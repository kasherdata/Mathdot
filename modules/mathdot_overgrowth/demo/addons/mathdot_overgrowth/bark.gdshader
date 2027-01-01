// SPDX-License-Identifier: MIT
shader_type spatial;
// UV.y is metres along the stem; COLOR.r is 1 for young green ends.
uniform vec3 old_color : source_color = vec3(0.36, 0.29, 0.21);
uniform vec3 young_color : source_color = vec3(0.34, 0.33, 0.15);

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float noise(vec2 p, float wrap) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float x0 = mod(i.x, wrap);
	float x1 = mod(i.x + 1.0, wrap);
	return mix(mix(hash(vec2(x0, i.y)), hash(vec2(x1, i.y)), f.x), mix(hash(vec2(x0, i.y + 1.0)), hash(vec2(x1, i.y + 1.0)), f.x), f.y);
}

void fragment() {
	float fine = 1.0 - smoothstep(0.3, 1.0, max(fwidth(UV.x) * 11.0, fwidth(UV.y) * 60.0));
	float streaks = mix(0.5, 0.65 * noise(vec2(UV.x * 11.0, UV.y * 22.0), 11.0) + 0.35 * noise(vec2(UV.x * 5.0, UV.y * 90.0), 5.0), fine);
	ALBEDO = mix(old_color, young_color, COLOR.r) * (0.45 + 0.95 * streaks);
	ROUGHNESS = 0.9;
	SPECULAR = 0.3;
}
