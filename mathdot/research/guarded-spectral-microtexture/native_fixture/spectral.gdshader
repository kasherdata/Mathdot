shader_type canvas_item;
render_mode unshaded, blend_disabled;

uniform sampler2D tri_tex : filter_linear_mipmap, repeat_enable;
uniform sampler2D aniso_tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec4 terms[8]; // integer kx,ky; amplitude; phase (radians)
uniform int term_count = 0;
uniform bool eligible = false;
uniform vec2 origin = vec2(0.0);
uniform vec2 axis_x = vec2(0.001, 0.0);
uniform vec2 axis_y = vec2(0.0, 0.001);
uniform float size_px = 128.0;
uniform float diagnostic_scale = 0.001;
uniform int mode = 0;

float guarded_sinc(float x) {
	// Error < 1e-14 for |x|<0.001 in real arithmetic; avoid dividing zero.
	if (abs(x) < 0.001) {
		return 1.0 - x*x/6.0;
	}
	return sin(x)/x;
}
float evaluate_terms(vec2 p, vec2 dx, vec2 dy) {
	// Reduction is safe because frequencies are integers.
	// Derivatives MUST be taken before fract, not across periodic seams.
	vec2 q = fract(p);
	float value = 0.5;
	for (int i = 0; i < 8; i++) {
		if (i >= term_count) {
			break;
		}
		vec4 t = terms[i];
		float sx = guarded_sinc(PI*dot(t.xy, dx));
		float sy = guarded_sinc(PI*dot(t.xy, dy));
		value += t.z*cos(TAU*dot(t.xy, q)+t.w)*sx*sy;
	}
	return value;
}
void fragment() {
	vec2 p = origin + (UV.x - 0.5)*size_px*axis_x + (UV.y - 0.5)*size_px*axis_y;
	vec2 dx = dFdx(p);
	vec2 dy = dFdy(p);
	if (mode == 1) {
		COLOR = vec4(UV, 0.25, 1.0);
	} else if (mode == 2) {
		COLOR = vec4(vec2(0.5) + 0.25*dx/diagnostic_scale, 0.25, 1.0);
	} else if (mode == 3) {
		COLOR = vec4(vec2(0.5) + 0.25*dy/diagnostic_scale, 0.25, 1.0);
	} else if (mode == 4) {
		float v = eligible ? evaluate_terms(p, dx, dy) : textureGrad(tri_tex, p, dx, dy).r;
		COLOR = vec4(vec3(v), 1.0);
	} else if (mode == 5) {
		COLOR = vec4(vec3(textureGrad(tri_tex, p, dx, dy).r), 1.0);
	} else if (mode == 6) {
		COLOR = vec4(vec3(textureGrad(aniso_tex, p, dx, dy).r), 1.0);
	} else if (mode == 7) {
		COLOR = vec4(texture(tri_tex, p).r, textureGrad(tri_tex, p, dx, dy).r, 0.25, 1.0);
	} else {
		float tri = textureGrad(tri_tex, p, dx, dy).r;
		float anis = textureGrad(aniso_tex, p, dx, dy).r;
		float guarded = eligible ? evaluate_terms(p, dx, dy) : tri;
		COLOR = vec4(guarded, tri, anis, 1.0);
	}
}
