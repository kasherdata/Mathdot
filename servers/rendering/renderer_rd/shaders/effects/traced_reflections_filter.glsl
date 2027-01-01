#[compute]

#version 450

#VERSION_DEFINES

// Smooths what noise is left, in a few passes with growing steps. Mirrors stay
// untouched, and pixels with a long history need less.

layout(local_size_x = 8, local_size_y = 8, local_size_z = 1) in;

#include "traced_reflections_inc.glsl"

layout(set = 0, binding = 1) uniform sampler2D source_color;
layout(set = 0, binding = 2) uniform sampler2D source_info; // x: number of frames, y: roughness, z: view depth, w: distance to the reflected thing.
layout(set = 0, binding = 4) uniform sampler2D source_normal_roughness;
layout(rgba16f, set = 0, binding = 5) uniform restrict writeonly image2D output_color;

// The depth is already in source_info, so there is no need to read the depth buffer for each neighbor.
vec3 place_of(ivec2 p, float view_depth) {
	vec3 pos = compute_view_pos(vec3((vec2(p) + 0.5) / scene_data.full_size, 0.5));
	return params.orthogonal ? vec3(pos.xy, -view_depth) : pos * (-view_depth / pos.z);
}

void main() {
	ivec2 pixel_pos = ivec2(gl_GlobalInvocationID.xy);
	if (any(greaterThanEqual(pixel_pos, scene_data.full_size))) {
		return;
	}

	vec4 center = texelFetch(source_color, pixel_pos, 0);
	vec4 info = texelFetch(source_info, pixel_pos, 0);
	float roughness = info.y;

	if (info.z <= 0.0 || roughness < MIRROR_ROUGHNESS) {
		imageStore(output_color, pixel_pos, center);
		return;
	}

	vec3 pos = place_of(pixel_pos, info.z);
	vec3 normal = decode_normal(layer_that_reflects(texelFetch(source_normal_roughness, pixel_pos, 0)).xyz);

	// Width of the highlight where it meets the reflected thing, seen from here in
	// pixels. A wall that touches the floor stays sharp, a far one may blur.
	float cone = get_alpha(roughness) * info.w / (info.w + info.z);
	float cone_pixels = cone * 0.5 * abs(scene_data.projection[params.view_index][1][1]) * float(scene_data.full_size.y);
	float reach = clamp(cone_pixels * 0.35, 0.0, 8.0) / float(params.step_size);
	if (reach < 0.25) {
		imageStore(output_color, pixel_pos, center);
		return;
	}

	float confidence = clamp(info.x / 16.0, 0.0, 1.0);
	float luminance_scale = mix(1.0, 6.0, confidence);
	float center_luminance = get_luminance(center.rgb);
	center_luminance /= 1.0 + center_luminance;
	float plane_scale = 1.0 / (0.01 * abs(pos.z) + 0.01);
	float normal_power = mix(128.0, 16.0, roughness);

	const float kernel[3] = float[](0.375, 0.25, 0.0625);
	vec4 sum = center / (1.0 + get_luminance(center.rgb)) * kernel[0] * kernel[0];
	float weight_sum = kernel[0] * kernel[0] / (1.0 + get_luminance(center.rgb));

	for (int y = -2; y <= 2; y++) {
		for (int x = -2; x <= 2; x++) {
			if ((x == 0 && y == 0) || ((x + y) & 1) != 0) {
				continue; // Every other neighbor, like the black fields of a chessboard. It does the same for half the price.
			}
			ivec2 p = pixel_pos + ivec2(x, y) * params.step_size;
			if (any(lessThan(p, ivec2(0))) || any(greaterThanEqual(p, scene_data.full_size))) {
				continue;
			}
			vec4 sample_info = texelFetch(source_info, p, 0);
			if (sample_info.z <= 0.0) {
				continue;
			}

			vec4 color = texelFetch(source_color, p, 0);
			vec3 sample_pos = place_of(p, sample_info.z);
			vec3 sample_normal = decode_normal(layer_that_reflects(texelFetch(source_normal_roughness, p, 0)).xyz);
			float luminance = get_luminance(color.rgb);

			float weight = kernel[abs(x)] * kernel[abs(y)];
			weight *= exp(-float(x * x + y * y) / (2.0 * reach * reach));
			weight *= exp(-abs(dot(sample_pos - pos, normal)) * plane_scale);
			weight *= pow(max(dot(sample_normal, normal), 0.0), normal_power);
			weight *= exp(-abs(sample_info.y - roughness) * 16.0);
			weight *= exp(-abs(luminance / (1.0 + luminance) - center_luminance) * luminance_scale);
			weight /= 1.0 + luminance;

			sum += color * weight;
			weight_sum += weight;
		}
	}

	imageStore(output_color, pixel_pos, sum / weight_sum);
}
