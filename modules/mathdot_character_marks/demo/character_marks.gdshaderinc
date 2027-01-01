// Mud, dust, water, soot and blood that stay on their spot of a moving body.
// CUSTOM3 holds the unposed position and the vertex number, so UVs don't matter.
// vertex():   md_cm_rest = CUSTOM3.xyz; md_cm_soak = md_cm_soak_at_vertex(CUSTOM3);
// fragment(): md_cm_apply(VERTEX, normal, albedo, roughness, tangent_normal, wetness);
// Materials that can't include this file get character_marks_overlay.gdshader instead.
uniform int md_cm_count = 0;
uniform vec4 md_cm_center[12]; // unposed place, strength
uniform vec4 md_cm_x[12]; // along the incoming direction, kind
uniform vec4 md_cm_y[12]; // across it, freshness (1 wet, 0 dried)
uniform vec4 md_cm_z[12]; // out of the surface, way down (angle in x and y, 9 if it lies flat)
uniform float md_cm_metres = 1.0; // world metres for one unit of the unposed mesh
uniform sampler2D md_cm_wet_map : filter_nearest, repeat_disable;
// 0 leaves the vertex out of the overlay; 1/255 is skin or metal, 1 is cloth.
uniform sampler2D md_cm_absorb_map : filter_nearest, repeat_disable, hint_default_white;
uniform int md_cm_wet_width = 1;
uniform float md_cm_wet_strength = 0.0;
varying vec3 md_cm_rest;
varying vec2 md_cm_soak; // wetness, how much the surface soaks up

vec2 md_cm_soak_at_vertex(vec4 rest_vertex) {
	int id = int(rest_vertex.w + 0.5);
	int width = max(md_cm_wet_width, 1);
	ivec2 at = ivec2(id % width, id / width);
	float absorb = texelFetch(md_cm_absorb_map, min(at, textureSize(md_cm_absorb_map, 0) - 1), 0).r;
	return vec2(md_cm_wet_strength > 0.0 ? texelFetch(md_cm_wet_map, at, 0).r * md_cm_wet_strength : 0.0, absorb);
}

vec3 md_cm_hash(vec3 p) {
	p = fract(p * vec3(0.1031, 0.1030, 0.0973));
	p += dot(p, p.yxz + 33.33);
	return fract((p.xxy + p.yxx) * p.zyx);
}

// Smooth noise around 0 (about -0.5 to 0.5) in w, its slope in xyz.
vec4 md_cm_noise(vec3 p) {
	vec3 i = floor(p);
	vec3 f = p - i;
	vec3 u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
	vec3 du = 30.0 * f * f * (f * (f - 2.0) + 1.0);
	float a = md_cm_hash(i).x;
	float b = md_cm_hash(i + vec3(1.0, 0.0, 0.0)).x;
	float c = md_cm_hash(i + vec3(0.0, 1.0, 0.0)).x;
	float d = md_cm_hash(i + vec3(1.0, 1.0, 0.0)).x;
	float e = md_cm_hash(i + vec3(0.0, 0.0, 1.0)).x;
	float g = md_cm_hash(i + vec3(1.0, 0.0, 1.0)).x;
	float h = md_cm_hash(i + vec3(0.0, 1.0, 1.0)).x;
	float j = md_cm_hash(i + vec3(1.0, 1.0, 1.0)).x;
	float k1 = b - a;
	float k2 = c - a;
	float k3 = e - a;
	float k4 = a - b - c + d;
	float k5 = a - c - e + h;
	float k6 = a - b - e + g;
	float k7 = -a + b + c - d + e - g - h + j;
	return vec4(du * vec3(k1 + k4 * u.y + k6 * u.z + k7 * u.y * u.z,
				k2 + k5 * u.z + k4 * u.x + k7 * u.z * u.x,
				k3 + k6 * u.x + k5 * u.y + k7 * u.x * u.y),
			a - 0.5 + k1 * u.x + k2 * u.y + k3 * u.z + k4 * u.x * u.y + k5 * u.y * u.z + k6 * u.z * u.x + k7 * u.x * u.y * u.z);
}

