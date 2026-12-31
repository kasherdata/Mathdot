#[compute]

#version 450

#VERSION_DEFINES

// Sums up each 32x32 block of the last frame as two groups of pixels, near and far.
// SSIL can then read the light of the surface it hit, without what is seen in front of or behind it.
// Layer 0: plain average color, and 0 for a block with a single surface or 1 + how much of the block is near.
// Layer 1 and 2: average color of the near and the far group, and their log2 distance.

// One workgroup per block. Every invocation reads 2x2 of its 16x16 points.
layout(local_size_x = 8, local_size_y = 8, local_size_z = 1) in;

layout(set = 0, binding = 0) uniform sampler2D source_depth;
layout(set = 0, binding = 1) uniform sampler2D source_color; // Half size.
layout(set = 0, binding = 2) uniform sampler2D source_average; // One texel per block.
layout(rgba16f, set = 0, binding = 3) uniform restrict writeonly image2DArray dest_layers;

layout(push_constant, std430) uniform Params {
	ivec2 dest_size;
	float z_near;
	float z_far;
	bool orthogonal;
	uint pad[3];
}
params;

const int TAPS = 16;
const float SINGLE_SURFACE = 0.2; // Groups closer than this (15 %) count as one surface.

shared vec2 group_range[64];
shared vec4 group_distances[64]; // Sum and count of the near group, then of the far group.
shared vec3 group_near[64];
shared vec3 group_far[64];

ivec2 tap_pos(ivec2 tap, ivec2 size) {
	return min(ivec2((vec2(tap) + 0.5) / vec2(params.dest_size * TAPS) * vec2(size)), size - 1);
}

float log_distance(ivec2 tap, ivec2 depth_size) {
	float depth = texelFetch(source_depth, tap_pos(tap, depth_size), 0).x;
	if (params.orthogonal) {
		return log2(max(params.z_far - depth * (params.z_far - params.z_near), 1e-4));
	}
	return log2(params.z_near * params.z_far / (params.z_near + depth * (params.z_far - params.z_near)));
}

void sync() {
	memoryBarrierShared();
	barrier();
}

// First the rows, then the first column, so that entry 0 holds the whole block.
void reduce_range(uint index, uint stride) {
	vec2 range = group_range[index];
	for (uint i = 1; i < 8; i++) {
		vec2 other = group_range[index + i * stride];
		range = vec2(min(range.x, other.x), max(range.y, other.y));
	}
	group_range[index] = range;
}

void reduce_distances(uint index, uint stride) {
	vec4 sum = group_distances[index];
	for (uint i = 1; i < 8; i++) {
		sum += group_distances[index + i * stride];
	}
	group_distances[index] = sum;
}

void reduce_colors(uint index, uint stride) {
	vec3 near = group_near[index];
	vec3 far = group_far[index];
	for (uint i = 1; i < 8; i++) {
		near += group_near[index + i * stride];
		far += group_far[index + i * stride];
	}
	group_near[index] = near;
	group_far[index] = far;
}

vec4 split(vec4 distances, float border) {
	vec4 near = vec4(lessThanEqual(distances, vec4(border)));
	return vec4(dot(near, distances), dot(near, vec4(1.0)), dot(1.0 - near, distances), dot(1.0 - near, vec4(1.0)));
}

vec2 group_means() {
	vec4 sums = group_distances[0];
	float near = sums.x / max(sums.y, 1.0);
	return vec2(near, sums.w > 0.0 ? sums.z / sums.w : near);
}

void main() {
	ivec2 block = ivec2(gl_WorkGroupID.xy);
	uint index = gl_LocalInvocationIndex;
	bool row = gl_LocalInvocationID.x == 0;
	bool first = index == 0;

	ivec2 depth_size = textureSize(source_depth, 0);
	ivec2 tap = ivec2(gl_GlobalInvocationID.xy) * 2;
	vec4 distances = vec4(
			log_distance(tap, depth_size),
			log_distance(tap + ivec2(1, 0), depth_size),
			log_distance(tap + ivec2(0, 1), depth_size),
			log_distance(tap + ivec2(1, 1), depth_size));

	group_range[index] = vec2(min(min(distances.x, distances.y), min(distances.z, distances.w)), max(max(distances.x, distances.y), max(distances.z, distances.w)));
	sync();
	if (row) {
		reduce_range(index, 1);
	}
	sync();
	if (first) {
		reduce_range(0, 8);
	}
	sync();

	// Start halfway between the nearest and farthest point, then move the border to the middle of the two groups.
	vec2 range = group_range[0];
	group_distances[index] = split(distances, (range.x + range.y) * 0.5);
	sync();
	if (row) {
		reduce_distances(index, 1);
	}
	sync();
	if (first) {
		reduce_distances(0, 8);
	}
	sync();

	vec2 means = group_means();
	float border = (means.x + means.y) * 0.5;
	sync();
	group_distances[index] = split(distances, border);

	// Only blocks with two surfaces need their colors.
	bool mixed = range.y - range.x > SINGLE_SURFACE;
	vec3 near_color = vec3(0.0);
	vec3 far_color = vec3(0.0);
	if (mixed) {
		ivec2 color_size = textureSize(source_color, 0);
		for (int i = 0; i < 4; i++) {
			vec3 color = texelFetch(source_color, tap_pos(tap + ivec2(i & 1, i >> 1), color_size), 0).rgb;
			if (distances[i] <= border) {
				near_color += color;
			} else {
				far_color += color;
			}
		}
	}
	group_near[index] = near_color;
	group_far[index] = far_color;
	sync();
	if (row) {
		reduce_distances(index, 1);
		if (mixed) {
			reduce_colors(index, 1);
		}
	}
	sync();
	if (first) {
		reduce_distances(0, 8);
		if (mixed) {
			reduce_colors(0, 8);
		}

		means = group_means();
		vec4 sums = group_distances[0];
		vec3 average = texelFetch(source_average, block, 0).rgb;
		if (mixed && means.y - means.x > SINGLE_SURFACE) { // On a flat wall, rounding may leave one group empty.
			imageStore(dest_layers, ivec3(block, 0), vec4(average, 1.0 + sums.y / float(TAPS * TAPS)));
			imageStore(dest_layers, ivec3(block, 1), vec4(group_near[0] / max(sums.y, 1.0), means.x));
			imageStore(dest_layers, ivec3(block, 2), vec4(group_far[0] / max(sums.w, 1.0), means.y));
		} else {
			float middle = (sums.x + sums.z) / float(TAPS * TAPS);
			imageStore(dest_layers, ivec3(block, 0), vec4(average, 0.0));
			imageStore(dest_layers, ivec3(block, 1), vec4(average, middle));
			imageStore(dest_layers, ivec3(block, 2), vec4(average, middle));
		}
	}
}
