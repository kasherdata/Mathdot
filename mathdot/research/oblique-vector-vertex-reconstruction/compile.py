# Compile shared helper source with Vulkan GLSL shaderc; this is not Godot's renderer pipeline.
import ctypes as C,struct,json,sys
from hashlib import sha256
lib=C.CDLL('libshaderc.so.1')
def fun(n,r,*a):
 f=getattr(lib,n);f.restype=r;f.argtypes=a;return f
P=C.c_void_p; S=C.c_char_p; I=C.c_int; Z=C.c_size_t
init=fun('shaderc_compiler_initialize',P);optinit=fun('shaderc_compile_options_initialize',P)
setopt=fun('shaderc_compile_options_set_optimization_level',None,P,I)
comp=fun('shaderc_compile_into_spv',P,P,S,Z,I,S,S,P)
status=fun('shaderc_result_get_compilation_status',I,P);err=fun('shaderc_result_get_error_message',S,P)
length=fun('shaderc_result_get_length',Z,P);data=fun('shaderc_result_get_bytes',P,P)
release=fun('shaderc_result_release',None,P);optdestroy=fun('shaderc_compile_options_release',None,P);destroy=fun('shaderc_compiler_release',None,P)
source=open(sys.argv[1]).read()
helper=source[source.index('uint word('):source.index('void vertex(')]
header='''#version 450
layout(location=0) in vec3 in_pos;
layout(location=1) in vec3 in_norm;
layout(location=0) out vec3 norm;
layout(set=0,binding=0) uniform sampler2D packed_tex;
layout(set=0,binding=1) uniform sampler2D normal_tex;
layout(set=0,binding=2) uniform sampler2D direct_tex;
layout(set=0,binding=3,std140) uniform Params { vec2 coeff[9];float height_scale;vec2 residual_scale;};
'''
c=init();o=optinit();setopt(o,2);rows=[]
for mode in range(6):
 for bits in [12,20]:
  for depth_only in [False,True]:
   body='''void main(){
    ivec2 q=ivec2(round((in_pos.xy/vec2(.44,.38)+vec2(.5))*128.0));
    vec3 p=mode==3?in_pos:point_at(q);
    gl_Position=vec4(p,1.0);
    '''
   body+=('norm=vec3(0);' if depth_only else 'norm=mode==3?in_norm:((mode==1||mode==5)?oct_normal(q):normal_at(q,p));')+'}'
   s=(header+f'const int mode={mode}; const int bits_per_vertex={bits};\n'+helper+body).encode()
   r=comp(c,s,len(s),0,b'oblique.vert',b'main',o);assert status(r)==0,err(r).decode()
   a=C.string_at(data(r),length(r));w=struct.unpack('<'+'I'*(len(a)//4),a);i=5;ops={}
   while i<len(w):
    n=w[i]>>16;op=w[i]&65535;assert n>0
    ops[op]=ops.get(op,0)+1;i+=n
   rows.append(dict(mode=mode,bits=bits,depth_only=depth_only,spv_bytes=len(a),sha256=sha256(a).hexdigest(),static_image_fetch=ops.get(95,0),static_loop=ops.get(246,0),static_branch_conditional=ops.get(250,0)))
   release(r)
optdestroy(o);destroy(c);print(json.dumps(rows,indent=2))
