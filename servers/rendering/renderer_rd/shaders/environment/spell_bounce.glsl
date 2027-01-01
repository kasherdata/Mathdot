#[compute]

#version 450

#VERSION_DEFINES

// The bounced light of spells: of lights that move fast, and only live for a moment.
//
// Other bounced light here is an average over many frames. That keeps it quiet, but it comes late and leaves a trail behind a
// light that flies. So these lights don't take part in it. Instead, everything about them is worked out anew in each frame,
// without any chance and without any memory:
//
// 1. MODE_SEND. The light sends rays in fixed, even directions through SDFGI's distance fields. Where a ray ends, it
//    lights a round patch of the surface. The patch has the size of the piece of sky that the ray stands for.
// 2. MODE_SEE. Each patch looks around with 256 rays and keeps how far it can see, like the shadow map of a small lamp.
// 3. MODE_EXCHANGE. Patches light each other, a few times over. That is all the light from the second bounce on.
// 4. MODE_GATHER. Every fourth pixel in both directions adds up what it gets from the patches that see it.
// 5. MODE_APPLY. Every pixel takes that from the neighbors on the same surface and turns it to its own normal.
//
// The same scene always gives the same light. That's why nothing trails or flickers.
//
// Sources: see "Spell bounce" in mathdot/SOURCES.md.

#ifdef MODE_COLORS
layout(local_size_x = 64, local_size_y = 1, local_size_z = 1) in;
#elif defined(MODE_SEND) || defined(MODE_EXCHANGE)
layout(local_size_x = 32, local_size_y = 1, local_size_z = 1) in;
#else
layout(local_size_x = 8, local_size_y = 8, local_size_z = 1) in;
#endif

#define MAX_LIGHTS 8
#define MAX_CASCADES 8

const float PI = 3.14159265f;

#ifdef MODE_COLORS

// SDFGI keeps the colors of its voxels in a list. The rays need to look them up by place.

layout(set = 0, binding = 0, std430) restrict readonly buffer DispatchData {
	uint x;
	uint y;
	uint z;
	uint total_count;
}
dispatch_data;

struct ProcessVoxel {
	uint position;
	uint albedo;
	uint light;
	uint light_aniso;
};

layout(set = 0, binding = 1, std430) restrict readonly buffer ProcessVoxels {
	ProcessVoxel data[];
}
process_voxels;

layout(r16ui, set = 0, binding = 2) uniform restrict writeonly uimage3D out_colors;

void main() {
	uint index = gl_GlobalInvocationID.x;
	if (index >= dispatch_data.total_count) {
		return;
	}
	uint packed_position = process_voxels.data[index].position;
	ivec3 voxel = ivec3((uvec3(packed_position) >> uvec3(0, 7, 14)) & uvec3(0x7F));
	// The highest bit tells a black voxel from an empty one.
	imageStore(out_colors, voxel, uvec4((process_voxels.data[index].albedo & 0x7FFFu) | 0x8000u));
}

#else

const int TILE = 16; // Each patch looks around with TILE x TILE rays.
const int TILES_IN_ROW = 32;

struct Light {
	vec3 position; // In the world, but relative to the camera, like all positions here.
	float range;
	vec3 color;
	float decay;
	vec3 direction;
	float cos_cone; // -2 for a light that shines everywhere.
	float cone_decay;
	uint ray_count;
	uint first_patch;
	uint pad;
};

layout(set = 0, binding = 0, std140) uniform SceneData {
	mat4 inv_projection;
	mat4 cam_transform; // Rotation only.

	ivec2 screen_size;
	ivec2 size; // Of the picture with the gathered light.

	uint scale;
	uint light_count;
	uint max_patches; // For each light.
	float cell; // The size of SDFGI's smallest cells.

	Light lights[MAX_LIGHTS];
}
scene;

struct Patch {
	vec3 position;
	float area;
	vec3 normal;
	float cell;
	vec3 albedo;
	float pad;
	vec3 first_light; // What the patch sends on of the light that comes straight from the spell.
	float pad2;
};

layout(set = 0, binding = 1, std430) restrict buffer Patches {
	Patch data[]; // One for each ray. Those that hit nothing have no area.
}
patches;

// The light that each patch gives off. Two lists that swap their roles in each round of MODE_EXCHANGE.
layout(set = 0, binding = 2, std430) restrict buffer PatchLight {
	vec4 data[];
}
patch_light;

layout(set = 0, binding = 3) uniform sampler linear_sampler;

layout(push_constant, std430) uniform Params {
	uint light;
	uint read_offset;
	uint write_offset;
	uint pad;
}
params;

