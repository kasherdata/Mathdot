/**************************************************************************/
/*  mathdot_living_clothing_3d.cpp                                        */
/**************************************************************************/
/*                         This file is part of:                          */
/*                             GODOT ENGINE                               */
/*                        https://godotengine.org                         */
/**************************************************************************/
/* Copyright (c) 2014-present Godot Engine contributors (see AUTHORS.md). */
/* Copyright (c) 2007-2014 Juan Linietsky, Ariel Manzur.                  */
/*                                                                        */
/* Permission is hereby granted, free of charge, to any person obtaining  */
/* a copy of this software and associated documentation files (the        */
/* "Software"), to deal in the Software without restriction, including    */
/* without limitation the rights to use, copy, modify, merge, publish,    */
/* distribute, sublicense, and/or sell copies of the Software, and to     */
/* permit persons to whom the Software is furnished to do so, subject to  */
/* the following conditions:                                              */
/*                                                                        */
/* The above copyright notice and this permission notice shall be         */
/* included in all copies or substantial portions of the Software.        */
/*                                                                        */
/* THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,        */
/* EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF     */
/* MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. */
/* IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY   */
/* CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT,   */
/* TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE      */
/* SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.                 */
/**************************************************************************/

#include "mathdot_living_clothing_3d.h"

#include "mathdot_shaders.h"

#include "core/config/engine.h"
#include "core/object/callable_mp.h"
#include "core/object/class_db.h"
#include "core/object/worker_thread_pool.h"
#include "core/os/os.h"
#include "scene/3d/camera_3d.h"
#include "scene/3d/light_3d.h"
#include "scene/3d/mesh_instance_3d.h"
#include "scene/3d/multimesh_instance_3d.h"
#include "scene/3d/skeleton_3d.h"
#include "scene/3d/skeleton_modifier_3d.h"
#include "scene/main/scene_tree.h"
#include "scene/main/viewport.h"
#include "scene/main/window.h"
#include "scene/resources/3d/primitive_meshes.h"
#include "scene/resources/3d/skin.h"
#include "scene/resources/mesh.h"
#include "servers/rendering/rendering_server.h"

namespace {

// Bends, folds and shrivels a blade. X goes across it, Y from the stalk (0) to the tip (1), and Z up from its upper side.
const char *BLADE_VERTEX = R"SHADER(
varying vec3 place;
varying vec2 dryness;
varying vec3 glow;
varying vec3 along_way;
varying vec3 side_way;

void vertex() {
	float bend = INSTANCE_CUSTOM.x + INSTANCE_CUSTOM.z * (0.7 + 0.9 * fract(INSTANCE_CUSTOM.w * 13.0));
	float fold = INSTANCE_CUSTOM.y + INSTANCE_CUSTOM.z * (0.7 + 0.6 * fract(INSTANCE_CUSTOM.w * 29.0));
	float dry = INSTANCE_CUSTOM.z;
	bend = abs(bend) < 0.01 ? 0.01 : bend;
	place = VERTEX;
	dryness = INSTANCE_CUSTOM.zw;
	float turn = bend * VERTEX.y;
	float x = VERTEX.x * (1.0 - 0.2 * dry);
	float up = abs(x) * sin(fold) + VERTEX.z + dry * 0.07 * sin(VERTEX.y * 17.0 + INSTANCE_CUSTOM.w * 40.0) * (abs(VERTEX.x) * 3.0 + 0.4);
	vec3 up_way = vec3(0.0, sin(turn), cos(turn));
	VERTEX = vec3(x * cos(fold), sin(turn) / bend, (cos(turn) - 1.0) / bend) + up_way * up;
	NORMAL = normalize(up_way * max(cos(fold), 0.2) - vec3(sign(x) * sin(fold) * 0.8, 0.0, 0.0));
	along_way = normalize((MODELVIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	side_way = normalize((MODELVIEW_MATRIX * vec4(1.0, 0.0, 0.0, 0.0)).xyz);
}
)SHADER";

const char *LEAF_FRAGMENT = R"SHADER(
uniform vec3 lets_through : source_color = vec3(0.7, 0.8, 0.42);

void fragment() {
	float middle = abs(place.x);
	float across = abs(fract(place.y * 6.5 - middle * 3.2 + 0.5) - 0.5);
	float vein = 1.0 - smoothstep(0.02, 0.12, across);
	float rib = 1.0 - smoothstep(0.0, 0.03, middle);
	vec3 color = COLOR.rgb * (1.1 - 0.25 * vein) * (0.8 + 0.35 * place.y);
	color = mix(color, color * 1.6 + 0.01, rib);
	vec3 front;
	glow = mathdot_leaf(color, mix(lets_through, clamp(COLOR.rgb * 2.0, 0.0, 0.9), dryness.x), 1.0 + rib * 2.0 + vein * 0.8 + dryness.x, front);
	ALBEDO = front;
	ROUGHNESS = mix(0.6, 0.85, dryness.x);
	// The leaf bulges between its veins, or all of it would shine at once.
	float rows = place.y * 6.5 - middle * 3.2;
	float bulge = sin(rows * TAU) * 0.1 * clamp(1.5 - fwidth(rows) * 4.0, 0.0, 1.0);
	NORMAL = normalize(NORMAL + along_way * bulge + side_way * (sign(place.x) * 0.18 * smoothstep(0.0, 0.05, middle)));
	SPECULAR = 0.35;
}
)SHADER";

const char *PETAL_FRAGMENT = R"SHADER(
void fragment() {
	float lines = sin(place.x * 55.0 / (0.35 + place.y) + sin(place.y * 9.0 + dryness.y * 30.0) * 2.0) * 0.5 + 0.5;
	vec3 color = COLOR.rgb * mix(0.5, 1.12, smoothstep(0.0, 0.85, place.y)) * (0.92 + 0.1 * lines);
	color = mix(color, vec3(0.075, 0.03, 0.025), smoothstep(0.08, 0.7, dryness.x) * (0.45 + 0.5 * place.y));
	vec3 front;
	glow = mathdot_leaf(color, pow(clamp(color, 0.0, 0.95), vec3(mix(0.4, 1.0, smoothstep(0.1, 0.7, dryness.x)))), 1.0 + 2.0 * dryness.x, front);
	ALBEDO = front;
	ROUGHNESS = 0.65;
	SPECULAR = 0.3;
}
)SHADER";

const char *BLADE_LIGHT = R"SHADER(
void light() {
	DIFFUSE_LIGHT += mathdot_leaf_light(NORMAL, LIGHT, glow) * ATTENUATION * LIGHT_COLOR;
	SPECULAR_LIGHT += mathdot_leaf_gloss(NORMAL, LIGHT, VIEW, ROUGHNESS) * ATTENUATION * LIGHT_COLOR * SPECULAR_AMOUNT * 0.5; // Leaves shine less than the wax for which that was made.
}
)SHADER";

// Stems and thorns: a tube whose two ends have their own radius.
const char *STEM_SHADER = R"SHADER(shader_type spatial;

void vertex() {
	float radius = mix(INSTANCE_CUSTOM.x, INSTANCE_CUSTOM.y, VERTEX.y);
	VERTEX.xz *= radius;
}

void fragment() {
	ALBEDO = COLOR.rgb;
	ROUGHNESS = 0.7;
	SPECULAR = 0.3;
}
)SHADER";

const char *BERRY_SHADER = R"SHADER(shader_type spatial;

void fragment() {
	ALBEDO = COLOR.rgb;
	ROUGHNESS = 0.4;
}
)SHADER";

// A piece of bark that bends around the body. UV.x is the height of its ridges.
const char *BARK_SHADER = R"SHADER(shader_type spatial;

varying vec3 place;
varying vec3 state;

float mathdot_bark_dice(vec2 p) {
	uvec2 h = uvec2(ivec2(p)) * uvec2(1597334677u, 3812015801u);
	uint n = (h.x ^ h.y) * 1597334677u;
	n = (n ^ (n >> 16u)) * 2246822519u;
	return float((n ^ (n >> 13u)) & 65535u) / 65535.0;
}

float mathdot_bark_noise(vec2 p) {
	vec2 cell = floor(p);
	vec2 f = p - cell;
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mathdot_bark_dice(cell), mathdot_bark_dice(cell + vec2(1.0, 0.0)), f.x), mix(mathdot_bark_dice(cell + vec2(0.0, 1.0)), mathdot_bark_dice(cell + vec2(1.0, 1.0)), f.x), f.y);
}

void vertex() {
	float curve = abs(INSTANCE_CUSTOM.x) < 0.01 ? 0.01 : INSTANCE_CUSTOM.x;
	place = VERTEX;
	state = INSTANCE_CUSTOM.yzw;
	float turn = VERTEX.x * curve;
	float up = VERTEX.z * INSTANCE_CUSTOM.w;
	VERTEX = vec3(sin(turn) / curve + sin(turn) * up, VERTEX.y, ((cos(turn) - 1.0) / curve + cos(turn) * up) / INSTANCE_CUSTOM.w);
	float out_way = NORMAL.z * INSTANCE_CUSTOM.w;
	NORMAL = vec3(NORMAL.x * cos(turn) + out_way * sin(turn), NORMAL.y, (out_way * cos(turn) - NORMAL.x * sin(turn)) / INSTANCE_CUSTOM.w);
}

void fragment() {
	vec2 at = vec2(place.x * 13.0, place.y * 5.0) + state.x * 61.0;
	float grain = mathdot_bark_noise(at) * 0.6 + mathdot_bark_noise(at * vec2(2.7, 3.1)) * 0.4;
	float height = UV.x + (grain - 0.5) * 0.5;
	// New bark is still green inside, and the cracks stay dark.
	vec3 color = mix(COLOR.rgb * 0.22, COLOR.rgb * (0.75 + 0.5 * grain), smoothstep(0.05, 0.6, height));
	color = mix(color, color * vec3(0.75, 0.95, 0.6), smoothstep(0.55, 0.75, mathdot_bark_noise(at * 0.4 + 9.0)) * 0.6);
	color = mix(vec3(0.24, 0.3, 0.1) * (0.5 + 0.6 * grain), color, smoothstep(0.35, 1.0, state.y));
	ALBEDO = color;
	ROUGHNESS = 0.92;
	SPECULAR = 0.25;
	AO = mix(0.45, 1.0, smoothstep(0.0, 0.5, height));
	// Bumps from the grain, without a normal map.
	vec3 a = dFdx(VERTEX);
	vec3 b = dFdy(VERTEX);
	vec3 r1 = cross(b, NORMAL);
	vec3 r2 = cross(NORMAL, a);
	float under = dot(a, r1);
	vec3 slope = (r1 * dFdx(grain) + r2 * dFdy(grain)) * sign(under) * 0.004;
	NORMAL = normalize(abs(under) * NORMAL - slope);
}
)SHADER";

// The garment as a mat of woven vines, seen from three sides at once in the pose in which it was modeled. Where the
// sides meet, the higher vine wins, so they grow into each other and no seam shows.
const char *VINE_SHADER = R"SHADER(shader_type spatial;
render_mode cull_disabled;

uniform vec3 vine_color : source_color = vec3(0.3, 0.24, 0.14);
uniform float vine_width = 0.011;
uniform float withered = 0.0;

varying vec3 rest;
varying vec3 rest_normal;

void vertex() {
	rest = CUSTOM0.xyz;
	rest_normal = CUSTOM1.xyz;
}

float mathdot_vine_dice(vec2 p) {
	uvec2 h = uvec2(ivec2(p)) * uvec2(1597334677u, 3812015801u);
	uint n = (h.x ^ h.y) * 1597334677u;
	n = (n ^ (n >> 16u)) * 2246822519u;
	return float((n ^ (n >> 13u)) & 65535u) / 65535.0;
}

float mathdot_vine_noise(vec2 p) {
	vec2 cell = floor(p);
	vec2 f = p - cell;
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mathdot_vine_dice(cell), mathdot_vine_dice(cell + vec2(1.0, 0.0)), f.x), mix(mathdot_vine_dice(cell + vec2(0.0, 1.0)), mathdot_vine_dice(cell + vec2(1.0, 1.0)), f.x), f.y);
}

// Vines side by side along Y. Returns the height, the slope across and along, and the number of the vine.
vec4 mathdot_vines(vec2 p, float family) {
	p.x += (mathdot_vine_noise(p * vec2(0.11, 0.13) + family * 17.0) - 0.5) * 4.5;
	float number = floor(p.x);
	float dice = mathdot_vine_dice(vec2(number, family * 7.0 + 3.0));
	float across = p.x - number - 0.5;
	float thick = 0.42 + 0.16 * dice;
	float inside = 1.0 - across * across / (thick * thick);
	float round_part = sqrt(max(inside, 0.0));
	// Over one vine and under the next.
	float turn = PI * (p.y * 0.17 + number * 0.5) + dice * 2.5;
	float height = inside > 0.0 ? 0.5 * round_part + 0.42 * sin(turn) + 0.12 * dice : -1.0;
	return vec4(height, -0.55 * across / (thick * thick) / max(round_part, 0.25), 0.42 * 0.17 * PI * cos(turn), number + family * 131.0);
}

void fragment() {
	vec3 facing = abs(normalize(rest_normal));
	float best = -9.0;
	vec3 slope = vec3(0.0);
	vec2 along = vec2(0.0);
	float who = 0.0;
	for (int side = 0; side < 3; side++) {
		float seen = facing[side];
		if (seen < 0.25) {
			continue;
		}
		vec3 u = side == 0 ? vec3(0.0, 0.0, 1.0) : vec3(1.0, 0.0, 0.0);
		vec3 v = side == 1 ? vec3(0.0, 0.0, 1.0) : vec3(0.0, 1.0, 0.0);
		vec2 flat_place = vec2(dot(rest, u), dot(rest, v)) / vine_width + float(side) * 37.0;
		// Three directions, none of them straight up, as shoots climb.
		for (int family = 0; family < 3; family++) {
			float angle = -0.75 + float(family) * 0.75;
			float c = cos(angle);
			float s = sin(angle);
			vec2 p = vec2(c * flat_place.x + s * flat_place.y, c * flat_place.y - s * flat_place.x);
			vec4 vine = mathdot_vines(p, float(family + side * 3));
			float height = vine.x + (seen - 1.0) * 1.6;
			if (height > best) {
				best = height;
				slope = (u * c + v * s) * vine.y + (v * c - u * s) * vine.z;
				along = vec2(p.x, p.y);
				who = vine.w;
			}
		}
	}
	// Farther away than a vine is a pixel wide, only its average color is left.
	float pixel = max(length(dFdx(rest)), length(dFdy(rest))) / vine_width;
	float near_enough = clamp(1.6 - pixel * 2.2, 0.0, 1.0);
	float dice = mathdot_vine_dice(vec2(who, 5.0));
	float grain = mathdot_vine_noise(vec2(along.x * 7.0, along.y * 0.9) + who);
	vec3 color = vine_color * (0.65 + 0.7 * dice) * mix(1.0, 0.7 + 0.6 * grain, near_enough);
	color = mix(color, color * vec3(0.75, 1.15, 0.55), step(0.55, fract(dice * 7.3)) * (1.0 - withered)); // Some are still green.
	color = mix(color, vec3(dot(color, vec3(0.35, 0.5, 0.15))) * vec3(0.62, 0.52, 0.45), withered * 0.75);
	float open = smoothstep(-0.15, 0.6, best);
	ALBEDO = color * mix(0.6, 0.16 + 0.84 * open, near_enough);
	AO = mix(0.75, 0.35 + 0.65 * open, near_enough);
	ROUGHNESS = 0.82;
	SPECULAR = 0.3;
	vec3 right = dFdx(VERTEX);
	vec3 below = dFdy(VERTEX);
	vec3 r1 = cross(below, NORMAL);
	vec3 r2 = cross(NORMAL, right);
	float under = dot(right, r1);
	vec3 bump = (r1 * dot(slope, dFdx(rest)) + r2 * dot(slope, dFdy(rest))) * sign(under) * near_enough * 0.75;
	NORMAL = normalize(abs(under) * NORMAL - bump);
}
)SHADER";

Ref<Material> _make_material(const String &p_code) {
	Ref<Shader> shader;
	shader.instantiate();
	shader->set_code(p_code);
	Ref<ShaderMaterial> material;
	material.instantiate();
	material->set_shader(shader);
	return material;
}

