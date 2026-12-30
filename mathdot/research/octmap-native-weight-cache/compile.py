from pathlib import Path
import ctypes as C, struct
lib=C.CDLL('libshaderc.so.1')
def fun(n,r,*a):
    f=getattr(lib,n); f.restype=r; f.argtypes=a; return f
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
    w=struct.unpack('<%dI'%(len(blob)//4),blob); i=5; out={}
    while i<len(w):
        count,op=w[i]>>16,w[i]&65535
        assert count>0
        key='ext_'+str(w[i+4]) if op==12 and count>=5 else 'op_'+str(op)
        out[key]=out.get(key,0)+1
        i+=count
    return out
def compile_one(name, source,disk):
    source=source.encode()
    for opt in [0,2]:
        o=optinit();setopt(o,opt)
        res=comp(c,source,len(source),2,name.encode(),b'main',o)
        print(name,'opt',opt,'status',status(res),'bytes',length(res),err(res).decode())
        assert status(res)==0
        blob=C.string_at(data(res),length(res))
        counts=instructions(blob)
        print('Normalize',counts.get('ext_69',0),'Pow',counts.get('ext_26',0),'Sqrt',counts.get('ext_31',0),'InverseSqrt',counts.get('ext_32',0),'explicitLod',counts.get('op_88',0),'fetch',counts.get('op_95',0),'FDiv',counts.get('op_136',0))
        release(res);optdestroy(o)
root=Path('.')
if not (root/'oct_inc.glsl').exists():
    root=Path(__file__).resolve().parents[3]/'servers/rendering/renderer_rd/shaders'
oct=(root/'oct_inc.glsl').read_text()
def load(name):
    p=root/name if (root/name).exists() else root/'effects'/name
    return p.read_text().replace('#[compute]','').replace('#include "../oct_inc.glsl"',oct)
c=init()
for hq in [False,True]:
    for array in [False,True]:
        source=load('octmap_filter.glsl').replace('#VERSION_DEFINES','#define OCTMAP_FORMAT rgba16f\n'+('#define USE_HIGH_QUALITY\n' if hq else '')+('#define USE_TEXTURE_ARRAY\n' if array else ''))
        compile_one(f'filter_{int(hq)}_{int(array)}_base',source,None)
        compile_one(f'filter_{int(hq)}_{int(array)}_no_l2',source.replace('vec3_to_oct_with_border(normalize(sample_dir), params.border_size)','vec3_to_oct_with_border(sample_dir, params.border_size)'),None)
source=load('octmap_downsampler.glsl').replace('#VERSION_DEFINES','#define OCTMAP_FORMAT rgba16f')
compile_one('downsample_base',source,None)
start=source.index('float weights[4];')
end=source.index('vec4 color = textureLod',start)
gen=source.replace('layout(OCTMAP_FORMAT, set = 1, binding = 0)','layout(rgba32f, set = 1, binding = 0)')
a=gen.index('vec4 color = textureLod'); z=gen.index('imageStore(dest_octmap, ivec2(id), color);',a)+len('imageStore(dest_octmap, ivec2(id), color);')
gen=gen[:a]+'imageStore(dest_octmap, ivec2(id), vec4(weights[0],weights[1],weights[2],weights[3]));'+gen[z:]
compile_one('weight_cache_generate',gen,None)
plain=source[:start]+'''vec4 cw=texelFetch(cached_weights,ivec2(id),0);
        float weights[4]=float[](cw.x,cw.y,cw.z,cw.w);
        '''+source[end:]
plain=plain.replace('layout(set = 0, binding = 0) uniform sampler2D source_octmap;','layout(set = 0, binding = 0) uniform sampler2D source_octmap;\nlayout(set=2,binding=0) uniform sampler2D cached_weights;')
compile_one('weight_cache_rgba32',plain,None)
decoder='''
        uint x=id.x,y=id.y,N=params.size;
        bool rx=x >= (N+1u)/2u, ry=y >= (N+1u)/2u;
        uint xx=rx?N-1u-x:x, yy=ry?N-1u-y:y;
        bool sw=xx>yy;
        if(sw){uint z=xx;xx=yy;yy=z;}
        vec4 can=canonical.weights[yy*(yy+1u)/2u+xx];
        uint packed=texelFetch(residual_tex,ivec2(id),0).r;
        float weights[4];
        for(uint k=0u;k<4u;k++){
            uint a=k&1u,b=k>>1u;if(rx)a=1u-a;if(ry)b=1u-b;if(sw){uint z=a;a=b;b=z;}
            uint m=(packed>>(k*BITS))&((1u<<BITS)-1u);
            int d=int(m);if(m>=(1u<<(BITS-1u)))d-=int(1u<<BITS);
            weights[k]=uintBitsToFloat(uint(int(floatBitsToUint(can[a+2u*b]))+d));
        }
        '''
for bits in [4,8]:
    packed_source=source[:start]+decoder+source[end:]
    packed_source=packed_source.replace('#define OCTMAP_FORMAT rgba16f','#define OCTMAP_FORMAT rgba16f\n#define BITS '+str(bits)+'u')
    packed_source=packed_source.replace('layout(set = 0, binding = 0) uniform sampler2D source_octmap;','layout(set = 0, binding = 0) uniform sampler2D source_octmap;\nlayout(std430,set=2,binding=0) readonly buffer Canon {vec4 weights[];} canonical;\nlayout(set=2,binding=1) uniform usampler2D residual_tex;')
    compile_one('weight_cache_residual_'+str(bits),packed_source,None)
destroy(c)
