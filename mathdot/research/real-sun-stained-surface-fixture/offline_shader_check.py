"""Offline GLSL syntax/SPIR-V compilation of adapted receiver math only.
Not Godot shader code generation, native rendering, or a GPU result.
Requires ctypes-visible libshaderc.so.1 on Linux.
"""
import ctypes as c, pathlib
path=pathlib.Path(__file__).with_name("receiver.gdshader")
s=path.read_text().splitlines()
s=[l for l in s if not l.startswith(("shader_type ", "render_mode "))]
# Use explicit Vulkan UBO declarations instead of Godot standalone uniforms.
s=[l for l in s if not l.startswith(("uniform ", "varying "))]
source="""#version 450
layout(location=0) in vec3 in_world;
layout(location=0) out vec4 pixel;
layout(set=0,binding=0,std140) uniform Parameters { bool enabled; int sample_count; float disk_radius; float pane_y; vec2 pane_center; vec2 pane_half_extent; };
vec3 world_position, VERTEX, ALBEDO, NORMAL, LIGHT, LIGHT_COLOR, DIFFUSE_LIGHT;
float ROUGHNESS, METALLIC, ATTENUATION;
bool LIGHT_IS_DIRECTIONAL;
mat4 MODEL_MATRIX, INV_VIEW_MATRIX;
const float PI=3.141592653589793238;
"""+'\n'.join(s)+"""
void main(){
world_position=in_world;
VERTEX=in_world; MODEL_MATRIX=mat4(1.0); INV_VIEW_MATRIX=mat4(1.0);
NORMAL=vec3(0.0,1.0,0.0); LIGHT=normalize(vec3(0.35,1.0,0.18));
LIGHT_COLOR=vec3(1.0); LIGHT_IS_DIRECTIONAL=true; ATTENUATION=1.0;
DIFFUSE_LIGHT=vec3(0.0); vertex(); fragment(); light();
pixel=vec4(ALBEDO*DIFFUSE_LIGHT,1.0);
}
"""
L=c.CDLL("libshaderc.so.1")
L.shaderc_compiler_initialize.restype=c.c_void_p
L.shaderc_compile_into_spv.restype=c.c_void_p
L.shaderc_compile_into_spv.argtypes=[c.c_void_p,c.c_char_p,c.c_size_t,c.c_int,c.c_char_p,c.c_char_p,c.c_void_p]
L.shaderc_result_get_compilation_status.argtypes=[c.c_void_p]
L.shaderc_result_get_compilation_status.restype=c.c_int
L.shaderc_result_get_error_message.argtypes=[c.c_void_p]
L.shaderc_result_get_error_message.restype=c.c_char_p
L.shaderc_result_get_length.argtypes=[c.c_void_p]
L.shaderc_result_get_length.restype=c.c_size_t
L.shaderc_result_release.argtypes=[c.c_void_p]
L.shaderc_compiler_release.argtypes=[c.c_void_p]
compiler=L.shaderc_compiler_initialize()
raw=source.encode()
res=L.shaderc_compile_into_spv(compiler,raw,len(raw),1,b"receiver-adapted.frag",b"main",None)
status=L.shaderc_result_get_compilation_status(res)
print("Adapted fragment shaderc status:",status,"SPIR-V bytes:",L.shaderc_result_get_length(res))
print(L.shaderc_result_get_error_message(res).decode())
L.shaderc_result_release(res)
L.shaderc_compiler_release(compiler)
assert status==0