String _blade_code(const char *p_fragment) {
	return String("shader_type spatial;\nrender_mode cull_disabled;\n") + MathdotShaders::get_include("backlit_leaf")->get_code() + BLADE_VERTEX + p_fragment + BLADE_LIGHT;
}

// All living clothes share these, so that many wearers need one shader only.
struct SharedLooks {
	Ref<Mesh> leaf_mesh;
	Ref<Mesh> petal_mesh;
	Ref<Mesh> stem_mesh;
	Ref<Mesh> berry_mesh;
	Ref<Mesh> bark_mesh;
	Ref<Material> leaf;
	Ref<Material> petal;
	Ref<Material> stem;
	Ref<Material> berry;
	Ref<Material> bark;
	Ref<Shader> vines;
};
SharedLooks *shared_looks = nullptr;
int shared_users = 0;

void _add_grid(PackedInt32Array &r_indices, int p_columns, int p_rows, int p_step_x, int p_step_y) {
	for (int y = 0; y + p_step_y <= p_rows; y += p_step_y) {
		for (int x = 0; x + p_step_x <= p_columns; x += p_step_x) {
			const int a = y * (p_columns + 1) + x;
			const int b = a + p_step_x;
			const int c = a + p_step_y * (p_columns + 1);
			const int d = c + p_step_x;
			const int corners[6] = { a, c, b, b, c, d };
			for (int corner : corners) {
				r_indices.push_back(corner);
			}
		}
	}
}

Ref<Mesh> _make_mesh(const PackedVector3Array &p_points, const PackedVector3Array &p_normals, const PackedVector2Array &p_uvs, const PackedInt32Array &p_indices, const Dictionary &p_lods = Dictionary()) {
	Array arrays;
	arrays.resize(Mesh::ARRAY_MAX);
	arrays[Mesh::ARRAY_VERTEX] = p_points;
	arrays[Mesh::ARRAY_NORMAL] = p_normals;
	if (!p_uvs.is_empty()) {
		arrays[Mesh::ARRAY_TEX_UV] = p_uvs;
	}
	arrays[Mesh::ARRAY_INDEX] = p_indices;
	Ref<ArrayMesh> mesh;
	mesh.instantiate();
	mesh->add_surface_from_arrays(Mesh::PRIMITIVE_TRIANGLES, arrays, TypedArray<Array>(), p_lods);
	return mesh;
}

// A flat blade, whose shape is its width at each height.
template <typename F>
Ref<Mesh> _make_blade(int p_columns, int p_rows, F p_shape) {
	PackedVector3Array points, normals;
	PackedVector2Array uvs;
	for (int y = 0; y <= p_rows; y++) {
		for (int x = 0; x <= p_columns; x++) {
			const float s = float(x) / p_columns * 2.0f - 1.0f;
			const float t = float(y) / p_rows;
			points.push_back(p_shape(s, t));
			normals.push_back(Vector3(0, 0, 1));
			uvs.push_back(Vector2(s * 0.5f + 0.5f, 1.0f - t));
		}
	}
	PackedInt32Array indices, half, least, simplest;
	_add_grid(indices, p_columns, p_rows, 1, 1);
	_add_grid(half, p_columns, p_rows, 2, 2);
	_add_grid(least, p_columns, p_rows, p_columns / 2, p_rows / 2);
	Dictionary lods; // By how far the surface is off, in the size of the blade.
	lods[0.04f] = half;
	lods[0.12f] = least;
	_add_grid(simplest, p_columns, p_rows, p_columns, p_rows / 2);
	lods[0.25f] = simplest;
	return _make_mesh(points, normals, uvs, indices, lods);
}

Ref<Mesh> _make_leaf_mesh() {
	return _make_blade(4, 8, [](float p_x, float p_y) {
		const float teeth = 1.0f - 0.12f * (int(Math::round(p_y * 8.0f)) % 2);
		const float width = p_y <= 0.0f || p_y >= 1.0f ? 0.0f : 0.36f * Math::pow(Math::sin(float(Math::PI) * Math::pow(p_y, 0.72f)), 0.85f) * teeth;
		return Vector3(p_x * width, p_y + (p_y > 0.0f && p_y < 1.0f ? Math::abs(p_x) * 0.05f : 0.0f), 0.0f);
	});
}

Ref<Mesh> _make_petal_mesh() {
	return _make_blade(4, 4, [](float p_x, float p_y) {
		const float width = 0.52f * Math::pow(Math::sin(float(Math::PI) * MIN(1.0f, 0.06f + p_y * 0.74f)), 0.8f);
		return Vector3(p_x * width, p_y * (1.0f - 0.1f * p_x * p_x * p_y - (p_y > 0.95f ? 0.05f * Math::exp(-p_x * p_x * 9.0f) : 0.0f)), 0.0f);
	});
}

Ref<Mesh> _make_stem_mesh() {
	PackedVector3Array points, normals;
	PackedInt32Array indices;
	const int sides = 5;
	for (int y = 0; y < 2; y++) {
		for (int i = 0; i <= sides; i++) {
			const float turn = float(i) / sides * float(Math::TAU);
			points.push_back(Vector3(Math::sin(turn), y, Math::cos(turn)));
			normals.push_back(Vector3(Math::sin(turn), 0, Math::cos(turn)));
		}
	}
	_add_grid(indices, sides, 1, 1, 1);
	return _make_mesh(points, normals, PackedVector2Array(), indices);
}

Ref<Mesh> _make_berry_mesh() {
	Ref<SphereMesh> sphere;
	sphere.instantiate();
	sphere->set_radius(1.0f);
	sphere->set_height(2.0f);
	sphere->set_radial_segments(8);
	sphere->set_rings(5);
	return sphere;
}

float _get_bark_height(float p_x, float p_y) {
	// Long plates with cracks between them that wander a little.
	const float at = p_x * 4.2f + Math::sin(p_y * 5.0f + 0.7f) * 0.35f + Math::sin(p_y * 11.0f + p_x * 3.0f) * 0.14f;
	const float ridge = 1.0f - Math::pow(Math::abs(Math::sin(at * float(Math::PI) * 0.5f + 0.9f)), 3.0f);
	const float crack = Math::exp(-Math::pow((p_y - 0.11f + p_x * 0.25f) * 14.0f, 2.0f)) * (p_x > -0.1f ? 0.8f : 0.0f) + Math::exp(-Math::pow((p_y + 0.24f - p_x * 0.2f) * 14.0f, 2.0f)) * (p_x < 0.12f ? 0.7f : 0.0f);
	return CLAMP(0.25f + 0.75f * ridge - 0.55f * crack, 0.0f, 1.0f);
}

Ref<Mesh> _make_bark_mesh() {
	const int columns = 10, rows = 10;
	PackedVector3Array points;
	PackedVector2Array uvs;
	for (int y = 0; y <= rows; y++) {
		for (int x = 0; x <= columns; x++) {
			// The outer ring goes down into the garment.
			const bool rim = x == 0 || y == 0 || x == columns || y == rows;
			float s = CLAMP((x - 1.0f) / (columns - 2.0f), 0.0f, 1.0f) - 0.5f;
			float t = CLAMP((y - 1.0f) / (rows - 2.0f), 0.0f, 1.0f) - 0.5f;
			const float end = 1.0f - Math::pow(Math::abs(t * 2.0f), 3.0f) * 0.55f;
			const float jag = 1.0f + 0.09f * Math::sin(t * 23.0f + (s > 0.0f ? 1.0f : 4.0f)) * (Math::abs(s) > 0.4f ? 1.0f : 0.0f);
			const float height = rim ? 0.0f : _get_bark_height(s, t);
			const float round = 1.0f - 0.35f * Math::pow(Math::abs(s * 2.0f), 4.0f) - 0.3f * Math::pow(Math::abs(t * 2.0f), 4.0f);
			const float notch = 1.0f - 0.07f * Math::abs(Math::sin(s * 17.0f + 1.0f)) * (Math::abs(t) > 0.4f ? 1.0f : 0.0f);
			points.push_back(Vector3(s * end * jag, t * notch, rim ? -0.6f : (0.3f + 0.7f * height) * round));
			uvs.push_back(Vector2(height, 0));
		}
	}
	PackedInt32Array indices, half;
	// Columns go to the right and rows up, so the front is toward +Z.
	_add_grid(indices, columns, rows, 1, 1);
	_add_grid(half, columns, rows, 2, 2);
	PackedVector3Array normals;
	normals.resize_initialized(points.size());
	Vector3 *write = normals.ptrw();
	for (int i = 0; i < indices.size(); i += 3) {
		// The plate is flat, so weigh its height as it will be drawn.
		const Vector3 size = Vector3(0.7f, 1.0f, 0.22f);
		const Vector3 a = points[indices[i]] * size, b = points[indices[i + 1]] * size, c = points[indices[i + 2]] * size;
		const Vector3 normal = (c - a).cross(b - a);
		for (int j = 0; j < 3; j++) {
			write[indices[i + j]] += normal;
		}
	}
	for (int i = 0; i < normals.size(); i++) {
		// The engine multiplies the normal by the size of the plate, so divide by it here.
		write[i] = (write[i] / Vector3(0.7f, 1.0f, 0.22f)).normalized();
	}
	Dictionary lods;
	lods[0.08f] = half;
	return _make_mesh(points, normals, uvs, indices, lods);
}

void _use_shared_looks() {
	if (shared_users++ > 0) {
		return;
	}
	shared_looks = memnew(SharedLooks);
	shared_looks->leaf_mesh = _make_leaf_mesh();
	shared_looks->petal_mesh = _make_petal_mesh();
	shared_looks->stem_mesh = _make_stem_mesh();
	shared_looks->berry_mesh = _make_berry_mesh();
	shared_looks->bark_mesh = _make_bark_mesh();
	shared_looks->leaf = _make_material(_blade_code(LEAF_FRAGMENT));
	shared_looks->petal = _make_material(_blade_code(PETAL_FRAGMENT));
	shared_looks->stem = _make_material(STEM_SHADER);
	shared_looks->berry = _make_material(BERRY_SHADER);
	shared_looks->bark = _make_material(BARK_SHADER);
	shared_looks->vines.instantiate();
	shared_looks->vines->set_code(VINE_SHADER);
}

void _drop_shared_looks() {
	if (--shared_users == 0) {
		memdelete(shared_looks);
		shared_looks = nullptr;
	}
}

float _smooth(float p_from, float p_to, float p_x) {
	return Math::smoothstep(p_from, p_to, p_x);
}

Color _mix(const Color &p_a, const Color &p_b, float p_t) {
	return p_a.lerp(p_b, CLAMP(p_t, 0.0f, 1.0f));
}

// Turns p_vector as the shortest way from p_from to p_to does. Both have length 1.
Vector3 _turn_along(const Vector3 &p_vector, const Vector3 &p_from, const Vector3 &p_to) {
	const Vector3 sum = p_from + p_to;
	const float under = 1.0f + p_from.dot(p_to);
	if (under < 0.001f) {
		return p_vector;
	}
	return p_vector - sum * (p_vector.dot(sum) / under) + p_to * (2.0f * p_vector.dot(p_from));
}

// Leaves give way less the farther they are bent.
Vector3 _soften(const Vector3 &p_swing) {
	return p_swing / Math::sqrt(1.0f + p_swing.length_squared() / (0.9f * 0.9f));
}

Color _dry_leaf(const Color &p_color, float p_wilt, float p_brown, float p_seed) {
	// It dulls to olive, some leaves to ochre, and darkens from there.
	const Color dull = _mix(Color(0.1f, 0.1f, 0.034f), Color(0.2f, 0.125f, 0.03f), _smooth(0.45f, 1.0f, Math::fposmod(p_seed * 31.7f, 1.0f)));
	return _mix(_mix(p_color, dull, _smooth(0.05f, 0.95f, p_wilt)), Color(0.05f, 0.026f, 0.018f), p_brown * 1.3f);
}

} // namespace

MeshInstance3D *MathdotLivingClothing3D::_get_garment() const {
	if (!is_inside_tree()) {
		return nullptr;
	}
	Node *node = garment_path.is_empty() ? get_parent() : get_node_or_null(garment_path);
	return Object::cast_to<MeshInstance3D>(node);
}

void MathdotLivingClothing3D::_make_dirty() {
	dirty = true;
	update_configuration_warnings();
}

void MathdotLivingClothing3D::_make_plant_dirty() {
	plant_dirty = true;
}

void MathdotLivingClothing3D::_clear() {
	_drop_pieces();
	surface.clear();
	growth.nodes.clear();
	growth.flowers.clear();
	growth.spots.clear();
	plates.clear();
	braces.clear();
	bits.clear();
	bind_bones.clear();
	bind_poses.clear();
	mesh_vertices.clear();
	skinned.clear();
	cloth_points.clear();
	cloth_tries = 10;
	built = false;
	for (Batch &batch : batches) {
		if (batch.node) {
			batch.node->queue_free();
			_drop_shared_looks();
		}
		batch = Batch();
	}
}

// A cloth that has already put its own mesh into the garment lets go of it as long as this lives. A copy of its
// mesh would keep what it added to the bones, and it would move twice.
class MathdotLivingClothing3D::ClothHold {
	ObjectID id;

public:
	ClothHold(const MathdotLivingClothing3D *p_plants, MeshInstance3D *p_garment) {
		SkeletonModifier3D *cloth = p_garment ? p_plants->_find_cloth(p_garment) : nullptr;
		if (cloth && cloth->is_inside_tree() && cloth->is_active()) {
			id = cloth->get_instance_id();
			cloth->set_active(false);
		}
	}
	~ClothHold() {
		if (SkeletonModifier3D *cloth = ObjectDB::get_instance<SkeletonModifier3D>(id)) {
			cloth->set_active(true); // It starts anew, on the mesh that it finds now.
		}
	}
};

SkeletonModifier3D *MathdotLivingClothing3D::_find_cloth(MeshInstance3D *p_garment) const {
	if (!cloth_path.is_empty()) {
		if (SkeletonModifier3D *cloth = Object::cast_to<SkeletonModifier3D>(get_node_or_null(cloth_path))) {
			return cloth;
		}
	}
	const Node *skeleton = p_garment->get_node_or_null(p_garment->get_skeleton_path());
	for (int i = 0; skeleton && i < skeleton->get_child_count(); i++) {
		SkeletonModifier3D *cloth = Object::cast_to<SkeletonModifier3D>(skeleton->get_child(i));
		if (cloth && cloth->has_method("get_animated_points") && cloth->get_node_or_null(cloth->get("mesh_instance")) == p_garment) {
			return cloth;
		}
	}
	return nullptr;
}