// The noise of one scale in metres, turned so that no grid shows.
const mat3 md_cm_turn = mat3(vec3(0.0, 0.8, 0.6), vec3(-0.8, 0.36, -0.48), vec3(-0.6, -0.48, 0.64));
vec4 md_cm_layer(vec3 metres, float scale, float keep) {
	if (keep <= 0.0) {
		return vec4(0.0);
	}
	vec4 n = md_cm_noise(md_cm_turn * metres * scale + scale);
	return vec4(n.xyz * md_cm_turn * scale, n.w) * keep;
}

// One round spatter per cell, fully inside it, so that one lookup is enough.
// Returns the slope in xyz and the cover in w.
vec4 md_cm_drops(vec3 p, float chance) {
	vec3 cell = floor(p);
	vec3 h = md_cm_hash(cell + 7.0);
	vec3 k = md_cm_hash(cell + 91.0);
	if (k.x > chance) {
		return vec4(0.0);
	}
	float size = 0.12 + 0.20 * k.y * k.y;
	vec3 d = p - cell - (0.36 + 0.28 * h);
	float l = max(length(d), 1e-4);
	float t = clamp((size - l) / (size * 0.6), 0.0, 1.0);
	return vec4(-d / l * 6.0 * t * (1.0 - t), t * t * (3.0 - 2.0 * t));
}

// Drops running down from the splash: slope in the mark's own x and y, cover in w.
vec4 md_cm_runs(vec2 v, float way, float seed) {
	vec2 down = vec2(cos(way), sin(way));
	float along = dot(v, down);
	float across = dot(v, vec2(-down.y, down.x)) * 6.0;
	float lane = floor(across);
	vec3 h = md_cm_hash(vec3(lane, seed * 3.1, 17.0));
	float stop = 0.35 + 0.6 * h.x;
	if (along < 0.0 || along > stop || h.y > 0.32) {
		return vec4(0.0);
	}
	float side = across - lane - 0.5 - (h.z - 0.5) * 0.3 - 0.07 * sin(along * 11.0 + h.x * 20.0);
	float tip = (stop - along) * 6.0;
	// Thin trail, round drop at its end.
	float width = mix(0.13, 0.26, smoothstep(0.9, 0.3, tip)) * sqrt(clamp(tip * 3.0, 0.0, 1.0));
	float t = clamp((width - abs(side)) / 0.10, 0.0, 1.0);
	float fade = smoothstep(0.0, 0.25, along);
	return vec4(vec2(-down.y, down.x) * (-sign(side) * 36.0 * t * (1.0 - t)) * fade, 0.0, t * t * (3.0 - 2.0 * t) * fade);
}

