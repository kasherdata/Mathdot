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
	{ "wet_ground",
			"Makes ground wet: it darkens as real wet stone does, and puddles fill its low places.",
			"Rain, shores, cellars and caves, on ground with a height texture. One number raises or dries the water.",
			"A little arithmetic, and one height texture read if the material has none yet.",
			R"SHADER(// Makes ground wet. Puddles fill the low places of a height texture, and what rises above them darkens.
//   vec3 bumps = texture(normal_texture, UV).xyz;
//   vec3 color = texture(albedo_texture, UV).rgb;
//   float rough = texture(roughness_texture, UV).r;
//   float shine = 0.5;
//   // Water up to height 0.4, dirt fully soaked, bumps 0.05 high, clear water.
//   mathdot_wet(color, rough, shine, bumps, texture(height_texture, UV).r, 0.4, 1.0, 0.05, vec3(3.0, 5.0, 8.0));
//   ALBEDO = color; ROUGHNESS = rough; SPECULAR = shine; NORMAL_MAP = bumps;
// Let `level` rise in rain and sink afterwards. Below 0.0 there are no puddles.

// The color of a rough surface under a film of water. Light that the surface scatters is partly thrown back
// by the water's own surface, again and again, and loses some color each time.
vec3 mathdot_wet_color(vec3 albedo) {
	const float enters = 0.9340; // Of light from all sides, for water with an index of 1.333.
	const float thrown_back = 0.4744;
	return albedo * enters * (1.0 - thrown_back) / (1.0 - thrown_back * albedo);
}

// Fragment only. `height` and `level` go from 0.0 to 1.0. `bump_height` is the height of the bumps, and `absorb` how
// much color the water takes away, both for the same unit of length.
void mathdot_wet(inout vec3 albedo, inout float roughness, inout float specular, inout vec3 normal_map, float height, float level, float soaked, float bump_height, vec3 absorb) {
	float depth = level - height;
	float water = clamp(depth / max(fwidth(depth), 0.0001) + 0.5, 0.0, 1.0) * step(0.0, level);
	vec3 through = exp(-absorb * (2.0 * bump_height * max(depth, 0.0)));
	vec3 wet = mathdot_wet_color(albedo);
	albedo = mix(mix(albedo, wet, soaked), wet * through, water);
	roughness = mix(mix(roughness, roughness * 0.5, soaked), 0.03, water);
	specular = mix(specular, 0.354, max(water, soaked)); // Water reflects 2 percent head-on.
	normal_map = mix(normal_map, vec3(0.5, 0.5, 1.0), water);
}
)SHADER" },
	{ "thin_film",
			"The shifting colors of soap bubbles, oil on water, beetle shells and heated steel.",
			"Bubbles, oil puddles, shells, tempered blades, pearls or magic crystals.",
			"Nine cosines and exponentials of three numbers. No texture.",
			R"SHADER(// The colors of a film as thin as a wavelength: soap, oil, beetle shells, tempered steel.
//   // Oil on water, 300 to 500 nanometers thick:
//   float thick = mix(300.0, 500.0, texture(noise, UV).r);
//   ALBEDO = mathdot_thin_film(thick, 1.5, vec3(0.02), abs(dot(NORMAL, VIEW)), fwidth(thick));
//   METALLIC = 1.0; // So that ALBEDO is the reflection's color.
// `below` is what the surface under the film reflects head-on: 0.0 for air (a bubble), 0.02 for water, 0.56, 0.57 and
// 0.58 for iron. Films under about 100 nanometers are colorless, and so are films over about 1,500.
// `spread` is how much the thickness changes within a pixel. It fades colors that are too fine to see.

vec3 mathdot_thin_film(float nanometers, float index, vec3 below, float cos_view, float spread) {
	cos_view = clamp(cos_view, 0.001, 1.0);
	float cos_film = sqrt(1.0 - (1.0 - cos_view * cos_view) / (index * index));
	vec3 root = sqrt(clamp(below, 0.0, 0.98));
	vec3 base = (1.0 + root) / (1.0 - root);
	vec3 cos_base = sqrt(max(1.0 - (1.0 - cos_view * cos_view) / (base * base), 0.0));

	// What both sides of the film reflect, for both polarizations.
	float top_s = (cos_view - index * cos_film) / (cos_view + index * cos_film);
	float top_p = (index * cos_view - cos_film) / (index * cos_view + cos_film);
	vec3 low_s = (index * cos_film - base * cos_base) / (index * cos_film + base * cos_base);
	vec3 low_p = (base * cos_film - index * cos_base) / (base * cos_film + index * cos_base);
	vec3 q_s = top_s * low_s;
	vec3 q_p = top_p * low_p;
	vec3 through_s = (1.0 - top_s * top_s) * (1.0 - low_s * low_s) / (1.0 - q_s * q_s);
	vec3 through_p = (1.0 - top_p * top_p) * (1.0 - low_p * low_p) / (1.0 - q_p * q_p);

	// The light goes back and forth in the film. Each round trip adds a wave, summed over the colors that red, green
	// and blue stand for: three bell curves each.
	float path = 0.002 * index * nanometers * cos_film;
	float blur = 0.002 * index * spread * cos_film;
	vec3 wave_s = vec3(1.0);
	vec3 wave_p = vec3(1.0);
	vec3 power_s = vec3(2.0);
	vec3 power_p = vec3(2.0);
	const vec3 at_a = vec3(10.367, 11.552, 13.888);
	const vec3 at_b = vec3(14.357, 14.240, 14.589);
	const vec3 at_c = vec3(12.080, 10.171, 11.274);
	const vec3 wide_a = vec3(0.2333, 0.5027, 0.4556); // Squares.
	const vec3 wide_b = vec3(0.1444, 0.2450, 0.0104);
	const vec3 wide_c = vec3(0.3457, 0.1211, 0.4096);
	for (float trip = 1.0; trip < 3.5; trip += 1.0) {
		float d = path * trip;
		float d2 = -0.5 * d * d;
		float b2 = -0.5 * blur * blur * trip * trip / 12.0;
		vec3 wave = vec3(1.389, 1.246, 1.100) * exp(d2 * wide_a + b2 * at_a * at_a) * cos(at_a * d);
		wave += vec3(0.057, -0.092, 0.042) * exp(d2 * wide_b + b2 * at_b * at_b) * cos(at_b * d);
		wave += vec3(-0.446, -0.154, -0.142) * exp(d2 * wide_c + b2 * at_c * at_c) * cos(at_c * d);
		power_s *= -q_s;
		power_p *= -q_p;
		wave_s += power_s * wave;
		wave_p += power_p * wave;
	}
	return clamp(1.0 - 0.5 * (through_s * wave_s + through_p * wave_p), 0.0, 1.0);
}
)SHADER" },
	{ "backlit_leaf",
			"Leaves, petals, paper and sails glow when the light is behind them, by the right amount.",
			"Foliage, banners, paper lamps and tents with thin surfaces. BACKLIGHT glows the same from every angle; this doesn't.",
			"A light() function, so the material can't use the engine's own light model as well.",
			R"SHADER(// Light through leaves, petals, paper and cloth. Thick veins stay dark against the sun, and thin parts glow.
//   render_mode cull_disabled;
//   varying vec3 glow;
//   // fragment():
//   vec3 front;
//   glow = mathdot_leaf(texture(leaf_texture, UV).rgb, vec3(0.45, 0.6, 0.15), thickness, front);
//   ALBEDO = front;
//   // light():
//   DIFFUSE_LIGHT += mathdot_leaf_light(NORMAL, LIGHT, glow) * ATTENUATION * LIGHT_COLOR;
//   SPECULAR_LIGHT += mathdot_leaf_gloss(NORMAL, LIGHT, VIEW, ROUGHNESS) * ATTENUATION * LIGHT_COLOR;

// `pile` is the color of a thick pile of such leaves, and `clear` the color that one layer lets through if nothing were
// scattered. `thickness` counts layers: 1.0 for the leaf, 2.0 or more for a vein. Light that isn't reflected or let
// through is absorbed, so a leaf never gives back more than it gets. Returns what it lets through, divided by what it
// reflects, because the engine multiplies all light by ALBEDO.
vec3 mathdot_leaf(vec3 pile, vec3 clear, float thickness, out vec3 reflected) {
	pile = clamp(pile, 0.01, 0.98);
	vec3 once = pow(clamp(clear, 0.001, 0.999), vec3(thickness));
	vec3 rest = 1.0 / (1.0 - pile * pile * once * once);
	reflected = pile * (1.0 - once * once) * rest;
	return once * (1.0 - pile * pile) * rest / max(reflected, vec3(0.0001));
}

vec3 mathdot_leaf_light(vec3 normal, vec3 light, vec3 glow) {
	float facing = dot(normal, light);
	return (facing > 0.0 ? vec3(facing) : glow * -facing) / PI;
}

// The waxy shine on the lit side.
float mathdot_leaf_gloss(vec3 normal, vec3 light, vec3 view, float roughness) {
	float n_l = dot(normal, light);
	float n_v = max(dot(normal, view), 0.001);
	if (n_l <= 0.0) {
		return 0.0;
	}
	vec3 h = normalize(light + view);
	float n_h = max(dot(normal, h), 0.0);
	float a2 = max(pow(roughness, 4.0), 0.0001);
	float d = n_h * n_h * (a2 - 1.0) + 1.0;
	float shadowed = 0.5 / (n_l * sqrt(n_v * n_v * (1.0 - a2) + a2) + n_v * sqrt(n_l * n_l * (1.0 - a2) + a2));
	float edge = pow(1.0 - max(dot(light, h), 0.0), 5.0);
	return a2 / (PI * d * d) * shadowed * mix(0.04, 1.0, edge) * n_l;
}
)SHADER" },
	{ "glinting_floor",
			"Polished stone, marble and wet ground sparkle around lamps, as in a slow offline renderer, without flicker from single bright pixels.",
			"Glossy floors with a normal map, seen from a few meters away, under lamps with a light_size.",
			"Eight simple reads of the normal map per pixel. A lamp costs a few operations where its mirror image is far away, and one short formula for all eight places where it is near. Put it on the floor only.",
			R"SHADER(// Tiny lamp glints on polished floors. From afar one pixel covers several bumps of the normal map. Averaging the bumps
// first turns their glints into a dull patch; this adds up the light of eight places in the pixel instead.
//   varying mat4 glint_slopes;
//   varying vec3 glint_range;
//   varying mat3 glint_frame;
//   void fragment() {
//       glint_slopes = mathdot_glint_slopes(normal_texture, UV, vec2(textureSize(normal_texture, 0)), 1.0);
//       glint_range = mathdot_glint_range(glint_slopes);
//       glint_frame = mat3(TANGENT, BINORMAL, NORMAL);
//       NORMAL_MAP = texture(normal_texture, UV).rgb; // As usual, along with ALBEDO and ROUGHNESS.
//   }
//   void light() {
//       DIFFUSE_LIGHT += LIGHT_COLOR * ATTENUATION * max(dot(NORMAL, LIGHT), 0.0) / PI;
//       SPECULAR_LIGHT += LIGHT_COLOR * ATTENUATION * SPECULAR_AMOUNT *
//               mathdot_glints(glint_slopes, glint_range, glint_frame, LIGHT, VIEW, ROUGHNESS, LIGHT_DISC, vec3(0.04));
//   }
// The last value is the color of the mirror image: 0.04 for stone and water, the metal's color for metals.
// Lamps need a light_size above 0, as big as the glowing part. Glowing meshes that such a lamp stands for should not
// show up in screen-space reflections a second time. Made for flat floors and gentle bumps, up to about 20 degrees.

// The slope of the normal map at eight places spread over the pixel: x in the first two columns, y in the others.
// `strength` works like NORMAL_MAP_DEPTH, `size` is the texture's size in texels.
mat4 mathdot_glint_slopes(sampler2D normal_map, vec2 uv, vec2 size, float strength) {
	vec2 dx = dFdx(uv);
	vec2 dy = dFdy(uv);
	// Each place stands for an eighth of the pixel.
	float level = max(0.5 * log2(max(abs(dx.x * dy.y - dx.y * dy.x) * size.x * size.y, 0.000001)) - 1.5, 0.0);
	mat4 slopes;
	for (int i = 0; i < 8; i++) {
		// An even spread over the pixel (R2 sequence).
		vec2 place = fract(vec2(0.7548777, 0.5698403) * float(i) + 0.5) - 0.5;
		vec2 bump = textureLod(normal_map, uv + dx * place.x + dy * place.y, level).xy * 2.0 - 1.0;
		bump *= strength / sqrt(max(1.0 - dot(bump, bump), 0.05));
		slopes[i / 4][i % 4] = bump.x;
		slopes[2 + i / 4][i % 4] = bump.y;
	}
	return slopes;
}

// The middle of the eight slopes, and how far they reach from it.
vec3 mathdot_glint_range(mat4 slopes) {
	vec2 middle = vec2(dot(slopes[0] + slopes[1], vec4(0.125)), dot(slopes[2] + slopes[3], vec4(0.125)));
	vec4 x1 = slopes[0] - middle.x;
	vec4 x2 = slopes[1] - middle.x;
	vec4 y1 = slopes[2] - middle.y;
	vec4 y2 = slopes[3] - middle.y;
	vec4 reach = max(x1 * x1 + y1 * y1, x2 * x2 + y2 * y2);
	return vec3(middle, sqrt(max(max(reach.x, reach.y), max(reach.z, reach.w))));
}

// How much of a round lamp four places mirror, added up. Seen from the mirror direction, the gloss is an evenly covered
// sphere and the lamp a circle on it, so its share is the area of a cap: no loop over the lamp.
float mathdot_glint_four(vec4 x, vec4 y, vec2 plane, float bend, float v_h, float alpha2, float size2) {
	vec4 along = x * plane.x + y * plane.y;
	vec4 tilt2 = (x * x + y * y) * bend;
	vec4 around = 4.0 * (v_h * v_h * tilt2 + (bend - v_h * v_h * bend) * along * along + v_h * alpha2);
	vec4 lobe2 = around / (tilt2 + alpha2) * alpha2;
	vec4 q = around - size2;
	vec4 r = sqrt(q * q + 4.0 * size2 * lobe2);
	vec4 share = 2.0 * lobe2 / (r * max(r + q, 0.000000000001));
	return dot(share * (4.0 * v_h * size2 + lobe2 * lobe2 / alpha2) / (lobe2 + size2), vec4(1.0));
}

vec3 mathdot_glints(mat4 slopes, vec3 range, mat3 frame, vec3 light, vec3 view, float roughness, float disc, vec3 mirror_color) {
	vec3 l = light * frame;
	vec3 v = view * frame;
	vec3 halfway = l + v;
	if (l.z <= 0.0 || halfway.z <= 0.001) {
		return vec3(0.0);
	}
	vec2 h = halfway.xy / halfway.z; // The slope that mirrors the lamp's middle into the eye.
	float v_h = sqrt(clamp(0.5 + 0.5 * dot(l, v), 0.0001, 1.0));
	float edge = max(1.0 - disc, 0.01);
	float size2 = 1.0 / (edge * edge) - 1.0;
	float alpha = max(roughness * roughness, 0.0001);
	// Too far from the mirror image: less than a hundredth of what a gray floor scatters anyway.
	vec2 off = h - range.xy;
	float reach = range.z + 0.5 * sqrt(size2) / v_h + 1.3 * sqrt(alpha);
	if (dot(off, off) > reach * reach * (1.0 + dot(h, h))) {
		return vec3(0.0);
	}
	vec3 across = l - v;
	vec2 plane = across.xy - h * across.z;
	plane /= max(length(plane), 0.000001);
	float bend = 1.0 / (1.0 + dot(h, h));
	float sum = mathdot_glint_four(slopes[0] - h.x, slopes[2] - h.y, plane, bend, v_h, alpha * alpha, size2);
	sum += mathdot_glint_four(slopes[1] - h.x, slopes[3] - h.y, plane, bend, v_h, alpha * alpha, size2);
	float n_v = max(v.z, 0.0001);
	float shadowed = 0.5 / mix(2.0 * l.z * n_v, l.z + n_v, alpha);
	float rim = 1.0 - v_h;
	float rim2 = rim * rim;
	return mix(mirror_color, vec3(1.0), rim2 * rim2 * rim) * (sum * shadowed * l.z / (8.0 * PI));
}
)SHADER" },
	{ "deep_relief",
			"Gives flat walls and floors real depth from a height texture, without steps or missed edges.",
			"Brick, carvings, cobbles and scales seen up close at a slant.",
			"Two texel reads per texel that the view passes, up to 48. Use it near the camera only.",
			R"SHADER(// Depth for flat walls and floors. It finds the exact point where the view meets the height texture, where the usual
// method takes steps and can miss thin edges.
//   vec3 to_eye = normalize(vec3(dot(VIEW, TANGENT), -dot(VIEW, BINORMAL), dot(VIEW, NORMAL)));
//   vec3 hit = mathdot_relief(height_texture, UV, to_eye, 0.05);
//   vec2 uv = hit.xy; // Read all other textures there.
// `depth` is the deepest point in units of UV: 0.05 on a wall whose texture is 2 meters wide is 10 centimeters.
// White in the height texture is the wall's surface, black the deepest point. The texture has to repeat or
// have an even border. hit.z is the height there, from 0.0 to 1.0.
// Shadows and things that touch the surface still see it as flat. mathdot_relief_place() below changes that.

float mathdot_relief_texel(sampler2D tex, ivec2 at, ivec2 size, int lod) {
	return texelFetch(tex, ((at % size) + size) % size, lod).r;
}

// Follows a ray from `from` (UV and height) and returns the first point below the surface, or `from + along`.
vec3 mathdot_relief_ray(sampler2D tex, vec3 from, vec3 along, float lod_wanted) {
	const float most = 48.0;
	vec2 size0 = vec2(textureSize(tex, 0));
	float crossed = dot(abs(along.xy) * size0, vec2(1.0));
	float last = floor(log2(max(size0.x, size0.y)));
	int lod = int(clamp(ceil(max(lod_wanted - 0.5, log2(max(crossed, 1.0) / (most - 2.0)))), 0.0, last));
	ivec2 size = max(textureSize(tex, 0) >> lod, ivec2(1)); // textureSize(tex, lod) is wrong in some drivers if neighbors differ in lod.
	vec2 at = from.xy * vec2(size) - 0.5;
	vec2 go = along.xy * vec2(size);
	go = mix(go, vec2(1e-6), lessThan(abs(go), vec2(1e-6)));
	ivec2 cell = ivec2(floor(at));
	ivec2 step_to = ivec2(sign(go));
	vec2 every = abs(1.0 / go);
	vec2 next = (vec2(cell) + max(vec2(step_to), 0.0) - at) / go;
	float h00 = mathdot_relief_texel(tex, cell, size, lod);
	float h10 = mathdot_relief_texel(tex, cell + ivec2(1, 0), size, lod);
	float h01 = mathdot_relief_texel(tex, cell + ivec2(0, 1), size, lod);
	float h11 = mathdot_relief_texel(tex, cell + ivec2(1, 1), size, lod);
	float t = 0.0;
	for (int i = 0; i < int(most) + 2 && t < 1.0; i++) {
		float end = min(min(next.x, next.y), 1.0);
		// Within a cell, the height above the ray is a parabola: c + b * s + a * s * s.
		vec2 f = at + go * t - vec2(cell);
		float twist = h00 - h10 - h01 + h11;
		vec2 slope = vec2(h10 - h00, h01 - h00) + twist * f.yx;
		float c = h00 + (h10 - h00) * f.x + (h01 - h00) * f.y + twist * f.x * f.y - (from.z + along.z * t);
		float b = dot(slope, go) - along.z;
		float a = twist * go.x * go.y;
		if (c > 0.0) {
			return from + along * t;
		}
		float inside = b * b - 4.0 * a * c;
		if (inside >= 0.0) {
			float q = -0.5 * (b + (b < 0.0 ? -sqrt(inside) : sqrt(inside)));
			float s1 = abs(a) > 1e-12 ? q / a : -1.0;
			float s2 = abs(q) > 1e-12 ? c / q : -1.0;
			float s = min(s1 < 0.0 ? 2.0 : s1, s2 < 0.0 ? 2.0 : s2);
			if (s <= end - t) {
				return from + along * (t + s);
			}
		}
		t = end;
		// The next cell shares two of its corners with this one.
		if (next.x < next.y) {
			next.x += every.x;
			cell.x += step_to.x;
			ivec2 edge = cell + ivec2(max(step_to.x, 0), 0);
			float low = mathdot_relief_texel(tex, edge, size, lod);
			float high = mathdot_relief_texel(tex, edge + ivec2(0, 1), size, lod);
			if (step_to.x > 0) {
				h00 = h10;
				h01 = h11;
				h10 = low;
				h11 = high;
			} else {
				h10 = h00;
				h11 = h01;
				h00 = low;
				h01 = high;
			}
		} else {
			next.y += every.y;
			cell.y += step_to.y;
			ivec2 edge = cell + ivec2(0, max(step_to.y, 0));
			float low = mathdot_relief_texel(tex, edge, size, lod);
			float high = mathdot_relief_texel(tex, edge + ivec2(1, 0), size, lod);
			if (step_to.y > 0) {
				h00 = h01;
				h10 = h11;
				h01 = low;
				h11 = high;
			} else {
				h01 = h00;
				h11 = h10;
				h00 = low;
				h10 = high;
			}
		}
	}
	return from + along;
}

// Fragment only.
vec3 mathdot_relief(sampler2D tex, vec2 uv, vec3 to_eye, float depth) {
	vec2 size = vec2(textureSize(tex, 0));
	vec2 a = dFdx(uv) * size;
	vec2 b = dFdy(uv) * size;
	float lod = 0.5 * log2(max(max(dot(a, a), dot(b, b)), 1.0));
	vec2 slide = to_eye.xy / max(to_eye.z, 0.05) * depth;
	return mathdot_relief_ray(tex, vec3(uv, 1.0), vec3(-slide, -1.0), lod);
}

// Fragment only. Where the point that mathdot_relief() found lies in space, for VERTEX, `uv`, `to_eye` and `depth` as above.
// With it, shadows bend over the stones, and things stand between them:
//   vec3 hit = vec3(UV, 1.0);
//   if (!IN_SHADOW_PASS) { // Never leave this out if you write DEPTH: the search would run in every shadow map too.
//     hit = mathdot_relief(height_texture, UV, to_eye, 0.05);
//     LIGHT_VERTEX = mathdot_relief_place(VERTEX, UV, VIEW, to_eye, hit, 0.05);
//   }
//   vec4 screen = PROJECTION_MATRIX * vec4(LIGHT_VERTEX, 1.0);
//   DEPTH = IN_SHADOW_PASS ? FRAGCOORD.z : screen.z / screen.w;
// LIGHT_VERTEX is cheap. DEPTH can be expensive on big floors, because the graphics card then draws pixels that something
// else hides. Without the `if`, a harbor quay took 11.7 instead of 4.1 ms per frame on a Radeon RX 9060 XT. So write
// DEPTH only where things touch the surface, on a small mesh of its own if possible, and measure it.
// The relief lies below the mesh, which would shadow all of it. So turn off cast_shadow on floors. On walls, put this
// in vertex(), with the relief's depth in meters (0.05 times the size that the texture covers):
//   if (IN_SHADOW_PASS) { VERTEX -= NORMAL * depth_in_meters; }
vec3 mathdot_relief_place(vec3 vertex, vec2 uv, vec3 view, vec3 to_eye, vec3 hit, float depth) {
	vec2 a = dFdx(uv);
	vec2 b = dFdy(uv);
	float size = sqrt(length(cross(dFdx(vertex), dFdy(vertex))) / max(abs(a.x * b.y - a.y * b.x), 1e-12)); // Of one UV unit.
	return vertex - view * ((1.0 - hit.z) / max(to_eye.z, 0.05) * depth * size);
}

// 1.0 where the light reaches the point that mathdot_relief() found, 0.0 in the shadow of the relief.
// `to_light` is in the same directions as `to_eye`.
// From afar, mathdot_relief() finds its point on a smaller mipmap, which can lie below the sharp one that the light is
// followed through here. So this starts on the sharp one again. Otherwise stones would shade themselves, in wide bands.
float mathdot_relief_light(sampler2D tex, vec3 hit, vec3 to_light, float depth) {
	if (to_light.z <= 0.0) {
		return 0.0;
	}
	ivec2 size = textureSize(tex, 0);
	vec2 at = hit.xy * vec2(size) - 0.5;
	ivec2 cell = ivec2(floor(at));
	at -= vec2(cell);
	hit.z = mix(mix(mathdot_relief_texel(tex, cell, size, 0), mathdot_relief_texel(tex, cell + ivec2(1, 0), size, 0), at.x),
			mix(mathdot_relief_texel(tex, cell + ivec2(0, 1), size, 0), mathdot_relief_texel(tex, cell + ivec2(1, 1), size, 0), at.x), at.y);
	float up = 1.0 - hit.z;
	vec3 along = vec3(to_light.xy / max(to_light.z, 0.05) * depth * up, up);
	vec3 from = vec3(hit.xy, hit.z) + along * 0.02;
	from.z += 0.01;
	vec3 end = mathdot_relief_ray(tex, from, along, 0.0);
	return end.z >= from.z + along.z - 0.0001 ? 1.0 : 0.0;
}
)SHADER" },
	{ "eye_iris",
			"Eyes whose iris lies behind a clear, bent front, so it stays deep and alive from the side.",
			"Characters whose faces fill a good part of the screen.",
			"A little arithmetic. No extra texture read.",
			R"SHADER(// The iris behind the clear front of the eye. From the side it seems to turn toward the viewer, as in real eyes.
//   // vertex(): the eye looks along +Z of its mesh, with its center at the origin.
//   place = VERTEX;
//   outward = NORMAL;
//   // fragment():
//   vec3 eye = (inverse(MODEL_MATRIX) * vec4(CAMERA_POSITION_WORLD, 1.0)).xyz;
//   vec2 iris = mathdot_iris(place, normalize(outward), normalize(eye - place), 0.0088, 0.006);
//   if (length(iris) < 1.0 && place.z > 0.0) { ALBEDO = texture(iris_texture, iris * vec2(0.5, -0.5) + 0.5).rgb; }
// `iris_z` is how far the iris lies in front of the eye's center, and `iris_radius` its size, in the mesh's units.
// A real eye has a radius of 0.012, its iris 0.0088 in front of the center and 0.006 in radius.
// Returns where the view meets the iris: (0, 0) is the pupil's center and a length of 1.0 the rim.

vec2 mathdot_iris(vec3 position, vec3 normal, vec3 to_eye, float iris_z, float iris_radius) {
	const float index = 1.336; // Of the fluid behind the front.
	vec3 inward = refract(-to_eye, normal, 1.0 / index);
	float way = (iris_z - position.z) / min(inward.z, -0.01);
	return (position.xy + inward.xy * way) / iris_radius;
}
)SHADER" },
	{ "swaying_tree",
			"Trees whose trunk, branches and twigs each sway at their own pace, without stretching.",
			"Trees near the camera whose branches are known, together with MathdotTreeSway.",
			"Four texel reads per vertex, and a few microseconds of processor time per tree and frame.",
			R"SHADER(// Moves the vertices of a tree with its branches. MathdotTreeSway works out how the branches sway.
//   uniform sampler2D sway : filter_nearest, repeat_disable; // MathdotTreeSway.get_texture()
//   // vertex(): CUSTOM0 holds what MathdotTreeSway.make_vertex_data() gives, two numbers for each vertex.
//   mathdot_sway_tree(sway, 0, CUSTOM0.xy, VERTEX, NORMAL, TANGENT);
//   BINORMAL = cross(NORMAL, TANGENT) * (dot(cross(old_normal, old_tangent), BINORMAL) < 0.0 ? -1.0 : 1.0); // With normal maps only.
// `tree` is the number of the tree. For many trees in a MultiMesh, use INSTANCE_ID.
// Work in the space of the mesh, as vertex() does by default. Give the mesh some extra cull margin.

vec3 mathdot_sway_turn(vec4 rotation, vec3 v) {
	vec3 t = 2.0 * cross(rotation.xyz, v);
	return v + rotation.w * t + cross(rotation.xyz, t);
}

void mathdot_sway_tree(sampler2D sway, int tree, vec2 place, inout vec3 vertex, inout vec3 normal, inout vec3 tangent) {
	ivec2 at = ivec2(int(place.x + 0.5), tree * 4);
	vec4 socket_turn = texelFetch(sway, at, 0);
	vec3 socket_move = texelFetch(sway, at + ivec2(0, 1), 0).xyz;
	vec4 own_turn = texelFetch(sway, at + ivec2(0, 2), 0);
	vec3 own_move = texelFetch(sway, at + ivec2(0, 3), 0).xyz;
	// The branch leaves its parent in the parent's direction and bends evenly from there.
	float weight = place.y * (2.0 - place.y);
	vertex = mix(mathdot_sway_turn(socket_turn, vertex) + socket_move, mathdot_sway_turn(own_turn, vertex) + own_move, weight);
	normal = normalize(mix(mathdot_sway_turn(socket_turn, normal), mathdot_sway_turn(own_turn, normal), weight));
	tangent = normalize(mix(mathdot_sway_turn(socket_turn, tangent), mathdot_sway_turn(own_turn, tangent), weight));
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
