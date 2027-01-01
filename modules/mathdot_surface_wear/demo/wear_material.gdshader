shader_type spatial;

#include "res://surface_wear.gdshaderinc"

uniform sampler2D wear_atlas : filter_linear, repeat_disable;
uniform float bake_distance = 0.25;
uniform vec4 base_color : source_color = vec4(0.43,0.33,0.24,1.0);
uniform vec4 edge_color : source_color = vec4(0.82,0.70,0.48,1.0);
uniform vec4 dirt_color : source_color = vec4(0.11,0.08,0.04,1.0);
uniform vec4 dust_color : source_color = vec4(0.44,0.42,0.24,1.0);
uniform float base_roughness = 0.7;
uniform float base_metallic = 0.0;
uniform vec3 strengths = vec3(0.9,0.8,0.4);
uniform vec3 sizes = vec3(0.09,0.19,0.35);
uniform float variation : hint_range(0.0,1.0) = 0.55;
uniform vec3 layer_roughness = vec3(0.42,0.95,0.9);
varying vec2 wear_uv;
varying vec3 world_position;
void vertex() {
	wear_uv = CUSTOM0.xy;
	world_position = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}
void fragment() {
	vec3 color = base_color.rgb;
	float rough = base_roughness;
	vec3 masks = md_surface_wear_masks(wear_atlas, wear_uv, world_position, bake_distance, strengths, sizes, variation);
	md_surface_wear_apply(color, rough, masks, edge_color.rgb, dirt_color.rgb, dust_color.rgb, layer_roughness);
	ALBEDO = color;
	ROUGHNESS = rough;
	METALLIC = base_metallic * (1.0 - max(masks.y, masks.z));
}
