shader_type spatial;
render_mode cull_disabled;

uniform sampler2D strands : filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec3 tone : source_color;

void fragment() {
	ALBEDO = tone;
	ALPHA = texture(strands, UV).a;
	ALPHA_SCISSOR_THRESHOLD = 0.35;
	ROUGHNESS = 0.4;
	ANISOTROPY = -0.9;
}
