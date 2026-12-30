#[compute]

#version 450

#VERSION_DEFINES

// Detailed bounced light.
//
// SDFGI keeps light in probes that stand more than a meter apart, so it can't show how
// light changes over smaller distances. Here every pixel sends rays of its own. A ray
// first follows the depth buffer, which knows about small things. When it leaves what the
// depth buffer can tell, it goes on through the distance fields of SDFGI, and ends in
// lit voxels or in the sky. Few rays are noisy, so the result is averaged over time and
// over neighboring pixels.
//
// Besides the light E, each ray adds G = L * d / dot(d, n), the change of the light with
// the normal. dot(G, m) is the light for another normal m close to n. The average can
// then mix pixels with different normals, and normal maps stay visible.
//
// Sources: see "Detailed bounced light" in mathdot/SOURCES.md.

#include "../oct_inc.glsl"

layout(local_size_x = 8, local_size_y = 8, local_size_z = 1) in;

#define SDFGI_MAX_CASCADES 8

layout(set = 0, binding = 0) uniform sampler linear_sampler;
layout(set = 0, binding = 1) uniform texture2D depth_buffer;
layout(set = 0, binding = 2) uniform texture2D normal_roughness_buffer;

layout(set = 0, binding = 3, std140) uniform SceneData {
	mat4 projection;
	mat4 inv_projection;
	mat4 cam_transform; // Rotation only.
	mat4 reprojection; // From this view to the clip space of the last frame.

	ivec2 screen_size;
	ivec2 size; // Of the buffers in which the rays are stored.

	uint frame;
	uint scale; // 2 when only every fourth pixel sends rays, otherwise 1.
	uint max_history;
	uint ray_count;

	vec4 sky_quaternion;

	uint sky_mode; // 0: black, 1: one color, 2: sky.
	float sky_energy;
	vec2 sky_border_size;

	vec3 sky_color;
	float max_radiance;

	bool has_last_frame;
	uint pad0;
	uint pad1;
	uint pad2;
}
scene;

const float PI = 3.14159265f;

vec3 octahedron_decode(vec2 f) {
	f = f * 2.0 - 1.0;
	vec3 n = vec3(f.x, f.y, 1.0 - abs(f.x) - abs(f.y));
	float t = clamp(-n.z, 0.0, 1.0);
	n.x += n.x >= 0.0 ? -t : t;
	n.y += n.y >= 0.0 ? -t : t;
	return normalize(n);
}

vec2 octahedron_encode(vec3 n) {
	n /= abs(n.x) + abs(n.y) + abs(n.z);
	vec2 s = vec2(n.x >= 0.0 ? 1.0 : -1.0, n.y >= 0.0 ? 1.0 : -1.0);
	n.xy = n.z >= 0.0 ? n.xy : (1.0 - abs(n.yx)) * s;
	return n.xy * 0.5 + 0.5;
}

float luminance(vec3 c) {
	return dot(c, vec3(0.2126, 0.7152, 0.0722));
}

float view_z(float depth) {
	// Works for perspective and orthogonal cameras.
	return (scene.inv_projection[2][2] * depth + scene.inv_projection[3][2]) / (scene.inv_projection[2][3] * depth + scene.inv_projection[3][3]);
}

vec3 view_position(vec2 uv, float depth) {
	vec4 p = scene.inv_projection * vec4(uv * 2.0 - 1.0, depth, 1.0);
	return p.xyz / p.w;
}

ivec2 full_pixel(ivec2 pos) {
	return min(pos * int(scene.scale) + ivec2(scene.scale >> 1), scene.screen_size - 1);
}

vec3 fetch_normal(ivec2 full) {
	return normalize(texelFetch(sampler2D(normal_roughness_buffer, linear_sampler), full, 0).xyz * 2.0 - 1.0);
}

#ifdef MODE_TRACE

layout(rgba16f, set = 1, binding = 0) uniform restrict writeonly image2D out_light; // Light, and the distance of the hits.
layout(rgba16f, set = 1, binding = 1) uniform restrict writeonly image2D out_change; // G, and dot(G, n).
layout(rgba16f, set = 1, binding = 2) uniform restrict writeonly image2D out_guide; // Depth, unused, normal.

