#[compute]

#version 450

#VERSION_DEFINES

// One ray per pixel. It follows the depth buffer first. Where the screen can't
// tell what the ray meets, it goes on through SDFGI's distance fields, and
// where those end it reads the sky.

layout(local_size_x = 8, local_size_y = 8, local_size_z = 1) in;

#include "traced_reflections_inc.glsl"

#include "../oct_inc.glsl"

layout(set = 0, binding = 1) uniform sampler2D source_last_frame;
layout(set = 0, binding = 2) uniform sampler2D source_hiz;
layout(set = 0, binding = 3) uniform sampler2D source_normal_roughness;
layout(rgba16f, set = 0, binding = 4) uniform restrict writeonly image2D output_color; // a: 1 when the ray found something.
layout(rgba16f, set = 0, binding = 5) uniform restrict writeonly image2D output_ray; // xyz: way to the hit in view space, w: probability density.

#ifdef USE_SDFGI

#define SDFGI_MAX_CASCADES 8

layout(set = 1, binding = 1) uniform texture3D sdf_cascades[SDFGI_MAX_CASCADES];
layout(set = 1, binding = 2) uniform texture3D light_cascades[SDFGI_MAX_CASCADES];
layout(set = 1, binding = 3) uniform texture3D aniso0_cascades[SDFGI_MAX_CASCADES];
layout(set = 1, binding = 4) uniform texture3D aniso1_cascades[SDFGI_MAX_CASCADES];
layout(set = 1, binding = 5) uniform sampler linear_sampler;

struct ProbeCascadeData {
	vec3 position;
	float to_probe;
	ivec3 probe_world_offset;
	float to_cell; // 1/bounds * grid_size
	vec3 pad;
	float exposure_normalization;
};

