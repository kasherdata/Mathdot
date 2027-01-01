"""Independent CPU projection of actual Godot headless triangle and rigid-transform capture.
Not a Godot renderer, not actual shading/particles. Input is demo --reference --record JSON.
"""
import json,sys,numpy as np
from PIL import Image,ImageDraw
from pathlib import Path
frames=json.loads(Path(sys.argv[1]).read_text())
def norm(x):return x/np.linalg.norm(x)
def view(frame, eye, aim, w,h):
    im=Image.new('RGB',(w,h),(66,65,63)); d=ImageDraw.Draw(im)
    eye=np.asarray(eye); f=norm(np.asarray(aim)-eye); r=norm(np.cross(f,[0,1,0])); u=np.cross(r,f)
    focal=h/(2*np.tan(np.deg2rad(48/2)))
    def project(pos):
        p=np.asarray(pos)-eye; z=p@f
        return np.column_stack((w/2+focal*(p@r)/z,h/2-focal*(p@u)/z)),z
    tris=[]
    for x in range(-20,21):
        for z in range(-12,13):
            p=np.array([[x-.5,0,z-.5],[x+.5,0,z-.5],[x+.5,0,z+.5],[x-.5,0,z+.5]])
            xy,depth=project(p)
            if min(depth)>0:
                base=95 if (x+z)%2 else 98
                tris.append((depth.mean(),xy,(base,base-4,base-10)))
    for piece in frame['pieces']:
        t=np.asarray(piece['transform'])
        for surface in piece['surfaces']:
            verts=np.asarray(surface['vertices'])@t[:3]+t[3]
            for p in verts.reshape(-1,3,3):
                n=norm(np.cross(p[2]-p[0],p[1]-p[0]))
                if n@(eye-p.mean(axis=0))<=0:continue
                xy,depth=project(p)
                if min(depth)<=0:continue
                col=np.asarray(surface['color'])*(.38+.62*max(0,n@norm(np.array([-0.4,1,0.6]))))
                tris.append((depth.mean(),xy,tuple((col*255).clip(0,255).astype(int))))
    for _,xy,col in sorted(tris,key=lambda x:-x[0]):
        d.polygon([tuple(v) for v in xy],fill=col)
    d.text((8,8),f"{frame['step']/60:.2f} s",fill=(255,255,255))
    return im
dest=Path(__file__).parent
for name,eye,aim in [('14m',(0,7.5,12.7),(0,1.6,0)),('close',(3.5,3.9,6.2),(2.5,1.4,0))]:
    out=Image.new('RGB',(960,3*300),(34,34,34)); d=ImageDraw.Draw(out)
    for i,fi in enumerate([0,1,2,3,4,6]):
        pic=view(frames[fi],eye,aim,480,270)
        x=(i%2)*480;y=(i//2)*300
        out.paste(pic,(x,y+20))
        d.text((x+8,y+4),f"{name} | actual physics + independent CPU triangles",fill=(230,230,230))
    out.save(dest/f'{name}.png',optimize=True)
