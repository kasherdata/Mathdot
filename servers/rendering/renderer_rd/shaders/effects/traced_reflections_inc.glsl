// Shared by the passes of Mathdot's traced reflections.
// Sources of each idea: mathdot/research/traced-reflections/README.md

#define M_PI 3.14159265359

#include "../normal_roughness_layers_inc.glsl"

layout(set = 0, binding = 0, std140) uniform SceneData {
	mat4 projection[2];
	mat4 inv_projection[2];
	mat4 reprojection[2]; // Clip space of this frame to clip space of the last one.
	mat4 view_to_prev_view;
	mat4 view_to_world; // Rotation only, the camera stays at the origin like in SDFGI.
	mat4 view_to_sky;
	vec4 eye_offset[2];

	vec4 sky_color; // rgb: color when there is no sky texture, a: brightness of the sky texture.
	vec2 sky_border_size;
	uint sky_mode; // 0: unknown, 1: color, 2: texture.
	float sky_max_lod;

	ivec2 full_size;
	ivec2 trace_size;

	int mipmaps;
	int num_steps;
	float depth_tolerance;
	float max_roughness;

	uint frame;
	float distance_fade;
	float curve_fade_in;
	uint history_valid;
}
scene_data;

layout(push_constant, std430) uniform Params {
	int view_index;
	int step_size;
	bool orthogonal;
	int last_pass;
}
params;

const vec3 luminance_weights = vec3(0.2126, 0.7152, 0.0722);

float get_luminance(vec3 color) {
	return dot(color, luminance_weights);
}

vec3 compute_view_pos(vec3 screen_pos) {
	vec4 pos = scene_data.inv_projection[params.view_index] * vec4(screen_pos.xy * 2.0 - 1.0, screen_pos.z, 1.0);
	return pos.xyz / pos.w;
}

vec3 compute_screen_pos(vec3 pos) {
	vec4 screen_pos = scene_data.projection[params.view_index] * vec4(pos, 1.0);
	screen_pos.xyz /= screen_pos.w;
	screen_pos.xy = screen_pos.xy * 0.5 + 0.5;
	return screen_pos.xyz;
}

float decode_roughness(float packed_roughness) {
	// Values above 0.5 mark dynamic objects.
	float roughness = packed_roughness > 0.5 ? 1.0 - packed_roughness : packed_roughness;
	return clamp(roughness / (127.0 / 255.0), 0.0, 1.0);
}

vec3 decode_normal(vec3 packed_normal) {
	return normalize(packed_normal * 2.0 - 1.0);
}

vec3 get_view_dir(vec3 view_pos) {
	return params.orthogonal ? vec3(0.0, 0.0, -1.0) : normalize(view_pos - scene_data.eye_offset[params.view_index].xyz);
}

// Smooth surfaces get one mirror ray, everything else samples its highlight.
const float MIRROR_ROUGHNESS = 0.06;

float get_alpha(float roughness) {
	return max(roughness * roughness, 0.0036);
}

// Interleaved gradient noise. Neighbors differ a lot, so the filter averages it out well.
float gradient_noise(vec2 pixel, uint frame) {
	pixel += 5.588238 * float(frame % 64u);
	return fract(52.9829189 * fract(dot(pixel, vec2(0.06711056, 0.00583715))));
}

float ggx_distribution(float n_dot_h, float alpha) {
	float a2 = alpha * alpha;
	float d = (n_dot_h * a2 - n_dot_h) * n_dot_h + 1.0;
	return a2 / (M_PI * d * d);
}

// Smith masking and shadowing, divided by 4 * n_dot_l * n_dot_v.
float ggx_visibility(float n_dot_l, float n_dot_v, float alpha) {
	float a2 = alpha * alpha;
	float gv = n_dot_l * sqrt(n_dot_v * n_dot_v * (1.0 - a2) + a2);
	float gl = n_dot_v * sqrt(n_dot_l * n_dot_l * (1.0 - a2) + a2);
	return 0.5 / max(gv + gl, 1e-5);
}

float ggx_g1(float n_dot_v, float alpha) {
	float a2 = alpha * alpha;
	return 2.0 * n_dot_v / (n_dot_v + sqrt(a2 + (1.0 - a2) * n_dot_v * n_dot_v));
}