#if defined(MODE_SEND) || defined(MODE_SEE) || defined(MODE_GATHER) || defined(MODE_APPLY)
#define USE_VOXELS

layout(set = 2, binding = 0) uniform texture3D sdf_cascades[MAX_CASCADES];
#ifdef MODE_SEND
layout(set = 2, binding = 1) uniform utexture3D color_cascades[MAX_CASCADES];
#endif

struct ProbeCascadeData {
	vec3 position;
	float to_probe;
	ivec3 probe_world_offset;
	float to_cell;
	vec3 pad;
	float exposure_normalization;
};

layout(set = 2, binding = 2, std140) uniform SDFGI {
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

	ProbeCascadeData cascades[MAX_CASCADES];
}
sdfgi;

// Neighboring rays can end in different cascades. Reading them by constant numbers works with every driver.
float read_sdf(uint c, vec3 uvw) {
	switch (c) {
		case 0u:
			return textureLod(sampler3D(sdf_cascades[0], linear_sampler), uvw, 0.0).r;
		case 1u:
			return textureLod(sampler3D(sdf_cascades[1], linear_sampler), uvw, 0.0).r;
		case 2u:
			return textureLod(sampler3D(sdf_cascades[2], linear_sampler), uvw, 0.0).r;
		case 3u:
			return textureLod(sampler3D(sdf_cascades[3], linear_sampler), uvw, 0.0).r;
		case 4u:
			return textureLod(sampler3D(sdf_cascades[4], linear_sampler), uvw, 0.0).r;
		case 5u:
			return textureLod(sampler3D(sdf_cascades[5], linear_sampler), uvw, 0.0).r;
		case 6u:
			return textureLod(sampler3D(sdf_cascades[6], linear_sampler), uvw, 0.0).r;
		default:
			return textureLod(sampler3D(sdf_cascades[7], linear_sampler), uvw, 0.0).r;
	}
}

vec3 slope_at(uint c, vec3 uvw) {
	vec2 e = vec2(0.5 / sdfgi.grid_size.x, 0.0);
	return vec3(
			read_sdf(c, uvw + e.xyy) - read_sdf(c, uvw - e.xyy),
			read_sdf(c, uvw + e.yxy) - read_sdf(c, uvw - e.yxy),
			read_sdf(c, uvw + e.yyx) - read_sdf(c, uvw - e.yyx));
}

#ifdef MODE_SEND

uint read_color(uint c, ivec3 voxel) {
	if (any(lessThan(voxel, ivec3(0))) || any(greaterThanEqual(voxel, ivec3(sdfgi.grid_size)))) {
		return 0u;
	}
	switch (c) {
		case 0u:
			return texelFetch(usampler3D(color_cascades[0], linear_sampler), voxel, 0).r;
		case 1u:
			return texelFetch(usampler3D(color_cascades[1], linear_sampler), voxel, 0).r;
		case 2u:
			return texelFetch(usampler3D(color_cascades[2], linear_sampler), voxel, 0).r;
		case 3u:
			return texelFetch(usampler3D(color_cascades[3], linear_sampler), voxel, 0).r;
		case 4u:
			return texelFetch(usampler3D(color_cascades[4], linear_sampler), voxel, 0).r;
		case 5u:
			return texelFetch(usampler3D(color_cascades[5], linear_sampler), voxel, 0).r;
		case 6u:
			return texelFetch(usampler3D(color_cascades[6], linear_sampler), voxel, 0).r;
		default:
			return texelFetch(usampler3D(color_cascades[7], linear_sampler), voxel, 0).r;
	}
}

#endif // MODE_SEND

// Follows the distance fields. `origin` and `dir` are in SDFGI's space with its squeezed height. Returns the cascade of the hit, or -1.
int trace_voxels(vec3 origin, vec3 dir, float leave, float max_distance, float surface, out float hit_distance, out vec3 hit_uvw) {
	vec3 inv_dir = 1.0 / mix(dir, vec3(1e-6), lessThan(abs(dir), vec3(1e-6)));
	float t = 0.0;
	bool first = true;
	hit_uvw = vec3(0.0);

	for (uint c = 0u; c < sdfgi.max_cascades; c++) {
		float to_cell = sdfgi.cascades[c].to_cell;
		vec3 pos = (origin + dir * t - sdfgi.cascades[c].position) * to_cell;
		if (any(lessThan(pos, vec3(1.0))) || any(greaterThanEqual(pos, sdfgi.grid_size - 1.0))) {
			continue;
		}
		vec3 t0 = (vec3(1.0) - pos) * inv_dir;
		vec3 t1 = (sdfgi.grid_size - 1.0 - pos) * inv_dir;
		vec3 tm = max(t0, t1);
		float end = min(min(tm.x, min(tm.y, tm.z)), (max_distance - t) * to_cell);

		float advance = 0.0;
		float ignore = first ? leave : 0.0; // The surface that the ray comes from fills voxels too.
		first = false;
		for (int i = 0; i < 64 && advance < end; i++) {
			vec3 uvw = (pos + dir * advance) / sdfgi.grid_size;
			float d = textureLod(sampler3D(sdf_cascades[c], linear_sampler), uvw, 0.0).r * 255.0 - 1.0;
			d -= surface;
			if (d < 0.02) {
				if (advance >= ignore) {
					hit_distance = t + advance / to_cell;
					hit_uvw = uvw;
					return int(c);
				}
				d = 0.5;
			}
			advance += max(d, surface < 0.0 ? 0.25 : 0.05);
		}
		t += min(advance, end) / to_cell;
		if (t >= max_distance) {
			break;
		}
	}
	hit_distance = max_distance;
	return -1;
}

