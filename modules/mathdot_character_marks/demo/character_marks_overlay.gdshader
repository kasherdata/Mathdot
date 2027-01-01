shader_type spatial;
// Draws the marks over any material, which stays as it is. Costs a second draw
// of the mesh, but only while it carries marks or water.
render_mode blend_premul_alpha, depth_draw_never, cull_back, shadows_disabled;
#include "character_marks.gdshaderinc"

void vertex() {
	md_cm_rest = CUSTOM3.xyz;
	md_cm_soak = md_cm_soak_at_vertex(CUSTOM3);
}

void fragment() {
	if (md_cm_soak.y <= 0.0) {
		discard;
	}
	vec4 dirt;
	float dirt_roughness;
	float water;
	vec3 slope;
	md_cm_evaluate(VERTEX, dirt, dirt_roughness, water, slope);
	float cover = max(dirt.a, water);
	if (cover < 0.004) {
		discard;
	}
	// What is left of the material below; the rest is the dirt's own light.
	ALPHA = 1.0 - md_cm_darken(water) * (1.0 - dirt.a);
	PREMUL_ALPHA_FACTOR = 1.0;
	ALBEDO = dirt.rgb * dirt.a;
	SPECULAR = mix(0.5, 0.3, md_cm_soak.y) * cover;
	float wet_roughness = mix(0.20, 0.58, md_cm_soak.y);
	ROUGHNESS = mix(wet_roughness, mix(dirt_roughness, min(dirt_roughness, 0.45), water), dirt.a);
	NORMAL = md_cm_bend(VERTEX, NORMAL, slope);
}
