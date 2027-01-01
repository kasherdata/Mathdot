// SPDX-License-Identifier: MIT
#pragma once
inline constexpr char MATHDOT_WEAR_SHADER_CODE[] = R"WEARSHADER(// SPDX-License-Identifier: MIT
// In vertex(): vary wear_uv = CUSTOM0.xy, and world_position = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz.
// Use a non-sRGB, filter_linear, repeat_disable atlas sampler, without mipmaps.
float md_wear_hash(vec3 cell) {
	vec3 q = fract(cell * vec3(0.1031, 0.1030, 0.0973));
	q += dot(q, q.yxz + 33.33);
	return fract((q.x + q.y) * q.z);
}
float md_wear_noise(vec3 p) {
	vec3 c = floor(p);
	vec3 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float a = mix(md_wear_hash(c), md_wear_hash(c + vec3(1,0,0)), f.x);
	float b = mix(md_wear_hash(c + vec3(0,1,0)), md_wear_hash(c + vec3(1,1,0)), f.x);
	float d = mix(md_wear_hash(c + vec3(0,0,1)), md_wear_hash(c + vec3(1,0,1)), f.x);
	float e = mix(md_wear_hash(c + vec3(0,1,1)), md_wear_hash(c + vec3(1,1,1)), f.x);
	return mix(mix(a,b,f.y),mix(d,e,f.y),f.z);
}
vec3 md_surface_wear_masks(sampler2D wear_atlas, vec2 wear_uv, vec3 world_position,
		float baked_distance, vec3 strengths, vec3 sizes, float variation) {
	vec3 data = texture(wear_atlas, wear_uv).rgb;
	// R/G are normalized distance to exposed/sheltered crease segments. Sentinel 1 = outside bake range.
	vec2 dist = data.rg * baked_distance;
	vec2 radius = clamp(sizes.xy, vec2(0.0001), vec2(max(baked_distance, 0.0001)));
	vec2 bands = (vec2(1.0) - smoothstep(0.15 * radius, radius, dist)) * step(vec2(0.0001), sizes.xy);
	float top = smoothstep(0.35, 0.85, data.b);
	float w = md_wear_noise(world_position / max(sizes.x * 1.7, 0.01));
	float d = md_wear_noise(world_position / max(sizes.y * 2.9, 0.01) + vec3(71.0));
	float t = md_wear_noise(world_position / max(sizes.z, 0.01) + vec3(137.0));
	vec3 broken = smoothstep(vec3(0.15),vec3(0.75),vec3(w,d,t));
	return clamp(vec3(bands, top * step(0.0001, sizes.z)) * strengths * mix(vec3(1.0), broken, clamp(variation,0.0,1.0)), vec3(0.0), vec3(1.0));
}
void md_surface_wear_apply(inout vec3 albedo, inout float roughness, vec3 masks,
		vec3 edge_color, vec3 dirt_color, vec3 dust_color, vec3 layer_roughness) {
	// Absolute layer colors permit scratches on metal as well as lighter exposed stone/wood.
	albedo = mix(albedo, edge_color, masks.x);
	albedo = mix(albedo, dirt_color, masks.y);
	albedo = mix(albedo, dust_color, masks.z);
	roughness = mix(roughness, layer_roughness.x, masks.x);
	roughness = mix(roughness, layer_roughness.y, masks.y);
	roughness = mix(roughness, layer_roughness.z, masks.z);
}
)WEARSHADER";