bool MathdotLivingClothing3D::_build() {
	MeshInstance3D *garment = _get_garment();
	const ClothHold hold(this, garment);
	_clear();
	dirty = false;
	if (!garment || garment->get_mesh().is_null()) {
		return false;
	}
	Ref<Mesh> mesh = garment->get_mesh();
	garment_id = garment->get_instance_id();
	Skeleton3D *skeleton = Object::cast_to<Skeleton3D>(garment->get_node_or_null(garment->get_skeleton_path()));
	skeleton_id = skeleton ? skeleton->get_instance_id() : ObjectID();

	Ref<Skin> skin = garment->get_skin();
	if (skeleton && skin.is_null()) {
		skin = skeleton->create_skin_from_rest_transforms();
	}
	const Vector3 scale = garment->get_global_basis().get_scale_abs();
	LocalVector<Transform3D> rest;
	if (skeleton) {
		for (int i = 0; i < skin->get_bind_count(); i++) {
			const StringName name = skin->get_bind_name(i);
			const int bone = name != StringName() ? skeleton->find_bone(name) : skin->get_bind_bone(i);
			bind_bones.push_back(bone);
			bind_poses.push_back(skin->get_bind_pose(i));
			rest.push_back(bone >= 0 && bone < skeleton->get_bone_count() ? skeleton->get_bone_global_rest(bone) * skin->get_bind_pose(i) : Transform3D());
		}
	}

	HashMap<Vector3i, uint32_t> known;
	for (int s = 0; s < mesh->get_surface_count(); s++) {
		if (_is_piece_surface(s) || (surface_index >= 0 && s != surface_index) || mesh->surface_get_primitive_type(s) != Mesh::PRIMITIVE_TRIANGLES) {
			continue;
		}
		const Array arrays = mesh->surface_get_arrays(s);
		const PackedVector3Array points = arrays[Mesh::ARRAY_VERTEX];
		const PackedVector3Array normals = arrays[Mesh::ARRAY_NORMAL];
		const PackedColorArray colors = arrays[Mesh::ARRAY_COLOR];
		const PackedInt32Array bones = arrays[Mesh::ARRAY_BONES];
		const PackedFloat32Array weights = arrays[Mesh::ARRAY_WEIGHTS];
		PackedInt32Array indices = arrays[Mesh::ARRAY_INDEX];
		const int each = points.is_empty() ? 0 : MIN(int(bones.size() / points.size()), MathdotGarmentSurface::MOST_BONES);
		LocalVector<uint32_t> number;
		for (int i = 0; i < points.size(); i++) {
			const Vector3i key = Vector3i((points[i] * 20000.0f).round());
			HashMap<Vector3i, uint32_t>::Iterator found = known.find(key);
			if (found) {
				number.push_back(found->value);
				continue;
			}
			known.insert(key, surface.vertices.size());
			number.push_back(surface.vertices.size());
			MathdotGarmentSurface::Vertex vertex;
			Vector3 at;
			float sum = 0.0f;
			for (int j = 0; j < each; j++) {
				const int bind = bones[i * each + j];
				const float weight = weights[i * each + j];
				if (weight > 0.0f && bind >= 0 && bind < int(rest.size())) {
					vertex.bones[vertex.bone_count] = bind;
					vertex.weights[vertex.bone_count++] = weight;
					at += rest[bind].xform(points[i]) * weight;
					sum += weight;
				}
			}
			if (sum > 0.0f) {
				at /= sum;
				for (int j = 0; j < vertex.bone_count; j++) {
					vertex.weights[j] /= sum;
				}
			} else {
				at = points[i];
			}
			vertex.rest = at * scale;
			if (vertex_colors && i < colors.size()) {
				vertex.plants = CLAMP(colors[i].r, 0.0f, 1.0f);
				vertex.flowers = CLAMP(colors[i].g, 0.0f, 1.0f);
				vertex.bark = CLAMP(colors[i].b, 0.0f, 1.0f);
			}
			surface.vertices.push_back(vertex);
			mesh_vertices.push_back(points[i]);
		}
		if (indices.is_empty()) {
			for (int i = 0; i < points.size(); i++) {
				indices.push_back(i);
			}
		}
		for (int i = 0; i + 2 < indices.size(); i += 3) {
			MathdotGarmentSurface::Triangle triangle;
			for (int j = 0; j < 3; j++) {
				triangle.corners[j] = number[indices[i + j]];
			}
			// The normals say which side is the outside. Without them, the front does.
			triangle.side = -1.0f;
			if (normals.size() == points.size()) {
				const Vector3 cross = (points[indices[i + 1]] - points[indices[i]]).cross(points[indices[i + 2]] - points[indices[i]]);
				triangle.side = cross.dot(normals[indices[i]] + normals[indices[i + 1]] + normals[indices[i + 2]]) >= 0.0f ? 1.0f : -1.0f;
			}
			surface.triangles.push_back(triangle);
		}
	}
	surface.finish();
	if (surface.triangles.is_empty()) {
		return false;
	}
	_build_plates();
	_setup_growth();
	_make_batches();
	_build_pieces(garment);
	built = true;
	return true;
}

void MathdotLivingClothing3D::_setup_growth() {
	plant_dirty = false;
	if (surface.triangles.is_empty()) {
		return;
	}
	Vector3 from = heart;
	if (from == Vector3()) {
		AABB box(surface.vertices[0].rest, Vector3());
		for (const MathdotGarmentSurface::Vertex &vertex : surface.vertices) {
			box.expand_to(vertex.rest);
		}
		from = box.position + box.size * Vector3(0.5f, 0.75f, 0.5f);
	}
	growth.most_nodes = most_leaves;
	growth.setup(&surface, from, spacing, roots, seed);
	if (!plants) {
		growth.nodes.clear();
	}
}

void MathdotLivingClothing3D::_build_plates() {
	plates.clear();
	braces.clear();
	if (!bark) {
		return;
	}
	RandomPCG dice(seed + 1);
	LocalVector<MathdotGarmentSurface::Place> places;
	surface.scatter(bark_size * 0.47f, dice, 6000, places);
	Skeleton3D *skeleton = ObjectDB::get_instance<Skeleton3D>(skeleton_id);
	for (const MathdotGarmentSurface::Place &place : places) {
		const MathdotGarmentSurface::Triangle &triangle = surface.triangles[place.triangle];
		const MathdotGarmentSurface::Vertex &vertex = surface.vertices[triangle.corners[0]];
		Plate plate;
		plate.place = place;
		plate.position = surface.get_point(place);
		plate.normal = triangle.normal;
		plate.seed = dice.randf();
		plate.bark = vertex.bark;
		if (plate.bark < 0.05f) {
			continue;
		}
		// The grain runs along the limb.
		Vector3 grain = Vector3(0, -1, 0);
		if (skeleton && vertex.bone_count > 0) {
			int strongest = 0;
			for (int i = 1; i < vertex.bone_count; i++) {
				strongest = vertex.weights[i] > vertex.weights[strongest] ? i : strongest;
			}
			const int bone = bind_bones[vertex.bones[strongest]];
			if (bone >= 0) {
				const Vector<int> children = skeleton->get_bone_children(bone);
				if (children.size() == 1) {
					const Vector3 way = skeleton->get_bone_global_rest(children[0]).origin - skeleton->get_bone_global_rest(bone).origin;
					if (way.length() > 0.02f) {
						grain = way.normalized();
						grain = grain.y > 0.3f ? -grain : grain;
					}
				}
			}
		}
		grain = grain.slide(plate.normal);
		grain = grain.length() > 0.05f ? grain.normalized() : plate.normal.get_any_perpendicular();
		grain = grain.rotated(plate.normal, (dice.randf() - 0.5f) * 0.35f);
		plate.along = MathdotPlantGrowth::get_along(surface, place.triangle, grain);

		// How the garment bends across the grain, from the normals around.
		const Vector3 across = grain.cross(plate.normal);
		const Vector3 left = plate.position - across * bark_size * 0.35f;
		const Vector3 right = plate.position + across * bark_size * 0.35f;
		MathdotGarmentSurface::Place a, b;
		if (surface.find_closest(left, plate.normal, triangle.part, bark_size * 0.4f, a) && surface.find_closest(right, plate.normal, triangle.part, bark_size * 0.4f, b)) {
			const float way = (surface.get_point(b) - surface.get_point(a)).dot(across);
			if (way > bark_size * 0.2f) {
				plate.curve = CLAMP((surface.triangles[b.triangle].normal - surface.triangles[a.triangle].normal).dot(across) / way, -2.0f / bark_size, 2.5f / bark_size);
			}
		}
		plates.push_back(plate);
	}
}

void MathdotLivingClothing3D::_make_batches() {
	const char *names[BATCH_MAX] = { "Leaves", "Petals", "Stems", "Berries", "Bark" };
	for (int i = 0; i < BATCH_MAX; i++) {
		Batch &batch = batches[i];
		_use_shared_looks();
		batch.multimesh.instantiate();
		batch.multimesh->set_transform_format(MultiMesh::TRANSFORM_3D);
		batch.multimesh->set_use_colors(true);
		batch.multimesh->set_use_custom_data(true);
		batch.node = memnew(MultiMeshInstance3D);
		batch.node->set_name(names[i]);
		batch.node->set_as_top_level(true);
		batch.node->set_physics_interpolation_mode(PHYSICS_INTERPOLATION_MODE_OFF);
		batch.node->set_visible(false);
		batch.node->set_multimesh(batch.multimesh);
		if (i == BATCH_STEM || i == BATCH_BERRY) {
			batch.node->set_cast_shadows_setting(GeometryInstance3D::SHADOW_CASTING_SETTING_OFF); // Too thin, or hidden in the flower.
		}
		add_child(batch.node, false, INTERNAL_MODE_BACK);
	}
	_update_looks();
}

void MathdotLivingClothing3D::_update_looks() {
	if (!batches[0].node) {
		return;
	}
	const Ref<Mesh> meshes[BATCH_MAX] = {
		leaf_mesh.is_valid() ? leaf_mesh : shared_looks->leaf_mesh,
		petal_mesh.is_valid() ? petal_mesh : shared_looks->petal_mesh,
		shared_looks->stem_mesh,
		shared_looks->berry_mesh,
		bark_mesh.is_valid() ? bark_mesh : shared_looks->bark_mesh,
	};
	const Ref<Material> materials[BATCH_MAX] = {
		leaf_material.is_valid() ? leaf_material : shared_looks->leaf,
		petal_material.is_valid() ? petal_material : shared_looks->petal,
		shared_looks->stem,
		shared_looks->berry,
		bark_material.is_valid() ? bark_material : shared_looks->bark,
	};
	for (int i = 0; i < BATCH_MAX; i++) {
		batches[i].multimesh->set_mesh(meshes[i]);
		batches[i].node->set_material_override(materials[i]);
	}
}

DirectionalLight3D *MathdotLivingClothing3D::_find_sun() {
	if (!sun_path.is_empty()) {
		return Object::cast_to<DirectionalLight3D>(get_node_or_null(sun_path));
	}
	DirectionalLight3D *sun = ObjectDB::get_instance<DirectionalLight3D>(sun_id);
	const uint64_t now = OS::get_singleton()->get_ticks_msec();
	if ((sun && sun->is_visible_in_tree()) || (sun_search != 0 && now < sun_search)) {
		return sun && sun->is_visible_in_tree() ? sun : nullptr;
	}
	// The brightest one. Looking for it goes through the whole scene, so do it rarely.
	sun_search = now + 2000;
	sun = nullptr;
	const TypedArray<Node> found = get_tree()->get_root()->find_children("*", "DirectionalLight3D", true, false);
	for (int i = 0; i < found.size(); i++) {
		DirectionalLight3D *light = Object::cast_to<DirectionalLight3D>(found[i]);
		if (light && light->is_visible_in_tree() && (!sun || light->get_param(Light3D::PARAM_ENERGY) > sun->get_param(Light3D::PARAM_ENERGY))) {
			sun = light;
		}
	}
	sun_id = sun ? sun->get_instance_id() : ObjectID();
	return sun;
}

void MathdotLivingClothing3D::_skin(bool p_points) {
	const MeshInstance3D *garment = ObjectDB::get_instance<MeshInstance3D>(garment_id);
	const Skeleton3D *skeleton = ObjectDB::get_instance<Skeleton3D>(skeleton_id);
	Transform3D to_world = garment->get_global_transform();
	origin = to_world.origin;
	ground = skeleton ? skeleton->get_global_position().y : origin.y;
	to_world.origin = Vector3();
	LocalVector<Transform3D> bones;
	bones.resize(bind_bones.size());
	for (uint32_t i = 0; i < bones.size(); i++) {
		bones[i] = skeleton && bind_bones[i] >= 0 && bind_bones[i] < skeleton->get_bone_count() ? to_world * skeleton->get_bone_global_pose(bind_bones[i]) * bind_poses[i] : to_world;
	}
	if (!p_points) {
		return;
	}
	skinned.resize(mesh_vertices.size());
	for (uint32_t i = 0; i < skinned.size(); i++) {
		const MathdotGarmentSurface::Vertex &vertex = surface.vertices[i];
		if (vertex.bone_count == 0) {
			skinned[i] = to_world.xform(mesh_vertices[i]);
			continue;
		}
		Vector3 at;
		for (int j = 0; j < vertex.bone_count; j++) {
			at += bones[vertex.bones[j]].xform(mesh_vertices[i]) * vertex.weights[j];
		}
		skinned[i] = at;
	}
	_read_cloth();
}

void MathdotLivingClothing3D::_read_cloth() {
	// Any node that tells where the points of a cloth are, and where the bones alone would have them: MathdotCloth3D does.
	Node *cloth = cloth_path.is_empty() ? nullptr : get_node_or_null(cloth_path);
	if (!cloth || !cloth->has_method("get_points") || !cloth->has_method("get_animated_points")) {
		return;
	}
	const PackedVector3Array points = cloth->call("get_points");
	if (points.is_empty()) {
		return;
	}
	if (cloth_tries > 0) {
		// The cloth has its own numbers for the vertices. In the same pose, the same vertices are in the same place.
		// The two may not have seen the same pose yet, so what isn't found is looked for again in the next frames.
		cloth_tries--;
		const PackedVector3Array animated = cloth->call("get_animated_points");
		const float cell = 0.002f;
		HashMap<Vector3i, LocalVector<int>> cells;
		for (int i = 0; i < animated.size(); i++) {
			cells[Vector3i(((animated[i] - origin) / cell).floor())].push_back(i);
		}
		if (cloth_points.size() != skinned.size()) {
			cloth_points.resize(skinned.size());
			for (int &point : cloth_points) {
				point = -1;
			}
		}
		for (uint32_t i = 0; i < skinned.size(); i++) {
			if (cloth_points[i] >= 0) {
				continue;
			}
			float best = cell * cell;
			const Vector3i center = Vector3i((skinned[i] / cell).floor());
			for (int n = 0; n < 27; n++) {
				const LocalVector<int> *list = cells.getptr(center + Vector3i(n % 3 - 1, (n / 3) % 3 - 1, n / 9 - 1));
				if (!list) {
					continue;
				}
				for (int other : *list) {
					const float distance = (animated[other] - origin).distance_squared_to(skinned[i]);
					if (distance < best) {
						best = distance;
						cloth_points[i] = other;
					}
				}
			}
		}
	}
	for (uint32_t i = 0; i < skinned.size(); i++) {
		if (cloth_points[i] >= 0 && cloth_points[i] < points.size()) {
			skinned[i] = points[cloth_points[i]] - origin;
		}
	}
}

MathdotLivingClothing3D::Frame MathdotLivingClothing3D::_get_frame(const MathdotGarmentSurface::Place &p_place, const Vector2 &p_along) const {
	const MathdotGarmentSurface::Triangle &triangle = surface.triangles[p_place.triangle];
	const Vector3 a = skinned[triangle.corners[0]];
	const Vector3 e1 = skinned[triangle.corners[1]] - a;
	const Vector3 e2 = skinned[triangle.corners[2]] - a;
	Frame frame;
	frame.position = a + e1 * p_place.b + e2 * p_place.c;
	frame.normal = e1.cross(e2) * triangle.side;
	const float length = frame.normal.length();
	frame.normal = length > 1e-12f ? frame.normal / length : Vector3(0, 1, 0);
	frame.along = (e1 * p_along.x + e2 * p_along.y).normalized();
	frame.side = frame.along.cross(frame.normal);
	return frame;
}

Vector3 MathdotLivingClothing3D::_get_wind(const Vector3 &p_at) const {
	const float speed = wind.length();
	if (speed < 0.001f) {
		return Vector3();
	}
	// Gusts travel with the wind. Waves of different length, so that it doesn't repeat.
	const Vector3 way = wind / speed;
	const Vector3 at = p_at + origin;
	const float along = at.dot(way) - time * speed;
	const float a = Math::sin(along * 1.1f + at.y * 0.7f);
	const float b = Math::sin(along * 2.63f + at.x * 1.3f - at.z * 0.9f + 1.7f);
	const float c = Math::sin(along * 0.37f + 4.1f);
	const float gust = (a * 0.35f + b * 0.25f + c * 0.4f) * wind_gusts;
	return wind * (1.0f + gust) + Vector3(way.z, 0.3f, -way.x) * (speed * wind_gusts * 0.3f * (a * b));
}

MathdotLivingClothing3D::SwingStep MathdotLivingClothing3D::_make_step(float p_frequency, float p_damping, float p_delta) {
	const float w = p_frequency * float(Math::TAU);
	const float ring = Math::sqrt(1.0f - p_damping * p_damping);
	const float kept = Math::exp(-p_damping * w * p_delta);
	const float c = Math::cos(w * ring * p_delta);
	const float s = Math::sin(w * ring * p_delta) / ring;
	SwingStep step;
	step.keep_place = kept * (c + p_damping * s);
	step.place_from_speed = kept * s / w;
	step.speed_from_place = -kept * s * w;
	step.keep_speed = kept * (c - p_damping * s);
	return step;
}

bool MathdotLivingClothing3D::_is_in_sight(const AABB &p_box) const {
	const float radius = p_box.size.length() * 0.5f + 2.0f; // Its shadow may show although it doesn't.
	for (const Plane &plane : get_viewport()->get_camera_3d()->get_frustum()) {
		if (plane.distance_to(p_box.get_center() + origin) > radius) {
			return false;
		}
	}
	return true;
}

