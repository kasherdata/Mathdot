"""Optional isolated GLSL fragment arithmetic smoke test using shaderc C API.
NOT Godot shading-language parser or actual renderer shader variant.
No files produced; shaderc compilation only.
"""
import ctypes as ct
import pathlib,sys
def compile_fragment(source,library="/lib/x86_64-linux-gnu/libshaderc.so.1"):
    src=source.split("void fragment(){",1)[1]
    src=src.replace("ALBEDO=col;","out_color=vec4(col,1.0);")
    glsl="""#version 450
layout(location=0) in vec2 film_pixel;
layout(location=0) out vec4 out_color;
layout(push_constant) uniform Params {int layer_id;float time_index;} params;
#define layer_id params.layer_id
#define time_index params.time_index
const float PI=3.141592653589793;
const float TAU=6.283185307179586;
void main(){
"""+src
    lib=ct.CDLL(library)
    def f(name,restype,types):
        fn=getattr(lib,name);fn.restype=restype;fn.argtypes=types;return fn
    ptr=ct.c_void_p
    init=f("shaderc_compiler_initialize",ptr,[])
    release=f("shaderc_compiler_release",None,[ptr])
    compile=f("shaderc_compile_into_spv",ptr,[ptr,ct.c_char_p,ct.c_size_t,ct.c_int,ct.c_char_p,ct.c_char_p,ptr])
    status=f("shaderc_result_get_compilation_status",ct.c_int,[ptr])
    err=f("shaderc_result_get_error_message",ct.c_char_p,[ptr])
    length=f("shaderc_result_get_length",ct.c_size_t,[ptr])
    free=f("shaderc_result_release",None,[ptr])
    compiler=init()
    if not compiler:raise RuntimeError("shaderc init failure")
    raw=glsl.encode()
    result=compile(compiler,raw,len(raw),1,b"planar-surrogate.frag",b"main",None)
    if not result:raise RuntimeError("shaderc returned no result")
    try:
        if status(result)!=0:raise RuntimeError(err(result).decode())
        print("Isolated translated Vulkan GLSL fragment arithmetic PASS",length(result),"SPIR-V bytes")
    finally:
        free(result);release(compiler)
if __name__=="__main__":
    compile_fragment(pathlib.Path(__file__).with_name("planes.gdshader").read_text(encoding="utf-8"),sys.argv[1] if len(sys.argv)>1 else "/lib/x86_64-linux-gnu/libshaderc.so.1")