layout(set = 1, binding = 3) uniform texture2D last_frame;
#ifdef USE_RADIANCE_OCTMAP_ARRAY
layout(set = 1, binding = 4) uniform texture2DArray sky_radiance;
#else
layout(set = 1, binding = 4) uniform texture2D sky_radiance;
#endif
layout(set = 1, binding = 5) uniform sampler linear_sampler_mipmaps;

layout(set = 1, binding = 6) uniform texture3D sdf_cascades[SDFGI_MAX_CASCADES];
layout(set = 1, binding = 7) uniform texture3D light_cascades[SDFGI_MAX_CASCADES];
layout(set = 1, binding = 8) uniform texture3D aniso0_cascades[SDFGI_MAX_CASCADES];
layout(set = 1, binding = 9) uniform texture3D aniso1_cascades[SDFGI_MAX_CASCADES];

struct ProbeCascadeData {
	vec3 position;
	float to_probe;
	ivec3 probe_world_offset;
	float to_cell;
	vec3 pad;
	float exposure_normalization;
};

layout(set = 1, binding = 10, std140) uniform SDFGI {
	vec3 grid_size;
	uint max_cascades;

	bool use_occlusion;
	int probe_axis_size;
	float probe_to_uvw;
	float normal_bias;

	vec3 lightprobe_tex_pixel_size;
	float energy;

	vec3 lightprobe_uv_offset;
	float y_mult;

	vec3 occlusion_clamp;
	uint mathdot_correct_sdfgi;

	vec3 occlusion_renormalize;
	uint pad4;

	vec3 cascade_probe_size;
	uint pad5;

	ProbeCascadeData cascades[SDFGI_MAX_CASCADES];
}
sdfgi;

uvec2 pcg2d(uvec2 v) {
	v = v * 1664525u + 1013904223u;
	v.x += v.y * 1664525u;
	v.y += v.x * 1664525u;
	v ^= v >> 16u;
	v.x += v.y * 1664525u;
	v.y += v.x * 1664525u;
	v ^= v >> 16u;
	return v;
}

vec3 random3(uvec2 pixel, uint index) {
	// The 16 pixels of a block share one well spread sequence, so that their rays never bunch up.
	const uint order[16] = uint[](0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5);
	uvec2 cell = pixel & 3u;
	vec3 offset = vec3(vec2(pcg2d(pixel >> 2u) >> 8u) / 16777216.0, 0.0);
	offset.z = fract(offset.x * 7.31 + offset.y * 3.17);
	uint n = (index * 16u + order[cell.y * 4u + cell.x]) & 0xFFFFu;
	return fract(offset + float(n) * vec3(0.8191725134, 0.6710436067, 0.5497004779));
}

vec3 cosine_direction(vec2 r, vec3 n) {
	float phi = r.x * 2.0 * PI;
	float z = 1.0 - 2.0 * r.y;
	vec3 on_sphere = vec3(sqrt(max(0.0, 1.0 - z * z)) * vec2(cos(phi), sin(phi)), z);
	vec3 d = n + on_sphere * 0.999;
	return normalize(d);
}

// Follows the depth buffer. Returns true for a hit. `reach` becomes the distance up to
// which the ray is known to be free, or the distance of the hit.
bool trace_screen(vec3 origin, vec3 dir, float max_distance, float jitter, out float reach, out vec2 hit_uv) {
	const int STEPS = 20;

	if (dir.z > 0.0) {
		// Stay in front of the camera.
		max_distance = min(max_distance, (-origin.z * 0.9) / dir.z);
	}

	vec4 from = scene.projection * vec4(origin, 1.0);
	vec4 to = scene.projection * vec4(origin + dir * max_distance, 1.0);
	vec2 uv_from = from.xy / from.w * 0.5 + 0.5;
	vec2 uv_to = to.xy / to.w * 0.5 + 0.5;

	reach = 0.0;
	float prev_z = origin.z;
	for (int i = 0; i < STEPS; i++) {
		// Short steps first, because close things matter most.
		float s = (float(i) + jitter) / float(STEPS);
		s *= s;
		vec2 uv = mix(uv_from, uv_to, s);
		if (any(lessThan(uv, vec2(0.0))) || any(greaterThanEqual(uv, vec2(1.0)))) {
			return false;
		}
		// Even steps on the screen aren't even along the ray.
		float t = max_distance * s * from.w / mix(to.w, from.w, s);
		float z = origin.z + dir.z * t;

		float depth = texelFetch(sampler2D(depth_buffer, linear_sampler), ivec2(uv * vec2(scene.screen_size)), 0).r;
		float surface_z = depth > 0.0 ? view_z(depth) : -1e20;

		float bias = -surface_z * 0.002 + 0.002;
		if (z < surface_z - bias) {
			// Behind something. Nobody knows how thick it is, so assume a few centimeters, and more for far things.
			float thickness = 0.06 - surface_z * 0.02 + abs(z - prev_z);
			if (z > surface_z - thickness) {
				reach = t;
				hit_uv = uv;
				return true;
			}
			// Passes behind it, unseen. The distance fields have to decide from the last visible point on.
			return false;
		}
		reach = t;
		prev_z = z;
	}
	return false;
}

