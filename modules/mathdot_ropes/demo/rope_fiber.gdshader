shader_type spatial;
// Three twisted strands. One UV unit is once around the rope, both ways.
uniform vec3 light_fiber : source_color = vec3(0.60, 0.46, 0.28);
uniform vec3 dark_fiber : source_color = vec3(0.27, 0.18, 0.09);
uniform float lay : hint_range(0.1, 2.0) = 0.5; // turns for one unit of length
uniform float depth : hint_range(0.0, 2.0) = 1.0;

void fragment() {
	float strand = fract((UV.x + UV.y * lay) * 3.0) - 0.5;
	float pixel = fwidth(UV.x * 3.0 + UV.y * lay * 3.0);
	float keep = 1.0 - smoothstep(0.35, 1.0, min(pixel, 1.0));
	float groove = smoothstep(0.30, 0.50, abs(strand)) * keep;
	// Yarns run against the strands.
	float yarn = sin((UV.x * 1.0 - UV.y * lay * 2.2) * 6.28318 * 9.0 + strand * 5.0);
	float fine = 1.0 - smoothstep(0.02, 0.10, pixel);
	ALBEDO = mix(light_fiber, dark_fiber, clamp(groove * 0.9 + (0.25 - 0.15 * yarn * fine), 0.0, 1.0));
	// Slope of a round strand, across its own direction.
	vec2 across = normalize(vec2(1.0, lay));
	vec2 tilt = across * strand * 1.5 * depth * keep + vec2(1.0, -lay * 2.2) * 0.12 * yarn * fine * depth;
	NORMAL_MAP = vec3(clamp(tilt * 0.5 + 0.5, 0.0, 1.0), 1.0);
	AO = 1.0 - 0.6 * groove;
	ROUGHNESS = 0.92;
	SPECULAR = 0.25;
}
