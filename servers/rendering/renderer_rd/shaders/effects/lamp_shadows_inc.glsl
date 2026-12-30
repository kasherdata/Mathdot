// Shared by the passes of the lamp shadows. See mathdot/research/lamp-shadows/README.md.

layout(set = 0, binding = 0, std140) uniform SceneData {
	mat4 projection;
	mat4 inv_projection;
	mat4 view_to_prev_view;
	mat4 prev_projection;

	ivec2 screen_size;
	uint cluster_shift;
	uint cluster_width;

	uint cluster_type_size;
	uint max_cluster_element_count_div_32;
	float z_far;
	uint frame;

	uint rays;
	uint steps;
	float thickness;
	float lamp_size;

	float pixel_size; // Size of a pixel at one meter, in meters.
	uint history_valid;
	uint orthogonal;
	uint pad;
}
scene;

layout(push_constant, std430) uniform Params {
	int step_size;
	int pad0;
	int pad1;
	int pad2;
}
params;

vec3 view_position(vec2 uv, float depth) {
	vec4 position = scene.inv_projection * vec4(uv * 2.0 - 1.0, depth, 1.0);
	return position.xyz / position.w;
}

// Distance in front of the camera. It doesn't depend on the place on the screen.
float view_distance(float depth) {
	return -(scene.inv_projection[2].z * depth + scene.inv_projection[3].z) / (scene.inv_projection[2].w * depth + scene.inv_projection[3].w);
}

float size_of_pixel(float view_z) {
	return scene.orthogonal != 0u ? scene.pixel_size : scene.pixel_size * view_z;
}

vec3 decode_normal(vec4 normal_roughness) {
	return normalize(normal_roughness.xyz * 2.0 - 1.0);
}