vec3 sky_light(vec3 world_dir) {
	if (scene.sky_mode == 0u) {
		return vec3(0.0);
	}
	if (scene.sky_mode == 1u) {
		return scene.sky_color * scene.sky_energy;
	}
	vec3 d = cross(scene.sky_quaternion.xyz, world_dir);
	d = world_dir + (d * scene.sky_quaternion.w + cross(scene.sky_quaternion.xyz, d)) * 2.0;
#ifdef USE_RADIANCE_OCTMAP_ARRAY
	return textureLod(sampler2DArray(sky_radiance, linear_sampler_mipmaps), vec3(vec3_to_oct_with_border(d, scene.sky_border_size), 0.0), 2.0).rgb * scene.sky_energy;
#else
	return textureLod(sampler2D(sky_radiance, linear_sampler_mipmaps), vec3_to_oct_with_border(d, scene.sky_border_size), 2.0).rgb * scene.sky_energy;
#endif
}

vec3 voxel_light(uint c, vec3 uvw, vec3 ray_dir) {
	vec2 e = vec2(0.5 / sdfgi.grid_size.x, 0.0);
	vec3 n = vec3(
			textureLod(sampler3D(sdf_cascades[c], linear_sampler), uvw + e.xyy, 0.0).r - textureLod(sampler3D(sdf_cascades[c], linear_sampler), uvw - e.xyy, 0.0).r,
			textureLod(sampler3D(sdf_cascades[c], linear_sampler), uvw + e.yxy, 0.0).r - textureLod(sampler3D(sdf_cascades[c], linear_sampler), uvw - e.yxy, 0.0).r,
			textureLod(sampler3D(sdf_cascades[c], linear_sampler), uvw + e.yyx, 0.0).r - textureLod(sampler3D(sdf_cascades[c], linear_sampler), uvw - e.yyx, 0.0).r);
	float slope = dot(n, n);
	n = slope > 1e-10 ? n * inversesqrt(slope) : -ray_dir;
	n = dot(n, ray_dir) > 0.0 ? -n : n;

	vec3 light = textureLod(sampler3D(light_cascades[c], linear_sampler), uvw, 0.0).rgb;
	vec4 aniso0 = textureLod(sampler3D(aniso0_cascades[c], linear_sampler), uvw, 0.0);
	vec3 aniso1 = vec3(aniso0.a, textureLod(sampler3D(aniso1_cascades[c], linear_sampler), uvw, 0.0).rg);
	float facing = dot(max(vec3(0.0), n * aniso0.rgb), vec3(1.0)) + dot(max(vec3(0.0), -n * aniso1), vec3(1.0));
	return light * facing * sdfgi.cascades[c].exposure_normalization * sdfgi.energy;
}