#endif // USE_VOXELS

// Two directions along a surface.
void make_frame(vec3 n, out vec3 x, out vec3 y) {
	float s = n.z >= 0.0 ? 1.0 : -1.0;
	float a = -1.0 / (s + n.z);
	float b = n.x * n.y * a;
	x = vec3(1.0 + s * n.x * n.x * a, s * b, -s * n.x);
	y = vec3(b, s + n.y * n.y * a, -n.y);
}

#ifdef MODE_SEND

void main() {
	Light light = scene.lights[params.light];
	uint ray = gl_GlobalInvocationID.x;
	if (ray >= light.ray_count) {
		return;
	}
	uint index = light.first_patch + ray;
	patches.data[index].area = 0.0;
	patch_light.data[index] = vec4(0.0);

	// Even directions, from a spiral with the golden angle. They don't turn with the camera or the light, so the patches glide along
	// the walls when the light moves.
	float bottom = light.cos_cone > -1.5 ? light.cos_cone : -1.0;
	float z = 1.0 - (float(ray) + 0.5) / float(light.ray_count) * (1.0 - bottom);
	float phi = float(ray) * 2.39996322972865;
	vec3 dir = vec3(sqrt(max(0.0, 1.0 - z * z)) * vec2(cos(phi), sin(phi)), z);
	float solid_angle = 2.0 * PI * (1.0 - bottom) / float(light.ray_count);
	if (light.cos_cone > -1.5) {
		vec3 x, y;
		make_frame(light.direction, x, y);
		dir = x * dir.x + y * dir.y + light.direction * dir.z;
	}

	vec3 squeeze = vec3(1.0, sdfgi.y_mult, 1.0);
	vec3 origin = light.position * squeeze;
	// A spell that hits a wall ends inside the wall's voxels. Start in front of them. Walls are hollow here, so the nearest way out can
	// lead into the wall. Go to the side with more room.
	for (uint c = 0u; c < sdfgi.max_cascades; c++) {
		vec3 p = (origin - sdfgi.cascades[c].position) * sdfgi.cascades[c].to_cell;
		if (all(greaterThan(p, vec3(4.0))) && all(lessThan(p, sdfgi.grid_size - 4.0))) {
			vec3 slope = slope_at(c, p / sdfgi.grid_size);
			if (read_sdf(c, p / sdfgi.grid_size) * 255.0 - 1.0 < 0.3 && dot(slope, slope) > 1e-10) {
				vec3 out_of_it = normalize(slope);
				if (read_sdf(c, (p - out_of_it * 3.0) / sdfgi.grid_size) > read_sdf(c, (p + out_of_it * 3.0) / sdfgi.grid_size) + 0.5 / 255.0) {
					out_of_it = -out_of_it;
				}
				for (int i = 0; i < 6; i++) {
					p += out_of_it * 0.5;
					if (read_sdf(c, p / sdfgi.grid_size) * 255.0 - 1.0 > 0.3) {
						break;
					}
				}
				origin = p / sdfgi.cascades[c].to_cell + sdfgi.cascades[c].position;
			}
			break;
		}
	}

	vec3 stretched = dir * squeeze;
	float stretch = length(stretched);
	float hit_distance;
	vec3 uvw;
	int hit = trace_voxels(origin, stretched / stretch, 0.0, light.range * stretch, 0.0, hit_distance, uvw);
	if (hit < 0) {
		return;
	}
	uint c = uint(hit);
	float cell = 1.0 / sdfgi.cascades[c].to_cell;
	vec3 slope = slope_at(c, uvw);
	vec3 squeezed_normal = dot(slope, slope) > 1e-10 ? normalize(slope) : -stretched / stretch;
	if (dot(squeezed_normal, stretched) > 0.0) {
		squeezed_normal = -squeezed_normal;
	}
	vec3 normal = normalize(squeezed_normal * squeeze);

	// The ray stops one cell in front of the middle of the voxel. That is where its color is, and where the surface most likely is too.
	vec3 inside = uvw * sdfgi.grid_size - squeezed_normal;
	ivec3 voxel = ivec3(floor(inside));
	uint color = read_color(c, voxel);
	if (color == 0u) {
		float nearest = 1e10;
		for (int i = 0; i < 27; i++) {
			ivec3 o = ivec3(i % 3, (i / 3) % 3, i / 9) - 1;
			vec3 away = vec3(voxel + o) + 0.5 - inside;
			float d = dot(away, away);
			if (d < nearest) {
				uint other = read_color(c, voxel + o);
				if (other != 0u) {
					color = other;
					nearest = d;
				}
			}
		}
	}
	if (color == 0u) {
		color = (8u << 10) | (8u << 5) | 8u; // Nothing is known about this place. A quarter of the light is a fair guess.
	}
	vec3 albedo = vec3((uvec3(color) >> uvec3(10, 5, 0)) & uvec3(0x1F)) / 31.0;
	albedo = mix(min(albedo + 0.5 / 31.0, vec3(1.0)), vec3(0.0), equal(albedo, vec3(0.0))); // They were rounded down.

	vec3 position = (inside / sdfgi.cascades[c].to_cell + sdfgi.cascades[c].position) / squeeze;
	float facing = max(dot(-dir, normal), 0.05);
	float far = max(distance(position, light.position), cell * 0.5);

	float falloff = far / light.range;
	falloff *= falloff;
	falloff = max(1.0 - falloff * falloff, 0.0);
	falloff *= falloff * pow(far, -light.decay);
	if (light.cos_cone > -1.5) {
		float rim = max(0.0001, (1.0 - dot(dir, light.direction)) / (1.0 - light.cos_cone));
		falloff *= 1.0 - pow(rim, light.cone_decay);
	}
	vec3 sent = light.color * albedo * falloff * facing;
	if (max(sent.r, max(sent.g, sent.b)) <= 0.0) {
		return;
	}

	patches.data[index].position = position;
	patches.data[index].area = far * far * solid_angle / facing;
	patches.data[index].normal = normal;
	patches.data[index].cell = cell;
	patches.data[index].albedo = albedo;
	patches.data[index].first_light = sent;
	patch_light.data[index] = vec4(sent, 0.0);
}

