shader_type spatial;
render_mode cull_disabled;

uniform sampler2D leaf : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform bool flat_mask = false;
uniform float mask_tone = 0.0;

void vertex() {
	float t = TIME;
	VERTEX += 0.06 * vec3(sin(t * 2.3 + VERTEX.x * 3.0 + VERTEX.y * 2.0), 0.4 * sin(t * 3.1 + VERTEX.z * 4.0), cos(t * 1.9 + VERTEX.z * 3.0 + VERTEX.x));
}

void fragment() {
	vec4 t = texture(leaf, UV);
	ALBEDO = flat_mask ? vec3(0.0) : t.rgb;
	EMISSION = flat_mask ? vec3(mask_tone, 0.0, 0.0) : vec3(0.0);
	ALPHA = t.a;
	ALPHA_SCISSOR_THRESHOLD = 0.4;
	ROUGHNESS = 0.6;
	SPECULAR = flat_mask ? 0.0 : 0.4;
}