MathdotLivingClothing3D::Detail MathdotLivingClothing3D::_get_detail() {
	Detail now;
	now.seen = is_visible_in_tree();
	const Camera3D *camera = get_viewport()->get_camera_3d();
	if (!now.seen || !camera || skinned.is_empty()) {
		return now;
	}
	AABB box(skinned[0], Vector3());
	for (uint32_t i = 0; i < skinned.size(); i += 7) {
		box.expand_to(skinned[i]);
	}
	seen_box = box;
	now.seen = _is_in_sight(box);
	if (!now.seen) {
		return now;
	}
	const Vector3 eye = camera->get_global_position() - origin;
	const float distance = MAX(0.05f, eye.distance_to(eye.clamp(box.position, box.position + box.size)));
	const Projection view = camera->get_camera_projection();
	const float height = get_viewport()->get_visible_rect().size.y;
	// How high a meter there is on the screen.
	const float pixels = height * 0.5f * view.columns[1][1] / (view.is_orthogonal() ? 1.0f : distance) * detail_bias;
	now.leaf_pixels = leaf_size * pixels;
	now.leaves = CLAMP(now.leaf_pixels / 14.0f, 0.12f, 1.0f);
	now.leaf_scale = 1.0f / Math::sqrt(now.leaves);
	return now;
}

float MathdotLivingClothing3D::_get_bark_at(const Vector3 &p_rest) const {
	float amount = bark_everywhere;
	for (const Brace &one : braces) {
		const float distance = one.center.distance_to(p_rest) / one.radius;
		if (distance >= 1.0f) {
			continue;
		}
		// It starts where the hit will land, and is complete just before it does.
		const float since = (time - one.start) / one.duration;
		const float grown = _smooth(0.0f, 1.0f, (since - 0.5f * distance) / 0.42f);
		const float left = 1.0f - _smooth(0.0f, 1.0f, (time - one.end - (1.0f - distance) * 0.5f) / 0.7f);
		amount = MAX(amount, grown * left * (1.0f - _smooth(0.8f, 1.0f, distance)));
	}
	return amount;
}

bool MathdotLivingClothing3D::_to_rest(const Vector3 &p_world, Vector3 &r_rest) {
	if (built && !plants && plates.is_empty()) {
		_skin(); // Modeled pieces alone don't need these points in every frame.
	}
	const Vector3 at = p_world - origin;
	float best = Math::INF;
	for (uint32_t i = 0; i < skinned.size(); i++) {
		const float distance = skinned[i].distance_squared_to(at);
		if (distance < best) {
			best = distance;
			r_rest = surface.vertices[i].rest;
		}
	}
	return best < Math::INF;
}

void MathdotLivingClothing3D::_begin(BatchKind p_kind) {
	Batch &batch = batches[p_kind];
	batch.count = 0;
	batch.write = batch.capacity > 0 ? batch.buffer.ptrw() : nullptr;
}

LocalVector<MathdotLivingClothing3D *> MathdotLivingClothing3D::everybody;

float *MathdotLivingClothing3D::_make_room(BatchKind p_kind, int p_count) {
	Batch &batch = batches[p_kind];
	if (batch.count + p_count > batch.capacity) {
		// Not much more than needed, because all of it goes to the graphics card.
		batch.capacity = (batch.count + p_count) * 9 / 8 + 32;
		batch.buffer.resize_initialized(batch.capacity * 20);
		batch.write = batch.buffer.ptrw();
	}
	return batch.write + batch.count * 20;
}

void MathdotLivingClothing3D::_write(float *p_to, const Vector3 &p_x, const Vector3 &p_y, const Vector3 &p_z, const Vector3 &p_at, const Color &p_color, float p_a, float p_b, float p_c, float p_d) {
	for (int row = 0; row < 3; row++) {
		p_to[row * 4] = p_x[row];
		p_to[row * 4 + 1] = p_y[row];
		p_to[row * 4 + 2] = p_z[row];
		p_to[row * 4 + 3] = p_at[row];
	}
	p_to[12] = p_color.r;
	p_to[13] = p_color.g;
	p_to[14] = p_color.b;
	p_to[15] = p_color.a;
	p_to[16] = p_a;
	p_to[17] = p_b;
	p_to[18] = p_c;
	p_to[19] = p_d;
}

void MathdotLivingClothing3D::_write_blade(float *p_to, const Vector3 &p_at, float p_size, const Vector3 &p_way, const Vector3 &p_normal, float p_bend, float p_fold, float p_wilt, float p_seed, const Color &p_color) {
	const Vector3 along = p_way.normalized();
	const Vector3 side = along.cross(p_normal).normalized();
	const Vector3 up = side.cross(along);
	_write(p_to, side * p_size, along * p_size, up * p_size, p_at, p_color, p_bend, p_fold, p_wilt, p_seed);
}

bool MathdotLivingClothing3D::_write_stem(float *p_to, const Vector3 &p_from, float p_radius_from, const Vector3 &p_to_end, float p_radius_to, const Color &p_color) {
	const Vector3 way = p_to_end - p_from;
	const float length = way.length();
	if (length < 1e-6f) {
		return false;
	}
	const Vector3 side = (way / length).get_any_perpendicular();
	_write(p_to, side, way, side.cross(way / length), p_from, p_color, p_radius_from, p_radius_to, 0.0f, 0.0f);
	return true;
}

void MathdotLivingClothing3D::_put(BatchKind p_kind, const Vector3 &p_x, const Vector3 &p_y, const Vector3 &p_z, const Vector3 &p_at, const Color &p_color, float p_a, float p_b, float p_c, float p_d) {
	_write(_make_room(p_kind, 1), p_x, p_y, p_z, p_at, p_color, p_a, p_b, p_c, p_d);
	batches[p_kind].count++;
}

void MathdotLivingClothing3D::_put_blade(BatchKind p_kind, const Vector3 &p_at, float p_size, const Vector3 &p_way, const Vector3 &p_normal, float p_bend, float p_fold, float p_wilt, float p_seed, const Color &p_color) {
	_write_blade(_make_room(p_kind, 1), p_at, p_size, p_way, p_normal, p_bend, p_fold, p_wilt, p_seed, p_color);
	batches[p_kind].count++;
}

void MathdotLivingClothing3D::_put_stem(const Vector3 &p_from, float p_radius_from, const Vector3 &p_to, float p_radius_to, const Color &p_color) {
	if (_write_stem(_make_room(BATCH_STEM, 1), p_from, p_radius_from, p_to, p_radius_to, p_color)) {
		batches[BATCH_STEM].count++;
	}
}

// Closes the gaps between those that are drawn.
void MathdotLivingClothing3D::_keep_drawn(BatchKind p_kind, uint8_t p_bit) {
	Batch &batch = batches[p_kind];
	int kept = 0;
	for (uint32_t i = 0; i < drawn.size(); i++) {
		if (drawn[i] & p_bit) {
			if (kept != int(i)) {
				memcpy(batch.write + kept * 20, batch.write + i * 20, 20 * sizeof(float));
			}
			kept++;
		}
	}
	batch.count = kept;
}

void MathdotLivingClothing3D::_finish_batch(BatchKind p_kind) {
	Batch &batch = batches[p_kind];
	batch.node->set_visible(batch.count > 0);
	if (batch.count == 0) {
		return;
	}
	if (batch.capacity > 256 && batch.count < batch.capacity / 2) {
		batch.capacity = batch.count * 9 / 8 + 32;
		batch.buffer.resize(batch.capacity * 20);
		batch.write = batch.buffer.ptrw();
	}
	if (batch.multimesh->get_instance_count() != batch.capacity) {
		batch.multimesh->set_instance_count(batch.capacity);
	}
	AABB box(Vector3(batch.write[3], batch.write[7], batch.write[11]), Vector3());
	for (int i = 1; i < batch.count; i++) {
		const float *w = batch.write + i * 20;
		box.expand_to(Vector3(w[3], w[7], w[11]));
	}
	batch.multimesh->set_custom_aabb(box.grow(0.2f));
	batch.multimesh->set_visible_instance_count(batch.count);
	RenderingServer::get_singleton()->multimesh_set_buffer(batch.multimesh->get_rid(), batch.buffer);
	batch.node->set_global_transform(Transform3D(Basis(), origin));
	batch.node->force_update_transform(); // The scene has sent its changes already, and this one belongs to the same frame.
}

void MathdotLivingClothing3D::_put_flower(const MathdotPlantGrowth::Flower &p_flower, const Frame &p_frame, const Vector3 &p_axis, float p_scale) {
	const Vector3 axis = p_axis;
	const Vector3 across = axis.cross(Math::abs(axis.y) > 0.9f ? Vector3(1, 0, 0) : Vector3(0, 1, 0)).normalized();
	const Vector3 other = axis.cross(across);
	const float size = p_flower.size * (0.35f + 0.65f * p_flower.grown) * p_scale;
	// It stands off the garment, or its petals would open into the body.
	const Vector3 foot = p_frame.position + p_frame.normal * (size * 0.12f);
	const Vector3 center = foot + axis * (size * 0.38f);
	const Color stalk = stem_color.srgb_to_linear();
	_put_stem(p_frame.position, size * 0.05f, center, size * 0.07f, _mix(stalk, Color(0.13f, 0.062f, 0.025f), p_flower.wilt));

	const float seed_here = p_flower.seed;
	const Color cup = _mix(Color(0.07f, 0.15f, 0.04f), Color(0.62f, 0.13f, 0.03f), p_flower.lost);
	const float hip = size * (0.2f + 0.1f * p_flower.lost) * (1.0f - p_flower.hip * p_flower.hip);
	_put(BATCH_BERRY, across * hip, axis * hip, other * hip, center, cup, 0, 0, 0, 0);
	if (p_flower.hip > 0.0f) {
		return;
	}
	const Color base = petal_color.srgb_to_linear();
	// Each flower keeps the color of the mood in which it budded.
	Color color = p_flower.mood < 0.0f ? _mix(base, Color(0.6f, 0.5f, 0.42f), -p_flower.mood * 1.6f) : _mix(base, _mix(base, Color(1, 1, 1), 0.35f), p_flower.mood);
	color = color * (0.85f + 0.3f * seed_here);
	const int count = p_flower.petals;
	const int shown = int(Math::ceil(count * (1.0f - p_flower.lost)));
	// Every second or third petal is enough from afar. Not all flowers change at once.
	const float height = p_flower.size / MAX(leaf_size, 0.0001f) * detail.leaf_pixels * (0.8f + 0.4f * seed_here);
	const int step = height > 11.0f ? 1 : (height > 5.0f ? 2 : 3);
	const float larger = Math::sqrt(float(step));
	for (int k = 0; k < shown; k += step) {
		const float f = (k + 0.5f) / count;
		const float turn = k * 2.399963f + seed_here * 6.0f; // The golden angle.
		const Vector3 out = across * Math::cos(turn) + other * Math::sin(turn);
		const float open = _smooth(0.0f, 1.0f, p_flower.open * 1.7f - (1.0f - f) * 0.75f);
		const float tilt = Math::lerp(0.1f + 0.05f * f, Math::lerp(0.22f, 1.4f, f), open) + p_flower.wilt * f * 0.5f;
		const float c = Math::cos(tilt), s = Math::sin(tilt);
		const float shade = 0.72f + 0.5f * f;
		_put_blade(BATCH_PETAL, center + out * (size * 0.13f * f) + axis * (size * 0.15f * (1.0f - f)), size * Math::lerp(0.55f, 1.02f, f) * Math::lerp(larger, 1.0f, f), axis * c + out * s, axis * s - out * c, Math::lerp(-0.75f, 0.75f, open * f), Math::lerp(0.75f, 0.22f, open), p_flower.wilt * 0.7f, seed_here, Color(color.r * shade, color.g * shade, color.b * shade));
	}
}

void MathdotLivingClothing3D::_swing(Vector3 &r_swing, Vector3 &r_speed, Vector3 &r_last_position, Vector3 &r_last_speed, const Vector3 &p_position, float p_length, float p_seed, float p_delta, const Vector3 &p_shift, bool p_first, Vector3 *r_air) {
	// The garment pulls the stalk along, and the blade stays behind.
	Vector3 speed;
	if (r_last_position.x != Math::INF && !p_first && p_delta > 0.0f) {
		speed = (p_position - r_last_position + p_shift) / p_delta;
		Vector3 jerk = speed - r_last_speed;
		if (jerk.length_squared() > 15.0f * 15.0f) {
			jerk = Vector3(); // It was put somewhere else.
			r_speed = Vector3();
		}
		r_speed -= jerk * (0.6f / MAX(p_length, 0.01f) * sway);
	}
	r_last_position = p_position;
	r_last_speed = speed;
	if (pending_shake > 0.0f) {
		// Its own dice for each leaf, because several threads come here.
		const uint32_t dice = hash_murmur3_one_float(p_seed, uint32_t(time * 1000.0f));
		r_speed += Vector3((dice & 1023) / 1023.0f - 0.5f, ((dice >> 10) & 1023) / 1023.0f - 0.5f, ((dice >> 20) & 1023) / 1023.0f - 0.5f) * (pending_shake * 60.0f);
	}
	const Vector3 air = _get_wind(p_position) - speed;
	const float air_speed = air.length();
	// The push grows with the square of the wind, until the leaf lies in it.
	const Vector3 push = air_speed > 0.001f ? air / air_speed * (1.1f * air_speed * air_speed / (air_speed * air_speed + 49.0f) * sway) : Vector3();
	const SwingStep &step = leaf_steps[int(p_seed * (SWING_KINDS - 0.001f))];
	const Vector3 away = r_swing - push;
	r_swing = push + away * step.keep_place + r_speed * step.place_from_speed;
	r_speed = away * step.speed_from_place + r_speed * step.keep_speed;
	if (r_air) {
		*r_air = air;
	}
}

void MathdotLivingClothing3D::_grow_piece(Piece &r_piece, float p_delta) const {
	if (r_piece.size >= 1.0f || growth.sap <= 0.15f) {
		return;
	}
	if (r_piece.size <= 0.0f) {
		r_piece.brown = 0.0f;
	}
	const float step = p_delta * growth.pace / MathdotPlantGrowth::USUAL_PACE;
	r_piece.wait -= step;
	if (r_piece.wait <= 0.0f) {
		r_piece.size = MIN(1.0f, r_piece.size + step * 0.3f);
	}
}

bool MathdotLivingClothing3D::_is_vine_surface(int p_surface) const {
	return vine_surfaces.has(p_surface) && !_is_piece_surface(p_surface);
}

bool MathdotLivingClothing3D::_is_piece_surface(int p_surface) const {
	return leaf_surfaces.has(p_surface) || petal_surfaces.has(p_surface) || thorn_surfaces.has(p_surface);
}

void MathdotLivingClothing3D::_drop_pieces() {
	MeshInstance3D *garment = ObjectDB::get_instance<MeshInstance3D>(garment_id);
	const ClothHold hold(this, own_mesh.is_valid() ? garment : nullptr);
	if (garment && own_mesh.is_valid() && garment->get_mesh() == own_mesh) {
		garment->set_mesh(source_mesh);
		for (uint32_t i = 0; i < dry_materials.size(); i++) {
			if (dry_materials[i].is_valid() && int(i) < garment->get_surface_override_material_count()) {
				garment->set_surface_override_material(i, own_overrides[i]);
			}
		}
	}
	if (own_skeleton.is_valid()) {
		if (garment) {
			const Ref<SkinReference> skin = garment->get_skin_reference();
			RenderingServer::get_singleton()->instance_attach_skeleton(garment->get_instance(), skin.is_valid() ? skin->get_skeleton() : RID());
			RenderingServer::get_singleton()->instance_set_extra_visibility_margin(garment->get_instance(), garment->get_extra_cull_margin());
		}
		RenderingServer::get_singleton()->free_rid(own_skeleton);
		own_skeleton = RID();
	}
	own_mesh.unref();
	source_mesh.unref();
	dry_materials.clear();
	own_overrides.clear();
	pieces.clear();
}