#endif // MODE_SEND

#ifdef MODE_SEE

layout(r16f, set = 1, binding = 0) uniform restrict writeonly image2D out_views;

void main() {
	ivec2 pos = ivec2(gl_GlobalInvocationID.xy);
	ivec2 tile = pos / TILE;
	uint index = uint(tile.y * TILES_IN_ROW + tile.x);
	uint light = index / scene.max_patches;
	if (light >= scene.light_count || index - light * scene.max_patches >= scene.lights[light].ray_count) {
		return;
	}
	Patch from = patches.data[index];
	if (from.area == 0.0) {
		return;
	}

	vec2 f = (vec2(pos - tile * TILE) + 0.5) / float(TILE) * 2.0 - 1.0;
	vec3 local = vec3((f.x + f.y) * 0.5, (f.x - f.y) * 0.5, 0.0);
	local.z = max(1.0 - abs(local.x) - abs(local.y), 0.02);
	vec3 x, y;
	make_frame(from.normal, x, y);
	vec3 dir = normalize(x * local.x + y * local.y + from.normal * local.z);

	vec3 squeeze = vec3(1.0, sdfgi.y_mult, 1.0);
	vec3 stretched = dir * squeeze;
	float stretch = length(stretched);
	float hit_distance;
	vec3 uvw;
	vec3 start = from.position + from.normal * from.cell * 1.5;
	trace_voxels(start * squeeze, stretched / stretch, 1.0, 40.0, -0.35, hit_distance, uvw);
	imageStore(out_views, pos, vec4(hit_distance / stretch));
}

#endif // MODE_SEE

#if defined(MODE_EXCHANGE) || defined(MODE_GATHER) || defined(MODE_APPLY)

layout(set = 1, binding = 0) uniform texture2D views;

// The size of SDFGI's cells at a place. They get coarser with the distance from the camera.
float cell_at(vec3 position) {
	vec3 d = abs(position);
	return max(scene.cell, max(d.x, max(d.y, d.z)) * (2.0 / 110.0));
}

// How many cells in front of a surface its light is looked for, because what the rays hit are the voxels, which stand out from it.
// The view rays of a patch are about 0.12 radians apart, so the distance counts as well.
const float LIFT = 2.5;
const float LIFT_FAR = 0.06;

