#!/usr/bin/env python3
import ctypes as c,struct,json,sys
from pathlib import Path
def compile_all(common,packet,frame):
 l=c.CDLL('libshaderc.so.1')
 l.shaderc_compiler_initialize.restype=c.c_void_p
 l.shaderc_compile_options_initialize.restype=c.c_void_p
 l.shaderc_compile_options_set_optimization_level.argtypes=[c.c_void_p,c.c_int]
 l.shaderc_compile_into_spv.argtypes=[c.c_void_p,c.c_char_p,c.c_size_t,c.c_int,c.c_char_p,c.c_char_p,c.c_void_p];l.shaderc_compile_into_spv.restype=c.c_void_p
 l.shaderc_result_get_compilation_status.argtypes=[c.c_void_p];l.shaderc_result_get_compilation_status.restype=c.c_int
 l.shaderc_result_get_error_message.argtypes=[c.c_void_p];l.shaderc_result_get_error_message.restype=c.c_char_p
 l.shaderc_result_get_length.argtypes=[c.c_void_p];l.shaderc_result_get_length.restype=c.c_size_t
 l.shaderc_result_get_bytes.argtypes=[c.c_void_p];l.shaderc_result_get_bytes.restype=c.c_void_p
 l.shaderc_result_release.argtypes=[c.c_void_p];l.shaderc_compile_options_release.argtypes=[c.c_void_p];l.shaderc_compiler_release.argtypes=[c.c_void_p]
 cc=l.shaderc_compiler_initialize();opt=l.shaderc_compile_options_initialize();l.shaderc_compile_options_set_optimization_level(opt,2)
 out=[]
 for name,body in [('packet',packet),('frame',frame)]:
  for mode in range(14):
   src=body.replace('@COMMON@',common).replace('#version 450','#version 450\n#define MODE '+str(mode)).encode()
   r=l.shaderc_compile_into_spv(cc,src,len(src),2,(name+'.comp').encode(),b'main',opt)
   status=l.shaderc_result_get_compilation_status(r);err=l.shaderc_result_get_error_message(r).decode()
   rec={'fixture':name,'mode':mode,'status':status,'diagnostic':err}
   if status==0:
    b=c.string_at(l.shaderc_result_get_bytes(r),l.shaderc_result_get_length(r));w=struct.unpack('<'+'I'*(len(b)//4),b);i=5;ops={}
    while i<len(w):
     n=w[i]>>16;op=w[i]&65535
     if not n:raise ValueError('bad SPIRV')
     ops[op]=ops.get(op,0)+1;i+=n
    rec.update(bytes=len(b),static_instructions=sum(ops.values()),image_sample_explicit_lod=ops.get(88,0),loop_merge=ops.get(246,0))
   out.append(rec);l.shaderc_result_release(r)
 l.shaderc_compile_options_release(opt);l.shaderc_compiler_release(cc)
 return out
if __name__=='__main__':
 print(json.dumps(compile_all(*[Path(p).read_text() for p in ['gamut_common.glsl','packet.comp.glsl','frame.comp.glsl']]),indent=2))
