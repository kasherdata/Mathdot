#[compute]

#version 450

#VERSION_DEFINES

// Sums up each 32x32 block of the last frame as two groups of pixels, near and far.
// SSIL can then read the light of the surface it hit, without what is seen in front of or behind it.
// Layer 0 and 1: average color of the near and the far group. Layer 2: log2 distance of both, and how much of the block is near.

layout(local_size_x = 8, local_size_y = 8, local_size_z = 1) in;

layout(set = 0, binding = 0) uniform sampler2D source_depth;
layout(set = 0, binding = 1) uniform sampler2D source_color; // Half size.
layout(rgba16f, set = 0, binding = 2) uniform restrict writeonly image2DArray dest_layers;

layout(push_constant, std430) uniform Params {
	ivec2 dest_size;
	float z_near;
	float z_far;
	bool orthogonal;
	uint pad[3];
}
params;

const int TAPS = 16;

ivec2 tap_pos(ivec2 block, ivec2 tap, ivec2 size) {
	return min(ivec2((vec2(block * TAPS + tap) + 0.5) / vec2(params.dest_size * TAPS) * vec2(size)), size - 1);
}

float log_distance(ivec2 block, ivec2 tap, ivec2 depth_size) {
	float depth = texelFetch(source_depth, tap_pos(block, tap, depth_size), 0).x;
	if (params.orthogonal) {
		return log2(max(params.z_far - depth * (params.z_far - params.z_near), 1e-4));
	}
	return log2(params.z_near * params.z_far / (params.z_near + depth * (params.z_far - params.z_near)));
}

void main() {
	ivec2 block = ivec2(gl_GlobalInvocationID.xy);
	if (any(greaterThanEqual(block, params.dest_size))) {
		return;
	}

	ivec2 depth_size = textureSize(source_depth, 0);
	ivec2 color_size = textureSize(source_color, 0);

	// Start halfway between the nearest and farthest point, then move the border to the middle of the two groups.
	float nearest = 1e6;
	float farthest = -1e6;
	for (int i = 0; i < TAPS * TAPS; i++) {
		float d = log_distance(block, ivec2(i % TAPS, i / TAPS), depth_size);
		nearest = min(nearest, d);
		farthest = max(farthest, d);
	}
	float border = (nearest + farthest) * 0.5;

	vec4 near_sum = vec4(0.0);
	vec4 far_sum = vec4(0.0);
	float near_distance = nearest;
	float far_distance = farthest;
	for (int pass = 0; pass < 2; pass++) {
		near_sum = vec4(0.0);
		far_sum = vec4(0.0);
		float near_total = 0.0;
		float far_total = 0.0;
		for (int i = 0; i < TAPS * TAPS; i++) {
			ivec2 tap = ivec2(i % TAPS, i / TAPS);
			float d = log_distance(block, tap, depth_size);
			vec3 color = pass == 0 ? vec3(0.0) : texelFetch(source_color, tap_pos(block, tap, color_size), 0).rgb;
			if (d <= border) {
				near_sum += vec4(color, 1.0);
				near_total += d;
			} else {
				far_sum += vec4(color, 1.0);
				far_total += d;
			}
		}
		near_distance = near_total / max(near_sum.a, 1.0);
		far_distance = far_sum.a > 0.0 ? far_total / far_sum.a : near_distance;
		border = (near_distance + far_distance) * 0.5;
	}

	vec3 near_color = near_sum.rgb / max(near_sum.a, 1.0);
	vec3 far_color = far_sum.a > 0.0 ? far_sum.rgb / far_sum.a : near_color;
	imageStore(dest_layers, ivec3(block, 0), vec4(near_color, 1.0));
	imageStore(dest_layers, ivec3(block, 1), vec4(far_color, 1.0));
	imageStore(dest_layers, ivec3(block, 2), vec4(near_distance, far_distance, near_sum.a / float(TAPS * TAPS), 0.0));
}