// Where in the list the light of the places without patches is kept.
uint rest_index(uint light) {
	return uint(patch_light.data.length()) - uint(MAX_LIGHTS) + light;
}

// How much of its surroundings a place sees that has no patches, although it isn't open sky. `closed` is the part of the spell's rays
// that hit something. Places that see few patches are probably in another room, and don't get much of this.
float hidden_share(float share, float closed) {
	float gap = max(closed - share, 0.0);
	gap *= gap / (gap + 0.2); // Small gaps are only noise.
	float here = share * share / (share + 0.3);
	return 1.3 * here * gap / (here + gap + 1e-6);
}

// Patches are only as exact as the voxels. One that belongs to a flat wall can stand out a little and shine along that wall, and right
// next to a spell that is very bright. So patch and place have to be half a cell in front of each other, and count fully from
// one and a half on. `heights` are both distances from the other one's plane.
float clearly_apart(vec2 heights, float cell) {
	vec2 apart = clamp(heights / cell - 0.5, vec2(0.0), vec2(1.0));
	return apart.x * apart.y;
}

// How much of the patch's light gets to this place? `to_place` starts at the patch, and should end LIFT cells in front of the surface there.
float patch_sees(uint index, vec3 normal, float cell, vec3 to_place) {
	vec3 start = to_place - normal * cell * 1.5;
	float far = length(start);
	vec3 x, y;
	make_frame(normal, x, y);
	vec3 local = vec3(dot(start, x), dot(start, y), max(dot(start, normal), 0.0));
	local /= abs(local.x) + abs(local.y) + local.z + 1e-6;
	vec2 at = clamp((vec2(local.x + local.y, local.x - local.y) * 0.5 + 0.5) * float(TILE), vec2(0.5), vec2(float(TILE) - 0.5));
	vec2 corner = vec2(int(index) % TILES_IN_ROW, int(index) / TILES_IN_ROW) * float(TILE);
	vec2 texel = 1.0 / vec2(textureSize(sampler2D(views, linear_sampler), 0));
	vec2 base = floor(at - 0.5);
	vec4 seen = textureGather(sampler2D(views, linear_sampler), (corner + base + 1.0) * texel); // (0,1) (1,1) (1,0) (0,0)
	vec2 w = at - 0.5 - base;
	// The rays are far apart, and what they hit is as coarse as the voxels. So shadows begin softly.
	float soft = cell + far * 0.18;
	vec4 open = clamp((seen + cell + soft - far) / soft, 0.0, 1.0);
	// On open floors and walls, all this still loses a tenth of the light, measured against a path tracer.
	return 1.1 * mix(mix(open.w, open.z, w.x), mix(open.x, open.y, w.x), w.y);
}

#endif

#ifdef MODE_EXCHANGE

void main() {
	uint slot = gl_GlobalInvocationID.x;
	uint count = scene.lights[params.light].ray_count;
	if (slot >= count) {
		return;
	}
	uint first = scene.lights[params.light].first_patch;
	Patch to = patches.data[first + slot];
	vec3 sum = vec3(0.0);
	float share = 0.0;
	vec3 passed_on = vec3(0.0);
	float found = 0.0;
	for (uint i = 0u; i < count; i++) {
		Patch from = patches.data[first + i];
		if (from.area == 0.0) {
			continue;
		}
		vec3 sent = patch_light.data[params.read_offset + first + i].rgb;
		passed_on += sent - from.first_light;
		found += 1.0;

		vec3 d = to.position - from.position;
		float d2 = max(dot(d, d), 1e-6);
		float leaving = dot(from.normal, d);
		float arriving = dot(to.normal, -d);
		float apart = clearly_apart(vec2(leaving, arriving), from.cell);
		if (apart <= 0.0) {
			continue;
		}
		float part = apart * leaving * arriving / d2 * from.area / (PI * d2 + from.area);
		float lift = to.cell * LIFT + sqrt(d2) * LIFT_FAR;
		part *= patch_sees(first + i, from.normal, from.cell, d + to.normal * lift);
		part *= min(patch_sees(first + slot, to.normal, to.cell, from.normal * lift - d), 1.0);
		sum += sent * part;
		share += part;
	}
	// What the spell can't see, like the back of a pillar, has no patches. It only passes light on, about as much as the patches do.
	vec3 rest = passed_on / max(found, 1.0);
	float closed = found / float(count);
	if (slot == 0u) {
		patch_light.data[rest_index(params.light)] = vec4(rest, closed);
	}
	if (to.area == 0.0) {
		patch_light.data[params.write_offset + first + slot] = vec4(0.0);
		return;
	}
	// Round patches can't cover a room without gaps or overlaps. Never count more than all there is to see.
	sum /= max(share, 1.0);
	sum += rest * hidden_share(share, closed);
	patch_light.data[params.write_offset + first + slot] = vec4(to.first_light + to.albedo * sum, 0.0);
}