// Follows the distance fields of SDFGI. Positions are in the world, but relative to the camera, with SDFGI's squeezed height.
bool trace_voxels(vec3 origin, vec3 dir, float start, out float hit_distance, out vec3 light) {
	vec3 inv_dir = 1.0 / mix(dir, vec3(1e-6), lessThan(abs(dir), vec3(1e-6)));
	float t = start;
	bool first = true;

	for (uint c = 0u; c < sdfgi.max_cascades; c++) {
		float to_cell = sdfgi.cascades[c].to_cell;
		vec3 pos = (origin + dir * t - sdfgi.cascades[c].position) * to_cell;
		if (any(lessThan(pos, vec3(1.0))) || any(greaterThanEqual(pos, sdfgi.grid_size - 1.0))) {
			continue;
		}
		vec3 t0 = (vec3(1.0) - pos) * inv_dir;
		vec3 t1 = (sdfgi.grid_size - 1.0 - pos) * inv_dir;
		vec3 tm = max(t0, t1);
		float end = min(tm.x, min(tm.y, tm.z));

		float advance = 0.0;
		// The surface that the ray comes from fills voxels too. Don't count those as a hit.
		float leave = first ? 1.75 : 0.0;
		first = false;
		for (int i = 0; i < 64 && advance < end; i++) {
			vec3 uvw = (pos + dir * advance) / sdfgi.grid_size;
			float d = textureLod(sampler3D(sdf_cascades[c], linear_sampler), uvw, 0.0).r * 255.0 - 1.0;
			if (d < 0.05) {
				if (advance >= leave) {
					hit_distance = t + advance / to_cell;
					light = voxel_light(c, uvw, dir);
					return true;
				}
				d = 0.5;
			}
			advance += max(d, 0.1);
		}
		t += min(advance, end) / to_cell;
	}
	hit_distance = 1e4;
	return false;
}

void main() {
	ivec2 pos = ivec2(gl_GlobalInvocationID.xy);
	if (any(greaterThanEqual(pos, scene.size))) {
		return;
	}
	ivec2 full = full_pixel(pos);
	float depth = texelFetch(sampler2D(depth_buffer, linear_sampler), full, 0).r;
	if (depth == 0.0) {
		imageStore(out_light, pos, vec4(0.0));
		imageStore(out_change, pos, vec4(0.0));
		imageStore(out_guide, pos, vec4(0.0));
		return;
	}

	vec3 normal = fetch_normal(full);
	vec3 vertex = view_position((vec2(full) + 0.5) / vec2(scene.screen_size), depth);
	mat3 to_world = mat3(scene.cam_transform);
	vec3 squeeze = vec3(1.0, sdfgi.y_mult, 1.0);

	// A few cells of the finest cascade around this point.
	vec3 world_pos = to_world * vertex * squeeze;
	float cell = 1.0 / sdfgi.cascades[sdfgi.max_cascades - 1u].to_cell;
	for (uint c = 0u; c < sdfgi.max_cascades; c++) {
		vec3 p = (world_pos - sdfgi.cascades[c].position) * sdfgi.cascades[c].to_cell;
		if (all(greaterThan(p, vec3(2.0))) && all(lessThan(p, sdfgi.grid_size - 2.0))) {
			cell = 1.0 / sdfgi.cascades[c].to_cell;
			break;
		}
	}

	vec3 light_sum = vec3(0.0);
	vec3 change_sum = vec3(0.0);
	float change_along_sum = 0.0;
	float distance_sum = 0.0;

	vec3 origin = vertex + normal * (-vertex.z * 0.0015 + 0.002);

	for (uint i = 0u; i < scene.ray_count; i++) {
		vec3 r = random3(uvec2(pos), scene.frame * scene.ray_count + i);
		vec3 dir = cosine_direction(r.xy, normal);

		vec3 light = vec3(0.0);
		float hit_distance = 0.0;
		vec2 hit_uv;
		float reach = 0.0;
		bool lit = false;

		if (trace_screen(origin, dir, max(cell * 8.0, -vertex.z * 0.25), r.z, reach, hit_uv)) {
			hit_distance = reach;
			if (scene.has_last_frame) {
				vec4 prev = scene.reprojection * vec4(origin + dir * reach, 1.0);
				vec2 uv = prev.xy / prev.w * 0.5 + 0.5;
				if (all(greaterThanEqual(uv, vec2(0.0))) && all(lessThan(uv, vec2(1.0)))) {
					light = textureLod(sampler2D(last_frame, linear_sampler), uv, 0.0).rgb;
					lit = true;
				}
			}
			if (!lit) {
				// Seen, but its color isn't known yet.
				vec3 world_dir = normalize(to_world * dir * squeeze);
				float ignored;
				trace_voxels(world_pos + to_world * normal * squeeze * cell, world_dir, reach, ignored, light);
			}
		} else {
			vec3 stretched = to_world * dir * squeeze;
			float stretch = length(stretched);
			vec3 world_dir = stretched / stretch;
			vec3 lift = to_world * normal * squeeze * cell * 1.1 * clamp(1.0 - reach / (cell * 3.0), 0.0, 1.0);
			if (!trace_voxels(world_pos + lift, world_dir, reach * stretch, hit_distance, light)) {
				light = sky_light(to_world * dir);
			}
		}

		light = clamp(light, vec3(0.0), vec3(65000.0));
		// A single very bright ray leaves a bright spot for many frames.
		float y = luminance(light);
		light *= min(1.0, scene.max_radiance / max(y, 1e-6));
		y = min(y, scene.max_radiance);

		float along = dot(dir, normal);
		vec3 change = dir * (y / max(along, 0.15));
		light_sum += light;
		change_sum += change;
		change_along_sum += dot(change, normal);
		distance_sum += min(hit_distance, 100.0);
	}

	float w = 1.0 / float(scene.ray_count);
	imageStore(out_light, pos, vec4(light_sum * w, distance_sum * w));
	imageStore(out_change, pos, vec4(change_sum, change_along_sum) * w);
	imageStore(out_guide, pos, vec4(-vertex.z, 0.0, octahedron_encode(normal)));
}

