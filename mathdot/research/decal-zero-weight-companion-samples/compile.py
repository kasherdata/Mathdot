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
        if op in (180,181,129,79,88,87,95,169,129,128,170,171,250,136,133,131):
            key=str(op);o=out.setdefault(key,[0,0]);o[0]+=1;o[1]+=widths.get(a[0],1)
        i+=count
    return out
here=Path(__file__).resolve().parent
source=(here.parents[2]/'servers/rendering/renderer_rd/shaders/forward_clustered/scene_forward_clustered.glsl').read_text()
assert sha1(('blob '+str(len(source.encode()))+'\0').encode()+source.encode()).hexdigest()=='d001bd4c55423da97066524ae892c890f3f6e7e7'
a=source.index('\t\t\t\tif (decals.data[decal_index].albedo_rect != vec4(0.0)) {')
z=source.index('\n\t\t\t}\n\t\t}\n\t}',a)
baseline=source[a:z]
candidate=(here/'candidate.glsl.txt').read_text()
orm=(here/'candidate-orm.glsl.txt').read_text()
decal_struct=(here.parents[2]/'servers/rendering/renderer_rd/shaders/decal_data_inc.glsl').read_text()
prefix="""#version 450
#define MIP_VALUE 1
layout(set=0,binding=0) uniform texture2D decal_atlas_srgb;
layout(set=0,binding=1) uniform texture2D decal_atlas;
layout(set=0,binding=2) uniform sampler decal_sampler;
"""+decal_struct+"""
layout(std430,set=1,binding=0) readonly buffer Decals { DecalData data[]; } decals;
layout(push_constant,std430) uniform Params { uint certified; uint index; float fade; } p;
layout(location=0) in vec3 uv_local;
layout(location=1) in vec3 n_input;
layout(location=2) in vec3 a_input;
layout(location=3) in vec3 orm_input;
layout(location=4) in vec3 e_input;
layout(location=0) out vec4 c0;
layout(location=1) out vec4 c1;
layout(location=2) out vec4 c2;
bool sc_decal_use_mipmaps(){return MIP_VALUE != 0;}
void main(){
uint decal_index=p.index;
float fade=p.fade;
vec2 ddx=dFdx(uv_local.xz), ddy=dFdy(uv_local.xz);
vec3 normal=n_input,albedo=a_input,emission=e_input;
float ao=orm_input.r,roughness=orm_input.g,metallic=orm_input.b;
"""
suffix=""" c0=vec4(albedo,ao);c1=vec4(normal,roughness);c2=vec4(emission,metallic);}
"""
c=init();ret=[]
for mip in (0,1):
    for name,fn in [('native',baseline),('orm_only',orm),('skip',candidate)]:
        for opt in (0,2):
            s=(prefix.replace('#define MIP_VALUE 1','#define MIP_VALUE '+str(mip))+fn+suffix).encode();o=optinit();setopt(o,opt)
            res=comp(c,s,len(s),1,name.encode(),b'main',o)
            assert status(res)==0,err(res).decode()
            blob=C.string_at(data(res),length(res))
            ret.append(dict(mode=name,mip=mip,opt=opt,bytes=len(blob),instructions=instructions(blob)))
            release(res);optdestroy(o)
destroy(c);print(json.dumps(ret,indent=2))
