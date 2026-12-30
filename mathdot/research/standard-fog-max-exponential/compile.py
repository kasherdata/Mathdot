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
        if op==12 and len(a)>=4 and a[3] in (26,27,28,37,40,66):
            key='ext_'+str(a[3]);o=out.setdefault(key,[0,0]);o[0]+=1;o[1]+=widths.get(a[0],1)
        if op in (180,181,129,79,95,169,128,170,171,250):
            key=str(op);o=out.setdefault(key,[0,0]);o[0]+=1;o[1]+=widths.get(a[0],1)
        i+=count
    return out
prefix="""#version 450
struct Scene { float fog_depth_begin; float fog_depth_end; float fog_depth_curve; float fog_density; float fog_height; float fog_height_density; vec4 inv_view_matrix[3]; };
layout(std140,set=0,binding=0) uniform Block { Scene data; } scene_data_block;
layout(push_constant,std430) uniform Flags { uint depth_mode; uint height_mode; } flags;
layout(location=0) in vec3 vertex;
layout(location=0) out vec4 color;
DEPTH_DEFINE
HEIGHT_DEFINE
bool sc_use_depth_fog(){return DEPTH_MODE;}
bool sc_use_fog_height_density(){return HEIGHT_MODE;}
void main(){
"""
suffix="""color=vec4(fog_amount);}
"""
here=Path(__file__).resolve().parent
root=here.parents[2]
native={}
for renderer,sub,expected in [('forward','forward_clustered','d001bd4c55423da97066524ae892c890f3f6e7e7'),('mobile','forward_mobile','a4f1016fbffb0e964599c95cf7642702a58f7f09')]:
    source=(root/'servers/rendering/renderer_rd/shaders'/sub/('scene_'+sub+'.glsl')).read_text()
    assert sha1(('blob '+str(len(source.encode()))+'\0').encode()+source.encode()).hexdigest()==expected
    start=source.index('\tfloat fog_amount = 0.0;',source.index('fog_process(vec3 vertex)'))
    end=source.index('\n\treturn '+('vec4' if renderer=='forward' else 'hvec4')+'(fog_color, fog_amount);',start)
    native[renderer]=source[start:end]
c=init();ret=[]
for renderer in ('forward','mobile'):
    for depth in ('off','on','spec','dynamic'):
        for height in (('dynamic',) if renderer=='forward' else ('off','on','spec','dynamic')):
            for variant in ('native','candidate','split','shared'):
                for opt in (0,2):
                    fn=native[renderer] if variant=='native' else (here/f'{renderer}-{variant}.glsl.txt').read_text()
                    dp=('#define DEPTH_MODE '+('true' if depth=='on' else 'false')) if depth not in ('spec','dynamic') else ('layout(constant_id=0) const bool DEPTH_MODE=false;' if depth=='spec' else '#define DEPTH_MODE (flags.depth_mode != 0u)')
                    hp=('#define HEIGHT_MODE '+('true' if height=='on' else 'false')) if height not in ('spec','dynamic') else ('layout(constant_id=1) const bool HEIGHT_MODE=true;' if height=='spec' else '#define HEIGHT_MODE (flags.height_mode != 0u)')
                    s=(prefix.replace('DEPTH_DEFINE',dp).replace('HEIGHT_DEFINE',hp)+fn+suffix).encode();o=optinit();setopt(o,opt)
                    res=comp(c,s,len(s),1,variant.encode(),b'main',o)
                    assert status(res)==0,err(res).decode()
                    blob=C.string_at(data(res),length(res))
                    ret.append(dict(renderer=renderer,depth=depth,height=height,variant=variant,opt=opt,bytes=len(blob),instructions=instructions(blob)))
                    release(res);optdestroy(o)
destroy(c);print(json.dumps(ret,indent=2))
