"""Standalone software EGL check of the Godot sky shader's arithmetic.

Run export_samples.gd beforehand in a native Godot build. The test uses those
actual RGBF image bytes. It substitutes only the sky-specific entry point and
builtins with a fullscreen GLSL draw, not the engine's sky renderer.
"""
import hashlib
import base64
import json
from pathlib import Path
import re
import sys
import zlib
import moderngl
import numpy as np

root=Path(__file__).resolve().parent
sample_dir=Path(sys.argv[1])
packed=base64.b64decode("".join(re.findall(r'"([A-Za-z0-9+/=]{100,})"',(root/"sky_table_data.gd").read_text())))
raw=zlib.decompress(packed)
assert len(raw)==60320 and hashlib.sha256(raw).hexdigest()=="b51181b9f61f7a59ecca89dfbac85146d1627492e67a50c3d034b9fa786b020b"
a=np.frombuffer(raw,'<f4')
elev=a[:26].astype(float)
table=a[26:-78].reshape(26,2,6,16,3).astype(float)
meta=json.loads((sample_dir/"samples.json").read_text())
rng=np.random.default_rng(1470)
n=64
dirs=rng.normal(size=(n*n,3))
dirs/=np.linalg.norm(dirs,axis=1,keepdims=True)
dirs[:8]=[[0,1,0],[0,-1,0],[-1e-6,1,0],[1e-6,1,0],[1,0,0],[-1,0,0],[0,0,1],[0,0,-1]]
dirs=dirs.astype(np.float32)
dirs/=np.linalg.norm(dirs,axis=1,keepdims=True).astype(np.float32)

# Translate Godot-specific declarations and entry/built-in names only.
shader=(root/"clear_sky.gdshader").read_text()
shader=shader.replace("shader_type sky;","")
shader=shader.replace(" : filter_linear, repeat_disable","")
shader=shader.replace("void sky()", "void shade_sky()")
shader="#version 330\nuniform sampler2D direction_map;\nout vec4 output_color;\nconst float PI=3.141592653589793;\n#define EYEDIR texelFetch(direction_map,ivec2(gl_FragCoord.xy),0).xyz\n#define COLOR output_color.rgb\n"+shader+"\nvoid main(){output_color.a=1.;shade_sky();}\n"
ctx=moderngl.create_standalone_context(require=330,backend="egl")
print("EGL renderer:",ctx.info["GL_RENDERER"],"GL",ctx.version_code)
prog=ctx.program(vertex_shader="""#version 330
void main(){ vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2); gl_Position=vec4(p*2.0-1.0,0,1); }
""",fragment_shader=shader)
vao=ctx.vertex_array(prog,[])
dir_tex=ctx.texture((n,n),3,dirs.tobytes(),dtype="f4")
dir_tex.use(0);prog["direction_map"].value=0
target=ctx.texture((n,n),4,dtype="f4")
fbo=ctx.framebuffer(color_attachments=[target])
fbo.use()

def horizontal(d):
    q=d[..., [0,2]].astype(float)
    norm=np.linalg.norm(q,axis=-1)
    return np.where((norm>1e-6)[...,None],q/np.maximum(norm[...,None],1e-30),np.array([1.,0.]))
def predict(images,sun,haze,exposure):
    up=np.clip(dirs[:,1].astype(float),0,1)
    u=horizontal(dirs);v=horizontal(sun[None,:])[0]
    x=np.sqrt(np.arcsin(up)/(np.pi/2))*15
    y=np.arccos(np.clip(u@v,-1,1))/np.pi*5
    ix=np.minimum(np.floor(x).astype(int),14);iy=np.minimum(np.floor(y).astype(int),4)
    fx=x-ix;fy=y-iy
    def bil(image):
        return ((1-fx)*(1-fy))[:,None]*image[iy,ix]+(fx*(1-fy))[:,None]*image[iy,ix+1]+((1-fx)*fy)[:,None]*image[iy+1,ix]+(fx*fy)[:,None]*image[iy+1,ix+1]
    horizontal_len=np.sqrt(np.maximum(0,1-up*up))
    sky=np.stack([u[:,0]*horizontal_len,up,u[:,1]*horizontal_len],axis=1)
    c=np.clip(sky@sun,-1,1)
    g=.8
    pr=3/(16*np.pi)*(1+c*c)
    pm=3/(8*np.pi)*(1-g*g)*(1+c*c)/((2+g*g)*(1+g*g-2*g*c)**1.5)
    return exposure*(bil(images[0])*pr[:,None]+haze*bil(images[1])*pm[:,None])

max_texture_error=0
worst=0
rmse=0
nvalues=0
for i,row in enumerate(meta):
    sun=np.asarray(row["direction"],np.float32)
    actual_sun=np.degrees(np.arcsin(np.clip(float(sun[1]),-1,1)))
    k=np.clip(np.searchsorted(elev,actual_sun,side="right")-1,0,24)
    f=np.clip((actual_sun-elev[k])/(elev[k+1]-elev[k]),0,1)
    expected_rows=table[k] if f==0 else table[k+1] if f==1 else np.where((table[k]==0)&(table[k+1]==0),0,np.exp((1-f)*np.log(np.maximum(table[k],1e-12))+f*np.log(np.maximum(table[k+1],1e-12))))
    images=np.stack([np.fromfile(sample_dir/f"{i}-{p}.bin",dtype="<f4").reshape(6,16,3) for p in ["air","haze"]])
    terr=float(np.max(abs(images-expected_rows)))
    max_texture_error=max(max_texture_error,terr)
    assert terr<2e-6
    textures=[ctx.texture((16,6),3,im.tobytes(),dtype="f4") for im in images]
    for t in textures:t.filter=(moderngl.LINEAR,moderngl.LINEAR);t.repeat_x=False;t.repeat_y=False
    textures[0].use(1);textures[1].use(2)
    prog["air"].value=1;prog["haze"].value=2;prog["sun_dir"].value=tuple(sun)
    for haze,exposure in [(0.,1.),(1.,1.),(1.,10.)]:
        prog["haze_amount"].value=haze;prog["exposure"].value=exposure
        vao.render(vertices=3)
        got=np.frombuffer(fbo.read(components=3,dtype="f4"),dtype=np.float32).reshape(-1,3)
        expected=predict(images.astype(float),sun.astype(float),haze,exposure)
        err=float(np.max(abs(got-expected))); rel=float(np.sqrt(np.mean((got-expected)**2))/max(np.sqrt(np.mean(expected**2)),1e-12))
        if not (np.isfinite(got).all() and np.min(got)>=0 and err<5e-4 and rel<1e-4):
            j=int(np.argmax(np.max(abs(got-expected),axis=1)))
            print("DIAGNOSTIC",row["elevation"],haze,exposure,"err",err,"rel",rel,"min",got.min(),"range",expected.min(),expected.max(),"direction",dirs[j],"got",got[j],"expected",expected[j],flush=True)
            raise AssertionError("software shader parity")
        worst=max(worst,err);rmse=max(rmse,rel);nvalues+=got.size
    for t in textures:t.release()
print("Godot RGBF texel independent max abs",max_texture_error)
print("Software EGL RGB values",nvalues,"worst absolute",worst,"worst relative RMSE",rmse)