#endif // MODE_EXCHANGE

#if defined(MODE_GATHER) || defined(MODE_APPLY)

layout(set = 1, binding = 1) uniform texture2D depth_buffer;
layout(set = 1, binding = 2) uniform texture2D normal_roughness_buffer;

float luminance(vec3 c) {
	return dot(c, vec3(0.2126, 0.7152, 0.0722));
}

float decode_roughness(float stored) {
	return (stored > 0.5 ? 1.0 - stored : stored) / (127.0 / 255.0);
}

vec3 view_position(vec2 uv, float depth) {
	vec4 p = scene.inv_projection * vec4(uv * 2.0 - 1.0, depth, 1.0);
	return p.xyz / p.w;
}

ivec2 full_pixel(ivec2 pos) {
	return min(pos * int(scene.scale) + ivec2(scene.scale >> 1), scene.screen_size - 1);
}

// How far a place can see, in NEAR_VIEW x NEAR_VIEW directions, up to NEAR_FAR meters. The patches look from afar, so next to a wall
// they can't tell on which side of it a place is. The place itself can.
const int NEAR_VIEW = 4;
const float NEAR_FAR = 2.0;
float near_view[NEAR_VIEW * NEAR_VIEW];

// The edge of a wall lies in the voxels of the wall next to it, which then seems to hide itself. Light is looked for a few
// centimeters further out. Returns by how much to move.
vec3 out_of_corner(vec3 position, vec3 normal, float cell) {
	vec3 squeeze = vec3(1.0, sdfgi.y_mult, 1.0);
	vec3 start = (position + normal * cell * 2.0) * squeeze;
	for (uint c = 0u; c < sdfgi.max_cascades; c++) {
		vec3 p = (start - sdfgi.cascades[c].position) * sdfgi.cascades[c].to_cell;
		if (all(greaterThan(p, vec3(3.0))) && all(lessThan(p, sdfgi.grid_size - 3.0))) {
			float d = read_sdf(c, p / sdfgi.grid_size) * 255.0 - 1.0;
			if (d >= 0.5) {
				break;
			}
			vec3 slope = slope_at(c, p / sdfgi.grid_size) * squeeze;
			slope -= normal * dot(normal, slope);
			float steep = dot(slope, slope);
			if (steep < 1e-9) {
				break;
			}
			slope *= inversesqrt(steep);
			// Walls are hollow, and the nearest way out can lead into the wall. Go to the side with more room.
			if (read_sdf(c, (p - slope * squeeze * 3.0) / sdfgi.grid_size) > read_sdf(c, (p + slope * squeeze * 3.0) / sdfgi.grid_size) + 0.5 / 255.0) {
				slope = -slope;
			}
			return slope * (1.0 - d) / sdfgi.cascades[c].to_cell;
		}
	}
	return vec3(0.0);
}

void look_around(vec3 position, vec3 normal, float cell) {
	vec3 x, y;
	make_frame(normal, x, y);
	vec3 squeeze = vec3(1.0, sdfgi.y_mult, 1.0);
	vec3 start = (position + normal * cell * 1.5) * squeeze;
	for (int i = 0; i < NEAR_VIEW * NEAR_VIEW; i++) {
		vec2 f = (vec2(i % NEAR_VIEW, i / NEAR_VIEW) + 0.5) / float(NEAR_VIEW) * 2.0 - 1.0;
		vec3 local = vec3((f.x + f.y) * 0.5, (f.x - f.y) * 0.5, 0.0);
		local.z = 1.0 - abs(local.x) - abs(local.y);
		vec3 stretched = normalize(x * local.x + y * local.y + normal * local.z) * squeeze;
		float stretch = length(stretched);
		float hit_distance;
		vec3 uvw;
		near_view[i] = trace_voxels(start, stretched / stretch, 1.0, NEAR_FAR * stretch, -0.35, hit_distance, uvw) < 0 ? 1e4 : hit_distance / stretch;
	}
}

