#[compute]

#version 450

#VERSION_DEFINES

// Each full size pixel borrows the rays of its neighbors, weighted by how much
// their light would matter in its own highlight. A few rays then do the work of many.

layout(local_size_x = 8, local_size_y = 8, local_size_z = 1) in;

#include "traced_reflections_inc.glsl"

layout(set = 0, binding = 1) uniform sampler2D source_color;
layout(set = 0, binding = 2) uniform sampler2D source_ray;
layout(set = 0, binding = 3) uniform sampler2D source_trace_depth;
layout(set = 0, binding = 4) uniform sampler2D source_trace_normal_roughness;
layout(set = 0, binding = 5) uniform sampler2D source_depth;
layout(set = 0, binding = 6) uniform sampler2D source_normal_roughness;
layout(rgba16f, set = 0, binding = 7) uniform restrict writeonly image2D output_color;
layout(rgba16f, set = 0, binding = 8) uniform restrict writeonly image2D output_info; // x: distance to the reflected thing, y: roughness, z: view depth.

const int SAMPLE_COUNT = 10;

void main() {
	ivec2 pixel_pos = ivec2(gl_GlobalInvocationID.xy);
	if (any(greaterThanEqual(pixel_pos, scene_data.full_size))) {
		return;
	}

	float depth = texelFetch(source_depth, pixel_pos, 0).x;
	vec4 normal_roughness = layer_that_reflects(texelFetch(source_normal_roughness, pixel_pos, 0));
	float roughness = decode_roughness(normal_roughness.w);

	if (depth == 0.0 || roughness > scene_data.max_roughness) {
		imageStore(output_color, pixel_pos, vec4(0.0));
		imageStore(output_info, pixel_pos, vec4(0.0, 1.0, 0.0, 0.0));
		return;
	}

	vec2 uv = (vec2(pixel_pos) + 0.5) / scene_data.full_size;
	vec3 pos = compute_view_pos(vec3(uv, depth));
	vec3 normal = decode_normal(normal_roughness.xyz);
	vec3 to_viewer = -get_view_dir(pos);
	float n_dot_v = max(dot(normal, to_viewer), 0.001);
	float alpha = get_alpha(roughness);
	bool mirror = roughness < MIRROR_ROUGHNESS;

	vec2 trace_pos = uv * scene_data.trace_size - 0.5;
	float spin = gradient_noise(vec2(pixel_pos), scene_data.frame) * 2.0 * M_PI;
	// Sharp reflections only fill in the missing pixels, blurry ones reach further.
	float radius = mix(1.0, 4.0, smoothstep(0.05, 0.4, roughness));
	float plane_scale = 1.0 / (0.02 * abs(pos.z) + 0.01);

	vec4 color_sum = vec4(0.0);
	float weight_sum = 0.0;
	float distance_sum = 0.0;
	float distance_weight = 0.0;

	for (int i = 0; i < SAMPLE_COUNT; i++) {
		ivec2 p;
		float weight;
		if (i < 4) {
			// The four nearest rays, blended smoothly.
			ivec2 ofs = ivec2(i & 1, i >> 1);
			vec2 f = fract(trace_pos);
			p = ivec2(floor(trace_pos)) + ofs;
			vec2 b = mix(1.0 - f, f, vec2(ofs));
			weight = b.x * b.y + (mirror ? 0.0 : 0.15);
			if (mirror) {
				weight = max(weight, 0.0001);
			}
		} else {
			if (mirror) {
				break;
			}
			// A spiral around the pixel, turned differently for each one.
			float a = float(i - 4) * 2.399963 + spin;
			float r = sqrt((float(i - 4) + 0.7) / float(SAMPLE_COUNT - 4)) * radius;
			p = ivec2(round(trace_pos + vec2(cos(a), sin(a)) * r));
			weight = 0.25;
		}
		if (any(lessThan(p, ivec2(0))) || any(greaterThanEqual(p, scene_data.trace_size))) {
			continue;
		}

		float sample_depth = texelFetch(source_trace_depth, p, 0).x;
		if (sample_depth == 0.0) {
			continue;
		}

		vec4 sample_nr = layer_that_reflects(texelFetch(source_trace_normal_roughness, p, 0));
		float sample_roughness = decode_roughness(sample_nr.w);
		if (sample_roughness > scene_data.max_roughness) {
			continue;
		}

		vec3 sample_pos = compute_view_pos(vec3((vec2(p) + 0.5) / scene_data.trace_size, sample_depth));
		vec3 sample_normal = decode_normal(sample_nr.xyz);

		// Only rays from the same surface count.
		weight *= exp(-abs(dot(sample_pos - pos, normal)) * plane_scale);
		weight *= pow(max(dot(sample_normal, normal), 0.0), mirror ? 256.0 : 32.0);
		weight *= exp(-abs(sample_roughness - roughness) * 16.0);

		vec4 ray = texelFetch(source_ray, p, 0);
		float ray_length = length(ray.xyz);
		if (ray_length <= 0.0) {
			continue;
		}

		if (!mirror) {
			// Look from this pixel at the place that the neighbor's ray hit.
			vec3 light_dir = normalize(sample_pos + ray.xyz - pos);
			vec3 h = normalize(light_dir + to_viewer);
			float n_dot_l = dot(normal, light_dir);
			if (n_dot_l <= 0.0) {
				continue;
			}
			float brdf = ggx_distribution(max(dot(normal, h), 0.0), alpha) * ggx_visibility(n_dot_l, n_dot_v, alpha) * n_dot_l;
			weight *= clamp(brdf / max(ray.w, 1e-4), 0.0, 10.0);
		}

		vec4 color = texelFetch(source_color, p, 0);
		// Very bright single rays count less, or they'd sparkle.
		weight /= 1.0 + (mirror ? 0.0 : get_luminance(color.rgb));

		color_sum += color * weight;
		weight_sum += weight;
		distance_sum += weight / (ray_length + 0.01);
		distance_weight += weight;
	}

	vec4 result = vec4(0.0);
	float hit_distance = 0.0;
	if (weight_sum > 1e-8) {
		result = color_sum / weight_sum;
		hit_distance = distance_weight / distance_sum;
	} else {
		// No neighbor fits, for example on a thin edge. Take the nearest ray as it is.
		ivec2 p = clamp(ivec2(round(trace_pos)), ivec2(0), scene_data.trace_size - 1);
		result = texelFetch(source_color, p, 0);
		hit_distance = length(texelFetch(source_ray, p, 0).xyz);
	}

	imageStore(output_color, pixel_pos, result);
	imageStore(output_info, pixel_pos, vec4(hit_distance, roughness, -pos.z, 0.0));
}
