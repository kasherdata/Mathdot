shader_type spatial;
#include "res://character_marks.gdshaderinc"
uniform vec4 base_color : source_color = vec4(0.60,0.58,0.44,1.0);
uniform float base_roughness : hint_range(0.0,1.0) = 0.52;
uniform float base_metallic : hint_range(0.0,1.0) = 0.0;
void vertex() {
	md_cm_rest = CUSTOM3.xyz;
	md_cm_vertex_wet = md_cm_wet_at_vertex(CUSTOM3);
}
void fragment() {
	vec3 col=base_color.rgb;
	float rough=base_roughness;
	vec3 nm=vec3(0.5,0.5,1.0);
	float wet=0.0;
	md_cm_apply(col,rough,nm,wet);
	ALBEDO=col;
	ROUGHNESS=rough;
	METALLIC=base_metallic;
	NORMAL_MAP=nm;
}