void MathdotLivingClothing3D::_build_pieces(MeshInstance3D *p_garment) {
	if (leaf_surfaces.is_empty() && petal_surfaces.is_empty() && thorn_surfaces.is_empty() && vine_surfaces.is_empty()) {
		return;
	}
	Ref<Mesh> mesh = p_garment->get_mesh();
	Ref<ArrayMesh> made;
	made.instantiate();
	for (int i = 0; i < mesh->get_blend_shape_count(); i++) {
		made->add_blend_shape(mesh->get_blend_shape_name(i));
	}
	Ref<ArrayMesh> array_mesh = mesh;
	if (array_mesh.is_valid()) {
		made->set_blend_shape_mode(array_mesh->get_blend_shape_mode());
	}
	RandomPCG dice(seed + 2);
	const float scale = p_garment->get_global_basis().get_scale_abs().x;
	for (int s = 0; s < mesh->get_surface_count(); s++) {
		Array arrays = mesh->surface_get_arrays(s);
		const PackedVector3Array points = arrays[Mesh::ARRAY_VERTEX];
		const PackedVector3Array normals = arrays[Mesh::ARRAY_NORMAL];
		const PackedVector2Array uvs = arrays[Mesh::ARRAY_TEX_UV];
		PackedInt32Array bones = arrays[Mesh::ARRAY_BONES];
		PackedFloat32Array weights = arrays[Mesh::ARRAY_WEIGHTS];
		const PackedInt32Array indices = arrays[Mesh::ARRAY_INDEX];
		const int count = points.size();
		const bool alive = _is_piece_surface(s) && mesh->surface_get_primitive_type(s) == Mesh::PRIMITIVE_TRIANGLES;
		if (alive && count > 0) {
			// Vertices that hang together are one piece.
			LocalVector<int> group;
			group.resize(count);
			HashMap<Vector3i, int> known;
			for (int i = 0; i < count; i++) {
				group[i] = known.insert(Vector3i((points[i] * 20000.0f).round()), i, false)->value;
			}
			auto find = [&](int p_from) {
				while (group[p_from] != p_from) {
					group[p_from] = group[group[p_from]];
					p_from = group[p_from];
				}
				return p_from;
			};
			const int corners = indices.is_empty() ? count : indices.size();
			for (int i = 0; i + 2 < corners; i += 3) {
				const int a = find(indices.is_empty() ? i : indices[i]);
				group[find(indices.is_empty() ? i + 1 : indices[i + 1])] = a;
				group[find(indices.is_empty() ? i + 2 : indices[i + 2])] = a;
			}
			HashMap<int, LocalVector<int>> members;
			for (int i = 0; i < count; i++) {
				members[find(i)].push_back(i);
			}
			const int each = bones.size() / count;
			int wide = each;
			if (wide == 0) {
				wide = 4;
				bones.resize_initialized(count * 4);
				weights.resize_initialized(count * 4);
			}
			LocalVector<const LocalVector<int> *> pieces_here;
			LocalVector<Vector3> ends_here;
			LocalVector<Vector3> outward_here;
			LocalVector<int> turned;
			float votes = 0.0f;
			for (const KeyValue<int, LocalVector<int>> &entry : members) {
				const LocalVector<int> &own = entry.value;
				Piece piece;
				piece.kind = leaf_surfaces.has(s) ? PIECE_LEAF : (petal_surfaces.has(s) ? PIECE_PETAL : PIECE_THORN);
				piece.seed = dice.randf();
				// A texture nearly always runs along the leaf, from the stalk to the tip or back.
				Vector3 ends[2];
				bool by_texture = false;
				if (uvs.size() == count) {
					float low = uvs[own[0]].y;
					float high = low;
					for (int i : own) {
						low = MIN(low, uvs[i].y);
						high = MAX(high, uvs[i].y);
					}
					const float edge = (high - low) * 0.02f;
					int found[2] = {};
					for (int i : own) {
						for (int k = 0; k < 2; k++) {
							if (Math::abs(uvs[i].y - (k == 0 ? low : high)) <= edge) {
								ends[k] += points[i];
								found[k]++;
							}
						}
					}
					ends[0] /= found[0];
					ends[1] /= found[1];
					by_texture = high - low > 0.0001f && ends[0].distance_squared_to(ends[1]) > 1e-8f;
				}
				if (!by_texture) {
					// Otherwise the longest way through it: from the point farthest from the middle to the one farthest from that.
					Vector3 middle;
					for (int i : own) {
						middle += points[i];
					}
					middle /= own.size();
					for (int k = 0; k < 2; k++) {
						const Vector3 start = k == 0 ? middle : ends[0];
						for (int i : own) {
							if (i == own[0] || points[i].distance_squared_to(start) > ends[k].distance_squared_to(start)) {
								ends[k] = points[i];
							}
						}
					}
				}
				// The stalk is the end closer to the garment underneath.
				Vector3 outward;
				float gap[2] = { 1e9f, 1e9f };
				const Vector3 to_scale = p_garment->get_global_basis().get_scale_abs();
				for (int k = 0; k < 2; k++) {
					const Vector3 at = ends[k] * to_scale;
					for (float reach = 0.03f; reach < 0.3f; reach *= 3.0f) {
						MathdotGarmentSurface::Place place;
						// Look from both sides, because the piece may lean either way.
						bool found = false;
						for (const Vector3 &side : { Vector3(1, 0, 0), Vector3(-1, 0, 0) }) {
							MathdotGarmentSurface::Place here;
							if (surface.find_closest(at, side, UINT32_MAX, reach, here)) {
								const float distance = surface.get_point(here).distance_to(at);
								if (distance < gap[k]) {
									gap[k] = distance;
									place = here;
									found = true;
								}
							}
						}
						if (found) {
							outward += surface.triangles[place.triangle].normal;
							break;
						}
					}
				}
				pieces_here.push_back(&entry.value);
				ends_here.push_back(ends[0]);
				ends_here.push_back(ends[1]);
				outward_here.push_back(outward);
				pieces.push_back(piece);
				// All pieces that share a texture point the same way in it, so they vote.
				turned.push_back(by_texture ? 2 : gap[1] < gap[0]);
				votes += by_texture ? SIGN(gap[0] - gap[1]) : 0.0f;
			}
			for (uint32_t n = 0; n < pieces_here.size(); n++) {
				const LocalVector<int> &own = *pieces_here[n];
				const uint32_t number = pieces.size() - pieces_here.size() + n;
				Piece &piece = pieces[number];
				const Vector3 outward = outward_here[n];
				const int from = turned[n] == 2 ? votes > 0.0f : turned[n];
				piece.stalk = ends_here[n * 2 + from];
				piece.way = ends_here[n * 2 + 1 - from] - piece.stalk;
				int root = own[0];
				for (int i : own) {
					root = points[i].distance_squared_to(piece.stalk) < points[root].distance_squared_to(piece.stalk) ? i : root;
				}
				piece.length = MAX(piece.way.length() * scale, 0.001f);
				piece.way = piece.way.normalized();
				Vector3 up;
				for (int i : own) {
					const Vector3 normal = i < normals.size() ? normals[i] : Vector3();
					up += normal.dot(up) >= 0.0f ? normal : -normal;
				}
				up = up.slide(piece.way);
				piece.up = up.length() > 0.01f ? up.normalized() : piece.way.get_any_perpendicular();
				piece.out = outward.length() > 0.01f ? outward.normalized() : piece.up;
				piece.up = piece.up.dot(piece.out) < 0.0f ? -piece.up : piece.up;

				// It is stiff: all of it follows the bones that the stalk follows.
				float sum = 0.0f;
				for (int j = 0; j < MIN(each, MathdotGarmentSurface::MOST_BONES); j++) {
					const float weight = weights[root * each + j];
					if (weight > 0.0f && bones[root * each + j] < int(bind_bones.size())) {
						piece.bones[piece.bone_count] = bones[root * each + j];
						piece.weights[piece.bone_count++] = weight;
						sum += weight;
					}
				}
				for (int j = 0; j < piece.bone_count; j++) {
					piece.weights[j] /= sum;
				}
				for (int i : own) {
					for (int j = 0; j < wide; j++) {
						bones.write[i * wide + j] = j == 0 ? bind_bones.size() + number : 0;
						weights.write[i * wide + j] = j == 0 ? 1.0f : 0.0f;
					}
				}
			}
			arrays[Mesh::ARRAY_BONES] = bones;
			arrays[Mesh::ARRAY_WEIGHTS] = weights;
		}
		const uint64_t format = mesh->surface_get_format(s);
		uint64_t flags = format & Mesh::ARRAY_FLAG_USE_8_BONE_WEIGHTS;
		for (int i = 0; i < 4; i++) {
			const int shift = Mesh::ARRAY_FORMAT_CUSTOM_BASE + i * Mesh::ARRAY_FORMAT_CUSTOM_BITS;
			flags |= format & (uint64_t(Mesh::ARRAY_FORMAT_CUSTOM_MASK) << shift);
		}
		if (_is_vine_surface(s) && normals.size() == count) {
			// The vines need to know where they are on the garment, however it bends.
			const Vector3 size = p_garment->get_global_basis().get_scale_abs();
			PackedFloat32Array places, ways;
			places.resize(count * 3);
			ways.resize(count * 3);
			for (int i = 0; i < count; i++) {
				for (int j = 0; j < 3; j++) {
					places.write[i * 3 + j] = points[i][j] * size[j];
					ways.write[i * 3 + j] = normals[i][j];
				}
			}
			arrays[Mesh::ARRAY_CUSTOM0] = places;
			arrays[Mesh::ARRAY_CUSTOM1] = ways;
			for (int shift : { Mesh::ARRAY_FORMAT_CUSTOM0_SHIFT, Mesh::ARRAY_FORMAT_CUSTOM1_SHIFT }) {
				flags = (flags & ~(uint64_t(Mesh::ARRAY_FORMAT_CUSTOM_MASK) << shift)) | (uint64_t(Mesh::ARRAY_CUSTOM_RGB_FLOAT) << shift);
			}
		}
		made->add_surface_from_arrays(mesh->surface_get_primitive_type(s), arrays, mesh->surface_get_blend_shape_arrays(s), mesh->surface_get_lods(s), flags);
		ERR_FAIL_COND(made->get_surface_count() != s + 1);
		made->surface_set_material(s, mesh->surface_get_material(s));
	}
	if (pieces.is_empty() && vine_surfaces.is_empty()) {
		return;
	}
	const Vector3 from = growth.get_heart();
	const Vector3 to_scale = p_garment->get_global_basis().get_scale_abs();
	float farthest = 0.001f;
	for (const Piece &piece : pieces) {
		farthest = MAX(farthest, (piece.stalk * to_scale).distance_to(from));
	}
	for (Piece &piece : pieces) {
		piece.far_out = (piece.stalk * to_scale).distance_to(from) / farthest;
		piece.uneven = MathdotPlantGrowth::get_uneven(piece.stalk * to_scale, piece.seed, piece.far_out);
	}

	source_mesh = mesh;
	own_mesh = made;
	p_garment->set_mesh(own_mesh);
	for (int s = 0; s < own_mesh->get_surface_count(); s++) {
		const Ref<Material> override = p_garment->get_surface_override_material(s);
		own_overrides.push_back(override);
		dry_materials.push_back(Ref<Material>());
		const Ref<BaseMaterial3D> base = override.is_valid() ? override : own_mesh->surface_get_material(s);
		if (_is_piece_surface(s) && base.is_valid()) {
			// A copy that turns brown when the plant withers.
			dry_materials[s] = base->duplicate();
			p_garment->set_surface_override_material(s, dry_materials[s]);
		} else if (_is_vine_surface(s)) {
			Ref<ShaderMaterial> vines;
			vines.instantiate();
			vines->set_shader(shared_looks->vines);
			dry_materials[s] = vines;
			p_garment->set_surface_override_material(s, vines);
		}
	}
	_update_vines(true);
	if (pieces.is_empty()) {
		return;
	}
	RenderingServer *server = RenderingServer::get_singleton();
	own_skeleton = server->skeleton_create();
	server->skeleton_allocate_data(own_skeleton, bind_bones.size() + pieces.size());
	server->instance_attach_skeleton(p_garment->get_instance(), own_skeleton);
	server->instance_set_extra_visibility_margin(p_garment->get_instance(), p_garment->get_extra_cull_margin() + 0.1f);
}

void MathdotLivingClothing3D::_update_pieces(float p_delta, const Vector3 &p_to_sun, float p_brightness, bool p_first, bool p_seen) {
	if (pieces.is_empty()) {
		return;
	}
	const MeshInstance3D *garment = ObjectDB::get_instance<MeshInstance3D>(garment_id);
	const Skeleton3D *skeleton = ObjectDB::get_instance<Skeleton3D>(skeleton_id);
	RenderingServer *server = RenderingServer::get_singleton();
	Transform3D to_world = garment->get_global_transform();
	to_world.origin = Vector3();
	const Basis to_mesh = to_world.basis.inverse();
	LocalVector<Transform3D> bones;
	bones.resize(bind_bones.size());
	for (uint32_t i = 0; i < bones.size(); i++) {
		bones[i] = skeleton && bind_bones[i] >= 0 && bind_bones[i] < skeleton->get_bone_count() ? skeleton->get_bone_global_pose(bind_bones[i]) * bind_poses[i] : Transform3D();
		server->skeleton_bone_set_transform(own_skeleton, i, bones[i]);
	}
	const Vector3 shift = p_first ? Vector3() : origin - last_origin;
	const Vector3 scale = garment->get_global_basis().get_scale_abs();
	const bool any_bark = bark && (bark_everywhere > 0.0f || !braces.is_empty());
	const Color green = leaf_color.srgb_to_linear();
	float dry = 0.0f;
	for (uint32_t i = 0; i < pieces.size(); i++) {
		Piece &piece = pieces[i];
		Transform3D pose;
		if (piece.bone_count > 0) {
			pose.basis = Basis(Vector3(), Vector3(), Vector3());
			for (int j = 0; j < piece.bone_count; j++) {
				const Transform3D &bone = bones[piece.bones[j]];
				for (int row = 0; row < 3; row++) {
					pose.basis.rows[row] += bone.basis.rows[row] * piece.weights[j];
				}
				pose.origin += bone.origin * piece.weights[j];
			}
		}
		const Vector3 rest = piece.stalk * scale;
		const Vector2 heard = growth.get_heard(rest.distance_to(growth.get_heart()));
		if (piece.kind == PIECE_THORN && heard.y == 0.0f && piece.size == 1.0f && !any_bark && growth.sap == 1.0f && growth.gloom == 0.0f && piece.wilt == 0.0f) {
			server->skeleton_bone_set_transform(own_skeleton, bones.size() + i, pose); // A thorn at rest.
			continue;
		}
		pose = to_world * pose;
		const Vector3 position = pose.xform(piece.stalk);
		const Vector3 way = pose.basis.xform(piece.way).normalized();
		const Vector3 up = pose.basis.xform(piece.up).slide(way).normalized();
		const Vector3 side = way.cross(up);
		const Vector3 out = pose.basis.xform(piece.out).normalized();

		// The far ends go without sap first. A piece that fell grows back.
		const float thirst = _smooth(0.0f, 0.42f, 0.42f - growth.sap * (1.25f - 0.55f * piece.far_out) + (growth.sap < 0.999f ? piece.seed * 0.06f : 0.0f));
		piece.wilt = growth.get_wither_step(piece.wilt, MAX(thirst, growth.get_gloom(piece.uneven)), piece.seed, p_delta);
		piece.brown = growth.get_brown_step(piece.wilt, piece.brown, piece.seed, p_delta);
		dry += MAX(piece.brown, piece.wilt * 0.6f);
		if (piece.kind != PIECE_THORN && piece.size > 0.3f && piece.brown > 0.55f + piece.seed * 0.45f) {
			piece.size = 0.0f;
			if (p_seen && bits.size() < 400) {
				Bit bit;
				bit.kind = piece.kind == PIECE_PETAL ? BATCH_PETAL : BATCH_LEAF;
				bit.position = origin + position;
				bit.angle = piece.seed * 6.0f;
				bit.spin = piece.seed * 5.0f - 2.5f;
				bit.seed = piece.seed;
				bit.size = MIN(piece.length, 0.08f);
				bit.color = piece.kind == PIECE_PETAL ? _mix(petal_color.srgb_to_linear(), Color(0.07f, 0.012f, 0.014f), piece.brown) : _dry_leaf(green, 1.0f, piece.brown, piece.seed);
				bits.push_back(bit);
			}
		} else if (piece.wilt < 0.3f) {
			_grow_piece(piece, p_delta);
		}

		_swing(piece.swing, piece.swing_speed, piece.last_position, piece.last_speed, position, piece.length, piece.seed, p_delta, shift, p_first);
		const Vector3 local_sun = Vector3(p_to_sun.dot(side), p_to_sun.dot(way), p_to_sun.dot(up));
		const float received = p_brightness * (0.3f + 0.7f * _smooth(-0.3f, 0.5f, p_to_sun.dot(out)));
		MathdotPlantGrowth::turn_to_sun(piece.facing, Vector3(0, 0, 1), local_sun, received * (1.0f - piece.wilt), growth.sun_follow, growth.sun_time * (0.7f + 0.6f * piece.seed), p_delta);

		const float bark_here = any_bark ? _get_bark_at(rest) : 0.0f;
		const float fold = MAX(growth.get_fold(rest), bark_here);
		float size = piece.size * (1.0f - 0.1f * piece.wilt) * (1.0f - 0.75f * bark_here);
		float narrow = 1.0f;
		Vector3 new_way = way;
		Vector3 new_up = up;
		if (piece.kind == PIECE_THORN) {
			size = piece.size * (1.0f + 1.5f * heard.y);
		} else {
			// Modeled pieces keep more of their place than grown ones: they lie as somebody laid them.
			const float awake = (1.0f - fold) * (1.0f - 0.6f * heard.y);
			const Vector3 facing = (side * piece.facing.x + way * piece.facing.y + up * piece.facing.z).normalized();
			const Vector3 goal = up.lerp(facing, 0.5f * awake).normalized();
			new_way = _turn_along(way, up, goal);
			new_up = goal;
			float lift = 0.0f; // Away from the garment.
			if (piece.kind == PIECE_PETAL) {
				const float close = MAX(heard.y, MAX(-heard.x, fold * 0.7f));
				lift = 0.7f * close;
				narrow = 1.0f - 0.35f * close;
				if (heard.x > 0.0f) {
					lift += 0.3f * heard.x;
					size *= 1.0f + 0.12f * heard.x;
				}
			} else {
				lift = -0.3f * fold - 0.2f * heard.y;
				narrow = 1.0f - 0.6f * MAX(fold, heard.y * 0.35f);
			}
			new_way += out * lift + _soften(piece.swing) * 0.8f + Vector3(0, -1, 0) * (0.9f * piece.wilt);
			narrow *= 1.0f - 0.2f * piece.wilt;
			// Never deeper into the garment than it was modeled.
			const float least = MIN(way.dot(out), 0.05f) + 0.4f * piece.wilt;
			const float into = new_way.normalized().dot(out);
			if (into < least) {
				new_way += out * ((least - into) * new_way.length());
			}
		}
		new_way = new_way.normalized();
		Vector3 new_side = new_way.cross(new_up);
		new_side = new_side.length_squared() > 1e-6f ? new_side.normalized() : side;
		new_up = new_side.cross(new_way);
		// From the piece's own axes, as posed, to the new ones.
		const Basis turned = Basis(new_side * (narrow * size), new_way * size, new_up * size) * Basis(side, way, up).transposed();
		Transform3D moved;
		moved.basis = to_mesh * turned * pose.basis;
		moved.origin = to_mesh.xform(position) - moved.basis.xform(piece.stalk);
		server->skeleton_bone_set_transform(own_skeleton, bones.size() + i, moved);
	}
	dry /= pieces.size();
	for (uint32_t s = 0; s < dry_materials.size(); s++) {
		const Ref<BaseMaterial3D> material = dry_materials[s];
		const Ref<BaseMaterial3D> before = own_overrides[s].is_valid() ? own_overrides[s] : own_mesh->surface_get_material(s);
		if (material.is_valid() && before.is_valid() && !thorn_surfaces.has(s)) {
			const Color fresh = before->get_albedo();
			const Color faded = petal_surfaces.has(s) ? Color(0.22f, 0.13f, 0.12f, 1.0f) : Color(1.3f, 0.52f, 0.6f, 1.0f);
			Color now = fresh.lerp(fresh * faded, CLAMP(dry * 1.3f, 0.0f, 1.0f));
			now.a = fresh.a;
			if (!material->get_albedo().is_equal_approx(now)) {
				material->set_albedo(now);
			}
		}
	}
}

