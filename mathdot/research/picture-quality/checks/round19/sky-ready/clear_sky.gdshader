shader_type sky;
// Clear sky from a small table. sky.gd fills these for the current sun height.
uniform sampler2D air : filter_linear, repeat_disable;
uniform sampler2D haze : filter_linear, repeat_disable;
uniform vec3 sun_dir = vec3(0.0, 1.0, 0.0);
uniform float exposure = 10.0;
uniform float haze_amount = 1.0;

void sky() {
	float up = clamp(EYEDIR.y, 0.0, 1.0);
	vec2 a = normalize(EYEDIR.xz + vec2(1e-6, 0.0));
	vec2 b = normalize(sun_dir.xz + vec2(1e-6, 0.0));
	// Undo the table's spacing: elevation = 90 degrees * x * x, azimuth evenly spaced. Texel centres hold the values.
	vec2 at = vec2(sqrt(asin(up) / (0.5 * PI)), acos(clamp(dot(a, b), -1.0, 1.0)) / PI);
	vec2 uv = (at * vec2(15.0, 5.0) + 0.5) / vec2(16.0, 6.0);
	float c = dot(vec3(a.x * sqrt(1.0 - up * up), up, a.y * sqrt(1.0 - up * up)), sun_dir);
	const float g = 0.8;
	float air_phase = 3.0 / (16.0 * PI) * (1.0 + c * c);
	float haze_phase = 3.0 / (8.0 * PI) * (1.0 - g * g) * (1.0 + c * c) / ((2.0 + g * g) * pow(1.0 + g * g - 2.0 * g * c, 1.5));
	COLOR = exposure * (texture(air, uv).rgb * air_phase + haze_amount * texture(haze, uv).rgb * haze_phase);
}
