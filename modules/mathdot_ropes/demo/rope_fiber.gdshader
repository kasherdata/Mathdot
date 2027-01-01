shader_type spatial;
uniform vec3 light_fiber : source_color = vec3(0.48, 0.31, 0.13);
uniform vec3 dark_fiber : source_color = vec3(0.21, 0.12, 0.045);
void fragment() {
	// The tube's UV frame twists along arc length; these bands spiral around it.
	float wave = cos(UV.x * 18.8495559);
	float width = max(fwidth(wave), 0.02);
	float strand = smoothstep(-0.45-width, -0.45+width, wave);
	ALBEDO = mix(dark_fiber, light_fiber, strand);
	ROUGHNESS = 0.88;
}
