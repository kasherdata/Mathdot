#[compute]

#version 450

#VERSION_DEFINES

// Shadows for all lamps that have no shadow map, at a price that doesn't depend
// on their number. Every pixel picks a lamp by chance, the brighter ones more
// often, and follows the depth buffer toward it. The result is the part of the
// light of all those lamps together that arrives, for each color.

layout(local_size_x = 8, local_size_y = 8, local_size_z = 1) in;

#include "../cluster_data_inc.glsl"
#include "../light_data_inc.glsl"
#include "lamp_shadows_inc.glsl"

layout(set = 0, binding = 1) uniform sampler2D source_depth;
layout(set = 0, binding = 2) uniform sampler2D source_normal_roughness;
layout(rgba16f, set = 0, binding = 3) uniform restrict writeonly image2D output_ratio;

layout(r8, set = 0, binding = 4) uniform restrict writeonly image2D output_tiles;

shared uint shadow_in_tile;

layout(set = 1, binding = 0, std430) restrict readonly buffer OmniLights {
	LightData data[];
}
omni_lights;

layout(set = 1, binding = 1, std430) restrict readonly buffer SpotLights {
	LightData data[];
}
spot_lights;

layout(set = 1, binding = 2, std430) restrict readonly buffer ClusterBuffer {
	uint data[];
}
cluster_buffer;

// Small shadow maps of some of the lamps, for what the camera doesn't see.
layout(set = 1, binding = 3) uniform sampler2D shadow_atlas;

const float PI = 3.14159265359;
const int MAX_RAYS = 4;

// What the flame hangs in must not hide it.
const float LAMP_HOLDER = 0.2;

struct Pick {
	vec3 position;
	float size;
	vec3 light;
	float weight;
	int small_map; // The lamp's number if it has a small shadow map, spots below -1.
};

Pick picks[MAX_RAYS];
float pick_random[MAX_RAYS];
vec3 all_light = vec3(0.0);
float all_weight = 0.0;

// Jimenez, "Next Generation Post Processing in Call of Duty: Advanced Warfare", 2014.
float gradient_noise(vec2 position) {
	return fract(52.9829189 * fract(dot(position, vec2(0.06711056, 0.00583715))));
}

float luminance(vec3 color) {
	return dot(color, vec3(0.2126, 0.7152, 0.0722));
}

float distance_attenuation(float light_distance, float inv_range, float decay) {
	float nd = light_distance * inv_range;
	nd *= nd;
	nd *= nd;
	nd = max(1.0 - nd, 0.0);
	nd *= nd;
	return nd * pow(max(light_distance, 0.0001), -decay);
}

void add_light(LightData light, uint index, bool spot, vec3 position, vec3 normal) {
	if (light.lamp_shadow < 0.5) {
		return; // Has a shadow map, or doesn't want a shadow.
	}

	vec3 to_light = light.position - position;
	float light_distance = length(to_light);
	if (light_distance * light.inv_radius >= 1.0) {
		return;
	}
	to_light /= max(light_distance, 0.0001);

	float attenuation = distance_attenuation(light_distance, light.inv_radius, light.attenuation);
	if (spot) {
		float cos_angle = max(dot(-to_light, light.direction), light.cone_angle);
		float rim = max(1e-4, (1.0 - cos_angle) / (1.0 - light.cone_angle));
		attenuation *= max(1.0 - pow(rim, light.cone_attenuation), 0.0);
	}
	// Slightly wrapped, so that grazing light and shine get a shadow too.
	attenuation *= max(dot(normal, to_light) * 0.95 + 0.05, 0.0);

	vec3 color = max(light.color, vec3(0.0)) * attenuation;
	float weight = luminance(color);
	if (weight <= 0.0) {
		return;
	}

	all_light += color;
	all_weight += weight;

	// One pass over a list of unknown length is enough to pick by weight:
	// Chao, "A general purpose unequal probability sampling plan", 1982.
	float chance = weight / all_weight;
	for (uint i = 0; i < scene.rays; i++) {
		if (pick_random[i] < chance) {
			pick_random[i] /= chance;
			picks[i] = Pick(light.position, max(light.size, scene.lamp_size), color, weight, light.small_shadow > 0.5 ? (spot ? -2 - int(index) : int(index)) : -1);
		} else {
			pick_random[i] = (pick_random[i] - chance) / (1.0 - chance);
		}
	}
}

