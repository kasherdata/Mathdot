#[compute]

#version 450

#VERSION_DEFINES

// From half the size to the size of the frame. Each pixel takes the shadow from
// those around it that lie on the same surface: Kopf and others, "Joint
// bilateral upsampling", 2007.

layout(local_size_x = 8, local_size_y = 8, local_size_z = 1) in;

#define USE_TILES
#include "lamp_shadows_inc.glsl"

layout(set = 0, binding = 1) uniform sampler2D source_depth;
layout(set = 0, binding = 2) uniform sampler2D source_normal_roughness;
layout(set = 0, binding = 3) uniform sampler2D source_ratio;
layout(rgba16f, set = 0, binding = 4) uniform restrict writeonly image2D output_ratio;

void main() {
	ivec2 full = ivec2(gl_GlobalInvocationID.xy);
	if (any(greaterThanEqual(full, scene.full_size))) {
		return;
	}
	ivec2 nearest = full / scene.scale;
	float depth = texelFetch(source_depth, full, 0).r;
	if (depth <= 0.0 || !is_near_shadow(nearest)) {
		imageStore(output_ratio, full, vec4(1.0));
		return;
	}

	vec3 position = view_position(full_uv(full), depth);
	vec3 normal = decode_normal(texelFetch(source_normal_roughness, full, 0));
	float flat_tolerance = size_of_pixel(-position.z) * 1.5 + 0.003;

	// The four that lie around it.
	vec2 texel = vec2(full - scene.offset) / float(scene.scale);
	ivec2 base = ivec2(floor(texel));
	vec2 f = texel - vec2(base);
	vec3 sum = vec3(0.0);
	float weights = 0.0;
	for (int i = 0; i < 4; i++) {
		ivec2 step_to = ivec2(i & 1, i >> 1);
		ivec2 p = clamp(base + step_to, ivec2(0), scene.screen_size - 1);
		ivec2 full_p = full_pixel(p);
		float d = texelFetch(source_depth, full_p, 0).r;
		if (d <= 0.0) {
			continue;
		}
		vec3 other = view_position(full_uv(full_p), d);
		vec3 other_normal = decode_normal(texelFetch(source_normal_roughness, full_p, 0));
		vec2 near = mix(1.0 - f, f, vec2(step_to));
		float weight = near.x * near.y + 0.01;
		weight *= exp(-abs(dot(other - position, normal)) / flat_tolerance);
		weight *= pow(max(dot(normal, other_normal), 0.0), 8.0) + 0.0001;
		sum += texelFetch(source_ratio, p, 0).rgb * weight;
		weights += weight;
	}
	imageStore(output_ratio, full, vec4(weights > 0.0 ? sum / weights : texelFetch(source_ratio, min(nearest, scene.screen_size - 1), 0).rgb, 1.0));
}
