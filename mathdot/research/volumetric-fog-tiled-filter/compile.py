import ctypes as C
from pathlib import Path
lib=C.CDLL('libshaderc.so.1')
def fun(n,r,*args):
 f=getattr(lib,n);f.restype=r;f.argtypes=args;return f
P=C.c_void_p;S=C.c_char_p;I=C.c_int;Z=C.c_size_t
init=fun('shaderc_compiler_initialize',P)
compile=fun('shaderc_compile_into_spv',P,P,S,Z,I,S,S,P)
status=fun('shaderc_result_get_compilation_status',I,P)
err=fun('shaderc_result_get_error_message',S,P)
length=fun('shaderc_result_get_length',Z,P)
release=fun('shaderc_result_release',None,P)
destroy=fun('shaderc_compiler_release',None,P)
c=init()
for mode in ('BASELINE','TILED','FUSED'):
 source=Path('filter.glsl').read_text().replace('#version 450','#version 450\n#define '+mode).encode()
 # shaderc_compute_shader = 2
 result=compile(c,source,len(source),2,b'filter.glsl',b'main',None)
 print(mode,'status',status(result),'bytes',length(result),err(result).decode())
 assert status(result)==0
 release(result)
destroy(c)