void gather_lights(ivec2 pixel, vec3 position, vec3 normal) {
	uvec2 cluster_pos = uvec2(pixel) >> scene.cluster_shift;
	uint cluster_offset = (scene.cluster_width * cluster_pos.y + cluster_pos.x) * (scene.max_cluster_element_count_div_32 + 32);
	uint cluster_z = uint(clamp((-position.z / scene.z_far) * 32.0, 0.0, 31.0));

	for (uint type = 0; type < 2; type++) {
		uint offset = cluster_offset + scene.cluster_type_size * type;
		uint range = cluster_buffer.data[offset + scene.max_cluster_element_count_div_32 + cluster_z];
		uint item_min = range & 0xFFFFu;
		uint item_max = range >> 16;
		if (item_max <= item_min) {
			continue;
		}
		for (uint i = item_min / 32; i < (item_max + 31) / 32; i++) {
			uint mask = cluster_buffer.data[offset + i];
			// Only bits that are inside the range at this depth.
			int from = clamp(int(item_min) - int(i * 32), 0, 32);
			int to = clamp(int(item_max) - int(i * 32), 0, 32);
			mask &= bitfieldInsert(uint(0), uint(0xffffffff), from, to - from);
			while (mask != 0) {
				uint bit = findLSB(mask);
				mask &= mask - 1;
				if (type == 0) {
					add_light(omni_lights.data[i * 32 + bit], i * 32 + bit, false, position, normal);
				} else {
					add_light(spot_lights.data[i * 32 + bit], i * 32 + bit, true, position, normal);
				}
			}
		}
	}
}

// How far away something on the screen stands between the two points, or -1 if nothing does.
float follow_ray(vec3 from, vec3 to, vec3 lamp, float jitter) {
	// Stay in front of the camera.
	const float near = 0.05;
	if (scene.orthogonal == 0u && -to.z < near) {
		to = mix(from, to, clamp((-from.z - near) / max(to.z - from.z, 0.0001), 0.0, 1.0));
	}

	vec3 ray = to - from;
	float previous = 0.0;
	for (uint i = 0; i < scene.steps; i++) {
		// Short steps first: that's where shadows are sharp.
		float t = (float(i) + jitter) / float(scene.steps);
		t *= t;
		vec3 position = from + ray * t;
		vec4 clip = scene.projection * vec4(position, 1.0);
		vec2 uv = clip.xy / clip.w * 0.5 + 0.5;
		if (any(lessThan(uv, vec2(0.0))) || any(greaterThanEqual(uv, vec2(1.0)))) {
			return -1.0;
		}

		float depth = textureLod(source_depth, uv, 0.0).r;
		if (depth > 0.0) {
			float behind = -position.z - view_distance(depth);
			float tolerance = size_of_pixel(-position.z) * 1.5 + 0.002;
			// How deep things are can't be seen. Long steps need a little more, and
			// what is seen near the lamp is most likely the lamp itself.
			float thickness = min(scene.thickness, distance(position, lamp) * 0.5) + abs(ray.z) * (t - previous);
			if (behind > tolerance && behind < thickness) {
				return length(ray) * t;
			}
		}
		previous = t;
	}
	return -1.0;
}

// How far from the lamp the light first meets something in this direction, in
// view space. `texel` is the angle between two texels.
float first_in_map(LightData light, bool spot, vec3 direction, float far, out float texel) {
	vec3 position = light.position + direction * far;
	float width = light.atlas_rect.z * float(textureSize(shadow_atlas, 0).x);
	if (spot) {
		vec4 shadow_position = light.shadow_matrix * vec4(position, 1.0);
		vec2 uv = shadow_position.xy / shadow_position.w;
		texel = 2.0 * sqrt(1.0 - light.cone_angle * light.cone_angle) / max(light.cone_angle * width, 1.0);
		if (shadow_position.w <= 0.0 || any(lessThan(uv, vec2(0.0))) || any(greaterThan(uv, vec2(1.0)))) {
			return far;
		}
		float depth = textureLod(shadow_atlas, light.atlas_rect.xy + uv * light.atlas_rect.zw, 0.0).r;
		// Back from the depth of a reversed projection that starts at 2.5 cm.
		const float near = 0.025;
		float range = 1.0 / light.inv_radius;
		float z = near * range / (depth * (range - near) + near);
		return z / max(dot(direction, light.direction), 0.01);
	}

	// Two halves of a sphere side by side.
	texel = 4.0 / max(width, 1.0);
	vec3 way = normalize((light.shadow_matrix * vec4(position, 1.0)).xyz);
	vec2 corner = light.atlas_rect.xy + (way.z >= 0.0 ? light.direction.xy : vec2(0.0));
	vec2 uv = way.xy / (1.0 + abs(way.z)) * 0.5 + 0.5;
	vec2 edge = 0.75 / vec2(textureSize(shadow_atlas, 0)) / light.atlas_rect.zw;
	float depth = textureLod(shadow_atlas, corner + clamp(uv, edge, 1.0 - edge) * light.atlas_rect.zw, 0.0).r;
	return (1.0 - depth) / light.inv_radius;
}

