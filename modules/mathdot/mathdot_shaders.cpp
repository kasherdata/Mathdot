/**************************************************************************/
/*  mathdot_shaders.cpp                                                   */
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

#include "mathdot_shaders.h"

#include "core/object/class_db.h"

namespace {

struct Piece {
	const char *name;
	const char *effect;
	const char *fits_when;
	const char *cost;
	const char *code;
};

const Piece PIECES[] = {
	{ "random_tiling",
			"Hides the repeats of a tiled texture, and keeps its contrast.",
			"Ground, rock, sand, moss, plaster or leather covers a large area. Not for bricks, planks, patterns or writing.",
			"Four texture reads instead of one, for each texture.",
			R"SHADER(// Hides the repeats of a tiled texture: every spot mixes three randomly shifted patches of it.
// The mix keeps the texture's average and contrast, where a plain mix would turn flat and grey.
// Use one MathdotTiling for all textures of a material, so that color, roughness and bumps stay together.
//   MathdotTiling tiling = mathdot_tiling(UV * 8.0);
//   ALBEDO = mathdot_tiling_sample(albedo_texture, tiling).rgb;
//   NORMAL_MAP = mathdot_tiling_normal_map(normal_texture, tiling);

struct MathdotTiling {
	vec2 uv_a;
	vec2 uv_b;
	vec2 uv_c;
	vec3 weights;
	vec2 ddx;
	vec2 ddy;
};

vec2 mathdot_patch_offset(vec2 cell) {
	uvec2 h = uvec2(ivec2(cell)) * uvec2(1597334677u, 3812015801u);
	uint n = (h.x ^ h.y) * 1597334677u;
	n = (n ^ (n >> 16u)) * 2246822519u;
	n ^= n >> 13u;
	return vec2(float(n & 65535u), float(n >> 16u)) / 65536.0;
}

// Fragment only. A patch is about as large as the texture itself; `patches` above 1.0 makes them smaller.
MathdotTiling mathdot_tiling_sized(vec2 uv, float patches) {
	vec2 at = uv * patches;
	at = vec2(at.x - at.y * 0.57735027, at.y * 1.15470054); // Triangles with equal sides.
	vec2 cell = floor(at);
	vec2 f = at - cell;
	bool upper = f.x + f.y > 1.0;
	vec3 weights = upper ? vec3(f.x + f.y - 1.0, 1.0 - f.y, 1.0 - f.x) : vec3(1.0 - f.x - f.y, f.y, f.x);
	weights = weights * weights * weights; // Narrower seams.
	MathdotTiling tiling;
	tiling.weights = weights / (weights.x + weights.y + weights.z);
	tiling.uv_a = uv + mathdot_patch_offset(upper ? cell + vec2(1.0, 1.0) : cell);
	tiling.uv_b = uv + mathdot_patch_offset(upper ? cell + vec2(1.0, 0.0) : cell + vec2(0.0, 1.0));
	tiling.uv_c = uv + mathdot_patch_offset(upper ? cell + vec2(0.0, 1.0) : cell + vec2(1.0, 0.0));
	tiling.ddx = dFdx(uv);
	tiling.ddy = dFdy(uv);
	return tiling;
}

MathdotTiling mathdot_tiling(vec2 uv) {
	return mathdot_tiling_sized(uv, 1.0);
}

// The texture needs mipmaps: the smallest one is its average.
vec4 mathdot_tiling_sample(sampler2D tex, MathdotTiling tiling) {
	vec3 w = tiling.weights;
	vec4 average = textureLod(tex, vec2(0.5), 100.0);
	vec4 mixed = (textureGrad(tex, tiling.uv_a, tiling.ddx, tiling.ddy) - average) * w.x;
	mixed += (textureGrad(tex, tiling.uv_b, tiling.ddx, tiling.ddy) - average) * w.y;
	mixed += (textureGrad(tex, tiling.uv_c, tiling.ddx, tiling.ddy) - average) * w.z;
	return clamp(average + mixed * inversesqrt(dot(w, w)), 0.0, 1.0);
}

vec3 mathdot_tiling_normal_map(sampler2D tex, MathdotTiling tiling) {
	vec3 w = tiling.weights;
	vec2 mixed = (textureGrad(tex, tiling.uv_a, tiling.ddx, tiling.ddy).xy - 0.5) * w.x;
	mixed += (textureGrad(tex, tiling.uv_b, tiling.ddx, tiling.ddy).xy - 0.5) * w.y;
	mixed += (textureGrad(tex, tiling.uv_c, tiling.ddx, tiling.ddy).xy - 0.5) * w.z;
	return vec3(clamp(mixed * inversesqrt(dot(w, w)) + 0.5, 0.0, 1.0), 1.0);
}
)SHADER" },
	{ "height_blend",
			"Blends two ground materials by their height, with bumps along the border.",
			"Sand, snow, moss or mud lies on stone or dirt, and both materials have a height texture.",
			"The reads of both materials and a little arithmetic.",
			R"SHADER(// Blends two ground materials by height, so sand settles between stones instead of fading over them.
// The bumps follow the blended surface, also along the border itself.
//   float sand;
//   vec2 slope = mathdot_height_blend(stone_height, sand_height, mask, 0.1, stone_slope, sand_slope, mask_slope, sand);
//   ALBEDO = mix(stone_color, sand_color, sand);
//   NORMAL_MAP = mathdot_slope_to_normal_map(slope);
// Heights and slopes need the same units: a slope is the change of the height per unit of UV.
// Get a slope from a normal map with mathdot_normal_map_to_slope(), and the mask's with mathdot_slope_of().

vec2 mathdot_normal_map_to_slope(vec3 normal_map) {
	vec2 xy = normal_map.xy * 2.0 - 1.0;
	return vec2(-xy.x, xy.y) * inversesqrt(max(1.0 - dot(xy, xy), 0.0001));
}

vec3 mathdot_slope_to_normal_map(vec2 slope) {
	vec2 xy = vec2(-slope.x, slope.y) * inversesqrt(1.0 + dot(slope, slope));
	return vec3(xy * 0.5 + 0.5, 1.0);
}

// Fragment only: how `value` changes per unit of `uv`, from the neighboring pixels.
vec2 mathdot_slope_of(float value, vec2 uv) {
	vec2 a = dFdx(uv);
	vec2 b = dFdy(uv);
	float across = dFdx(value);
	float down = dFdy(value);
	float area = a.x * b.y - a.y * b.x;
	return abs(area) < 1e-20 ? vec2(0.0) : vec2(across * b.y - down * a.y, down * a.x - across * b.x) / area;
}

// `mask` goes from 0.0 (only A) to 1.0 (only B). `softness` is in units of height: small values give a crisp border.
// Returns the slope of the blended surface. `amount_b` is how much of B shows.
vec2 mathdot_height_blend(float height_a, float height_b, float mask, float softness, vec2 slope_a, vec2 slope_b, vec2 mask_slope, out float amount_b) {
	mask = clamp(mask, 0.001, 0.999);
	softness = max(softness, 0.0001);
	float odds = log(mask / (1.0 - mask));
	amount_b = 1.0 / (1.0 + exp(-(odds + (height_b - height_a) / softness)));
	// The last part is the step along the border, which mixing two normal maps leaves out.
	return mix(slope_a, slope_b, amount_b) + softness * (amount_b - mask) / (mask * (1.0 - mask)) * mask_slope;
}
)SHADER" },
	{ "triplanar_normal",
			"Puts a normal map on objects without UVs, with the bumps facing the right way on slanted sides.",
			"Rocks, cliffs and caves use a triplanar material and their bumps are strong.",
			"Three texture reads, as in StandardMaterial3D, and a little more arithmetic.",
			R"SHADER(// Puts one tiling normal map on rocks and cliffs without UVs, with each side's bumps facing the right way.
// StandardMaterial3D mixes the three sides first and turns them once, which bends grooves on slanted faces.
//   // vertex():
//   local_position = VERTEX;
//   local_normal = NORMAL;
//   // fragment():
//   vec3 n = mathdot_triplanar_normal(normal_texture, local_position * scale, local_normal, 4.0, 1.0);
//   NORMAL = normalize((VIEW_MATRIX * MODEL_MATRIX * vec4(n, 0.0)).xyz);
// The texture lies on the object as in StandardMaterial3D, so existing normal maps fit.

vec3 mathdot_triplanar_weights(vec3 normal, float sharpness) {
	vec3 weights = pow(abs(normal), vec3(sharpness));
	return weights / (weights.x + weights.y + weights.z);
}

vec4 mathdot_triplanar_sample(sampler2D tex, vec3 position, vec3 normal, float sharpness) {
	vec3 weights = mathdot_triplanar_weights(normalize(normal), sharpness);
	vec3 p = position * vec3(1.0, -1.0, 1.0);
	return texture(tex, p.zy * vec2(-1.0, 1.0)) * weights.x + texture(tex, p.xz) * weights.y + texture(tex, p.xy) * weights.z;
}

vec2 mathdot_unit_slope(vec3 normal_map) {
	vec2 xy = normal_map.xy * 2.0 - 1.0;
	return xy * inversesqrt(max(1.0 - dot(xy, xy), 0.0001));
}

vec3 mathdot_triplanar_normal(sampler2D normal_map, vec3 position, vec3 normal, float sharpness, float strength) {
	normal = normalize(normal);
	vec3 weights = mathdot_triplanar_weights(normal, sharpness);
	vec3 p = position * vec3(1.0, -1.0, 1.0);
	vec2 x = mathdot_unit_slope(texture(normal_map, p.zy * vec2(-1.0, 1.0)).xyz) * weights.x;
	vec2 y = mathdot_unit_slope(texture(normal_map, p.xz).xyz) * weights.y;
	vec2 z = mathdot_unit_slope(texture(normal_map, p.xy).xyz) * weights.z;
	vec3 lean = vec3(y.x + z.x, x.y + z.y, -x.x - y.y) * strength;
	return normalize(normal + lean - normal * dot(normal, lean));
}
)SHADER" },
	{ "bending_grass",
			"Bends grass and reeds in the wind without stretching them, and lights them to match.",
			"Grass, reeds, stalks or ribbons that stand on their own and have 4 or more segments.",
			"Four sine and cosine pairs per vertex.",
			R"SHADER(// Bends grass, reeds and thin leaves in the wind without stretching them, and turns their normals along.
//   // vertex(): the blade stands on y = 0 and is 0.6 high.
//   vec2 wind = vec2(sin(TIME + NODE_POSITION_WORLD.x), 0.3) * 0.5;
//   mathdot_bend(VERTEX, NORMAL, TANGENT, 0.6, wind);
// `wind` lies in the object's XZ plane. Its length is the angle of the tip in radians, up to about 1.2.
// Give the blade 4 or more segments, and the node an extra cull margin of about its height.

void mathdot_bend(inout vec3 vertex, inout vec3 normal, inout vec3 tangent, float height, vec2 wind) {
	float angle = length(wind);
	if (angle < 0.0001 || height <= 0.0) {
		return;
	}
	vec3 side = vec3(wind.x, 0.0, wind.y) / angle;
	float s = clamp(vertex.y / height, 0.0, 1.0);
	float above = vertex.y - s * height;

	// A blade under an even wind: angle * s * (3 - 3 * s + s * s). Walk along it to keep its length.
	vec3 at = s * vec3(0.11270167, 0.5, 0.88729833);
	vec3 turns = angle * at * (3.0 - 3.0 * at + at * at);
	const vec3 parts = vec3(0.27777778, 0.44444444, 0.27777778);
	vec2 middle = s * height * vec2(dot(sin(turns), parts), dot(cos(turns), parts));

	float turn = angle * s * (3.0 - 3.0 * s + s * s);
	float sn = sin(turn);
	float cs = cos(turn);
	float curve = angle * 3.0 * (1.0 - s) * (1.0 - s) / height;

	float x = dot(vertex, side);
	vec3 across = vec3(vertex.x, 0.0, vertex.z) - side * x;
	vec3 new_side = side * cs - vec3(0.0, sn, 0.0);
	vec3 new_up = side * sn + vec3(0.0, cs, 0.0);
	// The inside of the bend is shorter than the outside.
	float squeeze = max(1.0 - x * curve, 0.05);

	vertex = side * middle.x + vec3(0.0, middle.y, 0.0) + across + new_side * x + new_up * above;

	float n_side = dot(normal, side);
	vec3 n_across = vec3(normal.x, 0.0, normal.z) - side * n_side;
	normal = normalize(n_across + new_side * n_side + new_up * (normal.y / squeeze));

	float t_side = dot(tangent, side);
	vec3 t_across = vec3(tangent.x, 0.0, tangent.z) - side * t_side;
	tangent = t_across + new_side * t_side + new_up * (tangent.y * squeeze);
	tangent = normalize(tangent - normal * dot(tangent, normal));
}
)SHADER" },
	{ "cloth_sheen",
			"Adds the soft bright edge of velvet, wool and other fuzzy cloth.",
			"Robes, curtains, carpets and cushions seen up close.",
			"A light() function, so the material can't use the engine's own light model as well. One power per light and pixel.",
			R"SHADER(// The soft bright edge of velvet, wool and other fuzzy cloth.
//   // light():
//   DIFFUSE_LIGHT += clamp(dot(NORMAL, LIGHT), 0.0, 1.0) * ATTENUATION * LIGHT_COLOR / PI;
//   SPECULAR_LIGHT += mathdot_sheen(NORMAL, LIGHT, VIEW, 0.4) * sheen_color * ATTENUATION * LIGHT_COLOR;
// `fuzz` goes from 0.2 (a thin bright edge) to 1.0 (an even glow). Keep sheen_color below about 0.5,
// because the sheen comes on top of the cloth's own color.
// A light() function replaces the engine's own, so highlights, rim and clear coat are up to you there.

float mathdot_sheen(vec3 normal, vec3 light, vec3 view, float fuzz) {
	float n_l = clamp(dot(normal, light), 0.0, 1.0);
	float n_v = clamp(abs(dot(normal, view)), 0.001, 1.0);
	float n_h = clamp(dot(normal, normalize(light + view)), 0.0, 1.0);
	float inverse = 1.0 / clamp(fuzz, 0.2, 1.0);
	float fibers = (2.0 + inverse) * pow(max(1.0 - n_h * n_h, 0.00001), inverse * 0.5) / 6.28318531;
	return fibers * n_l / (4.0 * (n_l + n_v - n_l * n_v));
}
)SHADER" },
};

} // namespace

TypedArray<Dictionary> MathdotShaders::get_pieces() {
	TypedArray<Dictionary> result;
	for (const Piece &piece : PIECES) {
		Dictionary entry;
		entry["name"] = piece.name;
		entry["effect"] = piece.effect;
		entry["fits_when"] = piece.fits_when;
		entry["cost"] = piece.cost;
		result.push_back(entry);
	}
	return result;
}

Ref<ShaderInclude> MathdotShaders::get_include(const String &p_name) {
	for (const Piece &piece : PIECES) {
		if (p_name == piece.name) {
			Ref<ShaderInclude> include;
			include.instantiate();
			include->set_code(String::utf8(piece.code));
			return include;
		}
	}
	ERR_FAIL_V_MSG(Ref<ShaderInclude>(), vformat("There is no shader piece named \"%s\". MathdotShaders.get_pieces() lists them.", p_name));
}

void MathdotShaders::_bind_methods() {
	ClassDB::bind_static_method("MathdotShaders", D_METHOD("get_pieces"), &MathdotShaders::get_pieces);
	ClassDB::bind_static_method("MathdotShaders", D_METHOD("get_include", "name"), &MathdotShaders::get_include);
}
