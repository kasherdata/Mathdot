"""Translated GLSL fragment arithmetic smoke test; NOT Godot shader parser."""
import pathlib,re,ctypes as ct,sys
def source_to_glsl(src):
    uniforms=[]
    for line in src.splitlines():
        if line.startswith("uniform "):
            t,n=re.match(r"uniform\s+(\w+)\s+(\w+)",line).groups()
            uniforms.append((t,n))
    funcs=src[src.index("vec3 normal_raw"):].replace("void fragment(){","void main(){").replace("ALBEDO","out_color")
    header="#version 450\nlayout(location=0) in vec2 patch_xy;\nlayout(location=1) in vec3 VERTEX;\nlayout(location=2) in vec2 VIEWPORT_SIZE;\nlayout(location=0) out vec3 out_color;\n"
    header+="layout(set=0,binding=0,std140) uniform Params {\n"+ "\n".join(t+" "+n+";" for t,n in uniforms)+"\n};\n"
    header+="const float EPS=1e-8;\nconst float PI=3.141592653589793;\n"
    return header+funcs
def compile_shader(src,path="/lib/x86_64-linux-gnu/libshaderc.so.1"):
    lib=ct.CDLL(path)
    def ff(name,out,args):
        f=getattr(lib,name);f.restype=out;f.argtypes=args;return f
    ptr=ct.c_void_p
    init=ff("shaderc_compiler_initialize",ptr,[])
    release=ff("shaderc_compiler_release",None,[ptr])
    comp=ff("shaderc_compile_into_spv",ptr,[ptr,ct.c_char_p,ct.c_size_t,ct.c_int,ct.c_char_p,ct.c_char_p,ptr])
    status=ff("shaderc_result_get_compilation_status",ct.c_int,[ptr])
    error=ff("shaderc_result_get_error_message",ct.c_char_p,[ptr])
    size=ff("shaderc_result_get_length",ct.c_size_t,[ptr])
    free=ff("shaderc_result_release",None,[ptr])
    c=init();raw=src.encode();r=comp(c,raw,len(raw),1,b"specular-surrogate.frag",b"main",None)
    try:
        if status(r):raise RuntimeError(error(r).decode())
        print("Translated isolated GLSL fragment arithmetic PASS",size(r),"SPIR-V bytes")
    finally:free(r);release(c)
if __name__=="__main__":
    compile_shader(source_to_glsl(pathlib.Path(__file__).with_name("specialist.gdshader").read_text()),sys.argv[1] if len(sys.argv)>1 else "/lib/x86_64-linux-gnu/libshaderc.so.1")