// The same as follow_ray(), but for what the camera doesn't see. `hit` is how
// far away follow_ray() found something, below 0 if it didn't.
float ask_map(Pick pick, vec3 position, vec3 normal, vec2 random, float hit) {
	bool spot = pick.small_map < -1;
	LightData light = spot ? spot_lights.data[-2 - pick.small_map] : omni_lights.data[pick.small_map];

	vec3 way = position - light.position;
	float texel;
	first_in_map(light, spot, normalize(way), length(way), texel);
	float width = length(way) * texel;
	if (hit >= 0.0 && hit < width * 6.0 + 0.1) {
		return 0.0; // Too close for this map, and the depth buffer is good at it.
	}

	// Away from the surface by two texels, to not find the surface itself.
	way += normal * (width * 2.0 + 0.02);
	float far = length(way);
	way /= far;
	float enough = far - (width * 2.0 + 0.02);

	vec3 side = normalize(cross(way, abs(way.y) < 0.9 ? vec3(0.0, 1.0, 0.0) : vec3(1.0, 0.0, 0.0)));
	vec3 up = cross(side, way);
	vec2 disk = vec2(cos(random.x * 2.0 * PI), sin(random.x * 2.0 * PI));
	float holder = max(LAMP_HOLDER, pick.size);

	float first = first_in_map(light, spot, way, far, texel);
	if (hit >= 0.0) {
		// The depth buffer doesn't know how thick things are. So something has to be
		// on this map too, or near it, because the map may be a few frames old.
		if (first > holder && first < enough) {
			return 0.0;
		}
		for (int i = 0; i < 4; i++) {
			disk = vec2(-disk.y, disk.x);
			first = first_in_map(light, spot, normalize(way + (side * disk.x + up * disk.y) * texel * (1.0 + float(i))), far, texel);
			if (first > holder && first < enough) {
				return 0.0;
			}
		}
		return 1.0;
	}

	// The farther away what is in the way, the softer the shadow.
	float soft = first > holder && first < far ? pick.size * (far - first) / (first * far) : 0.0;
	soft = max(soft, texel) * sqrt(random.y);
	first = first_in_map(light, spot, normalize(way + (side * disk.x + up * disk.y) * soft), far, texel);
	return first > holder && first < enough ? 0.0 : 1.0;
}

void trace(ivec2 pixel) {
	if (any(greaterThanEqual(pixel, scene.screen_size))) {
		return;
	}

	ivec2 full = full_pixel(pixel);
	float depth = texelFetch(source_depth, full, 0).r;
	if (depth <= 0.0) {
		imageStore(output_ratio, pixel, vec4(1.0, 1.0, 1.0, 0.0));
		return;
	}

	vec2 uv = full_uv(full);
	vec3 position = view_position(uv, depth);
	vec3 normal = decode_normal(texelFetch(source_normal_roughness, full, 0));

	vec2 noise_position = vec2(pixel) + 5.588238 * float(scene.frame % 64u);
	for (uint i = 0; i < scene.rays; i++) {
		pick_random[i] = fract(gradient_noise(noise_position) + float(i) / float(scene.rays)) * 0.9999;
	}

	gather_lights(full, position, normal);
	if (all_weight <= 0.0) {
		imageStore(output_ratio, pixel, vec4(1.0, 1.0, 1.0, 1.0));
		return;
	}

	vec3 origin = position + normal * (size_of_pixel(-position.z) * 1.5 + 0.002);

	vec3 blocked = vec3(0.0);
	for (uint i = 0; i < scene.rays; i++) {
		vec2 shift = vec2(47.0, 17.0) * float(i + 1u);
		float angle = 2.0 * PI * gradient_noise(noise_position + shift);
		float radius = sqrt(gradient_noise(noise_position + shift.yx + 31.0));
		float jitter = gradient_noise(noise_position + shift * 2.0 + 71.0);

		// A point on the flame as seen from here.
		vec3 to_light = picks[i].position - origin;
		float light_distance = length(to_light);
		vec3 forward = to_light / max(light_distance, 0.0001);
		vec3 side = normalize(cross(forward, abs(forward.y) < 0.9 ? vec3(0.0, 1.0, 0.0) : vec3(1.0, 0.0, 0.0)));
		vec3 up = cross(side, forward);
		vec3 target = picks[i].position + (side * cos(angle) + up * sin(angle)) * radius * picks[i].size;
		float stop = max(1.0 - max(LAMP_HOLDER, picks[i].size) / max(light_distance, 0.0001), 0.0);

		float hit = follow_ray(origin, mix(origin, target, stop), picks[i].position, jitter);
		float seen = hit < 0.0 ? 1.0 : 0.0;
		if (picks[i].small_map != -1) {
			seen = ask_map(picks[i], position, normal, vec2(fract(angle / (2.0 * PI) + jitter), radius * radius), hit);
		}
		blocked += picks[i].light / picks[i].weight * (1.0 - seen);
	}
	blocked /= float(scene.rays);

	// Of all the light, not of the light of the picked lamp. Counting what is
	// blocked leaves no noise where nothing is in the way. One sample can come
	// out below 0; only the average means something.
	vec3 ratio = 1.0 - blocked * all_weight / max(all_light, vec3(0.00001) * all_weight);
	imageStore(output_ratio, pixel, vec4(max(ratio, vec3(-8.0)), 1.0));
	if (any(greaterThan(blocked, vec3(0.0)))) {
		atomicOr(shadow_in_tile, 1u);
	}
}

void main() {
	if (gl_LocalInvocationIndex == 0) {
		shadow_in_tile = 0u;
	}
	memoryBarrierShared();
	barrier();
	trace(ivec2(gl_GlobalInvocationID.xy));
	memoryBarrierShared();
	barrier();
	if (gl_LocalInvocationIndex == 0) {
		imageStore(output_tiles, ivec2(gl_WorkGroupID.xy), vec4(float(shadow_in_tile)));
	}
}
