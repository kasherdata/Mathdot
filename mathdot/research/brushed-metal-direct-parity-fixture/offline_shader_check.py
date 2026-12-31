"""Offline adapted fragment compile only, NOT Godot generated shader or GPU."""
import ctypes as c
from pathlib import Path
f=Path(__file__).with_name("direct.gdshader")
lines=[l for l in f.read_text().splitlines() if not l.startswith(("shader_type ","render_mode ","uniform ","varying "))]
source="""#version 450
layout(location=0) in vec3 normal_input;
layout(location=0) out vec4 pixel;
layout(set=0,binding=0) uniform sampler2D energy_rows;
layout(set=0,binding=1,std140) uniform Params { vec3 f0_color; float rough_setting; float aniso_setting; float row_v; bool candidate; };
vec3 ALBEDO,NORMAL,TANGENT,BINORMAL,VIEW,LIGHT,LIGHT_COLOR,SPECULAR_LIGHT;
vec3 tangent_from_fragment,binormal_from_fragment;
float METALLIC,ROUGHNESS,ATTENUATION,SPECULAR_AMOUNT;
bool LIGHT_IS_DIRECTIONAL;
const float PI=3.141592653589793238;
"""+'\n'.join(lines)+"""
void main(){
NORMAL=normalize(normal_input);
TANGENT=normalize(cross(vec3(0,1,0),NORMAL)); BINORMAL=normalize(cross(NORMAL,TANGENT));
VIEW=vec3(0,0,1); LIGHT=normalize(vec3(-.65,.2,.74));
LIGHT_COLOR=vec3(1.0); ATTENUATION=1.0; SPECULAR_AMOUNT=1.0; LIGHT_IS_DIRECTIONAL=true;
SPECULAR_LIGHT=vec3(0); fragment(); light(); pixel=vec4(SPECULAR_LIGHT,1);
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
L.shaderc_result_release.argtypes=[c.c_void_p];L.shaderc_compiler_release.argtypes=[c.c_void_p]
compiler=L.shaderc_compiler_initialize();raw=source.encode()
res=L.shaderc_compile_into_spv(compiler,raw,len(raw),1,b'direct-adapted.frag',b'main',None)
status=L.shaderc_result_get_compilation_status(res)
print('Adapted fragment shaderc status',status,'SPIR-V bytes',L.shaderc_result_get_length(res))
print(L.shaderc_result_get_error_message(res).decode());L.shaderc_result_release(res);L.shaderc_compiler_release(compiler);assert status==0