#endif // MODE_TRACE

#ifdef MODE_TEMPORAL

layout(set = 1, binding = 0) uniform texture2D new_light;
layout(set = 1, binding = 1) uniform texture2D new_change;
layout(set = 1, binding = 2) uniform texture2D guide;
layout(set = 1, binding = 3) uniform texture2D old_light;
layout(set = 1, binding = 4) uniform texture2D old_change;
layout(set = 1, binding = 5) uniform texture2D old_guide;
layout(rgba16f, set = 1, binding = 6) uniform restrict writeonly image2D out_light;
layout(rgba16f, set = 1, binding = 7) uniform restrict writeonly image2D out_change;
layout(rgba16f, set = 1, binding = 8) uniform restrict writeonly image2D out_guide; // Now with the number of frames in y.

void main() {
	ivec2 pos = ivec2(gl_GlobalInvocationID.xy);
	if (any(greaterThanEqual(pos, scene.size))) {
		return;
	}
	vec4 light = texelFetch(sampler2D(new_light, linear_sampler), pos, 0);
	vec4 change = texelFetch(sampler2D(new_change, linear_sampler), pos, 0);
	vec4 here = texelFetch(sampler2D(guide, linear_sampler), pos, 0);
	if (here.x == 0.0) {
		imageStore(out_light, pos, vec4(0.0));
		imageStore(out_change, pos, vec4(0.0));
		imageStore(out_guide, pos, vec4(0.0));
		return;
	}
	vec3 normal = octahedron_decode(here.zw);

	ivec2 full = full_pixel(pos);
	float depth = texelFetch(sampler2D(depth_buffer, linear_sampler), full, 0).r;
	vec3 vertex = view_position((vec2(full) + 0.5) / vec2(scene.screen_size), depth);
	vec4 prev = scene.reprojection * vec4(vertex, 1.0);
	float prev_depth = prev.w; // The distance along the view, for perspective cameras.
	bool perspective = scene.projection[3][3] == 0.0;

	float frames = 0.0;
	vec4 old_l = vec4(0.0);
	vec4 old_c = vec4(0.0);
	float weight_sum = 0.0;

	vec2 uv = prev.xy / prev.w * 0.5 + 0.5;
	// Where this pixel's own sample was, in the buffers of the last frame.
	vec2 at = (uv * vec2(scene.screen_size) - vec2(scene.scale >> 1) - 0.5) / float(scene.scale);
	ivec2 base = ivec2(floor(at));
	vec2 f = at - vec2(base);
	for (int i = 0; i < 4; i++) {
		ivec2 o = ivec2(i & 1, i >> 1);
		ivec2 p = base + o;
		if (any(lessThan(p, ivec2(0))) || any(greaterThanEqual(p, scene.size))) {
			continue;
		}
		vec4 g = texelFetch(sampler2D(old_guide, linear_sampler), p, 0);
		if (g.x == 0.0) {
			continue;
		}
		float w = (o.x == 1 ? f.x : 1.0 - f.x) * (o.y == 1 ? f.y : 1.0 - f.y);
		if (perspective && abs(g.x - prev_depth) > prev_depth * 0.03 + 0.01) {
			w = 0.0;
		}
		w *= w > 0.0 ? 1.0 : 0.0;
		if (w > 0.001) {
			old_l += texelFetch(sampler2D(old_light, linear_sampler), p, 0) * w;
			old_c += texelFetch(sampler2D(old_change, linear_sampler), p, 0) * w;
			frames += g.y * w;
			weight_sum += w;
		}
	}
	if (weight_sum > 0.01) {
		old_l /= weight_sum;
		old_c /= weight_sum;
		frames = min(frames / weight_sum, float(scene.max_history) - 1.0);
	} else {
		frames = 0.0;
	}

	float alpha = 1.0 / (frames + 1.0);
	imageStore(out_light, pos, mix(old_l, light, alpha));
	imageStore(out_change, pos, mix(old_c, change, alpha));
	imageStore(out_guide, pos, vec4(here.x, frames + 1.0, here.zw));
}

