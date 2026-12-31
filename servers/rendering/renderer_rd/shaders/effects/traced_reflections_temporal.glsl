#[compute]

#version 450

#VERSION_DEFINES

// Blends with the last frames. A reflection moves differently from the surface
// it's on, so both ways to find the old pixel are tried.

layout(local_size_x = 8, local_size_y = 8, local_size_z = 1) in;

#include "traced_reflections_inc.glsl"

layout(set = 0, binding = 1) uniform sampler2D source_color;
layout(set = 0, binding = 2) uniform sampler2D source_info;
layout(set = 0, binding = 3) uniform sampler2D history_color;
layout(set = 0, binding = 4) uniform sampler2D history_info; // x: number of frames, y: roughness, z: view depth.
layout(set = 0, binding = 5) uniform sampler2D source_depth;
layout(rgba16f, set = 0, binding = 6) uniform restrict writeonly image2D output_color;
layout(rgba16f, set = 0, binding = 7) uniform restrict writeonly image2D output_info;

// Compress brightness so that one bright pixel doesn't rule the statistics.
vec4 squash(vec4 color) {
	return vec4(color.rgb / (1.0 + get_luminance(color.rgb)), color.a);
}

vec4 unsquash(vec4 color) {
	return vec4(color.rgb / max(1.0 - get_luminance(color.rgb), 0.001), color.a);
}

vec4 to_ycocg(vec4 c) {
	return vec4(0.25 * c.r + 0.5 * c.g + 0.25 * c.b, 0.5 * c.r - 0.5 * c.b, -0.25 * c.r + 0.5 * c.g - 0.25 * c.b, c.a);
}

vec4 from_ycocg(vec4 c) {
	return vec4(c.x + c.y - c.z, c.x + c.z, c.x - c.y - c.z, c.a);
}

// Reads the history and says how far it can be trusted.
bool read_history(vec2 uv, float expected_depth, float roughness, out vec4 color, out float age) {
	color = vec4(0.0);
	age = 0.0;
	if (any(lessThan(uv, vec2(0.0))) || any(greaterThan(uv, vec2(1.0)))) {
		return false;
	}

	vec2 pos = uv * scene_data.full_size - 0.5;
	ivec2 base = ivec2(floor(pos));
	vec2 f = pos - vec2(base);
	float weight_sum = 0.0;
	for (int i = 0; i < 4; i++) {
		ivec2 ofs = ivec2(i & 1, i >> 1);
		ivec2 p = clamp(base + ofs, ivec2(0), scene_data.full_size - 1);
		vec2 b = mix(1.0 - f, f, vec2(ofs));
		vec4 info = texelFetch(history_info, p, 0);
		float weight = b.x * b.y;
		weight *= abs(info.z - expected_depth) < 0.03 * expected_depth + 0.02 ? 1.0 : 0.0;
		weight *= abs(info.y - roughness) < 0.1 ? 1.0 : 0.0;
		color += texelFetch(history_color, p, 0) * weight;
		age += info.x * weight;
		weight_sum += weight;
	}
	if (weight_sum < 0.05) {
		return false;
	}
	color /= weight_sum;
	age /= weight_sum;
	return true;
}

