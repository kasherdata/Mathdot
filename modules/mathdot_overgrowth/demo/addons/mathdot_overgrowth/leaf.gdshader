// SPDX-License-Identifier: MIT
shader_type spatial;
render_mode cull_disabled;
// Ivy. INSTANCE_CUSTOM: how open the leaf lies (0 deep in the plant), how
// young it is, and two random numbers.
uniform vec3 old_color : source_color = vec3(0.10, 0.20, 0.065);
uniform vec3 young_color : source_color = vec3(0.33, 0.45, 0.13);
uniform vec3 autumn_color : source_color = vec3(0.45, 0.10, 0.05);
uniform float autumn : hint_range(0.0, 1.0) = 0.0;
uniform float wind : hint_range(0.0, 1.0) = 0.25;
varying flat vec4 leaf;
varying flat vec3 tint;

void vertex() {
	leaf = INSTANCE_CUSTOM;
	tint = mix(old_color, young_color, clamp(leaf.y * 0.8 + leaf.w * leaf.w * 0.25, 0.0, 1.0));
	tint *= 0.8 + 0.4 * leaf.w;
	tint = mix(tint, mix(autumn_color, vec3(0.42, 0.27, 0.05), leaf.w), smoothstep(1.0 - autumn, 1.3 - autumn, leaf.z + 0.3 * step(0.001, autumn) * leaf.x));
	// Gusts travel along the wall; each leaf shivers on its stalk.
	vec3 place = MODEL_MATRIX[3].xyz;
	float gust = 0.5 + 0.5 * sin(TIME * 0.9 - dot(place, vec3(0.9, 0.3, 0.7)));
	float shiver = sin(TIME * (5.0 + 3.0 * leaf.w) + leaf.z * 40.0);
	float swing = wind * (0.25 + 0.75 * gust) * (0.35 + 0.65 * leaf.x);
	VERTEX.z += swing * (0.10 + 0.14 * shiver) * max(VERTEX.y + 0.2, 0.0);
	VERTEX.x += swing * 0.10 * sin(TIME * 1.7 + leaf.w * 30.0) * max(VERTEX.y, 0.0);
}

float line(vec2 p, vec2 to, float width, float blur) {
	float t = clamp(dot(p, to) / dot(to, to), 0.0, 1.0);
	float w = width * (1.15 - t);
	return (1.0 - smoothstep(w, w + blur, length(p - to * t))) * min(1.0, w / blur);
}

void fragment() {
	vec2 p = vec2(abs(UV.x), UV.y);
	float pixel = max(length(fwidth(UV)), 0.0001);
	float veins = 0.0;
	if (UV.y > -0.5) {
		float blur = max(pixel, 0.012);
		veins = max(line(p, vec2(0.0, 0.97), 0.020, blur), max(line(p, vec2(0.53, 0.35), 0.016, blur), line(p, vec2(0.25, -0.14), 0.012, blur)));
		// Small side veins, until they are finer than a pixel.
		float side = abs(fract((p.y - p.x * 1.1) * 6.0) - 0.5) * 2.0;
		veins = max(veins, smoothstep(0.75, 1.0, side) * 0.13 * (1.0 - smoothstep(0.02, 0.06, pixel)));
	}
	float open = mix(0.45, 1.0, leaf.x);
	vec3 color = UV.y < -0.5 ? tint * vec3(1.5, 1.1, 0.9) : mix(tint, tint * 1.7 + vec3(0.03, 0.04, 0.015), veins * (1.0 - 0.6 * leaf.y));
	if (!FRONT_FACING) {
		color = mix(color, vec3(dot(color, vec3(0.33))) * vec3(1.1, 1.3, 0.8), 0.35) * 1.25;
	}
	ALBEDO = color * open;
	AO = open;
	AO_LIGHT_AFFECT = 0.3;
	ROUGHNESS = FRONT_FACING ? mix(0.52, 0.66, max(leaf.y, veins * 0.5)) : 0.8;
	SPECULAR = 0.3;
	BACKLIGHT = tint * vec3(1.0, 1.1, 0.4) * open;
}