// Is the way from the place to a patch free, as far as `near_view` can tell? `local` is the direction, as in `make_frame()`.
float near_open(vec3 local, float far, float cell) {
	local.z = max(local.z, 0.0);
	local /= abs(local.x) + abs(local.y) + local.z + 1e-6;
	vec2 at = clamp((vec2(local.x + local.y, local.x - local.y) * 0.5 + 0.5) * float(NEAR_VIEW) - 0.5, vec2(0.0), vec2(float(NEAR_VIEW) - 1.0));
	ivec2 a = min(ivec2(at), ivec2(NEAR_VIEW - 2));
	vec2 w = at - vec2(a);
	int i = a.y * NEAR_VIEW + a.x;
	// The directions are far apart, so only what is at least four times as far as the obstacle counts as hidden.
	vec4 open = clamp((vec4(near_view[i], near_view[i + 1], near_view[i + NEAR_VIEW], near_view[i + NEAR_VIEW + 1]) * 4.0 + cell * 2.0) / far * 2.0 - 1.0, 0.0, 1.0);
	return mix(mix(open.x, open.y, w.x), mix(open.z, open.w, w.x), w.y);
}

// Adds up the light of the patches at a place, or of every `stride`-th one.
// `light` is the light on a surface with this normal, `change` is how it changes with the normal, `shine` is what comes from around `mirrored`.
void gather(vec3 position, vec3 normal, vec3 mirrored, float roughness, uint stride, uint offset, out vec3 light, out vec3 change, out vec3 shine) {
	light = vec3(0.0);
	change = vec3(0.0);
	shine = vec3(0.0);
	float alpha = roughness * roughness;
	float sharp = min(2.0 / max(alpha * alpha, 1e-4), 16.0); // There are too few patches for a clear mirror image.
	float lobe = sharp / (2.0 * PI * (1.0 - exp(-2.0 * sharp)));

	float cell_here = cell_at(position);
	float lift = cell_here * LIFT;
	position += out_of_corner(position, normal, cell_here);
	vec3 x, y;
	make_frame(normal, x, y);
	look_around(position, normal, cell_here);

	for (uint l = 0u; l < scene.light_count; l++) {
		uint first = scene.lights[l].first_patch;
		uint last = first + scene.lights[l].ray_count;
		float share = 0.0;
		for (uint i = first + offset; i < last; i += stride) {
			vec3 d = position - patches.data[i].position;
			float d2 = max(dot(d, d), 1e-6);
			vec3 dir = d * inversesqrt(d2);
			vec3 from_normal = patches.data[i].normal;
			float leaving = dot(from_normal, dir);
			float arriving = dot(normal, -dir);
			float cell = patches.data[i].cell;
			float apart = clearly_apart(vec2(leaving, arriving) * sqrt(d2), cell);
			if (apart <= 0.0) {
				continue;
			}
			float area = patches.data[i].area;
			float part = apart * leaving * area / (PI * d2 + area);
			part *= patch_sees(i, from_normal, cell, d + normal * (lift + sqrt(d2) * LIFT_FAR));
			// In a corner, the other wall seems to hide itself from a place right next to it.
			float beside = clamp(2.5 - leaving * sqrt(d2) / cell_here, 0.0, 1.0);
			part *= max(near_open(-vec3(dot(dir, x), dot(dir, y), dot(dir, normal)), sqrt(d2), cell_here), beside);
			vec3 sent = patch_light.data[params.read_offset + i].rgb * part;
			light += sent * arriving;
			share += part * arriving;
			change += (-dir - normal * arriving) * luminance(sent);
			shine += sent * PI * lobe * exp(sharp * (dot(-dir, mirrored) - 1.0));
		}
		vec4 rest = patch_light.data[rest_index(l)];
		vec3 more = rest.rgb * hidden_share(share * float(stride), rest.a) / float(stride);
		light += more;
		shine += more;
	}
	float scale = float(stride);
	light *= scale;
	change *= scale;
	shine *= scale;
}

#endif

#ifdef MODE_GATHER

layout(rgba16f, set = 1, binding = 3) uniform restrict writeonly image2D out_light;
layout(rgba16f, set = 1, binding = 4) uniform restrict writeonly image2D out_change;
layout(rgba16f, set = 1, binding = 5) uniform restrict writeonly image2D out_shine;

void main() {
	ivec2 pos = ivec2(gl_GlobalInvocationID.xy);
	if (any(greaterThanEqual(pos, scene.size))) {
		return;
	}
	ivec2 full = full_pixel(pos);
	float depth = texelFetch(sampler2D(depth_buffer, linear_sampler), full, 0).r;
	vec3 light = vec3(0.0);
	vec3 change = vec3(0.0);
	vec3 shine = vec3(0.0);
	if (depth > 0.0) {
		vec4 surface = texelFetch(sampler2D(normal_roughness_buffer, linear_sampler), full, 0);
		mat3 to_world = mat3(scene.cam_transform);
		vec3 vertex = view_position((vec2(full) + 0.5) / vec2(scene.screen_size), depth);
		vec3 normal = normalize(surface.xyz * 2.0 - 1.0);
		vec3 view = scene.inv_projection[2][3] != 0.0 ? normalize(vertex) : vec3(0.0, 0.0, -1.0);
		gather(to_world * vertex, to_world * normal, to_world * reflect(view, normal), decode_roughness(surface.w), 1u, 0u, light, change, shine);
	}
	imageStore(out_light, pos, vec4(light, 0.0));
	imageStore(out_change, pos, vec4(change, 0.0));
	imageStore(out_shine, pos, vec4(shine, 0.0));
}