layout(set = 1, binding = 6, std140) uniform SDFGI {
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

#ifdef USE_RADIANCE_OCTMAP_ARRAY
layout(set = 1, binding = 7) uniform texture2DArray sky_radiance;
#else
layout(set = 1, binding = 7) uniform texture2D sky_radiance;
#endif
layout(set = 1, binding = 8) uniform sampler linear_sampler_mipmaps;

vec3 read_sky(vec3 view_dir, float roughness) {
	if (scene_data.sky_mode == 1) {
		return scene_data.sky_color.rgb;
	}

	vec2 uv = vec3_to_oct_with_border(normalize(mat3(scene_data.view_to_sky) * view_dir), scene_data.sky_border_size);
	// The ray already spreads with roughness, so read the sky a bit sharper than
	// one lookup for the whole highlight would. This keeps the sun from sparkling.
	float lod = sqrt(roughness * 0.7) * scene_data.sky_max_lod;
#ifdef USE_RADIANCE_OCTMAP_ARRAY
	float layer = floor(lod);
	vec3 a = textureLod(sampler2DArray(sky_radiance, linear_sampler_mipmaps), vec3(uv, layer), 0.0).rgb;
	vec3 b = textureLod(sampler2DArray(sky_radiance, linear_sampler_mipmaps), vec3(uv, min(layer + 1.0, scene_data.sky_max_lod)), 0.0).rgb;
	vec3 light = mix(a, b, lod - layer);
#else
	vec3 light = textureLod(sampler2D(sky_radiance, linear_sampler_mipmaps), uv, lod).rgb;
#endif
	return light * scene_data.sky_color.a;
}

// What a ray meets in cascade c. Rays that run side by side can end in different cascades, but a
// graphics card may use one ray's cascade for all of them when it picks a texture with a number that
// differs. So each cascade is asked by its fixed number. Only the drivers of some cards show the fault:
// light from the wrong place, for example bright blue where two cascades meet.
#define LIGHT_AT(m_index)                                                                                                                                                                 \
	case m_index: {                                                                                                                                                                       \
		normal = vec3(                                                                                                                                                                    \
				textureLod(sampler3D(sdf_cascades[m_index], linear_sampler), uvw + ofs.xyy, 0.0).r - textureLod(sampler3D(sdf_cascades[m_index], linear_sampler), uvw - ofs.xyy, 0.0).r,  \
				textureLod(sampler3D(sdf_cascades[m_index], linear_sampler), uvw + ofs.yxy, 0.0).r - textureLod(sampler3D(sdf_cascades[m_index], linear_sampler), uvw - ofs.yxy, 0.0).r,  \
				textureLod(sampler3D(sdf_cascades[m_index], linear_sampler), uvw + ofs.yyx, 0.0).r - textureLod(sampler3D(sdf_cascades[m_index], linear_sampler), uvw - ofs.yyx, 0.0).r); \
		normal = face_ray(normal, dir);                                                                                                                                                   \
		uvw -= normal * inside; /* The hit is about one voxel in front of the lit ones. */                                                                                                \
		light = textureLod(sampler3D(light_cascades[m_index], linear_sampler), uvw, 0.0).rgb;                                                                                             \
		aniso0 = textureLod(sampler3D(aniso0_cascades[m_index], linear_sampler), uvw, 0.0);                                                                                               \
		aniso1 = textureLod(sampler3D(aniso1_cascades[m_index], linear_sampler), uvw, 0.0).rg;                                                                                            \
	} break;

// The distances have no sign, so thin walls can give no slope or the wrong one.
vec3 face_ray(vec3 slope, vec3 dir) {
	float steep = dot(slope, slope);
	vec3 normal = steep > 1e-10 ? slope * inversesqrt(steep) : -dir;
	return dot(normal, dir) > 0.0 ? -normal : normal;
}

vec3 read_light(uint c, vec3 uvw, vec3 dir, vec3 inside) {
	vec2 ofs = vec2(0.5 / sdfgi.grid_size.x, 0.0);
	vec3 normal = -dir;
	vec3 light = vec3(0.0);
	vec4 aniso0 = vec4(0.0);
	vec2 aniso1 = vec2(0.0);
	switch (c) {
		LIGHT_AT(0)
		LIGHT_AT(1)
		LIGHT_AT(2)
		LIGHT_AT(3)
		LIGHT_AT(4)
		LIGHT_AT(5)
		LIGHT_AT(6)
		LIGHT_AT(7)
	}
	vec3 positive = aniso0.rgb;
	vec3 negative = vec3(aniso0.a, aniso1);
	light *= dot(max(vec3(0.0), normal * positive), vec3(1.0)) + dot(max(vec3(0.0), -normal * negative), vec3(1.0));
	return light * sdfgi.cascades[c].exposure_normalization * sdfgi.energy;
}

// Works in SDFGI's space: world orientation, camera at the origin, height scaled by y_mult.
// Returns true on a hit. "cell" is the size of a voxel there.
bool trace_sdf(vec3 origin, vec3 dir, float max_distance, out float hit_distance, out float cell, out vec3 light) {
	vec3 pos_to_uvw = 1.0 / sdfgi.grid_size;
	float traveled = 0.0;
	int steps = 0;

	hit_distance = max_distance;
	cell = 0.0;
	light = vec3(0.0);

	uint hit_cascade = SDFGI_MAX_CASCADES;
	vec3 hit_uvw = vec3(0.0);
	vec3 hit_inside = vec3(0.0);

	for (uint i = 0; i < sdfgi.max_cascades; i++) {
		float to_cell = sdfgi.cascades[i].to_cell;
		vec3 pos = (origin + dir * traveled - sdfgi.cascades[i].position) * to_cell;

		if (any(lessThan(pos, vec3(1.0))) || any(greaterThanEqual(pos, sdfgi.grid_size - 1.0))) {
			continue; // Outside of this cascade.
		}

		// Stay one voxel away from the border, so that filtering never reads across it.
		vec3 inv_dir = 1.0 / dir;
		vec3 t0 = (vec3(1.0) - pos) * inv_dir;
		vec3 t1 = (sdfgi.grid_size - 1.0 - pos) * inv_dir;
		vec3 t2 = max(t0, t1);
		float max_advance = min(min(t2.x, min(t2.y, t2.z)), (max_distance - traveled) * to_cell);

		float advance = 0.0;
		while (advance < max_advance && steps < 128) {
			vec3 uvw = (pos + dir * advance) * pos_to_uvw;
			float distance = textureLod(sampler3D(sdf_cascades[i], linear_sampler), uvw, 0.0).r * 255.0 - 1.0;

			if (distance < 0.05) {
				hit_cascade = i;
				hit_uvw = uvw;
				hit_inside = clamp(0.75 + distance, 0.0, 0.75) * pos_to_uvw;
				cell = 1.0 / to_cell;
				hit_distance = traveled + advance / to_cell;
				break;
			}

			advance += max(distance, 0.25);
			steps++;
		}

		if (hit_cascade < SDFGI_MAX_CASCADES) {
			break;
		}
		traveled += min(advance, max_advance) / to_cell;
		if (traveled >= max_distance || steps >= 128) {
			return false;
		}
	}

	if (hit_cascade == SDFGI_MAX_CASCADES) {
		return false;
	}
	light = read_light(hit_cascade, hit_uvw, dir, hit_inside);
	return true;
}

float get_cell_size_at(vec3 pos) {
	for (uint i = 0; i < sdfgi.max_cascades; i++) {
		vec3 local = (pos - sdfgi.cascades[i].position) * sdfgi.cascades[i].to_cell;
		if (all(greaterThan(local, vec3(1.0))) && all(lessThan(local, sdfgi.grid_size - 1.0))) {
			return 1.0 / sdfgi.cascades[i].to_cell;
		}
	}
	return -1.0; // Outside of the distance fields.
}

#endif // USE_SDFGI

float linearize_depth(float depth) {
	vec4 pos = scene_data.inv_projection[params.view_index] * vec4(0.0, 0.0, depth, 1.0);
	return pos.z / pos.w;
}

vec2 get_cell_count(int level) {
	return vec2(max(ivec2(1), scene_data.trace_size >> level));
}

vec2 reproject(vec3 screen_pos) {
	vec4 pos = scene_data.reprojection[params.view_index] * vec4(screen_pos.xy * 2.0 - 1.0, screen_pos.z, 1.0);
	return pos.xy / pos.w * 0.5 + 0.5;
}

// Same method as in screen_space_reflection.glsl: of the two neighbors on each
// axis, take the one that continues the surface.
vec3 compute_geometric_normal(ivec2 pixel_pos, float depth_c, vec3 view_c) {
	vec4 h = vec4(
			texelFetch(source_hiz, pixel_pos + ivec2(-1, 0), 0).x,
			texelFetch(source_hiz, pixel_pos + ivec2(-2, 0), 0).x,
			texelFetch(source_hiz, pixel_pos + ivec2(1, 0), 0).x,
			texelFetch(source_hiz, pixel_pos + ivec2(2, 0), 0).x);
	vec4 v = vec4(
			texelFetch(source_hiz, pixel_pos + ivec2(0, -1), 0).x,
			texelFetch(source_hiz, pixel_pos + ivec2(0, -2), 0).x,
			texelFetch(source_hiz, pixel_pos + ivec2(0, 1), 0).x,
			texelFetch(source_hiz, pixel_pos + ivec2(0, 2), 0).x);

	vec2 he = abs((2.0 * h.xz - h.yw) - depth_c);
	vec2 ve = abs((2.0 * v.xz - v.yw) - depth_c);
	int h_sign = he.x < he.y ? -1 : 1;
	int v_sign = ve.x < ve.y ? -1 : 1;

	vec3 view_h = compute_view_pos(vec3((pixel_pos + vec2(h_sign, 0) + 0.5) / scene_data.trace_size, h[1 + h_sign]));
	vec3 view_v = compute_view_pos(vec3((pixel_pos + vec2(0, v_sign) + 0.5) / scene_data.trace_size, v[1 + v_sign]));

	return cross(v_sign * (view_v - view_c), h_sign * (view_h - view_c));
}

// Picks a facet of the surface that the viewer can see.
// "Sampling Visible GGX Normals with Spherical Caps", Dupuy and Benyoub 2023.
vec3 sample_visible_normal(vec3 view_tangent, float alpha, vec2 u) {
	vec3 v = normalize(vec3(view_tangent.xy * alpha, view_tangent.z));
	float phi = 2.0 * M_PI * u.x;
	float z = (1.0 - u.y) * (1.0 + v.z) - v.z;
	float sin_theta = sqrt(clamp(1.0 - z * z, 0.0, 1.0));
	vec3 h = vec3(sin_theta * cos(phi), sin_theta * sin(phi), z) + v;
	return normalize(vec3(h.xy * alpha, max(h.z, 1e-4)));
}

struct ScreenHit {
	float validity; // 0 to 1.
	float distance; // Way along the ray.
	float safe_distance; // Up to here, the screen shows that nothing is in the way.
	bool went_behind; // The ray passed behind something, so what follows is a guess.
	vec2 last_frame_uv;
};

// Walks through the depth pyramid. The walk itself is the one of screen_space_reflection.glsl.
ScreenHit trace_screen(vec3 pos, vec3 ray_dir, vec3 origin) {
	ScreenHit result;
	result.validity = 0.0;
	result.distance = 0.0;
	result.safe_distance = 0.0;
	result.went_behind = false;
	result.last_frame_uv = vec2(0.0);

	vec3 screen_pos = compute_screen_pos(pos);
	vec3 end_pos = pos + ray_dir;
	if (end_pos.z > 0.0) { // Clip to the near plane.
		end_pos -= ray_dir / ray_dir.z * (end_pos.z + 0.00001);
	}

	// Go along depth in steps of 1, so that depths can be compared without a division.
	vec3 screen_ray_dir = compute_screen_pos(end_pos) - screen_pos;
	screen_ray_dir /= max(abs(screen_ray_dir.z), 1e-9);
	bool facing_camera = screen_ray_dir.z >= 0.0;

	vec2 t0 = (vec2(0.0) - screen_pos.xy) / screen_ray_dir.xy;
	vec2 t1 = (vec2(1.0) - screen_pos.xy) / screen_ray_dir.xy;
	vec2 t2 = max(t0, t1);
	float t_max = min(t2.x, t2.y);

	vec2 cell_step = vec2(screen_ray_dir.x < 0.0 ? -1.0 : 1.0, screen_ray_dir.y < 0.0 ? -1.0 : 1.0);

	int level = 0;
	int steps = scene_data.num_steps;

	float t;
	{
		vec2 cell_index = floor(screen_pos.xy * scene_data.trace_size);
		vec2 new_cell_pos = (cell_index + max(cell_step, vec2(0.0))) / scene_data.trace_size + cell_step * 0.000001;
		vec2 pos_t = (new_cell_pos - screen_pos.xy) / screen_ray_dir.xy;
		t = min(pos_t.x, pos_t.y);
	}

	float t_behind = -1.0;

	while (level >= 0 && steps > 0 && t < t_max) {
		vec3 cur = screen_pos + screen_ray_dir * t;
		vec2 cell_count = get_cell_count(level);
		vec2 cell_index = floor(cur.xy * cell_count);
		float cell_depth = texelFetch(source_hiz, ivec2(cell_index), level).x;
		float depth_t = (cell_depth - screen_pos.z) * screen_ray_dir.z;

		vec2 new_cell_pos = (cell_index + max(cell_step, vec2(0.0))) / cell_count + cell_step * 0.000001;
		vec2 pos_t = (new_cell_pos - screen_pos.xy) / screen_ray_dir.xy;
		float edge_t = min(pos_t.x, pos_t.y);

		bool hit = facing_camera ? (t <= depth_t) : (depth_t <= edge_t);
		int mip_offset = hit ? -1 : 1;

		if (level == 0 && hit) {
			if ((linearize_depth(cell_depth) - linearize_depth(cur.z)) > scene_data.depth_tolerance) {
				hit = false;
				mip_offset = 0;
				if (t_behind < 0.0) {
					t_behind = t;
				}
			}
		}

		if (hit) {
			if (!facing_camera) {
				t = max(t, depth_t);
			}
		} else {
			t = edge_t;
		}

		level = min(level + mip_offset, scene_data.mipmaps - 1);
		steps--;
	}

	bool left_screen = t >= t_max;
	t = min(t, t_max);
	vec3 cur = screen_pos + screen_ray_dir * t;
	vec3 cur_pos = compute_view_pos(cur);
	result.distance = length(cur_pos - origin);
	result.went_behind = t_behind >= 0.0;

	if (result.went_behind) {
		result.safe_distance = length(compute_view_pos(screen_pos + screen_ray_dir * t_behind) - origin);
	} else {
		result.safe_distance = result.distance;
	}

	if (left_screen || level >= 0) {
		return result; // Off screen, or out of steps.
	}

	ivec2 hit_pixel = clamp(ivec2(cur.xy * scene_data.trace_size), ivec2(0), scene_data.trace_size - 1);
	float hit_depth = texelFetch(source_hiz, hit_pixel, 0).x;
	if (hit_depth == 0.0) {
		return result; // The sky is no surface.
	}

	float validity = 1.0;

	// A hit on the back of a surface, or right next to the start, is the surface itself.
	vec3 hit_normal = texelFetch(source_normal_roughness, hit_pixel, 0).xyz * 2.0 - 1.0;
	if (dot(ray_dir, hit_normal) >= 0.0) {
		validity = 0.0;
	}

	vec3 surface_pos = compute_view_pos(vec3(cur.xy, hit_depth));
	float confidence = 1.0 - smoothstep(0.0, scene_data.depth_tolerance, length(cur_pos - surface_pos));
	validity *= confidence * confidence;

	vec2 uv = reproject(cur);
	if (any(lessThan(uv, vec2(0.0))) || any(greaterThan(uv, vec2(1.0)))) {
		validity = 0.0; // It wasn't on the screen in the last frame.
	}

#ifndef USE_SDFGI
	// Nothing takes over beyond the screen, so fade out like the ordinary effect.
	{
		vec2 margin = vec2((scene_data.trace_size.x + scene_data.trace_size.y) * 0.05);
		vec2 pixel = uv * scene_data.trace_size;
		vec2 edge = mix(scene_data.trace_size - pixel, pixel, lessThan(pixel, scene_data.trace_size * 0.5));
		validity *= smoothstep(0.0, margin.x * margin.y, edge.x * edge.y);

		float ray_len = length(screen_ray_dir.xy * t);
		validity *= scene_data.curve_fade_in == 0.0 ? 1.0 : pow(clamp(ray_len, 0.0, 1.0), scene_data.curve_fade_in);
		validity *= scene_data.distance_fade == 0.0 ? 1.0 : pow(clamp(1.0 - ray_len, 0.0, 1.0), scene_data.distance_fade);
	}
#endif

	if (validity <= 0.0) {
		// Not a hit after all. The way there was free unless the ray went behind something.
		result.safe_distance = min(result.safe_distance, max(0.0, result.distance - scene_data.depth_tolerance));
	}

	result.validity = validity;
	result.last_frame_uv = uv;
	return result;
}

#ifdef USE_SDFGI

// Voxels are coarse, so a hit in the distance fields lies up to two of them
// beside the real surface. If the screen shows the place, find the exact point.
// Returns how much the color can be trusted, and how far to move along the ray.
float look_up_on_screen(vec3 hit_pos, vec3 ray_dir, float cell, out vec3 color, out float way) {
	const int STEPS = 10;
	const float FROM = -1.0;
	const float TO = 3.0;

	color = vec3(0.0);
	way = 0.0;
	float previous_gap = -1.0;

	for (int i = 0; i <= STEPS; i++) {
		float step_way = mix(FROM, TO, float(i) / float(STEPS)) * cell;
		vec3 pos = hit_pos + ray_dir * step_way;
		if (pos.z >= 0.0) {
			return 0.0;
		}
		vec3 screen_pos = compute_screen_pos(pos);
		if (any(lessThan(screen_pos.xy, vec2(0.0))) || any(greaterThanEqual(screen_pos.xy, vec2(1.0)))) {
			return 0.0;
		}
		float depth = texelFetch(source_hiz, ivec2(screen_pos.xy * scene_data.trace_size), 0).x;
		float gap = depth == 0.0 ? -1000.0 : linearize_depth(depth) - pos.z; // Above 0: the ray is behind the surface.

		if (gap >= 0.0) {
			if (i == 0 || gap > cell * 2.0) {
				return 0.0; // Hidden by something in front.
			}
			// Between this step and the last one the ray went through the surface.
			float back = gap / max(gap - previous_gap, 1e-5);
			way = step_way - back * (TO - FROM) / float(STEPS) * cell;
			screen_pos = compute_screen_pos(hit_pos + ray_dir * way);
			ivec2 pixel = ivec2(screen_pos.xy * scene_data.trace_size);
			if (dot(texelFetch(source_normal_roughness, pixel, 0).xyz * 2.0 - 1.0, ray_dir) >= 0.0) {
				return 0.0; // Seen from the other side.
			}
			vec2 uv = reproject(vec3(screen_pos.xy, texelFetch(source_hiz, pixel, 0).x));
			if (any(lessThan(uv, vec2(0.0))) || any(greaterThan(uv, vec2(1.0)))) {
				return 0.0;
			}
			color = textureLod(source_last_frame, uv, 0.0).rgb;
			return 1.0;
		}
		previous_gap = gap;
	}
	return 0.0;
}

#endif // USE_SDFGI

void main() {
	ivec2 pixel_pos = ivec2(gl_GlobalInvocationID.xy);
	if (any(greaterThanEqual(pixel_pos, scene_data.trace_size))) {
		return;
	}

	vec3 screen_pos = vec3((vec2(pixel_pos) + 0.5) / scene_data.trace_size, texelFetch(source_hiz, pixel_pos, 0).x);
	vec4 normal_roughness = layer_that_reflects(texelFetch(source_normal_roughness, pixel_pos, 0));
	float roughness = decode_roughness(normal_roughness.w);

	if (screen_pos.z == 0.0 || roughness > scene_data.max_roughness) {
		imageStore(output_color, pixel_pos, vec4(0.0));
		imageStore(output_ray, pixel_pos, vec4(0.0));
		return;
	}

	vec3 origin = compute_view_pos(screen_pos);
	vec3 normal = decode_normal(normal_roughness.xyz);
	vec3 geom_normal = normalize(compute_geometric_normal(pixel_pos, screen_pos.z, origin));
	vec3 view_dir = get_view_dir(origin);

	vec3 ray_dir;
	float pdf;
	if (roughness < MIRROR_ROUGHNESS) {
		ray_dir = reflect(view_dir, normal);
		pdf = 1.0;
	} else {
		float alpha = get_alpha(roughness);
		vec3 tangent = normalize(cross(abs(normal.z) < 0.99 ? vec3(0.0, 0.0, 1.0) : vec3(0.0, 1.0, 0.0), normal));
		mat3 tangent_to_view = mat3(tangent, cross(normal, tangent), normal);
		vec3 to_viewer = -view_dir * tangent_to_view;
		to_viewer.z = max(to_viewer.z, 0.001);
		to_viewer = normalize(to_viewer);

		vec2 u = vec2(gradient_noise(vec2(pixel_pos), scene_data.frame), gradient_noise(vec2(pixel_pos.yx) + vec2(47.0, 17.0), scene_data.frame + 13u));
		u.y *= 0.85; // The outermost facets add much noise and little light.

		vec3 facet = sample_visible_normal(to_viewer, alpha, u);
		vec3 dir_tangent = reflect(-to_viewer, facet);
		dir_tangent.z = abs(dir_tangent.z);
		ray_dir = tangent_to_view * dir_tangent;
		pdf = ggx_g1(to_viewer.z, alpha) * ggx_distribution(facet.z, alpha) / (4.0 * to_viewer.z);
	}
	ray_dir = normalize(ray_dir);

	// A bumpy normal can point the ray into the surface. Bounce it off once more.
	if (dot(ray_dir, geom_normal) < 0.0) {
		ray_dir = normalize(reflect(ray_dir, geom_normal));
	}

	// Lift the start a little where the normal leans, to not hit the surface itself.
	vec3 pos = origin + geom_normal * (0.002 * abs(origin.z) + 0.2 * (1.0 - pow(clamp(dot(normal, geom_normal), 0.0, 1.0), 8.0)));

	ScreenHit screen = trace_screen(pos, ray_dir, origin);

	vec4 color = vec4(0.0);
	float hit_distance = 1000.0;

	if (screen.validity > 0.0) {
		color = vec4(textureLod(source_last_frame, screen.last_frame_uv, 0.0).rgb, 1.0) * screen.validity;
		hit_distance = screen.distance;
	}

#ifdef USE_SDFGI
	if (screen.validity < 0.99 || screen.went_behind) {
		vec3 y_scale = vec3(1.0, sdfgi.y_mult, 1.0);
		mat3 view_to_world = mat3(scene_data.view_to_world);

		vec3 world_origin = view_to_world * origin;
		float cell_here = get_cell_size_at(world_origin * y_scale);

		if (cell_here > 0.0) {
			vec3 world_dir = view_to_world * ray_dir;
			vec3 world_normal = view_to_world * geom_normal;

			// Start where the screen's knowledge ends, but never so close that the
			// surface's own voxels are in the way.
			float start = max(screen.safe_distance, cell_here * 0.5);
			float lift = cell_here * 1.5 * clamp(1.0 - dot(world_normal, world_dir) * start / (cell_here * 2.5), 0.0, 1.0);
			vec3 start_pos = world_origin + world_normal * lift + world_dir * start;

			vec3 sdf_dir = world_dir * y_scale;
			float sdf_scale = length(sdf_dir);
			sdf_dir /= sdf_scale;

			float sdf_distance;
			float cell;
			vec3 light;
			bool hit = trace_sdf(start_pos * y_scale, sdf_dir, 10000.0, sdf_distance, cell, light);
			float total = start + sdf_distance / sdf_scale;

			// When the screen found something behind an obstacle, believe it unless
			// the distance fields show that the ray never got there.
			bool use_screen = screen.validity > 0.0 && (!hit || total > screen.distance - cell * 2.0 || !screen.went_behind);

			vec4 far_color = vec4(0.0);
			float far_distance = 1000.0;
			if (hit) {
				far_color = vec4(light, 1.0);
				far_distance = total;

				// The last frame knows this place much better than a voxel does, if it can be seen there.
				vec3 hit_view = transpose(view_to_world) * (start_pos + world_dir * (sdf_distance / sdf_scale));
				vec3 seen_color;
				float seen_way;
				float seen = look_up_on_screen(hit_view, ray_dir, cell, seen_color, seen_way);
				far_color.rgb = mix(far_color.rgb, seen_color, seen);
				far_distance += seen_way * seen;
			} else if (scene_data.sky_mode > 0) {
				far_color = vec4(read_sky(ray_dir, roughness), 1.0);
			}

			if (use_screen) {
				color += far_color * (1.0 - color.a);
				hit_distance = mix(far_distance, hit_distance, screen.validity);
			} else {
				color = far_color;
				hit_distance = far_distance;
			}
		}
	}
#endif

	// Rough surfaces hand over to the ordinary light near the limit.
	color *= 1.0 - smoothstep(scene_data.max_roughness - 0.1, scene_data.max_roughness, roughness);

	color.rgb = min(color.rgb, vec3(1000.0));
	if (any(isnan(color)) || any(isinf(color))) {
		color = vec4(0.0);
	}

	imageStore(output_color, pixel_pos, color);
	imageStore(output_ray, pixel_pos, vec4(ray_dir * min(hit_distance, 1000.0), pdf));
}
