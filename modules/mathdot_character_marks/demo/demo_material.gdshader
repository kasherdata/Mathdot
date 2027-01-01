shader_type spatial;
#include "res://character_marks.gdshaderinc"
uniform vec4 base_color : source_color = vec4(0.60, 0.58, 0.44, 1.0);
uniform float base_roughness : hint_range(0.0, 1.0) = 0.52;
uniform float base_metallic : hint_range(0.0, 1.0) = 0.0;
void vertex() {
	md_cm_rest = CUSTOM3.xyz;
	md_cm_soak = md_cm_soak_at_vertex(CUSTOM3);
}
void fragment() {
	vec3 normal = NORMAL;
	vec3 color = base_color.rgb;
	float roughness = base_roughness;
	vec3 tangent_normal = vec3(0.5, 0.5, 1.0);
	float wetness;
	md_cm_apply(VERTEX, normal, color, roughness, tangent_normal, wetness);
	NORMAL = normal;
	ALBEDO = color;
	ROUGHNESS = roughness;
	METALLIC = base_metallic;
	NORMAL_MAP = tangent_normal;
}
