import ctypes as C,struct,json,sys,re
from hashlib import sha256
lib=C.CDLL('libshaderc.so.1')
def fun(n,r,*a):
 f=getattr(lib,n);f.restype=r;f.argtypes=a;return f
P=C.c_void_p; S=C.c_char_p; I=C.c_int; Z=C.c_size_t
init=fun('shaderc_compiler_initialize',P);optinit=fun('shaderc_compile_options_initialize',P)
setopt=fun('shaderc_compile_options_set_optimization_level',None,P,I)
comp=fun('shaderc_compile_into_spv',P,P,S,Z,I,S,S,P);status=fun('shaderc_result_get_compilation_status',I,P)
err=fun('shaderc_result_get_error_message',S,P);length=fun('shaderc_result_get_length',Z,P);data=fun('shaderc_result_get_bytes',P,P)
release=fun('shaderc_result_release',None,P);optdestroy=fun('shaderc_compile_options_release',None,P);destroy=fun('shaderc_compiler_release',None,P)
root=sys.argv[1];c=init();o=optinit();setopt(o,2);rows=[]
for k in ('ornate','ornate_chip'):
 d=json.load(open(root+'/'+k+'.fused.json'));r=d['row'];T=r['T'];typ={'oct':0,'hemioct':1,'lambert':2,'stereo':3}[r['method']]
 for method in ('fused','ordinary'):
  source=open(method+'.gdshader').read()
  if method=='fused':
   source=source.replace('chart_bounds[81]',f'chart_bounds[{T*T}]')
   for label,old,new in [('pos_bits',20,12 if k=='ornate' else 20),('normal_u_bits',6,r['bu']),('normal_v_bits',6,r['bv']),('chart_size',16,max(1,r['B'])),('chart_count',9,T),('chart_type',2,typ)]:source=source.replace(f'const int {label}={old};',f'const int {label}={new};')
   ubo=f'vec2 coeff[9];float height_scale;vec2 residual_scale;vec3 axis_x;vec3 axis_y;vec3 axis_z;vec4 chart_bounds[{T*T}];';tex='fused_tex'
   text=source[source.index('const int pos_bits'):source.index('void fragment')]
  else:
   ubo='vec3 vector_scale;';tex='direct_tex';text=source[source.index('float signed16'):source.index('void fragment')]
  for depth in [False,True]:
   header=f'''#version 450
layout(location=0) in vec3 in_pos;
layout(location=0) out vec3 norm;
layout(set=0,binding=0) uniform sampler2D {tex};
layout(set=0,binding=1,std140) uniform Params {{ {ubo} }};
vec3 VERTEX;vec3 NORMAL;
'''
   text2=text.replace('void vertex(){','void main(){VERTEX=in_pos;')
   end=text2.rfind('}');text2=text2[:end]+'gl_Position=vec4(VERTEX,1);norm='+('vec3(0)'if depth else 'NORMAL')+';}'
   a=(header+text2).encode();rr=comp(c,a,len(a),0,b'research.vert',b'main',o);assert status(rr)==0,err(rr).decode()
   b=C.string_at(data(rr),length(rr));w=struct.unpack('<'+'I'*(len(b)//4),b);i=5;ops={}
   while i<len(w):
    n=w[i]>>16;op=w[i]&65535;assert n>0;ops[op]=ops.get(op,0)+1;i+=n
   assert ops.get(95,0)==1
   rows.append(dict(kind=k,method=method,depth_only=depth,spv_bytes=len(b),static_image_fetch=ops.get(95,0),sha256=sha256(b).hexdigest()))
   release(rr)
optdestroy(o);destroy(c);print(json.dumps(rows,indent=2))