#endif // MODE_TEMPORAL

#ifdef MODE_FILTER

layout(set = 1, binding = 0) uniform texture2D in_light;
layout(set = 1, binding = 1) uniform texture2D in_change;
layout(set = 1, binding = 2) uniform texture2D guide;
layout(rgba16f, set = 1, binding = 3) uniform restrict writeonly image2D out_light;
layout(rgba16f, set = 1, binding = 4) uniform restrict writeonly image2D out_change;

layout(push_constant, std430) uniform Params {
	int step;
	uint pad0;
	uint pad1;
	uint pad2;
}
params;

void main() {
	ivec2 pos = ivec2(gl_GlobalInvocationID.xy);
	if (any(greaterThanEqual(pos, scene.size))) {
		return;
	}
	vec4 center = texelFetch(sampler2D(guide, linear_sampler), pos, 0);
	vec4 light = texelFetch(sampler2D(in_light, linear_sampler), pos, 0);
	vec4 change = texelFetch(sampler2D(in_change, linear_sampler), pos, 0);
	if (center.x == 0.0) {
		imageStore(out_light, pos, vec4(0.0));
		imageStore(out_change, pos, vec4(0.0));
		return;
	}
	vec3 normal = octahedron_decode(center.zw);
	vec2 texel = float(scene.scale) / vec2(scene.screen_size);
	vec2 uv = (vec2(full_pixel(pos)) + 0.5) / vec2(scene.screen_size);

	// One pixel in the world at this distance.
	float pixel_size = 2.0 * float(scene.scale) * center.x / (scene.projection[1][1] < 0.0 ? -scene.projection[1][1] : scene.projection[1][1]) / float(scene.screen_size.y);
	// Rays that hit something close mean that the light changes over short distances. Keep the average narrow there, once enough frames are in it.
	float settled = clamp(center.y / 16.0, 0.0, 1.0);
	float radius = mix(1e3, max(light.w * 0.35, pixel_size * 1.5), settled);
	float inv_radius2 = 1.0 / (radius * radius);

	vec3 vertex = view_position(uv, 0.5);
	vertex *= -center.x / vertex.z;

	const float kernel[3] = float[](0.375, 0.25, 0.0625);
	float sum = kernel[0] * kernel[0];
	vec4 light_sum = light * sum;
	vec4 change_sum = change * sum;

	for (int y = -2; y <= 2; y++) {
		for (int x = -2; x <= 2; x++) {
			if (x == 0 && y == 0) {
				continue;
			}
			ivec2 p = pos + ivec2(x, y) * params.step;
			if (any(lessThan(p, ivec2(0))) || any(greaterThanEqual(p, scene.size))) {
				continue;
			}
			vec4 g = texelFetch(sampler2D(guide, linear_sampler), p, 0);
			if (g.x == 0.0) {
				continue;
			}
			vec3 other = view_position(uv + vec2(x, y) * float(params.step) * texel, 0.5);
			other *= -g.x / other.z;
			vec3 delta = other - vertex;

			float off_plane = abs(dot(delta, normal)) / (pixel_size * (1.0 + float(params.step)) + center.x * 0.002);
			float turned = max(0.0, dot(normal, octahedron_decode(g.zw)));
			turned *= turned;
			turned *= turned;
			float w = kernel[abs(x)] * kernel[abs(y)] * exp(-off_plane - dot(delta, delta) * inv_radius2) * turned;

			light_sum += texelFetch(sampler2D(in_light, linear_sampler), p, 0) * w;
			change_sum += texelFetch(sampler2D(in_change, linear_sampler), p, 0) * w;
			sum += w;
		}
	}
	imageStore(out_light, pos, light_sum / sum);
	imageStore(out_change, pos, change_sum / sum);
}

