shader_type sky;
// Opt-in clear-sky LUT. No changes to engine sky materials or renderer defaults.
uniform sampler2D air : filter_linear, repeat_disable;
uniform sampler2D haze : filter_linear, repeat_disable;
uniform vec3 sun_dir = vec3(0.0, 1.0, 0.0);
uniform float exposure = 10.0;
uniform float haze_amount = 1.0;

// Azimuth is arbitrary at a pole. The LUT is invariant there.
vec2 safe_horizontal(vec2 v) {
	float d = dot(v, v);
	return d > 1e-12 ? v * inversesqrt(d) : vec2(1.0, 0.0);
}

void sky() {
	float up = clamp(EYEDIR.y, 0.0, 1.0);
	vec2 a = safe_horizontal(EYEDIR.xz);
	vec2 b = safe_horizontal(sun_dir.xz);
	// Table elevation is 90 degrees * x^2, azimuth evenly spaced.
	vec2 at = vec2(sqrt(asin(up) / (0.5 * PI)), acos(clamp(dot(a, b), -1.0, 1.0)) / PI);
	vec2 uv = (at * vec2(15.0, 5.0) + 0.5) / vec2(16.0, 6.0);
	float horizontal = sqrt(max(0.0, 1.0 - up * up));
	float c = clamp(dot(vec3(a.x * horizontal, up, a.y * horizontal), sun_dir), -1.0, 1.0);
	const float g = 0.8;
	float air_phase = 3.0 / (16.0 * PI) * (1.0 + c * c);
	float haze_phase = 3.0 / (8.0 * PI) * (1.0 - g * g) * (1.0 + c * c) / ((2.0 + g * g) * pow(1.0 + g * g - 2.0 * g * c, 1.5));
	COLOR = max(exposure, 0.0) * (texture(air, uv).rgb * air_phase + max(haze_amount, 0.0) * texture(haze, uv).rgb * haze_phase);
}
