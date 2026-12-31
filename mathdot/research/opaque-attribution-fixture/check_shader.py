"""Offline GLSL expression check only, NOT Godot shader-language compilation or GPU execution."""
from pathlib import Path
import ctypes as C,json,re
P=Path(__file__).resolve().parent
source=re.search(r'const SHADER_TEMPLATE := """\n(.*?)\n"""',(P/"run.gd").read_text(),re.S).group(1)
lib=C.CDLL("libshaderc.so.1")
lib.shaderc_compiler_initialize.restype=C.c_void_p
lib.shaderc_compile_into_spv.argtypes=[C.c_void_p,C.c_char_p,C.c_size_t,C.c_int,C.c_char_p,C.c_char_p,C.c_void_p]
lib.shaderc_compile_into_spv.restype=C.c_void_p
lib.shaderc_result_get_compilation_status.argtypes=[C.c_void_p];lib.shaderc_result_get_compilation_status.restype=C.c_int
lib.shaderc_result_get_length.argtypes=[C.c_void_p];lib.shaderc_result_get_length.restype=C.c_size_t
lib.shaderc_result_get_error_message.argtypes=[C.c_void_p];lib.shaderc_result_get_error_message.restype=C.c_char_p
lib.shaderc_result_release.argtypes=[C.c_void_p]
lib.shaderc_compiler_release.argtypes=[C.c_void_p]
def compile_test(pairs,alu,fetch):
    text=source.replace("shader_type spatial;","").replace("render_mode cull_disabled, diffuse_lambert, specular_disabled;","")
    text=text.replace("uniform sampler2D tex_a : filter_nearest, repeat_disable;","layout(set=0,binding=0) uniform sampler2D tex_a;").replace("uniform sampler2D tex_b : filter_nearest, repeat_disable;","layout(set=0,binding=1) uniform sampler2D tex_b;")
    text=text.replace("void fragment()","void main()").replace("ALBEDO=","out_color=")
    text=text.replace("ROUGHNESS=1.0;","").replace("METALLIC=0.0;","").replace("SPECULAR=0.0;","")
    text=text.replace("__SIZE__","1024").replace("__PAIRS__",str(pairs)).replace("__ALU__",str(alu)).replace("__FETCH__","texelFetch(tex_a,q,0).rgb+texelFetch(tex_b,q,0).rgb" if fetch else "vec3(1.0)")
    text=("#version 450\nlayout(location=0) in vec2 UV;\nlayout(location=0) out vec3 out_color;\n"+text).encode()
    comp=lib.shaderc_compiler_initialize()
    if not comp:raise RuntimeError("shaderc compiler allocation failed")
    r=lib.shaderc_compile_into_spv(comp,text,len(text),1,b"opaque_expression.frag",b"main",None)
    if not r:raise RuntimeError("shaderc compilation call failed")
    status=lib.shaderc_result_get_compilation_status(r);n=lib.shaderc_result_get_length(r);msg=lib.shaderc_result_get_error_message(r).decode()
    lib.shaderc_result_release(r);lib.shaderc_compiler_release(comp)
    return dict(pairs=pairs,alu=alu,fetch=fetch,status=status,spirv_bytes=n,diagnostics=msg)
out=[compile_test(*x) for x in [(1,1,True),(32,1,True),(32,1,False),(1,256,True),(64,512,True)]]
print(json.dumps(out,indent=2))
assert all(x["status"]==0 for x in out)