#endif // MODE_FILTER

#ifdef MODE_RESOLVE

layout(set = 1, binding = 0) uniform texture2D in_light;
layout(set = 1, binding = 1) uniform texture2D in_change;
layout(set = 1, binding = 2) uniform texture2D guide;
layout(rgba16f, set = 1, binding = 3) uniform restrict image2D ambient_buffer;
layout(rgba16f, set = 1, binding = 4) uniform restrict image2D reflection_buffer;

void main() {
	ivec2 pos = ivec2(gl_GlobalInvocationID.xy);
	if (any(greaterThanEqual(pos, scene.screen_size))) {
		return;
	}
	float depth = texelFetch(sampler2D(depth_buffer, linear_sampler), pos, 0).r;
	vec4 ambient = imageLoad(ambient_buffer, pos);
	if (depth == 0.0 || ambient.a == 0.0) {
		return;
	}
	vec4 normal_roughness = texelFetch(sampler2D(normal_roughness_buffer, linear_sampler), pos, 0);
	vec3 normal = normalize(normal_roughness.xyz * 2.0 - 1.0);
	float z = -view_z(depth);

	vec2 at = (vec2(pos) - vec2(scene.scale >> 1)) / float(scene.scale);
	ivec2 base = ivec2(floor(at));
	vec2 f = at - vec2(base);
	vec4 light = vec4(0.0);
	vec4 change = vec4(0.0);
	float sum = 0.0;
	for (int i = 0; i < 4; i++) {
		ivec2 o = ivec2(i & 1, i >> 1);
		ivec2 p = clamp(base + o, ivec2(0), scene.size - 1);
		vec4 g = texelFetch(sampler2D(guide, linear_sampler), p, 0);
		if (g.x == 0.0) {
			continue;
		}
		float w = (o.x == 1 ? f.x : 1.0 - f.x) * (o.y == 1 ? f.y : 1.0 - f.y) + 0.001;
		w *= exp(-abs(g.x - z) / (z * 0.01 + 0.005)) * (0.02 + max(0.0, dot(normal, octahedron_decode(g.zw)))) + 1e-7;
		light += texelFetch(sampler2D(in_light, linear_sampler), p, 0) * w;
		change += texelFetch(sampler2D(in_change, linear_sampler), p, 0) * w;
		sum += w;
	}
	if (sum == 0.0) {
		return;
	}
	light /= sum;
	change /= sum;

	float y = max(luminance(light.rgb), 1e-6);
	float turned = y + dot(change.xyz, normal) - change.w;
	light.rgb *= clamp(turned / y, 0.25, 2.5);

	// Blurry reflections come from the same directions as the bounced light. Darken them where that light is blocked.
	float roughness = normal_roughness.w;
	roughness = (roughness > 0.5 ? 1.0 - roughness : roughness) / (127.0 / 255.0);
	vec4 reflection = imageLoad(reflection_buffer, pos);
	float blocked = clamp(luminance(light.rgb) / max(luminance(ambient.rgb), 1e-5), 0.0, 1.0);
	reflection.rgb *= mix(1.0, blocked, smoothstep(0.2, 0.7, roughness));

	imageStore(ambient_buffer, pos, vec4(light.rgb, ambient.a));
	imageStore(reflection_buffer, pos, reflection);
}

#endif // MODE_RESOLVE