void main() {
	ivec2 pixel_pos = ivec2(gl_GlobalInvocationID.xy);
	if (any(greaterThanEqual(pixel_pos, scene_data.full_size))) {
		return;
	}

	vec4 current = texelFetch(source_color, pixel_pos, 0);
	vec4 info = texelFetch(source_info, pixel_pos, 0);
	float roughness = info.y;
	float view_depth = info.z;

	if (view_depth <= 0.0) {
		imageStore(output_color, pixel_pos, vec4(0.0));
		imageStore(output_info, pixel_pos, vec4(0.0, 1.0, 0.0, 0.0));
		return;
	}

	float age = 0.0;
	vec4 result = current;

	if (scene_data.history_valid != 0u) {
		// What the neighbors see now limits what the history may add.
		vec4 mean = vec4(0.0);
		vec4 mean_sq = vec4(0.0);
		float count = 0.0;
		for (int y = -2; y <= 2; y++) {
			for (int x = -2; x <= 2; x++) {
				if (((x + y) & 1) != 0) {
					continue; // Half of them give nearly the same average.
				}
				ivec2 p = pixel_pos + ivec2(x, y);
				if (any(lessThan(p, ivec2(0))) || any(greaterThanEqual(p, scene_data.full_size))) {
					continue;
				}
				vec4 neighbor_info = texelFetch(source_info, p, 0);
				if (abs(neighbor_info.z - view_depth) > 0.05 * view_depth || abs(neighbor_info.y - roughness) > 0.1) {
					continue;
				}
				vec4 c = to_ycocg(squash(texelFetch(source_color, p, 0)));
				mean += c;
				mean_sq += c * c;
				count += 1.0;
			}
		}
		mean /= max(count, 1.0);
		mean_sq /= max(count, 1.0);
		vec4 deviation = sqrt(max(mean_sq - mean * mean, vec4(0.0)));

		vec2 uv = (vec2(pixel_pos) + 0.5) / scene_data.full_size;
		vec3 screen_pos = vec3(uv, texelFetch(source_depth, pixel_pos, 0).x);
		vec3 pos = compute_view_pos(screen_pos);
		float expected_depth = -(scene_data.view_to_prev_view * vec4(pos, 1.0)).z;

		// The surface itself.
		vec4 prev = scene_data.reprojection[params.view_index] * vec4(screen_pos.xy * 2.0 - 1.0, screen_pos.z, 1.0);
		vec2 surface_uv = prev.xy / prev.w * 0.5 + 0.5;
		// The mirror image, which appears to lie behind the surface.
		vec3 image_screen = compute_screen_pos(pos + get_view_dir(pos) * info.x);
		prev = scene_data.reprojection[params.view_index] * vec4(image_screen.xy * 2.0 - 1.0, image_screen.z, 1.0);
		vec2 image_uv = prev.xy / prev.w * 0.5 + 0.5;

		vec4 surface_history;
		vec4 image_history;
		float surface_age;
		float image_age;
		bool has_surface = read_history(surface_uv, expected_depth, roughness, surface_history, surface_age);
		bool has_image = read_history(image_uv, expected_depth, roughness, image_history, image_age);

		// Take whichever fits better with what is seen now. The image counts for
		// sharp reflections, the surface for blurry ones.
		vec4 history = vec4(0.0);
		bool has_history = has_surface || has_image;
		if (has_surface && has_image) {
			vec4 spread = deviation + 0.01;
			float surface_error = length((to_ycocg(squash(surface_history)) - mean) / spread) + 4.0 * smoothstep(0.5, 0.1, roughness);
			float image_error = length((to_ycocg(squash(image_history)) - mean) / spread) + 4.0 * smoothstep(0.1, 0.5, roughness);
			bool take_image = image_error < surface_error;
			history = take_image ? image_history : surface_history;
			age = take_image ? image_age : surface_age;
		} else if (has_history) {
			history = has_image ? image_history : surface_history;
			age = has_image ? image_age : surface_age;
		}

		if (has_history) {
			float moved = length((surface_uv - uv) * vec2(scene_data.full_size));
			float slack = mix(3.0, 1.5, clamp(moved, 0.0, 1.0));
			vec4 h = to_ycocg(squash(history));
			vec4 limited = clamp(h, mean - deviation * slack - 0.002, mean + deviation * slack + 0.002);
			// History that had to be bent far is worth less from now on.
			float bent = length((h - limited) / (deviation + 0.01));
			age *= 1.0 / (1.0 + 0.5 * bent);

			float max_age = roughness < MIRROR_ROUGHNESS ? 8.0 : 32.0;
			age = min(age, max_age);
			vec4 blended = mix(limited, to_ycocg(squash(current)), 1.0 / (age + 1.0));
			result = max(unsquash(from_ycocg(blended)), vec4(0.0));
			result.a = min(result.a, 1.0);
		}
	}

	if (any(isnan(result)) || any(isinf(result))) {
		result = current;
	}

	imageStore(output_color, pixel_pos, result);
	imageStore(output_info, pixel_pos, vec4(age + 1.0, roughness, view_depth, info.x));
}
