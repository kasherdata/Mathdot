from pathlib import Path
import ctypes as C, struct, json
from hashlib import sha1
lib=C.CDLL('libshaderc.so.1')
def fun(n,r,*a):
    f=getattr(lib,n);f.restype=r;f.argtypes=a;return f
P=C.c_void_p; S=C.c_char_p; I=C.c_int; Z=C.c_size_t
init=fun('shaderc_compiler_initialize',P)
optinit=fun('shaderc_compile_options_initialize',P)
setopt=fun('shaderc_compile_options_set_optimization_level',None,P,I)
comp=fun('shaderc_compile_into_spv',P,P,S,Z,I,S,S,P)
status=fun('shaderc_result_get_compilation_status',I,P)
err=fun('shaderc_result_get_error_message',S,P)
length=fun('shaderc_result_get_length',Z,P)
data=fun('shaderc_result_get_bytes',P,P)
release=fun('shaderc_result_release',None,P)
optdestroy=fun('shaderc_compile_options_release',None,P)
destroy=fun('shaderc_compiler_release',None,P)
def instructions(blob):
    w=struct.unpack('<%dI'%(len(blob)//4),blob); i=5; out={}; widths={}
    while i<len(w):
        count,op=w[i]>>16,w[i]&65535
        assert count>0
        a=w[i+1:i+count]
        if op==23: widths[a[0]]=a[2]
        if op==12 and len(a)>=4:
            key='ext_'+str(a[3]);o=out.setdefault(key,[0,0]);o[0]+=1;o[1]+=widths.get(a[0],1)
        if op in (180,181,129,79,87,88,95,169,128,170,171,250,133,131,136,148):
            key=str(op);o=out.setdefault(key,[0,0]);o[0]+=1;o[1]+=widths.get(a[0],1)
        i+=count
    return out
here=Path(__file__).resolve().parent
root=here.parents[2]/'servers/rendering/renderer_rd/shaders'
moment=(root/'lightmap_moments_inc.glsl').read_text()
bicubic=(root/'bicubic_filter_inc.glsl').read_text()
assert sha1(('blob '+str(len(moment.encode()))+'\0').encode()+moment.encode()).hexdigest()=='123e21210caff44345e91cc7d4fd652b6c873dcc'
assert sha1(('blob '+str(len(bicubic.encode()))+'\0').encode()+bicubic.encode()).hexdigest()=='cb720904b1432c8db9e23409d331e31e2e1056f3'
moment_candidate=(here/'moment-candidate.glsl.txt').read_text()
bicubic_candidate=(here/'bicubic-candidate.glsl.txt').read_text()
moment_prefix="""#version 450
layout(location=0) in vec3 l0;
layout(location=1) in vec3 rx;
layout(location=2) in vec3 ry;
layout(location=3) in vec3 rz;
layout(location=4) in vec3 n;
layout(location=5) in vec3 supplied_surface;
layout(location=6) in vec3 spec_normal;
layout(location=0) out vec4 out_diff;
layout(location=1) out vec4 out_spec;
layout(push_constant,std430) uniform Params{uint flags;float exposure;mat3 normal_xform;} p;
"""
def moment_body(candidate,normal_used,flag_mode):
    flags='bool accurate = '+('true' if flag_mode=='fixed' else '(p.flags & 1u)!=0u')+'; bool specular = '+('true' if flag_mode=='fixed' else '(p.flags&2u)!=0u')+';'
    prep='LightmapMomentPrepared prepared;' if candidate else ''
    first='prepared=lightmap_moment_prepare(rx,ry,rz,surface_normal); sh=lightmap_moment_evaluate(prepared,l0,rx,ry,rz,n,surface_normal);' if candidate else 'sh=lightmap_moment_light(l0,rx,ry,rz,n,surface_normal);'
    second='sp=lightmap_moment_evaluate(prepared,l0,rx,ry,rz,transformed_spec,surface_normal);' if candidate else 'sp=lightmap_moment_light(l0,rx,ry,rz,transformed_spec,surface_normal);'
    return """void main(){
vec3 surface_normal="""+('supplied_surface' if normal_used else 'n')+""";
"""+flags+'\n'+prep+"""
vec3 sh=l0;
sh += l0 * ry * n.y * 4.0;
sh += l0 * rz * n.z * 4.0;
sh += l0 * rx * n.x * 4.0;
if(accurate){"""+first+"""}
sh *= p.exposure;
vec3 sp=vec3(0.0);
if(specular){
const vec3 lum=vec3(0.2126,0.7152,0.0722);
vec3 l1=vec3(dot(l0*rx,lum),dot(l0*ry,lum),dot(l0*rz,lum));
float l1_len=length(l1), l0_luminance=dot(l0,lum);
if(l1_len>1e-5 && l0_luminance>1e-5){
vec3 L_view=normalize((l1/l1_len)*p.normal_xform);
float NdotL=max(dot(spec_normal,L_view),0.0);
if(NdotL>1e-4){
vec3 transformed_spec=normalize(p.normal_xform*spec_normal);
sp=l0;
sp += l0 * ry * transformed_spec.y * 4.0;
sp += l0 * rz * transformed_spec.z * 4.0;
sp += l0 * rx * transformed_spec.x * 4.0;
if(accurate){"""+second+"""}
sp *= p.exposure;
sp=max(sp,vec3(0.0))/max(NdotL,0.1);
}}}
out_diff=vec4(sh,1.0);out_spec=vec4(sp,1.0);
}
"""
bicubic_prefix="""#version 450
layout(set=0,binding=0) uniform texture2DArray lm;
layout(set=0,binding=1) uniform sampler SAMPLER_LINEAR_CLAMP;
layout(location=0) in vec3 uvw;
layout(location=0) out vec4 l0;
layout(location=1) out vec4 l1;
layout(location=2) out vec4 l2;
layout(location=3) out vec4 l3;
layout(push_constant,std430) uniform Params{vec2 size;} p;
"""
bicubic_body_native="""void main(){
l0=texture_array_bicubic(lm,uvw+vec3(0.0,0.0,0.0),p.size);
l1=texture_array_bicubic(lm,uvw+vec3(0.0,0.0,1.0),p.size);
l2=texture_array_bicubic(lm,uvw+vec3(0.0,0.0,2.0),p.size);
l3=texture_array_bicubic(lm,uvw+vec3(0.0,0.0,3.0),p.size);
}"""
bicubic_body_candidate="""void main(){
BicubicFootprint q=texture_array_bicubic_prepare(uvw.xy+vec2(0.0),p.size);
l0=texture_array_bicubic_evaluate(lm,uvw.z+0.0,q);
l1=texture_array_bicubic_evaluate(lm,uvw.z+1.0,q);
l2=texture_array_bicubic_evaluate(lm,uvw.z+2.0,q);
l3=texture_array_bicubic_evaluate(lm,uvw.z+3.0,q);
}"""
c=init();ret=[]
def run(src,name,kind,normal_used,flags,opt):
    s=src.encode();o=optinit();setopt(o,opt)
    res=comp(c,s,len(s),1,name.encode(),b'main',o)
    assert status(res)==0,err(res).decode()
    blob=C.string_at(data(res),length(res))
    ret.append(dict(kind=kind,mode=name,normal=normal_used,flags=flags,opt=opt,bytes=len(blob),instructions=instructions(blob)))
    release(res);optdestroy(o)
for use in (False,True):
    for flags in ('fixed','dynamic'):
        for name,fn in [('native',moment),('prepared',moment_candidate)]:
            for opt in (0,2):run(moment_prefix+fn+moment_body(name=='prepared',use,flags),name,'moments',use,flags,opt)
for name,fn,body in [('native',bicubic,bicubic_body_native),('prepared',bicubic_candidate,bicubic_body_candidate)]:
    for opt in (0,2):run(bicubic_prefix+fn+body,name,'bicubic',False,'fixed',opt)
destroy(c);print(json.dumps(ret,indent=2))
