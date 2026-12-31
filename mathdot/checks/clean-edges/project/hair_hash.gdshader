// The same hair with Godot's ordinary alpha hash.
shader_type spatial;
render_mode cull_disabled;

uniform sampler2D strands : filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec3 tone : source_color;
uniform float rough = 0.3;
uniform float hash_scale = 1.0;

void fragment() {
	vec4 t = texture(strands, UV);
	ALBEDO = tone;
	ALPHA = t.a;
	ALPHA_HASH_SCALE = hash_scale;
	ROUGHNESS = rough;
	BINORMAL = normalize(BINORMAL + NORMAL * 0.1 * (t.r - 0.5));
}