// Everything on this spot: dirt color and cover, its roughness, water, and the
// slope of its surface as height in metres for one unit of the unposed mesh.
void md_cm_evaluate(vec3 vertex, out vec4 dirt, out float dirt_roughness, out float water, out vec3 slope) {
	dirt = vec4(0.0);
	dirt_roughness = 1.0;
	slope = vec3(0.0);
	water = clamp(md_cm_soak.x, 0.0, 1.0);
	bool touched = water > 0.0;
	for (int i = 0; i < 12; i++) {
		if (i >= md_cm_count || touched) { break; }
		vec3 d = md_cm_rest - md_cm_center[i].xyz;
		vec3 v = vec3(dot(d, md_cm_x[i].xyz), dot(d, md_cm_y[i].xyz), dot(d, md_cm_z[i].xyz));
		touched = dot(v, v) < 1.0;
	}
	vec3 rest_dx = dFdx(md_cm_rest);
	vec3 rest_dy = dFdy(md_cm_rest);
	vec3 view_dx = dFdx(vertex);
	vec3 view_dy = dFdy(vertex);
	if (!touched) {
		return;
	}
	vec3 metres = md_cm_rest * md_cm_metres;
	// Detail finer than a pixel would only flicker.
	float pixel = max(length(rest_dx), length(rest_dy)) * md_cm_metres;
	vec3 keep = 1.0 - smoothstep(vec3(0.3), vec3(0.9), pixel * vec3(38.0, 105.0, 290.0));
	vec4 coarse = md_cm_layer(metres, 14.0, 1.0);
	vec4 middle = md_cm_layer(metres, 38.0, keep.x);
	vec4 fine = md_cm_layer(metres.zxy, 105.0, keep.y);
	vec4 grain = md_cm_layer(metres, 290.0, keep.z);
	fine.xyz = fine.yzx;
	// The side of the body that faces the camera, on the unposed mesh.
	vec3 face = cross(view_dx, view_dy);
	vec3 rest_face = cross(rest_dx, rest_dy) * (dot(face, vertex) > 0.0 ? -1.0 : 1.0);
	rest_face /= max(length(rest_face), 1e-12);
	for (int i = 0; i < 12; i++) {
		if (i >= md_cm_count) { break; }
		vec3 d = md_cm_rest - md_cm_center[i].xyz;
		vec3 v = vec3(dot(d, md_cm_x[i].xyz), dot(d, md_cm_y[i].xyz), dot(d, md_cm_z[i].xyz));
		float r = length(v);
		float facing = dot(rest_face, normalize(md_cm_z[i].xyz));
		if (r >= 1.0 || facing < -0.6) { continue; }
		float strength = md_cm_center[i].w * smoothstep(-0.6, -0.1, facing);
		float fresh = md_cm_y[i].w;
		int kind = int(md_cm_x[i].w + 0.5);
		// Small marks need smaller bays and tongues than big ones.
		float size = md_cm_metres / max(length(md_cm_x[i].xyz), 1e-6);
		float big = clamp(size * 5.0, 0.0, 1.0);
		vec4 rough_edge = coarse * 0.62 * big + middle * mix(0.90, 0.50, big) + fine * mix(0.75, 0.30, big) + grain * mix(0.25, 0.0, big);
		vec3 out_slope = (v.x * md_cm_x[i].xyz + v.y * md_cm_y[i].xyz + v.z * md_cm_z[i].xyz) / max(r, 1e-4) / md_cm_metres;
		if (kind == 1 || kind == 3) { // dust, soot: soft clouds, no thickness
			float a = smoothstep(0.0, 0.75, 1.0 - r + (coarse.w * 0.9 + middle.w * 0.6 + fine.w * 0.35) * (1.0 - r * r));
			a *= strength * (kind == 3 ? 0.93 : 0.62 + 0.5 * grain.w);
			vec3 tint = kind == 3 ? vec3(0.012, 0.011, 0.010) : vec3(0.36, 0.28, 0.18);
			dirt = mix(dirt, vec4(tint, 1.0), a);
			dirt_roughness = mix(dirt_roughness, 0.95, a);
			slope *= 1.0 - a;
			continue;
		}
		// Main splash with a ragged edge, spatters around it.
		float body = kind == 4 ? 0.42 : 0.58;
		float soft = kind == 2 ? 0.16 : kind == 4 ? mix(0.10, 0.22, md_cm_soak.y) : 0.07;
		float e = body - r + rough_edge.w;
		float t = clamp(e / soft, 0.0, 1.0);
		float cover = t * t * (3.0 - 2.0 * t);
		vec3 cover_slope = (rough_edge.xyz - out_slope) * 6.0 * t * (1.0 - t) / soft;
		float chance = smoothstep(1.0, 0.45, r);
		vec3 seed = vec3(float(i) * 3.7, float(kind) * 5.3, 0.0) + md_cm_center[i].xyz * md_cm_metres * 17.0;
		vec4 drops = md_cm_drops(v * 4.5 + seed, chance * 0.55) * vec4(vec3(4.5), 1.0);
		vec4 smaller = md_cm_drops(v * 10.0 + seed, chance * 0.6) * vec4(vec3(10.0), 1.0);
		drops = smaller.w > drops.w ? smaller : drops;
		smaller = md_cm_drops(v * 23.0 + seed, chance * 0.45) * vec4(vec3(23.0), 1.0);
		drops = smaller.w > drops.w ? smaller : drops;
		if ((kind == 4 || kind == 2) && md_cm_z[i].w < 8.0) {
			vec4 runs = md_cm_runs(v.xy, md_cm_z[i].w, float(i) + seed.x) * (1.0 - md_cm_soak.y);
			drops = runs.w > drops.w ? runs : drops;
		}
		if (drops.w > cover) {
			cover = drops.w;
			cover_slope = (drops.x * md_cm_x[i].xyz + drops.y * md_cm_y[i].xyz + drops.z * md_cm_z[i].xyz) / md_cm_metres;
		}
		if (kind == 2) {
			water = max(water, cover * strength);
			slope += cover_slope * 0.0006 * strength * (1.0 - md_cm_soak.y);
			continue;
		}
		if (kind == 4) { // blood: thin, glossy while fresh
			float pool = clamp(0.35 + e * 1.1 + middle.w * 1.1 + fine.w * 0.7, 0.0, 1.0);
			vec3 tint = mix(vec3(0.050, 0.011, 0.007), mix(vec3(0.170, 0.007, 0.005), vec3(0.055, 0.002, 0.002), pool), fresh);
			float a = cover * strength * mix(0.66, 0.97, pool);
			dirt = mix(dirt, vec4(tint, 1.0), a);
			dirt_roughness = mix(dirt_roughness, mix(0.62, mix(0.14, 0.42, md_cm_soak.y), fresh), a);
			slope = mix(slope, cover_slope * 0.0007 * mix(0.35, 1.0, fresh), a);
			continue;
		}
		// Mud: a thin smear under thick lumps, dark while wet, pale when dry.
		float smear = smoothstep(-0.22, 0.05, e) * 0.5 * clamp(0.9 + middle.w * 1.4 + fine.w, 0.0, 1.0);
		vec3 tint = mix(vec3(0.215, 0.155, 0.098), vec3(0.060, 0.037, 0.020), fresh);
		tint *= 1.0 + middle.w * 0.5 + fine.w * 0.45 + grain.w * 0.35;
		float a = max(cover * 0.98, smear) * strength;
		dirt = mix(dirt, vec4(tint, 1.0), a);
		dirt_roughness = mix(dirt_roughness, mix(0.93, 0.56 + 0.3 * fine.w, fresh), a);
		vec3 lumps = (middle.xyz * 0.0028 + fine.xyz * 0.0013 + grain.xyz * 0.0004) * cover;
		slope = mix(slope, cover_slope * 0.0022 + lumps, a);
	}
	slope *= md_cm_metres;
	// Water creeps up in cloth and dries in patches instead of fading evenly.
	if (water > 0.0) {
		water = smoothstep(0.18, 0.62, water + (coarse.w * 0.5 + middle.w * 0.5 + fine.w * 0.25) * (1.0 - water * 0.6));
		float smooth_skin = (1.0 - md_cm_soak.y) * water * (1.0 - dirt.a);
		if (smooth_skin > 0.01) { // beads on skin and metal
			vec4 beads = md_cm_drops(metres * 150.0, 0.7) * vec4(vec3(150.0), 1.0) * keep.y;
			slope += beads.xyz * 0.0011 * smooth_skin * md_cm_metres;
		}
	}
	if (dirt.a > 0.0) {
		dirt.rgb /= dirt.a;
	}
}