void MathdotLivingClothing3D::_update_vines(bool p_all) {
	if (vine_surfaces.is_empty() || (!p_all && Math::abs(growth.average_wilt - shown_wilt) < 0.004f)) {
		return;
	}
	shown_wilt = growth.average_wilt;
	for (const Ref<Material> &one : dry_materials) {
		const Ref<ShaderMaterial> vines = one;
		if (vines.is_valid() && vines->get_shader() == shared_looks->vines) {
			vines->set_shader_parameter("withered", shown_wilt);
			vines->set_shader_parameter("vine_color", vine_color);
			vines->set_shader_parameter("vine_width", vine_width);
		}
	}
}

void MathdotLivingClothing3D::set_vine_color(const Color &p_color) {
	vine_color = p_color;
	_update_vines(true);
}

void MathdotLivingClothing3D::set_vine_width(float p_width) {
	vine_width = MAX(p_width, 0.001f);
	_update_vines(true);
}

PackedVector3Array MathdotLivingClothing3D::get_piece_stalks() const {
	PackedVector3Array stalks;
	for (const Piece &piece : pieces) {
		stalks.push_back(piece.stalk);
	}
	return stalks;
}

void MathdotLivingClothing3D::_update_bits(float p_delta) {
	for (uint32_t i = bits.size(); i-- > 0;) {
		Bit &bit = bits[i];
		bit.age += p_delta;
		if (bit.age > 14.0f) {
			bits.remove_at_unordered(i);
			continue;
		}
		if (!bit.lies) {
			// Leaves float down with the air, bark drops.
			if (bit.kind == BATCH_BARK) {
				bit.speed.y -= 9.8f * p_delta;
			} else {
				const Vector3 air = _get_wind(bit.position - origin) + Vector3(Math::sin(bit.age * 5.0f + bit.seed * 9.0f) * 0.35f, -0.75f, Math::cos(bit.age * 4.1f + bit.seed * 17.0f) * 0.35f);
				bit.speed += (air - bit.speed) * (1.0f - Math::exp(-p_delta * 4.0f));
			}
			bit.position += bit.speed * p_delta;
			bit.angle += bit.spin * p_delta;
			if (bit.position.y < ground + 0.01f) {
				bit.position.y = ground + 0.006f + bit.seed * 0.004f;
				bit.lies = true;
			}
		}
		const float shake_off = bit.lies ? 0.1f : 1.0f;
		const Vector3 up = Vector3(Math::sin(bit.angle * 1.7f) * shake_off, 1.0f, Math::cos(bit.angle * 1.3f) * shake_off).normalized();
		const Vector3 way = Vector3(Math::cos(bit.angle), 0.0f, Math::sin(bit.angle)).slide(up).normalized();
		const float size = bit.size * (1.0f - _smooth(11.0f, 14.0f, bit.age));
		if (size <= 0.0f) {
			continue;
		}
		const Vector3 at = bit.position - origin;
		if (bit.kind == BATCH_BARK) {
			_put(BATCH_BARK, way.cross(up) * (size * 0.6f), way * size, up * (bark_thickness * 0.6f), at, bit.color, 0.3f, bit.seed, 1.0f, bark_thickness / MAX(size, 0.001f));
		} else {
			const float dry = _smooth(5.0f, 11.0f, bit.age);
			_put_blade(bit.kind, at, size, way, up, bit.kind == BATCH_LEAF ? 0.4f : -0.4f, 0.2f, dry * 0.6f, bit.seed, _mix(bit.color, Color(0.12f, 0.06f, 0.03f), dry));
		}
	}
}

void MathdotLivingClothing3D::_update_nodes(uint32_t p_part) {
	const uint32_t last = MIN((p_part + 1) * NODES_IN_PART, growth.nodes.size());
	const Vector3 down = Vector3(0, -1, 0);
	const Vector3 &to_sun = job.to_sun;
	const float brightness = job.brightness;
	const float pixels = detail.leaf_pixels / MAX(leaf_size, 0.0001f);
	for (uint32_t i = p_part * NODES_IN_PART; i < last; i++) {
		MathdotPlantGrowth::Node &node = growth.nodes[i];
		drawn[i] = 0;
		const float radius = MIN(0.006f, (0.03f + 0.018f * Math::sqrt(node.load)) * spacing);
		const bool stem_shown = radius * 2.0f * pixels > 0.3f;
		// Far away, fewer and larger leaves cover as much. Each comes and goes slowly.
		const float turn = Math::fposmod(node.seed * 97.13f, 1.0f);
		const float shown = detail.leaves >= 1.0f ? 1.0f : _smooth(0.0f, 0.15f, detail.leaves * 1.15f - turn) * detail.leaf_scale;
		if (shown <= 0.0f && !stem_shown && node.flower == MathdotPlantGrowth::NONE) {
			node.last_position.x = Math::INF; // It starts anew when it is wanted.
			continue;
		}
		const Frame frame = _get_frame(node.place, node.along);

		// Where the light is for this leaf, and how much of it the leaf gets. The far side of the body lies in shade.
		node.sun = Vector3(to_sun.dot(frame.side), to_sun.dot(frame.along), to_sun.dot(frame.normal)) * brightness;
		const float received = brightness * (0.3f + 0.7f * _smooth(-0.3f, 0.5f, to_sun.dot(frame.normal)));
		node.light += (received - node.light) * (1.0f - job.keep_light);
		const Vector3 local_sun = Vector3(to_sun.dot(frame.side), to_sun.dot(frame.along), to_sun.dot(frame.normal));
		MathdotPlantGrowth::turn_to_sun(node.facing, Vector3(0, 0, 1), local_sun, received * (1.0f - node.wilt), growth.sun_follow, growth.sun_time * (0.7f + 0.6f * node.seed), job.delta);

		Vector3 air;
		_swing(node.swing, node.swing_speed, node.last_position, node.last_speed, frame.position, leaf_size, node.seed, job.delta, job.shift, job.first, &air);
		const float air_speed = air.length();

		if (!detail.seen) {
			continue;
		}
		const float bark_here = job.any_bark ? _get_bark_at(node.position) : 0.0f;
		const float wilt = node.wilt;
		if (node.parent != MathdotPlantGrowth::NONE && stem_shown) {
			const MathdotPlantGrowth::Node &parent = growth.nodes[node.parent];
			const float radius_from = MIN(0.006f, (0.03f + 0.018f * Math::sqrt(parent.load)) * spacing);
			const Frame from = _get_frame(parent.place, parent.along); // It may be another thread's.
			const Vector3 a = from.position + from.normal * radius_from;
			const Vector3 b = frame.position + frame.normal * radius;
			drawn[i] |= 2 * _write_stem(job.stems + i * 20, a, radius_from, a.lerp(b, node.stem), radius * node.stem, _mix(_mix(Color(0.08f, 0.13f, 0.03f), job.wood, _smooth(2.0f, 9.0f, growth.time - node.born)), Color(0.1f, 0.06f, 0.03f), node.brown));
		}
		const Vector2 heard = growth.get_heard(node.heart_distance);
		const float fold = MAX(node.fold, bark_here);
		const Vector3 facing = frame.side * node.facing.x + frame.along * node.facing.y + frame.normal * node.facing.z;
		const Vector3 swing = _soften(node.swing);
		if (node.leaf && shown > 0.0f) {
			const float lift = CLAMP(0.36f + heard.x * 0.18f - heard.y * 0.3f - fold * 0.3f + node.seed * 0.15f - wilt * 0.2f, 0.04f, 1.0f);
			Vector3 way = (frame.along + frame.side * (node.side * (0.62f + node.seed * 0.4f)) + frame.normal * lift + down * (0.4f + wilt * 1.6f)).normalized();
			Vector3 up = (frame.normal + down * -0.12f).normalized();
			const float awake = (1.0f - fold) * (1.0f - 0.6f * heard.y);
			const Vector3 goal = frame.normal.lerp(facing, awake).normalized();
			way = _turn_along(way, frame.normal, goal);
			up = _turn_along(up, frame.normal, goal);
			// Dry leaves are stiff and light and rattle more.
			way += swing * (1.0f + wilt * 0.4f);
			const float flutter = MIN(air_speed / 9.0f, 1.0f) * 0.4f * sway;
			up += way.cross(up) * (Math::sin(time * (17.0f + node.seed * 9.0f) + node.seed * 40.0f) * flutter);
			const float into = way.normalized().dot(frame.normal);
			const float least = 0.06f + 0.42f * wilt; // Hanging leaves stand off, or they would curl into the garment.
			if (into < least) {
				way += frame.normal * ((least - into) * way.length());
			}
			const float young = 1.0f - _smooth(1.5f, 9.0f, growth.time - node.born);
			const float shade = 0.85f + 0.3f * node.seed;
			const float size = leaf_size * (0.75f + 0.5f * node.seed) * (0.8f + 0.3f * node.light) * _smooth(0.0f, 1.0f, node.grown) * (1.0f - 0.75f * bark_here) * shown;
			if (size > 0.0005f) {
				Color color = _mix(job.green, job.young_green, young) * shade;
				drawn[i] |= 1;
				_write_blade(job.leaves + i * 20, frame.position + frame.normal * (radius * 2.0f), size, way, up, 0.5f - heard.y * 0.4f + fold * 0.3f, 0.12f + fold * 1.1f + heard.y * 0.25f, wilt * 0.8f, node.seed, _dry_leaf(color, wilt, node.brown, node.seed));
			}
		}
	}
}

// Three steps: what needs the scene, then the leaves on any thread, then the flowers on any thread, and the scene again.
void MathdotLivingClothing3D::_begin_update(float p_delta) {
	const uint64_t start = OS::get_singleton()->get_ticks_usec();
	time += p_delta;
	const bool first = last_origin == Vector3(Math::INF, 0, 0);
	_skin(plants || !plates.is_empty());
	growth.advance(p_delta, plants);
	for (uint32_t i = braces.size(); i-- > 0;) {
		if (time > braces[i].end + 1.3f) {
			braces.remove_at(i);
		}
	}
	const bool any_bark = bark && (bark_everywhere > 0.0f || !braces.is_empty());

	// The light that all leaves turn to.
	const DirectionalLight3D *light = _find_sun();
	Vector3 to_sun = Vector3(0, 1, 0);
	float brightness = 0.0f;
	if (light) {
		to_sun = light->get_global_basis().get_column(2).normalized();
		brightness = sunlight * CLAMP(light->get_param(Light3D::PARAM_ENERGY), 0.0f, 1.0f) * _smooth(-0.05f, 0.1f, to_sun.y);
	}

	detail = _get_detail();
	const bool seen = detail.seen;
	// The meshes are 1 meter large, and the engine doesn't know how small they are drawn.
	batches[BATCH_LEAF].node->set_lod_bias(leaf_size);
	batches[BATCH_PETAL].node->set_lod_bias(growth.flower_size);
	batches[BATCH_BARK].node->set_lod_bias(bark_size);
	for (int i = 0; i < BATCH_MAX; i++) {
		_begin(BatchKind(i));
	}
	for (int i = 0; i < SWING_KINDS; i++) {
		leaf_steps[i] = _make_step(3.6f + i * 0.45f, 0.13f, p_delta);
	}
	flower_step = _make_step(2.6f, 0.16f, p_delta);

	const Vector3 shift = first ? Vector3() : origin - last_origin;
	const Color green = leaf_color.srgb_to_linear();
	const uint32_t count = growth.nodes.size();
	drawn.resize(count);
	job.delta = p_delta;
	job.first = first;
	job.any_bark = any_bark;
	job.to_sun = to_sun;
	job.brightness = brightness;
	job.shift = shift;
	job.green = green;
	job.young_green = young_leaf_color.srgb_to_linear();
	job.wood = stem_color.srgb_to_linear();
	job.keep_light = Math::exp(-p_delta * 0.2f);
	job.leaves = seen ? _make_room(BATCH_LEAF, count) : nullptr;
	job.stems = seen ? _make_room(BATCH_STEM, count) : nullptr;
	frame_usec = OS::get_singleton()->get_ticks_usec() - start;
}

