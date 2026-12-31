#[compute]

#version 450

#VERSION_DEFINES

// Smooths the lamp shadows without crossing edges of things. It's an a-trous
// filter: Dammertz and others, "Edge-Avoiding A-Trous Wavelet Transform for
// fast Global Illumination Filtering", 2010.

layout(local_size_x = 8, local_size_y = 8, local_size_z = 1) in;

#define USE_TILES
#include "lamp_shadows_inc.glsl"

layout(set = 0, binding = 1) uniform sampler2D source_depth;
layout(set = 0, binding = 2) uniform sampler2D source_normal_roughness;
layout(set = 0, binding = 3) uniform sampler2D source_ratio; // a: number of frames.
layout(rgba16f, set = 0, binding = 4) uniform restrict writeonly image2D output_ratio;

void main() {
	ivec2 pixel = ivec2(gl_GlobalInvocationID.xy);
	if (any(greaterThanEqual(pixel, scene.screen_size))) {
		return;
	}

	vec4 center = texelFetch(source_ratio, pixel, 0);
	ivec2 full = full_pixel(pixel);
	float depth = texelFetch(source_depth, full, 0).r;
	if (depth <= 0.0 || !is_near_shadow(pixel)) {
		imageStore(output_ratio, pixel, center);
		return;
	}

	vec3 position = view_position(full_uv(full), depth);
	vec3 normal = decode_normal(texelFetch(source_normal_roughness, full, 0));
	float flat_tolerance = size_of_pixel(-position.z) * float(params.step_size * scene.scale) * 1.5 + 0.005;

	// The longer a pixel has been watched, the less it has to borrow.
	float value_tolerance = mix(1.5, 0.3, clamp((center.a - 1.0) / 12.0, 0.0, 1.0)) / float(params.step_size);

	const float kernel[2] = float[](1.0, 0.6);
	vec3 sum = center.rgb;
	float weights = 1.0;
	for (int y = -1; y <= 1; y++) {
		for (int x = -1; x <= 1; x++) {
			if (x == 0 && y == 0) {
				continue;
			}
			ivec2 p = pixel + ivec2(x, y) * params.step_size;
			if (any(lessThan(p, ivec2(0))) || any(greaterThanEqual(p, scene.screen_size))) {
				continue;
			}
			ivec2 full_p = full_pixel(p);
			float d = texelFetch(source_depth, full_p, 0).r;
			if (d <= 0.0) {
				continue;
			}
			vec3 other = view_position(full_uv(full_p), d);
			vec3 other_normal = decode_normal(texelFetch(source_normal_roughness, full_p, 0));
			vec3 c = texelFetch(source_ratio, p, 0).rgb;

			float weight = kernel[abs(x)] * kernel[abs(y)];
			weight *= exp(-abs(dot(other - position, normal)) / flat_tolerance);
			weight *= pow(max(dot(normal, other_normal), 0.0), 8.0);
			vec3 difference = abs(c - center.rgb);
			weight *= exp(-max(difference.r, max(difference.g, difference.b)) / value_tolerance);
			sum += c * weight;
			weights += weight;
		}
	}

	imageStore(output_ratio, pixel, vec4(sum / weights, center.a));
}