#endif // MODE_GATHER

#ifdef MODE_APPLY

layout(rgba16f, set = 1, binding = 3) uniform restrict image2D ambient_buffer;
layout(rgba16f, set = 1, binding = 4) uniform restrict image2D reflection_buffer;
layout(set = 1, binding = 5) uniform texture2D in_light;
layout(set = 1, binding = 6) uniform texture2D in_change;
layout(set = 1, binding = 7) uniform texture2D in_shine;

void main() {
	ivec2 to = ivec2(gl_GlobalInvocationID.xy);
	ivec2 to_size = imageSize(ambient_buffer);
	if (any(greaterThanEqual(to, to_size))) {
		return;
	}
	// The buffers have half the size when SDFGI works at half resolution.
	ivec2 pos = min(to * (scene.screen_size / to_size), scene.screen_size - 1);
	float depth = texelFetch(sampler2D(depth_buffer, linear_sampler), pos, 0).r;
	vec4 ambient = imageLoad(ambient_buffer, to);
	if (depth == 0.0 || ambient.a == 0.0) {
		return;
	}
	vec4 surface = texelFetch(sampler2D(normal_roughness_buffer, linear_sampler), pos, 0);
	mat3 to_world = mat3(scene.cam_transform);
	vec3 vertex = view_position((vec2(pos) + 0.5) / vec2(scene.screen_size), depth);
	vec3 view_normal = normalize(surface.xyz * 2.0 - 1.0);
	vec3 normal = to_world * view_normal;

	vec2 at = (vec2(pos) - vec2(scene.scale >> 1)) / float(scene.scale);
	ivec2 base = ivec2(floor(at));
	vec2 f = at - vec2(base);
	vec3 light = vec3(0.0);
	vec3 change = vec3(0.0);
	vec3 shine = vec3(0.0);
	float sum = 0.0;
	float close = 0.01 * abs(vertex.z) + 0.01;
	for (int i = 0; i < 4; i++) {
		ivec2 o = ivec2(i & 1, i >> 1);
		ivec2 p = clamp(base + o, ivec2(0), scene.size - 1);
		ivec2 there = full_pixel(p);
		float other_depth = texelFetch(sampler2D(depth_buffer, linear_sampler), there, 0).r;
		if (other_depth == 0.0) {
			continue;
		}
		vec3 other = view_position((vec2(there) + 0.5) / vec2(scene.screen_size), other_depth);
		vec3 other_normal = normalize(texelFetch(sampler2D(normal_roughness_buffer, linear_sampler), there, 0).xyz * 2.0 - 1.0);
		float w = (o.x == 1 ? f.x : 1.0 - f.x) * (o.y == 1 ? f.y : 1.0 - f.y) + 0.001;
		w *= exp(-abs(dot(other - vertex, view_normal)) / close) * smoothstep(0.3, 0.9, dot(view_normal, other_normal));
		light += texelFetch(sampler2D(in_light, linear_sampler), p, 0).rgb * w;
		change += texelFetch(sampler2D(in_change, linear_sampler), p, 0).rgb * w;
		shine += texelFetch(sampler2D(in_shine, linear_sampler), p, 0).rgb * w;
		sum += w;
	}
	if (sum > 0.02) {
		light /= sum;
		change /= sum;
		shine /= sum;
	} else {
		// None of the neighbors lies on this surface, as at the edges of thin things. Ask some of the patches directly.
		vec3 view = scene.inv_projection[2][3] != 0.0 ? normalize(vertex) : vec3(0.0, 0.0, -1.0);
		gather(to_world * vertex, normal, to_world * reflect(view, view_normal), decode_roughness(surface.w), 4u, uint((pos.x & 1) + (pos.y & 1) * 2), light, change, shine);
	}

	float y = max(luminance(light), 1e-6);
	light *= clamp((y + dot(change, normal)) / y, 0.25, 2.5);
	ambient.rgb += light;
	imageStore(ambient_buffer, to, ambient);

	vec4 reflection = imageLoad(reflection_buffer, to);
	reflection.rgb += shine;
	imageStore(reflection_buffer, to, reflection);
}

#endif // MODE_APPLY

#endif // !MODE_COLORS