void MathdotLivingClothing3D::_update_flowers() {
	const bool seen = detail.seen;
	const float delta = job.delta;
	const uint32_t count = growth.nodes.size();
	if (seen) {
		_keep_drawn(BATCH_LEAF, 1);
		_keep_drawn(BATCH_STEM, 2);
		// Thorns.
		for (uint32_t i = 0; i < count; i++) {
			const MathdotPlantGrowth::Node &node = growth.nodes[i];
			const float angry = node.seed < 0.42f && node.kids > 0 ? growth.get_heard(node.heart_distance).y : 0.0f;
			if (angry > 0.02f) {
				const Frame frame = _get_frame(node.place, node.along);
				const float length = angry * (0.018f + 0.05f * node.seed) * node.stem * (leaf_size / 0.05f);
				_put_stem(frame.position, length * 0.17f, frame.position + (frame.normal + frame.along * 0.5f).normalized() * length, 0.0f, Color(0.42f, 0.09f, 0.04f));
			}
		}
	}

	for (MathdotPlantGrowth::Flower &flower : growth.flowers) {
		MathdotPlantGrowth::Node &node = growth.nodes[flower.node];
		const Frame frame = _get_frame(node.place, node.along);
		const Vector3 local_sun = Vector3(job.to_sun.dot(frame.side), job.to_sun.dot(frame.along), job.to_sun.dot(frame.normal));
		const Vector3 local_up = Vector3(frame.side.y, frame.along.y, frame.normal.y);
		const Vector3 rest = (Vector3(0, 0, 1) + local_up * (0.3f - flower.wilt * 1.1f)).normalized();
		// Flowers turn less than leaves, but they do.
		MathdotPlantGrowth::turn_to_sun(flower.facing, rest, local_sun, node.light * (1.0f - flower.wilt), growth.sun_follow * 0.8f, growth.sun_time * 1.4f, delta);
		// It feels what its leaf feels, but is heavier.
		const Vector3 push = (_get_wind(frame.position) - node.last_speed) * (0.035f * sway);
		const Vector3 push_soft = _soften(push);
		if (delta > 0.0f) {
			flower.swing_speed += (node.swing_speed * 0.25f) * MIN(delta * 12.0f, 1.0f);
		}
		const Vector3 away = flower.swing - push_soft;
		flower.swing = push_soft + away * flower_step.keep_place + flower.swing_speed * flower_step.place_from_speed;
		flower.swing_speed = away * flower_step.speed_from_place + flower.swing_speed * flower_step.keep_speed;
		if (!seen) {
			continue;
		}
		Vector3 axis = frame.side * flower.facing.x + frame.along * flower.facing.y + frame.normal * flower.facing.z + _soften(flower.swing) * 0.7f;
		axis = axis.normalized();
		const float into = axis.dot(frame.normal);
		if (into < 0.2f) {
			axis = (axis + frame.normal * (0.2f - into)).normalized();
		}
		const float bark_here = job.any_bark ? _get_bark_at(node.position) : 0.0f;
		_put_flower(flower, frame, axis, 1.0f - 0.9f * bark_here);
	}
}

void MathdotLivingClothing3D::_finish_update() {
	const uint64_t start = OS::get_singleton()->get_ticks_usec();
	const bool seen = detail.seen;
	const bool any_bark = job.any_bark;
	const float delta = job.delta;
	_update_pieces(delta, job.to_sun, job.brightness, job.first, seen);
	pending_shake = 0.0f;
	_update_vines(false);

	for (const MathdotPlantGrowth::Fallen &one : growth.fallen) {
		if (bits.size() > 400 || !seen) {
			break;
		}
		const Frame frame = _get_frame(one.place, Vector2(1, 0));
		Bit bit;
		bit.kind = one.kind == MathdotPlantGrowth::FALLEN_LEAF ? BATCH_LEAF : BATCH_PETAL;
		bit.position = origin + frame.position + frame.normal * 0.015f;
		bit.speed = frame.normal * (0.15f + random.randf() * 0.4f) + Vector3(0, random.randf() * 0.3f, 0);
		bit.angle = random.randf() * 6.0f;
		bit.spin = random.randf() * 5.0f - 2.5f;
		bit.seed = random.randf();
		bit.size = one.kind == MathdotPlantGrowth::FALLEN_LEAF ? leaf_size : one.size * 0.95f;
		bit.color = one.kind == MathdotPlantGrowth::FALLEN_LEAF ? _dry_leaf(job.green, one.brown * 1.4f, one.brown, bit.seed) : _mix(petal_color.srgb_to_linear(), Color(0.07f, 0.012f, 0.014f), one.brown * 2.0f);
		bits.push_back(bit);
	}
	growth.fallen.clear();

	if (any_bark && seen) {
		const Color brown = bark_color.srgb_to_linear();
		for (const Plate &plate : plates) {
			const float amount = plate.broken ? 0.0f : _get_bark_at(plate.position) * plate.bark;
			if (amount < 0.02f) {
				continue;
			}
			const Frame frame = _get_frame(plate.place, plate.along);
			// It comes out as a sliver along the grain, widens, and pushes a little too far before it settles.
			const float late = CLAMP(amount * 1.25f - plate.seed * 0.25f, 0.0f, 1.0f);
			const float over = 1.0f + 0.25f * Math::sin(late * float(Math::PI)) * late;
			const float length = bark_size * (0.85f + 0.4f * plate.seed) * _smooth(0.0f, 0.6f, late);
			const float width = bark_size * 0.72f * (0.8f + 0.4f * Math::fposmod(plate.seed * 7.3f, 1.0f)) * _smooth(0.1f, 0.9f, late) * over;
			const float thick = bark_thickness * (0.75f + 0.5f * Math::fposmod(plate.seed * 3.7f, 1.0f)) * late * over;
			if (length < 0.001f || width < 0.001f || thick < 0.0002f) {
				continue;
			}
			// Laid like shingles: the lower end lies on the next one.
			const Vector3 way = (frame.along + frame.normal * 0.1f).normalized();
			const Vector3 up = frame.side.cross(way);
			const float mirror = plate.seed > 0.5f ? 1.0f : -1.0f; // Turned around, not mirrored, so that it keeps its front.
			const Color color = brown * (0.75f + 0.5f * Math::fposmod(plate.seed * 5.1f, 1.0f));
			_put(BATCH_BARK, frame.side * (width * mirror), way * (length * mirror), up * thick, frame.position + frame.normal * (0.003f + 0.004f * plate.seed), color, plate.curve * width, plate.seed, late, thick / width);
		}
	}
	if (!any_bark && !plates.is_empty()) {
		for (Plate &plate : plates) {
			plate.broken = false;
		}
	}
	_update_bits(delta);
	for (int i = 0; i < BATCH_MAX; i++) {
		_finish_batch(BatchKind(i));
	}
	last_origin = origin;
	frame_usec += OS::get_singleton()->get_ticks_usec() - start;
}

void MathdotLivingClothing3D::_do_part(uint32_t p_part, Part *p_parts) {
	p_parts[p_part].who->_update_nodes(p_parts[p_part].part);
}

void MathdotLivingClothing3D::_do_flowers(uint32_t p_index, MathdotLivingClothing3D **p_all) {
	p_all[p_index]->_update_flowers();
}

// All wearers together, so that the other processor cores have to be woken only once for them.
void MathdotLivingClothing3D::_update_all(LocalVector<MathdotLivingClothing3D *> &p_all) {
	LocalVector<Part> parts;
	for (MathdotLivingClothing3D *one : p_all) {
		const uint32_t count = Math::division_round_up(one->growth.nodes.size(), NODES_IN_PART);
		for (uint32_t i = 0; i < count; i++) {
			parts.push_back({ one, i });
		}
	}
	const uint64_t start = OS::get_singleton()->get_ticks_usec();
	if (p_all.size() > 1 && parts.size() * NODES_IN_PART > 3000) {
		WorkerThreadPool *pool = WorkerThreadPool::get_singleton();
		pool->wait_for_group_task_completion(pool->add_template_group_task(p_all[0], &MathdotLivingClothing3D::_do_part, parts.ptr(), parts.size(), -1, true, SNAME("LivingClothingLeaves")));
		pool->wait_for_group_task_completion(pool->add_template_group_task(p_all[0], &MathdotLivingClothing3D::_do_flowers, p_all.ptr(), p_all.size(), -1, true, SNAME("LivingClothingFlowers")));
	} else {
		for (const Part &part : parts) {
			part.who->_update_nodes(part.part);
		}
		for (MathdotLivingClothing3D *one : p_all) {
			one->_update_flowers();
		}
	}
	const uint64_t each = (OS::get_singleton()->get_ticks_usec() - start) / p_all.size();
	for (MathdotLivingClothing3D *one : p_all) {
		one->frame_usec += each;
		one->_finish_update();
	}
}

bool MathdotLivingClothing3D::_is_due() {
	const uint64_t frame = Engine::get_singleton()->get_process_frames();
	if (waiting <= 0.0 || !is_inside_tree() || frame == last_frame) {
		return false;
	}
	last_frame = frame;
	// Out of sight, it only lives on now and then. Modeled pieces have to follow their body.
	const MeshInstance3D *garment = ObjectDB::get_instance<MeshInstance3D>(garment_id);
	if (built && !dirty && !plant_dirty && garment && pieces.is_empty() && !detail.seen && waiting < 0.06 && get_viewport()->get_camera_3d()) {
		const Vector3 there = origin;
		origin = garment->get_global_position();
		const bool still = !is_visible_in_tree() || !_is_in_sight(seen_box);
		origin = there;
		return !still;
	}
	return true;
}

void MathdotLivingClothing3D::_before_draw() {
	LocalVector<MathdotLivingClothing3D *> due;
	if (!cloth_path.is_empty()) {
		// Its cloth has to be done first, so it goes alone.
		if (_is_due()) {
			due.push_back(this);
		}
	} else {
		// The first one takes the others along, and they find nothing left to do.
		for (MathdotLivingClothing3D *one : everybody) {
			if (one->cloth_path.is_empty() && one->_is_due()) {
				due.push_back(one);
			}
		}
	}
	LocalVector<MathdotLivingClothing3D *> ready;
	for (MathdotLivingClothing3D *one : due) {
		const float delta = MIN(one->waiting, 0.1);
		one->waiting = 0.0;
		if (one->_prepare()) {
			one->_begin_update(delta);
			ready.push_back(one);
		}
	}
	if (!ready.is_empty()) {
		_update_all(ready);
	}
	if (!cloth_path.is_empty() && !connected_late && !due.is_empty()) {
		// A cloth finishes in the same signal. Go behind it.
		connected_late = true;
		const Callable callable = callable_mp(this, &MathdotLivingClothing3D::_before_draw);
		RenderingServer::get_singleton()->disconnect("frame_pre_draw", callable);
		RenderingServer::get_singleton()->connect("frame_pre_draw", callable);
	}
}

bool MathdotLivingClothing3D::_prepare() {
	if (dirty) {
		_build();
	}
	if (!built) {
		return false;
	}
	if (!ObjectDB::get_instance(garment_id)) {
		_clear();
		dirty = true;
		return false;
	}
	if (plant_dirty) {
		_setup_growth();
	}
	return true;
}

void MathdotLivingClothing3D::advance(float p_delta) {
	ERR_FAIL_COND_MSG(!is_inside_tree(), "Add it to the scene first.");
	ERR_FAIL_COND_MSG(!(p_delta >= 0.0f) || !Math::is_finite(p_delta), "The time can't be negative.");
	if (!_prepare()) {
		return;
	}
	_begin_update(p_delta);
	LocalVector<MathdotLivingClothing3D *> alone;
	alone.push_back(this);
	_update_all(alone);
}

void MathdotLivingClothing3D::_notification(int p_what) {
	if (Engine::get_singleton()->is_editor_hint()) {
		return;
	}
	switch (p_what) {
		case NOTIFICATION_ENTER_TREE: {
			everybody.push_back(this);
			last_origin = Vector3(Math::INF, 0, 0);
			connected_late = false;
			set_process(true);
			RenderingServer::get_singleton()->connect("frame_pre_draw", callable_mp(this, &MathdotLivingClothing3D::_before_draw));
		} break;
		case NOTIFICATION_EXIT_TREE: {
			everybody.erase(this);
			RenderingServer::get_singleton()->disconnect("frame_pre_draw", callable_mp(this, &MathdotLivingClothing3D::_before_draw));
			_clear();
			dirty = true;
		} break;
		case NOTIFICATION_PROCESS: {
			// Read the garment before a cloth puts its own mesh in its place.
			if (dirty) {
				_build();
			}
			waiting += get_process_delta_time();
		} break;
	}
}

void MathdotLivingClothing3D::restart() {
	if (is_inside_tree() && dirty) {
		_build();
	}
	if (built && !plant_dirty) {
		growth.restart();
		if (!plants) {
			growth.nodes.clear();
		}
	}
	for (Piece &piece : pieces) {
		// Leaves come from the heart outward, and flowers after them.
		piece.size = 0.0f;
		piece.wilt = 0.0f;
		piece.brown = 0.0f;
		piece.wait = 9.0f * piece.far_out + 2.5f * piece.seed + (piece.kind == PIECE_PETAL ? 4.0f : 0.0f);
	}
	bits.clear();
	braces.clear();
}

void MathdotLivingClothing3D::grow(float p_seconds) {
	ERR_FAIL_COND_MSG(!(p_seconds >= 0.0f && p_seconds <= 3600.0f), "Give a time from 0 to 3,600 seconds.");
	if (is_inside_tree() && dirty) {
		_build();
	}
	if (!built) {
		return;
	}
	if (plant_dirty) {
		_setup_growth();
	}
	for (float left = p_seconds; left > 0.0f; left -= 0.1f) {
		growth.advance(MIN(left, 0.1f), plants);
		for (Piece &piece : pieces) {
			_grow_piece(piece, MIN(left, 0.1f));
		}
		growth.fallen.clear();
	}
}

void MathdotLivingClothing3D::touch(const Vector3 &p_point) {
	Vector3 rest;
	if (_to_rest(p_point, rest)) {
		growth.touch(rest);
	}
}

int MathdotLivingClothing3D::cut(const Vector3 &p_point, float p_radius) {
	Vector3 rest;
	int count = _to_rest(p_point, rest) ? growth.cut(rest, p_radius) : 0;
	for (Piece &piece : pieces) {
		if (piece.size > 0.3f && piece.last_position.distance_to(p_point - origin) < p_radius) {
			piece.size = 0.0f;
			count++;
		}
	}
	return count;
}

void MathdotLivingClothing3D::shake(float p_strength) {
	pending_shake = MAX(pending_shake, p_strength);
	// Loose leaves and petals come off.
	for (Piece &piece : pieces) {
		if (piece.brown > 0.3f && !growth.is_staying(piece.seed) && random.randf() < p_strength) {
			piece.brown = 1.0f;
		}
	}
	for (MathdotPlantGrowth::Node &node : growth.nodes) {
		if (node.leaf && node.brown > 0.3f && !growth.is_staying(node.seed) && random.randf() < p_strength) {
			MathdotPlantGrowth::Fallen one;
			one.place = node.place;
			one.brown = node.brown;
			growth.fallen.push_back(one);
			node.leaf = false;
			node.grown = 0.0f;
		}
	}
	for (MathdotPlantGrowth::Flower &flower : growth.flowers) {
		if (flower.age > flower.life * 0.6f && random.randf() < p_strength) {
			flower.age = MAX(flower.age, flower.life + 0.01f);
		}
	}
}

void MathdotLivingClothing3D::brace(const Vector3 &p_from, float p_seconds, float p_radius) {
	ERR_FAIL_COND_MSG(!(p_seconds >= 0.0f) || !(p_radius > 0.0f), "The time can't be negative, and the radius must be above 0.");
	Brace one;
	if (!bark || !_to_rest(p_from, one.center)) {
		return;
	}
	one.start = time;
	one.duration = MAX(p_seconds, 0.05f);
	one.radius = p_radius;
	one.end = time + one.duration + bark_hold;
	if (braces.size() >= 8) {
		braces.remove_at(0);
	}
	braces.push_back(one);
}

