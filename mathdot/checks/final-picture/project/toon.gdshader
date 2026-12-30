shader_type spatial;
// Two painted tones and a rim. No ambient, so that what is painted is what is lit.
render_mode ambient_light_disabled, specular_disabled;
uniform vec3 paint : source_color = vec3(1.0);
uniform vec3 shade : source_color = vec3(0.6, 0.55, 0.8);
uniform float glow = 0.0;
void fragment() {
	ALBEDO = paint;
	EMISSION = paint * shade * 0.42 + paint * glow;
}
void light() {
	float d = dot(NORMAL, LIGHT) * 0.5 + 0.5;
	float lit = smoothstep(0.49, 0.53, d) * step(0.02, ATTENUATION);
	float rim = smoothstep(0.62, 0.66, 1.0 - dot(NORMAL, VIEW)) * smoothstep(0.4, 0.7, d);
	DIFFUSE_LIGHT += (lit * 0.58 + rim * 0.25) * LIGHT_COLOR / PI * ATTENUATION;
}
