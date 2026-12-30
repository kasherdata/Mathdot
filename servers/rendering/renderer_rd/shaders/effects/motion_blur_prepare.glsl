#[compute]

#version 450

#VERSION_DEFINES

// Three steps before the blur. See mathdot/research/motion-blur/README.md.
// MODE_MOTION: how far each pixel moves while the shutter is open, and its distance.
// MODE_TILES: the longest way in each tile. MODE_NEIGHBORS: the longest that reaches a tile.

#include "motion_blur_inc.glsl"
#include "motion_vector_inc.glsl"

#ifdef MODE_MOTION
layout(local_size_x = 8, local_size_y = 8, local_size_z = 1) in;
layout(set = 0, binding = 0) uniform sampler2D source_depth;
layout(set = 0, binding = 1) uniform sampler2D source_velocity;
#else
layout(local_size_x = 1, local_size_y = 1, local_size_z = 1) in;
layout(set = 0, binding = 0) uniform sampler2D source_motion;
#endif
layout(rgba16f, set = 0, binding = 2) uniform restrict writeonly image2D dest;

void main() {
	ivec2 pos = ivec2(gl_GlobalInvocationID.xy);
	if (any(greaterThanEqual(pos, imageSize(dest)))) {
		return;
	}

#ifdef MODE_MOTION
	float depth = texelFetch(source_depth, pos, 0).x;
	vec2 uv = (vec2(pos) + 0.5) / vec2(params.source_size);
	vec2 from_camera = derive_motion_vector(uv, depth, params.reprojection);
	vec2 velocity = texelFetch(source_velocity, pos, 0).xy;
	if (velocity.x <= -0.999 && velocity.y <= -0.999) {
		velocity = from_camera; // Nothing that moves by itself was drawn here.
	}
	velocity += from_camera * (params.camera_motion - 1.0);

	vec2 way = velocity * vec2(params.size) * params.exposure;
	float far = length(way);
	way *= min(1.0, params.longest / max(far, 1e-6));
	if (any(isnan(way)) || any(isinf(way))) {
		way = vec2(0.0);
	}

	float inv_distance = depth * params.depth_scale + params.depth_offset;
	float distance = (params.frame & 0x80000000u) != 0u ? inv_distance : 1.0 / max(inv_distance, 1e-5);
	imageStore(dest, pos, vec4(way, min(distance, 60000.0), 0.0));
#endif

#ifdef MODE_TILES
	vec2 most = vec2(0.0);
	float most2 = 0.0;
	ivec2 from = pos * params.tile_size;
	ivec2 to = min(from + params.tile_size, params.source_size);
	for (int y = from.y; y < to.y; y++) {
		for (int x = from.x; x < to.x; x++) {
			vec2 way = texelFetch(source_motion, ivec2(x, y), 0).xy;
			float way2 = dot(way, way);
			if (way2 > most2) {
				most2 = way2;
				most = way;
			}
		}
	}
	imageStore(dest, pos, vec4(most, 0.0, 0.0));
#endif

#ifdef MODE_NEIGHBORS
	vec2 most = vec2(0.0);
	float most2 = 0.0;
	ivec2 last = textureSize(source_motion, 0) - 1;
	for (int y = -1; y <= 1; y++) {
		for (int x = -1; x <= 1; x++) {
			vec2 way = texelFetch(source_motion, clamp(pos + ivec2(x, y), ivec2(0), last), 0).xy;
			float way2 = dot(way, way);
			// From a corner, only motion across it gets here.
			if (x * y != 0 && abs(dot(normalize(vec2(x, y)), way)) < 0.7 * sqrt(way2)) {
				continue;
			}
			if (way2 > most2) {
				most2 = way2;
				most = way;
			}
		}
	}
	imageStore(dest, pos, vec4(most, 0.0, 0.0));
#endif
}