float MathdotLivingClothing3D::hit(const Vector3 &p_point, float p_strength) {
	Vector3 rest;
	if (!_to_rest(p_point, rest)) {
		return 0.0f;
	}
	const float amount = get_bark_at(p_point);
	const float radius = bark_size * 0.6f + 0.06f * p_strength;
	for (Plate &plate : plates) {
		const float distance = plate.position.distance_to(rest);
		if (plate.broken || distance > radius || _get_bark_at(plate.position) < 0.4f) {
			continue;
		}
		plate.broken = true;
		if (bits.size() > 400) {
			continue;
		}
		const Frame frame = _get_frame(plate.place, plate.along);
		Bit bit;
		bit.kind = BATCH_BARK;
		bit.position = origin + frame.position + frame.normal * 0.02f;
		bit.speed = frame.normal * (0.8f + random.randf() * 1.6f) * (0.5f + p_strength) + Vector3(random.randf() - 0.5f, random.randf() * 1.4f, random.randf() - 0.5f);
		bit.angle = random.randf() * 6.0f;
		bit.spin = random.randf() * 24.0f - 12.0f;
		bit.seed = plate.seed;
		bit.size = bark_size * (0.5f + 0.5f * random.randf());
		bit.color = bark_color.srgb_to_linear();
		bits.push_back(bit);
	}
	pending_shake = MAX(pending_shake, 0.35f * p_strength);
	return amount;
}

float MathdotLivingClothing3D::get_bark_at(const Vector3 &p_point) {
	Vector3 rest;
	if (!bark || !_to_rest(p_point, rest)) {
		return 0.0f;
	}
	float nearest = Math::INF;
	const Plate *closest = nullptr;
	for (const Plate &plate : plates) {
		const float distance = plate.position.distance_squared_to(rest);
		if (distance < nearest) {
			nearest = distance;
			closest = &plate;
		}
	}
	return closest && !closest->broken ? _get_bark_at(rest) * closest->bark : 0.0f;
}

int MathdotLivingClothing3D::get_leaf_count() const {
	int count = 0;
	for (const MathdotPlantGrowth::Node &node : growth.nodes) {
		count += node.leaf ? 1 : 0;
	}
	return count;
}

float MathdotLivingClothing3D::get_sun_alignment() const {
	double sum = 0.0;
	int count = 0;
	for (const MathdotPlantGrowth::Node &node : growth.nodes) {
		if (node.leaf && node.sun.length_squared() > 1e-6f) {
			sum += node.facing.dot(node.sun.normalized());
			count++;
		}
	}
	return count > 0 ? sum / count : 0.0;
}

PackedStringArray MathdotLivingClothing3D::get_configuration_warnings() const {
	PackedStringArray warnings = Node3D::get_configuration_warnings();
	if (is_inside_tree() && !_get_garment()) {
		warnings.push_back(RTR("Choose the MeshInstance3D of the clothes in Garment, or make this node its child."));
	}
	return warnings;
}

#define LIVING_SETTER(m_name, m_type, m_variable, m_after) \
	void MathdotLivingClothing3D::m_name(m_type p_value) { \
		if (m_variable == p_value) {                       \
			return;                                        \
		}                                                  \
		m_variable = p_value;                              \
		m_after();                                         \
	}

LIVING_SETTER(set_garment, const NodePath &, garment_path, _make_dirty)
LIVING_SETTER(set_cloth, const NodePath &, cloth_path, _make_dirty)
LIVING_SETTER(set_surface, int, surface_index, _make_dirty)
LIVING_SETTER(set_use_vertex_colors, bool, vertex_colors, _make_dirty)
LIVING_SETTER(set_heart, const Vector3 &, heart, _make_plant_dirty)
LIVING_SETTER(set_seed, int, seed, _make_dirty)
LIVING_SETTER(set_plants, bool, plants, _make_plant_dirty)
LIVING_SETTER(set_bark, bool, bark, _make_dirty)
LIVING_SETTER(set_leaf_surfaces, const PackedInt32Array &, leaf_surfaces, _make_dirty)
LIVING_SETTER(set_petal_surfaces, const PackedInt32Array &, petal_surfaces, _make_dirty)
LIVING_SETTER(set_thorn_surfaces, const PackedInt32Array &, thorn_surfaces, _make_dirty)
LIVING_SETTER(set_vine_surfaces, const PackedInt32Array &, vine_surfaces, _make_dirty)
LIVING_SETTER(set_leaf_mesh, const Ref<Mesh> &, leaf_mesh, _update_looks)
LIVING_SETTER(set_petal_mesh, const Ref<Mesh> &, petal_mesh, _update_looks)
LIVING_SETTER(set_bark_mesh, const Ref<Mesh> &, bark_mesh, _update_looks)
LIVING_SETTER(set_leaf_material, const Ref<Material> &, leaf_material, _update_looks)
LIVING_SETTER(set_petal_material, const Ref<Material> &, petal_material, _update_looks)
LIVING_SETTER(set_bark_material, const Ref<Material> &, bark_material, _update_looks)

void MathdotLivingClothing3D::set_spacing(float p_spacing) {
	spacing = MAX(p_spacing, 0.005f);
	_make_plant_dirty();
}

void MathdotLivingClothing3D::set_roots(int p_roots) {
	roots = CLAMP(p_roots, 1, 256);
	_make_plant_dirty();
}

void MathdotLivingClothing3D::set_most_leaves(int p_most) {
	most_leaves = CLAMP(p_most, 1, 50000);
	_make_plant_dirty();
}

void MathdotLivingClothing3D::set_grow_speed(float p_speed) {
	growth.pace = MAX(p_speed, 0.0f) * MathdotPlantGrowth::USUAL_PACE;
}

float MathdotLivingClothing3D::get_grow_speed() const {
	return growth.pace / MathdotPlantGrowth::USUAL_PACE;
}

void MathdotLivingClothing3D::set_bark_size(float p_size) {
	bark_size = MAX(p_size, 0.01f);
	_make_dirty();
}

void MathdotLivingClothing3D::set_sun(const NodePath &p_path) {
	sun_path = p_path;
	sun_id = ObjectID();
	sun_search = 0;
}

void MathdotLivingClothing3D::_bind_methods() {
#define LIVING_PROPERTY(m_type, m_name, m_hint, m_hint_string)                                                    \
	ClassDB::bind_method(D_METHOD("set_" #m_name, #m_name), &MathdotLivingClothing3D::set_##m_name);              \
	ClassDB::bind_method(D_METHOD("get_" #m_name), &MathdotLivingClothing3D::get_##m_name);                       \
	ADD_PROPERTY(PropertyInfo(Variant::m_type, #m_name, m_hint, m_hint_string), "set_" #m_name, "get_" #m_name);

	LIVING_PROPERTY(NODE_PATH, garment, PROPERTY_HINT_NODE_PATH_VALID_TYPES, "MeshInstance3D")
	LIVING_PROPERTY(INT, surface, PROPERTY_HINT_RANGE, "-1,15,1")
	LIVING_PROPERTY(NODE_PATH, cloth, PROPERTY_HINT_NODE_PATH_VALID_TYPES, "Node3D")
	ClassDB::bind_method(D_METHOD("set_use_vertex_colors", "enable"), &MathdotLivingClothing3D::set_use_vertex_colors);
	ClassDB::bind_method(D_METHOD("is_using_vertex_colors"), &MathdotLivingClothing3D::is_using_vertex_colors);
	ADD_PROPERTY(PropertyInfo(Variant::BOOL, "use_vertex_colors"), "set_use_vertex_colors", "is_using_vertex_colors");
	LIVING_PROPERTY(VECTOR3, heart, PROPERTY_HINT_NONE, "suffix:m")
	LIVING_PROPERTY(INT, seed, PROPERTY_HINT_NONE, "")

	ADD_GROUP("Plants", "");
	ClassDB::bind_method(D_METHOD("set_plants", "enable"), &MathdotLivingClothing3D::set_plants);
	ClassDB::bind_method(D_METHOD("has_plants"), &MathdotLivingClothing3D::has_plants);
	ADD_PROPERTY(PropertyInfo(Variant::BOOL, "plants"), "set_plants", "has_plants");
	LIVING_PROPERTY(FLOAT, spacing, PROPERTY_HINT_RANGE, "0.005,0.2,0.0005,suffix:m")
	LIVING_PROPERTY(INT, roots, PROPERTY_HINT_RANGE, "1,256,1")
	LIVING_PROPERTY(INT, most_leaves, PROPERTY_HINT_RANGE, "1,50000,1")
	LIVING_PROPERTY(FLOAT, grow_speed, PROPERTY_HINT_RANGE, "0,10,0.01,or_greater")
	LIVING_PROPERTY(FLOAT, leaf_size, PROPERTY_HINT_RANGE, "0.005,0.3,0.001,or_greater,suffix:m")
	LIVING_PROPERTY(COLOR, leaf_color, PROPERTY_HINT_COLOR_NO_ALPHA, "")
	LIVING_PROPERTY(COLOR, young_leaf_color, PROPERTY_HINT_COLOR_NO_ALPHA, "")
	LIVING_PROPERTY(COLOR, stem_color, PROPERTY_HINT_COLOR_NO_ALPHA, "")

	ADD_GROUP("Flowers", "");
	LIVING_PROPERTY(FLOAT, flower_amount, PROPERTY_HINT_RANGE, "0,1,0.01")
	LIVING_PROPERTY(FLOAT, flower_size, PROPERTY_HINT_RANGE, "0.005,0.3,0.001,or_greater,suffix:m")
	LIVING_PROPERTY(FLOAT, flower_life, PROPERTY_HINT_RANGE, "1,600,0.1,or_greater,suffix:s")
	LIVING_PROPERTY(INT, petals, PROPERTY_HINT_RANGE, "0,100,1")
	LIVING_PROPERTY(COLOR, petal_color, PROPERTY_HINT_COLOR_NO_ALPHA, "")

	ADD_GROUP("Modeled Pieces", "");
	LIVING_PROPERTY(PACKED_INT32_ARRAY, leaf_surfaces, PROPERTY_HINT_NONE, "")
	LIVING_PROPERTY(PACKED_INT32_ARRAY, petal_surfaces, PROPERTY_HINT_NONE, "")
	LIVING_PROPERTY(PACKED_INT32_ARRAY, thorn_surfaces, PROPERTY_HINT_NONE, "")

	ADD_GROUP("Woven Vines", "vine_");
	LIVING_PROPERTY(PACKED_INT32_ARRAY, vine_surfaces, PROPERTY_HINT_NONE, "")
	LIVING_PROPERTY(COLOR, vine_color, PROPERTY_HINT_COLOR_NO_ALPHA, "")
	LIVING_PROPERTY(FLOAT, vine_width, PROPERTY_HINT_RANGE, "0.002,0.05,0.0005,or_greater,suffix:m")

	ADD_GROUP("Life", "");
	LIVING_PROPERTY(FLOAT, sap, PROPERTY_HINT_RANGE, "0,1,0.01")
	LIVING_PROPERTY(FLOAT, sap_rate, PROPERTY_HINT_RANGE, "-1,1,0.001")
	LIVING_PROPERTY(FLOAT, gloom, PROPERTY_HINT_RANGE, "0,1,0.01")
	LIVING_PROPERTY(FLOAT, wither_time, PROPERTY_HINT_RANGE, "1,300,0.1,or_greater,suffix:s")
	LIVING_PROPERTY(FLOAT, least_leaves, PROPERTY_HINT_RANGE, "0,1,0.01")
	LIVING_PROPERTY(FLOAT, joy, PROPERTY_HINT_RANGE, "-1,1,0.01")
	LIVING_PROPERTY(FLOAT, guard, PROPERTY_HINT_RANGE, "0,1,0.01")

	ADD_GROUP("Sun and Wind", "");
	LIVING_PROPERTY(NODE_PATH, sun, PROPERTY_HINT_NODE_PATH_VALID_TYPES, "DirectionalLight3D")
	LIVING_PROPERTY(FLOAT, sunlight, PROPERTY_HINT_RANGE, "0,1,0.01")
	LIVING_PROPERTY(FLOAT, sun_follow, PROPERTY_HINT_RANGE, "0,2,0.01,or_greater")
	LIVING_PROPERTY(FLOAT, sun_time, PROPERTY_HINT_RANGE, "0.1,600,0.1,or_greater,suffix:s")
	LIVING_PROPERTY(VECTOR3, wind, PROPERTY_HINT_NONE, "suffix:m/s")
	LIVING_PROPERTY(FLOAT, wind_gusts, PROPERTY_HINT_RANGE, "0,2,0.01")
	LIVING_PROPERTY(FLOAT, detail_bias, PROPERTY_HINT_RANGE, "0.1,4,0.01,or_greater")
	LIVING_PROPERTY(FLOAT, sway, PROPERTY_HINT_RANGE, "0,2,0.01")

	ADD_GROUP("Bark", "");
	ClassDB::bind_method(D_METHOD("set_bark", "enable"), &MathdotLivingClothing3D::set_bark);
	ClassDB::bind_method(D_METHOD("has_bark"), &MathdotLivingClothing3D::has_bark);
	ADD_PROPERTY(PropertyInfo(Variant::BOOL, "bark"), "set_bark", "has_bark");
	LIVING_PROPERTY(FLOAT, bark_size, PROPERTY_HINT_RANGE, "0.01,0.3,0.001,or_greater,suffix:m")
	LIVING_PROPERTY(FLOAT, bark_thickness, PROPERTY_HINT_RANGE, "0.001,0.1,0.001,or_greater,suffix:m")
	LIVING_PROPERTY(COLOR, bark_color, PROPERTY_HINT_COLOR_NO_ALPHA, "")
	LIVING_PROPERTY(FLOAT, bark_hold, PROPERTY_HINT_RANGE, "0,60,0.1,or_greater,suffix:s")
	LIVING_PROPERTY(FLOAT, bark_everywhere, PROPERTY_HINT_RANGE, "0,1,0.01")

	ADD_GROUP("Own Looks", "");
	LIVING_PROPERTY(OBJECT, leaf_mesh, PROPERTY_HINT_RESOURCE_TYPE, "Mesh")
	LIVING_PROPERTY(OBJECT, petal_mesh, PROPERTY_HINT_RESOURCE_TYPE, "Mesh")
	LIVING_PROPERTY(OBJECT, bark_mesh, PROPERTY_HINT_RESOURCE_TYPE, "Mesh")
	LIVING_PROPERTY(OBJECT, leaf_material, PROPERTY_HINT_RESOURCE_TYPE, "BaseMaterial3D,ShaderMaterial")
	LIVING_PROPERTY(OBJECT, petal_material, PROPERTY_HINT_RESOURCE_TYPE, "BaseMaterial3D,ShaderMaterial")
	LIVING_PROPERTY(OBJECT, bark_material, PROPERTY_HINT_RESOURCE_TYPE, "BaseMaterial3D,ShaderMaterial")
#undef LIVING_PROPERTY

	ClassDB::bind_method(D_METHOD("restart"), &MathdotLivingClothing3D::restart);
	ClassDB::bind_method(D_METHOD("grow", "seconds"), &MathdotLivingClothing3D::grow);
	ClassDB::bind_method(D_METHOD("advance", "delta"), &MathdotLivingClothing3D::advance);
	ClassDB::bind_method(D_METHOD("touch", "point"), &MathdotLivingClothing3D::touch);
	ClassDB::bind_method(D_METHOD("cut", "point", "radius"), &MathdotLivingClothing3D::cut, DEFVAL(0.075));
	ClassDB::bind_method(D_METHOD("shake", "strength"), &MathdotLivingClothing3D::shake, DEFVAL(1.0));
	ClassDB::bind_method(D_METHOD("brace", "from", "seconds", "radius"), &MathdotLivingClothing3D::brace, DEFVAL(0.35));
	ClassDB::bind_method(D_METHOD("hit", "point", "strength"), &MathdotLivingClothing3D::hit, DEFVAL(1.0));
	ClassDB::bind_method(D_METHOD("get_bark_at", "point"), &MathdotLivingClothing3D::get_bark_at);
	ClassDB::bind_method(D_METHOD("get_leaf_count"), &MathdotLivingClothing3D::get_leaf_count);
	ClassDB::bind_method(D_METHOD("get_flower_count"), &MathdotLivingClothing3D::get_flower_count);
	ClassDB::bind_method(D_METHOD("get_piece_count"), &MathdotLivingClothing3D::get_piece_count);
	ClassDB::bind_method(D_METHOD("get_piece_stalks"), &MathdotLivingClothing3D::get_piece_stalks);
	ClassDB::bind_method(D_METHOD("get_coverage"), &MathdotLivingClothing3D::get_coverage);
	ClassDB::bind_method(D_METHOD("get_sun_alignment"), &MathdotLivingClothing3D::get_sun_alignment);
	ClassDB::bind_method(D_METHOD("get_frame_time"), &MathdotLivingClothing3D::get_frame_time);
}
