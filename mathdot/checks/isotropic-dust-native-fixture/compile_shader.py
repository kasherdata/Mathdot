"""Optional Linux offline shaderc compiler check; no GPU/native device involved."""
from pathlib import Path
import ctypes as C
L=C.CDLL('libshaderc.so.1')
L.shaderc_compiler_initialize.restype=C.c_void_p
L.shaderc_compile_into_spv.argtypes=[C.c_void_p,C.c_char_p,C.c_size_t,C.c_int,C.c_char_p,C.c_char_p,C.c_void_p];L.shaderc_compile_into_spv.restype=C.c_void_p
L.shaderc_result_get_compilation_status.argtypes=[C.c_void_p];L.shaderc_result_get_compilation_status.restype=C.c_int
L.shaderc_result_get_error_message.argtypes=[C.c_void_p];L.shaderc_result_get_error_message.restype=C.c_char_p
L.shaderc_result_get_length.argtypes=[C.c_void_p];L.shaderc_result_get_length.restype=C.c_size_t
L.shaderc_result_release.argtypes=[C.c_void_p];L.shaderc_compiler_release.argtypes=[C.c_void_p]
s=Path(__file__).with_name('dust.glsl').read_text().replace('#[compute]\n','',1).encode()
c=L.shaderc_compiler_initialize()
r=L.shaderc_compile_into_spv(c,s,len(s),2,b'dust.comp',b'main',None)
status=L.shaderc_result_get_compilation_status(r)
print('shaderc compute status',status,'SPIR-V length',L.shaderc_result_get_length(r),'message',L.shaderc_result_get_error_message(r))
L.shaderc_result_release(r);L.shaderc_compiler_release(c)
raise SystemExit(status)
