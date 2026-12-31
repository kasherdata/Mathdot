#[compute]

#version 450

#VERSION_DEFINES

// Blends the lamp shadows with those of the last frames.

layout(local_size_x = 8, local_size_y = 8, local_size_z = 1) in;

#define USE_TILES
#include "lamp_shadows_inc.glsl"

layout(set = 0, binding = 1) uniform sampler2D source_depth;
layout(set = 0, binding = 2) uniform sampler2D source_ratio;
layout(set = 0, binding = 3) uniform sampler2D history_ratio; // a: number of frames.
layout(set = 0, binding = 4) uniform sampler2D history_distance;
layout(rgba16f, set = 0, binding = 5) uniform restrict writeonly image2D output_ratio;
layout(r32f, set = 0, binding = 6) uniform restrict writeonly image2D output_distance;

const float MAX_AGE = 16.0;

void main() {
	ivec2 pixel = ivec2(gl_GlobalInvocationID.xy);
	if (any(greaterThanEqual(pixel, scene.screen_size))) {
		return;
	}

	ivec2 full = full_pixel(pixel);
	float depth = texelFetch(source_depth, full, 0).r;
	vec4 current = texelFetch(source_ratio, pixel, 0);
	if (depth <= 0.0) {
		imageStore(output_ratio, pixel, vec4(1.0, 1.0, 1.0, 0.0));
		imageStore(output_distance, pixel, vec4(0.0));
		return;
	}

	float view_z = view_distance(depth);
	if (!is_near_shadow(pixel)) {
		// What is left from before would be cut off below in any case.
		imageStore(output_ratio, pixel, vec4(1.0, 1.0, 1.0, MAX_AGE + 1.0));
		imageStore(output_distance, pixel, vec4(view_z));
		return;
	}
	vec3 result = current.rgb;
	float age = 0.0;

	if (scene.history_valid != 0u) {
		// What the neighbors see now limits what the past may add, or moving
		// shadows would leave trails.
		vec3 mean = vec3(0.0);
		vec3 mean_sq = vec3(0.0);
		float count = 0.0;
		int reach = scene.scale > 1 ? 2 : 3;
		for (int y = -reach; y <= reach; y++) {
			for (int x = -reach; x <= reach; x++) {
				ivec2 p = clamp(pixel + ivec2(x, y), ivec2(0), scene.screen_size - 1);
				float z = view_distance(texelFetch(source_depth, full_pixel(p), 0).r);
				if (abs(z - view_z) > 0.03 * view_z) {
					continue;
				}
				vec3 c = texelFetch(source_ratio, p, 0).rgb;
				mean += c;
				mean_sq += c * c;
				count += 1.0;
			}
		}
		mean /= max(count, 1.0);
		vec3 deviation = sqrt(max(mean_sq / max(count, 1.0) - mean * mean, vec3(0.0)));

		vec3 position = view_position(full_uv(full), depth);
		vec4 before = scene.view_to_prev_view * vec4(position, 1.0);
		vec4 clip = scene.prev_projection * vec4(before.xyz, 1.0);
		vec2 uv = clip.xy / clip.w * 0.5 + 0.5;

		if (all(greaterThanEqual(uv, vec2(0.0))) && all(lessThan(uv, vec2(1.0)))) {
			vec2 texel = uv * vec2(scene.full_size) / float(scene.scale) - 0.5;
			ivec2 base = ivec2(floor(texel));
			vec2 f = texel - vec2(base);
			vec4 history = vec4(0.0);
			float weights = 0.0;
			for (int i = 0; i < 4; i++) {
				ivec2 offset = ivec2(i & 1, i >> 1);
				ivec2 p = clamp(base + offset, ivec2(0), scene.screen_size - 1);
				vec2 b = mix(1.0 - f, f, vec2(offset));
				float z = texelFetch(history_distance, p, 0).r;
				float weight = b.x * b.y * (abs(z + before.z) < 0.02 * view_z + 0.01 ? 1.0 : 0.0);
				history += texelFetch(history_ratio, p, 0) * weight;
				weights += weight;
			}
			if (weights > 0.05) {
				history /= weights;
				vec3 limited = clamp(history.rgb, mean - deviation - 0.02, mean + deviation + 0.02);
				float bent = length(history.rgb - limited) / (length(deviation) + 0.05);
				age = min(history.a / (1.0 + bent), MAX_AGE);
				result = mix(limited, current.rgb, 1.0 / (age + 1.0));
			}
		}
	}

	imageStore(output_ratio, pixel, vec4(result, age + 1.0));
	imageStore(output_distance, pixel, vec4(view_z));
}