// Tilts a view-space normal by a slope given on the unposed mesh.
vec3 md_cm_bend(vec3 vertex, vec3 normal, vec3 slope) {
	vec3 sx = dFdx(vertex);
	vec3 sy = dFdy(vertex);
	float hx = dot(slope, dFdx(md_cm_rest));
	float hy = dot(slope, dFdy(md_cm_rest));
	vec3 r1 = cross(sy, normal);
	vec3 r2 = cross(normal, sx);
	float det = dot(sx, r1);
	vec3 bent = abs(det) * normal - sign(det) * (hx * r1 + hy * r2);
	float l = length(bent);
	return l > 1e-20 ? bent / l : normal;
}

// How much water darkens: cloth a lot, skin and metal hardly.
float md_cm_darken(float water) {
	return mix(1.0, mix(0.94, 0.45, md_cm_soak.y), water);
}

// normal is NORMAL, tangent_normal what the material would write to NORMAL_MAP.
void md_cm_apply(vec3 vertex, inout vec3 normal, inout vec3 albedo, inout float roughness, inout vec3 tangent_normal, out float wetness) {
	vec4 dirt;
	float dirt_roughness;
	vec3 slope;
	md_cm_evaluate(vertex, dirt, dirt_roughness, wetness, slope);
	albedo *= md_cm_darken(wetness);
	roughness = mix(roughness, min(roughness, mix(0.20, 0.58, md_cm_soak.y)), wetness);
	albedo = mix(albedo, dirt.rgb, dirt.a);
	roughness = mix(roughness, mix(dirt_roughness, min(dirt_roughness, 0.45), wetness), dirt.a);
	// Mud fills the weave under it.
	tangent_normal = mix(tangent_normal, vec3(0.5, 0.5, 1.0), dirt.a * 0.6);
	normal = md_cm_bend(vertex, normal, slope);
}
