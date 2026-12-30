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
def analyze(blob):
    w=struct.unpack('<%dI'%(len(blob)//4),blob);i=5; widths={};blocks={};loops=[];current=None;allins=[]
    while i<len(w):
        count,op=w[i]>>16,w[i]&65535;a=w[i+1:i+count];assert count>0
        if op==23:widths[a[0]]=a[2]
        if op==248:current=a[0];blocks[current]=[]
        if op==56:current=None
        if current is not None:
            blocks[current].append((op,a))
            if op==246:loops.append((current,a[0],a[1]))
        allins.append((op,a));i+=count
    def total(ins):
        out={}
        for op,a in ins:
            k=None
            if op in (129,131,133,136,148,250):k='op_'+str(op)
            elif op==12 and len(a)>=4:k='ext_'+str(a[3])
            if k is not None:
                q=out.setdefault(k,[0,0]);q[0]+=1;q[1]+=widths.get(a[0],1) if op!=250 else 1
        return out
    res=[]
    for h,m,c in loops:
        ids=set();todo=[h]
        while todo:
            k=todo.pop()
            if k==m or k in ids or k not in blocks:continue
            ids.add(k)
            for op,a in blocks[k]:
                if op==249:todo.append(a[0])
                elif op==250:todo.extend([a[1],a[2]])
        res.append(dict(blocks=len(ids),counts=total([v for k in ids for v in blocks[k]])))
    return dict(total=total(allins),loops=res)
here=Path(__file__).resolve().parent
source=(here.parents[2]/'servers/rendering/renderer_rd/shaders/scene_forward_lights_inc.glsl').read_text()
assert sha1(('blob '+str(len(source.encode()))+'\0').encode()+source.encode()).hexdigest()=='2449897c99e8b445f24aef0a15e0639c1e0cc0d0'
a=source.index('half D_GGX(')
z=source.index('\n#ifndef SHADOWS_DISABLED',a)
native=source[a:z]
candidate=(here/'candidate.glsl.txt').read_text()
half_source=(here.parents[2]/'servers/rendering/renderer_rd/shaders/half_inc.glsl').read_text()
prefix="""#version 450
DEFINES
#define MATHDOT_F82_PARAM
#define MATHDOT_F82_ARG
#define M_PI 3.14159265359
"""+half_source+"""
struct Light { vec4 dir_size;vec4 color_atten;float spec; };
layout(std430,set=0,binding=0) readonly buffer Lights { Light data[]; } lights;
layout(push_constant,std430) uniform Params { uint count;uint base_index;float metallic;float roughness; } p;
layout(location=0) in vec3 nn;
layout(location=1) in vec3 vv;
layout(location=2) in vec3 al;
layout(location=3) in vec3 ff;
layout(location=4) in vec3 ec;
layout(location=0) out vec4 diffuse;
layout(location=1) out vec4 specular;
"""
def body(pre,direction):
    return """void main(){
hvec3 N=hvec3(nn),V=hvec3(vv),albedo=hvec3(al),f0=hvec3(ff),energy_comp=hvec3(ec);
half metallic=half(p.metallic),roughness=half(p.roughness);
half alpha=half(1.0);hvec3 d=hvec3(0.0),sp=hvec3(0.0);
"""+(("""
hvec3 Vfixed = """+("hvec3(normalize(vv));" if direction else "V;")+"""
half pre_NdotV=max(dot(N,Vfixed),half(1e-4));
half pre_alpha=roughness*roughness;
half pre_f90=clamp(dot(f0,hvec3(50.0*0.33)),metallic,half(1.0));
hvec3 pre_span=pre_f90-f0;
half pre_SchlickV=SchlickFresnel(pre_NdotV);
""") if pre else "")+"""
for(uint i=0u;i<p.count;i++){
Light q=lights.data[p.base_index+i];
if(q.color_atten.a<=0.0)continue;
light_compute(N,hvec3(q.dir_size.xyz),"""+("Vfixed" if pre else ("hvec3(normalize(vv))" if direction else "V"))+""",half(q.dir_size.w),hvec3(q.color_atten.rgb),"""+("true" if direction else "false")+""",half(q.color_atten.a),f0,roughness,metallic,half(q.spec),albedo,alpha,vec2(0.5),energy_comp,"""+("pre_NdotV,pre_alpha,pre_f90,pre_span,pre_SchlickV," if pre else "")+"""d,sp);
}
diffuse=vec4(vec3(d),float(alpha));specular=vec4(vec3(sp),1.0);
}
"""
c=init();ret=[]
for fp16 in (False,True):
    for burley in (False,True):
        for direction in (False,True):
            defs='#define SPECULAR_SCHLICK_GGX\n'+('#define EXPLICIT_FP16\n' if fp16 else '')+('#define DIFFUSE_BURLEY\n' if burley else '')
            for name,fn in [('native',native),('hoisted',candidate)]:
                for opt in (0,2):
                    src=(prefix.replace('DEFINES',defs)+fn+body(name=='hoisted',direction)).encode()
                    o=optinit();setopt(o,opt)
                    res=comp(c,src,len(src),1,name.encode(),b'main',o)
                    assert status(res)==0,err(res).decode()
                    blob=C.string_at(data(res),length(res))
                    ret.append(dict(fp16=fp16,burley=burley,directional=direction,mode=name,opt=opt,bytes=len(blob),analysis=analyze(blob)))
                    release(res);optdestroy(o)
destroy(c);print(json.dumps(ret,indent=2))
