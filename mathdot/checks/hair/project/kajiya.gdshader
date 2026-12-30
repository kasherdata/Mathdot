// The highlight that most games use for hair: Kajiya and Kay's, twice, as
// Scheuermann showed in 2004.
shader_type spatial;
render_mode cull_disabled;

uniform sampler2D strands : filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec3 tone : source_color;

varying vec3 strand;

void fragment() {
	vec4 t = texture(strands, UV);
	ALBEDO = tone;
	ALPHA = t.a;
	ALPHA_SCISSOR_THRESHOLD = 0.35;
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
	if (!FRONT_FACING) {
		NORMAL = -NORMAL;
	}
	strand = normalize(BINORMAL + NORMAL * 0.15 * (t.r - 0.5));
}

float lobe(vec3 way, vec3 h, float sharp) {
	float d = dot(way, h);
	return pow(max(1.0 - d * d, 0.0), sharp * 0.5);
}

void light() {
	float n = dot(NORMAL, LIGHT);
	DIFFUSE_LIGHT += clamp(n * 0.75 + 0.25, 0.0, 1.0) * ATTENUATION * LIGHT_COLOR / PI;
	vec3 h = normalize(LIGHT + VIEW);
	float shown = smoothstep(-0.2, 0.4, n);
	SPECULAR_LIGHT += (0.08 * lobe(normalize(strand - NORMAL * 0.08), h, 90.0) + 0.25 * ALBEDO * lobe(normalize(strand + NORMAL * 0.12), h, 22.0)) * shown * ATTENUATION * LIGHT_COLOR;
}
