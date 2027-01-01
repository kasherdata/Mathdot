/**************************************************************************/
/*  mathdot_eye_material.cpp                                              */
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

#include "mathdot_eye_material.h"

#include "core/object/class_db.h"
#include "core/version.h"
#include "scene/resources/texture.h"
#include "servers/rendering/rendering_server.h"

Mutex MathdotEyeMaterial::shader_mutex;
RID MathdotEyeMaterial::shader;

void MathdotEyeMaterial::set_eye_radius(float p_radius) {
	eye_radius = p_radius;
	RS::get_singleton()->material_set_param(_get_material(), "eye_radius", eye_radius);
}

float MathdotEyeMaterial::get_eye_radius() const {
	return eye_radius;
}

void MathdotEyeMaterial::set_sclera_color(const Color &p_color) {
	sclera_color = p_color;
	RS::get_singleton()->material_set_param(_get_material(), "sclera_color", sclera_color);
}

Color MathdotEyeMaterial::get_sclera_color() const {
	return sclera_color;
}

void MathdotEyeMaterial::set_sclera_texture(const Ref<Texture2D> &p_texture) {
	sclera_texture = p_texture;
	RS::get_singleton()->material_set_param(_get_material(), "sclera_texture", sclera_texture.is_valid() ? Variant(sclera_texture->get_rid()) : Variant());
}

Ref<Texture2D> MathdotEyeMaterial::get_sclera_texture() const {
	return sclera_texture;
}

void MathdotEyeMaterial::set_sclera_softness(float p_softness) {
	sclera_softness = p_softness;
	RS::get_singleton()->material_set_param(_get_material(), "sclera_softness", sclera_softness);
}

float MathdotEyeMaterial::get_sclera_softness() const {
	return sclera_softness;
}

void MathdotEyeMaterial::set_iris_color(const Color &p_color) {
	iris_color = p_color;
	RS::get_singleton()->material_set_param(_get_material(), "iris_color", iris_color);
}

Color MathdotEyeMaterial::get_iris_color() const {
	return iris_color;
}

void MathdotEyeMaterial::set_iris_texture(const Ref<Texture2D> &p_texture) {
	iris_texture = p_texture;
	RS::get_singleton()->material_set_param(_get_material(), "iris_texture", iris_texture.is_valid() ? Variant(iris_texture->get_rid()) : Variant());
	RS::get_singleton()->material_set_param(_get_material(), "has_iris_texture", iris_texture.is_valid());
}

Ref<Texture2D> MathdotEyeMaterial::get_iris_texture() const {
	return iris_texture;
}

void MathdotEyeMaterial::set_iris_size(float p_size) {
	iris_size = p_size;
	RS::get_singleton()->material_set_param(_get_material(), "iris_size", iris_size);
}

float MathdotEyeMaterial::get_iris_size() const {
	return iris_size;
}

void MathdotEyeMaterial::set_iris_depth(float p_depth) {
	iris_depth = p_depth;
	RS::get_singleton()->material_set_param(_get_material(), "iris_depth", iris_depth);
}

float MathdotEyeMaterial::get_iris_depth() const {
	return iris_depth;
}

void MathdotEyeMaterial::set_pupil_size(float p_size) {
	pupil_size = p_size;
	RS::get_singleton()->material_set_param(_get_material(), "pupil_size", pupil_size);
}

float MathdotEyeMaterial::get_pupil_size() const {
	return pupil_size;
}

void MathdotEyeMaterial::set_rim_darkness(float p_darkness) {
	rim_darkness = p_darkness;
	RS::get_singleton()->material_set_param(_get_material(), "rim_darkness", rim_darkness);
}

float MathdotEyeMaterial::get_rim_darkness() const {
	return rim_darkness;
}

void MathdotEyeMaterial::set_rim_width(float p_width) {
	rim_width = p_width;
	RS::get_singleton()->material_set_param(_get_material(), "rim_width", rim_width);
}

float MathdotEyeMaterial::get_rim_width() const {
	return rim_width;
}

void MathdotEyeMaterial::set_cornea_bulge(float p_bulge) {
	cornea_bulge = p_bulge;
	RS::get_singleton()->material_set_param(_get_material(), "cornea_bulge", cornea_bulge);
}

float MathdotEyeMaterial::get_cornea_bulge() const {
	return cornea_bulge;
}

void MathdotEyeMaterial::set_wet_roughness(float p_roughness) {
	wet_roughness = p_roughness;
	RS::get_singleton()->material_set_param(_get_material(), "wet_roughness", wet_roughness);
}

float MathdotEyeMaterial::get_wet_roughness() const {
	return wet_roughness;
}

void MathdotEyeMaterial::set_lid_shadow(float p_shadow) {
	lid_shadow = p_shadow;
	RS::get_singleton()->material_set_param(_get_material(), "lid_shadow", lid_shadow);
}

float MathdotEyeMaterial::get_lid_shadow() const {
	return lid_shadow;
}

void MathdotEyeMaterial::set_lid_corner_left(const Vector2 &p_corner_left) {
	lid_corner_left = p_corner_left;
	RS::get_singleton()->material_set_param(_get_material(), "lid_corner_left", lid_corner_left);
}

Vector2 MathdotEyeMaterial::get_lid_corner_left() const {
	return lid_corner_left;
}

void MathdotEyeMaterial::set_lid_corner_right(const Vector2 &p_corner_right) {
	lid_corner_right = p_corner_right;
	RS::get_singleton()->material_set_param(_get_material(), "lid_corner_right", lid_corner_right);
}

Vector2 MathdotEyeMaterial::get_lid_corner_right() const {
	return lid_corner_right;
}

void MathdotEyeMaterial::set_lid_upper(float p_upper) {
	lid_upper = p_upper;
	RS::get_singleton()->material_set_param(_get_material(), "lid_upper", lid_upper);
}

float MathdotEyeMaterial::get_lid_upper() const {
	return lid_upper;
}

void MathdotEyeMaterial::set_lid_lower(float p_lower) {
	lid_lower = p_lower;
	RS::get_singleton()->material_set_param(_get_material(), "lid_lower", lid_lower);
}

float MathdotEyeMaterial::get_lid_lower() const {
	return lid_lower;
}

void MathdotEyeMaterial::set_lid_thickness(float p_thickness) {
	lid_thickness = p_thickness;
	RS::get_singleton()->material_set_param(_get_material(), "lid_thickness", lid_thickness);
}

float MathdotEyeMaterial::get_lid_thickness() const {
	return lid_thickness;
}

void MathdotEyeMaterial::set_lid_turn(const Quaternion &p_turn) {
	lid_turn = p_turn.normalized();
	RS::get_singleton()->material_set_param(_get_material(), "lid_turn", Vector4(lid_turn.x, lid_turn.y, lid_turn.z, lid_turn.w));
}

Quaternion MathdotEyeMaterial::get_lid_turn() const {
	return lid_turn;
}

Shader::Mode MathdotEyeMaterial::get_shader_mode() const {
	return Shader::MODE_SPATIAL;
}

RID MathdotEyeMaterial::get_rid() const {
	_update_shader();
	if (!shader_set) {
		RS::get_singleton()->material_set_shader(_get_material(), shader);
		shader_set = true;
	}
	return _get_material();
}

RID MathdotEyeMaterial::get_shader_rid() const {
	_update_shader();
	return shader;
}

void MathdotEyeMaterial::cleanup_shader() {
	if (shader.is_valid()) {
		RS::get_singleton()->free_rid(shader);
		shader = RID();
	}
}

void MathdotEyeMaterial::_update_shader() {
	MutexLock shader_lock(shader_mutex);
	if (shader.is_null()) {
		shader = RS::get_singleton()->shader_create();
		RS::get_singleton()->shader_set_code(shader, R"(
// NOTE: Shader automatically converted from )" GODOT_VERSION_NAME " " GODOT_VERSION_FULL_CONFIG R"('s MathdotEyeMaterial.

shader_type spatial;

// How it works: mathdot/research/eyes/README.md. All lengths but eye_radius are in eyeball radii.
uniform float eye_radius = 0.012;
uniform vec3 sclera_color : source_color = vec3(0.74, 0.70, 0.67);
uniform sampler2D sclera_texture : source_color, hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float sclera_softness : hint_range(0, 1) = 0.5;
uniform vec3 iris_color : source_color = vec3(0.32, 0.19, 0.09);
uniform sampler2D iris_texture : source_color, hint_default_white, filter_linear_mipmap_anisotropic, repeat_disable;
uniform bool has_iris_texture = false;
uniform float iris_size : hint_range(0.2, 0.8) = 0.49;
uniform float iris_depth : hint_range(0, 0.3) = 0.08;
uniform float pupil_size : hint_range(0.05, 0.9) = 0.35;
uniform float rim_darkness : hint_range(0, 1) = 0.6;
uniform float rim_width : hint_range(0.01, 0.5) = 0.12;
uniform float cornea_bulge : hint_range(0.5, 1) = 0.65;
uniform float wet_roughness : hint_range(0.02, 0.5) = 0.05;
uniform float lid_shadow : hint_range(0, 1) = 0.0;
uniform float lid_upper : hint_range(-1, 1) = 0.3;
uniform float lid_lower : hint_range(-1, 1) = -0.3;
uniform vec2 lid_corner_left = vec2(-0.85, 0.0);
uniform vec2 lid_corner_right = vec2(0.85, 0.0);
uniform float lid_thickness : hint_range(0, 0.5) = 0.12;
uniform vec4 lid_turn = vec4(0.0, 0.0, 0.0, 1.0); // How the eye is turned in the face.

const float WATER = 1.336; // How much the cornea and the water behind it bend light.
const float SKY_GAIN = 1.2;
const vec2 SKY_LIDS = vec2(1.0, 0.7); // The lower lid lies flatter.
const vec3 LID_COLOR = vec3(0.45, 0.32, 0.26); // What skin gives back of the light.

varying vec3 place; // On the eye.
varying vec3 iris_place; // Where the eye's ray meets the iris.
varying float iris_share;
varying float lamp_alpha;

// The cornea is a part of a smaller sphere around (0, 0, cornea_center()).
float iris_edge() {
	return sqrt(1.0 - iris_size * iris_size);
}

float cornea_radius() {
	return max(cornea_bulge, iris_size + 0.01);
}

float cornea_center() {
	return iris_edge() - sqrt(cornea_radius() * cornea_radius() - iris_size * iris_size);
}

float through(float cos_in, float cos_out) {
	float a = (cos_in - WATER * cos_out) / (cos_in + WATER * cos_out);
	float b = (cos_out - WATER * cos_in) / (cos_out + WATER * cos_in);
	return 1.0 - 0.5 * (a * a + b * b);
}

float noise(float x, float around) {
	float i = floor(x);
	float f = x - i;
	vec2 a = fract(sin(vec2(mod(i, around), mod(i + 1.0, around)) * 91.345 + around) * 47453.55);
	return mix(a.x, a.y, f * f * (3.0 - 2.0 * f));
}

// The lids stay where they are when the eye turns.
vec3 in_face(vec3 v) {
	return v + 2.0 * cross(lid_turn.xyz, cross(lid_turn.xyz, v) + lid_turn.w * v);
}

// How far away the edges of the upper and the lower lid are.
vec2 to_lids(vec3 p) {
	float x = (p.x - lid_corner_left.x) / (lid_corner_right.x - lid_corner_left.x);
	float open = 4.0 * x * (1.0 - x);
	float y = p.y - mix(lid_corner_left.y, lid_corner_right.y, x);
	return vec2(lid_upper * open - y, y - lid_lower * open) / sqrt(max(1.0 - p.y * p.y, 0.2));
}

// Does a light get past the lids to a place on the eye? They end a little above it.
float past_lids(vec3 p, vec3 to_light, float low, float high_enough) {
	float b = dot(p, to_light);
	float high = 1.0 + lid_thickness;
	p += to_light * max(-b + sqrt(max(b * b - dot(p, p) + high * high, 0.0)), 0.0);
	vec2 way = to_lids(in_face(normalize(p)));
	return mix(1.0, smoothstep(low, high_enough, min(way.x, way.y)), lid_shadow);
}

// The share of the sky that is seen between two long walls.
float between_lids(vec3 p) {
	vec2 way = max(to_lids(p), 0.0);
	vec2 high = lid_thickness * SKY_LIDS;
	vec2 seen = way / sqrt(way * way + high * high + 1e-6);
	return 0.5 * (seen.x + seen.y);
}

void vertex() {
	// Any sphere takes the shape of an eye.
	vec3 way = normalize(VERTEX);
	float far = 1.0;
	if (way.z > iris_edge()) {
		float c = cornea_center();
		far = c * way.z + sqrt(cornea_radius() * cornea_radius() - c * c * (1.0 - way.z * way.z));
	}
	place = way * far;
	VERTEX = place * eye_radius;
	NORMAL = way;
}

void fragment() {
	mat4 to_view = VIEW_MATRIX * MODEL_MATRIX;
	vec3 camera = (inverse(to_view) * vec4(0.0, 0.0, 0.0, 1.0)).xyz / eye_radius;
	vec3 ray = normalize(place - camera);

	// The exact place on the round shape, whatever the mesh is.
	float c = cornea_center();
	float k = cornea_radius();
	vec3 from = place - ray * 2.0;
	vec3 o = from - vec3(0.0, 0.0, c);
	float b = dot(o, ray);
	float d = b * b - dot(o, o) + k * k;
	vec3 lens_place = from + ray * (-b - sqrt(max(d, 0.0)));
	float lens = step(0.0, d) * step(0.0, lens_place.z) * (1.0 - smoothstep(iris_size * 0.95, iris_size * 1.06, length(lens_place.xy)));
	vec3 lens_normal = (lens_place - vec3(0.0, 0.0, c)) / k;
	float b2 = dot(from, ray);
	float d2 = b2 * b2 - dot(from, from) + 1.0;
	vec3 ball_normal = d2 > 0.0 ? normalize(from + ray * (-b2 - sqrt(max(d2, 0.0)))) : normalize(place);
	vec3 normal = normalize(mix(ball_normal, lens_normal, lens));

	// Into the eye, to the iris.
	vec3 inside = refract(ray, lens_normal, 1.0 / WATER);
	float iris_z = iris_edge() - iris_depth;
	iris_place = lens_place + inside * max((iris_z - lens_place.z) / min(inside.z, -0.05), 0.0);
	float r = length(iris_place.xy) / iris_size;
	float edge = max(fwidth(r), 0.01);
	iris_share = lens * (1.0 - smoothstep(1.0 - edge, 1.0 + edge, r));

	vec3 iris = iris_color;
	float ring = clamp((r - pupil_size) / (1.0 - pupil_size), 0.0, 1.0);
	if (has_iris_texture) {
		// The picture has a pupil of its own, up to a third of its iris.
		float in_picture = r < pupil_size ? r / pupil_size * 0.333 : mix(0.333, 1.0, ring);
		iris *= texture(iris_texture, 0.5 + vec2(iris_place.x, -iris_place.y) / max(r * iris_size, 1e-4) * in_picture * 0.5).rgb;
	} else {
		// Threads from the pupil outward, lighter around the pupil.
		float turn = atan(iris_place.y, iris_place.x) / TAU + 0.5;
		float threads = mix(noise(turn * 90.0 + ring * 1.5, 90.0), noise(turn * 210.0 - ring * 2.0, 210.0), 0.45);
		float fade = clamp(1.0 - fwidth(r) * 25.0, 0.0, 1.0);
		iris *= mix(1.0, 0.3 + 1.4 * smoothstep(0.1, 0.9, threads), fade) * mix(1.35, 0.85, smoothstep(0.1, 0.5, ring + (threads - 0.5) * 0.2 * fade));
	}
	iris *= 1.0 - rim_darkness * smoothstep(1.0 - rim_width * 2.0, 1.0, r);
	iris *= smoothstep(pupil_size - edge, pupil_size + edge + 0.02, r);

	vec3 sclera = sclera_color * texture(sclera_texture, UV).rgb;
	// The clear edge of the cornea lets the dark behind it shine through.
	float white_edge = length(lens_place.xy) / iris_size;
	sclera *= 1.0 - rim_darkness * 0.5 * step(0.0, lens_place.z) * (1.0 - smoothstep(1.0, 1.0 + rim_width, white_edge)) * step(0.0, d);

	// The sky lights it more evenly than one lamp does.
	ALBEDO = mix(sclera, iris * SKY_GAIN, iris_share);
	if (lid_shadow > 0.0) {
		float seen = mix(1.0, between_lids(in_face(mix(place, iris_place, iris_share))), lid_shadow);
		// Light that the lids take away comes back in part, and redder.
		vec3 bounced = 1.0 / (1.0 - LID_COLOR * (1.0 - seen));
		ALBEDO *= bounced / bounced.g;
		AO = seen * bounced.g;
	}
	NORMAL = normalize((to_view * vec4(normal, 0.0)).xyz);
	ROUGHNESS = wet_roughness;
	SPECULAR = 0.36; // Water.
	// So that small eyes don't sparkle.
	vec3 change = fwidth(normal);
	lamp_alpha = sqrt(min(pow(wet_roughness, 4.0) + min(dot(change, change) * 0.25, 0.18), 1.0));
}

void light() {
	mat4 to_view = VIEW_MATRIX * MODEL_MATRIX;
	vec3 to_light = normalize((vec4(LIGHT, 0.0) * to_view).xyz);
	vec3 power = LIGHT_COLOR * ATTENUATION / PI;

	float lit = 0.0;
	vec3 entry = place;
	if (iris_share > 0.0) {
		// Where on the cornea did the light come in that reaches this place on the iris?
		float c = cornea_center();
		float k = cornea_radius();
		vec3 o = iris_place - vec3(0.0, 0.0, c);
		vec3 way = -to_light;
		vec3 n = vec3(0.0);
		float far = 0.0;
		for (int i = 0; i < 4; i++) {
			float b = -dot(o, way);
			far = -b + sqrt(max(b * b - dot(o, o) + k * k, 0.0));
			n = (o - way * far) / k;
			way = i < 3 ? refract(-to_light, n, 1.0 / WATER) : way;
		}
		float cos_in = dot(n, to_light);
		entry = n * k + vec3(0.0, 0.0, c);
		if (cos_in > 0.0) {
			// The cornea is a lens: it gathers the light, and more so from the side.
			float cos_out = sqrt(1.0 - (1.0 - cos_in * cos_in) / (WATER * WATER));
			float bend = (WATER * cos_out - cos_in) / (k * WATER) * far;
			float spread = max(abs((1.0 - bend) * (1.0 - bend / (cos_out * cos_out))), 0.05);
			lit = through(cos_in, cos_out) * cos_in / cos_out / spread * max(-way.z, 0.0);
			lit *= 1.0 - smoothstep(iris_size * 0.94, iris_size * 1.02, length(n.xy) * k);
			// The color is what one sees with the light in front.
			float front = 1.0 - (c + k - iris_edge() + iris_depth) * (WATER - 1.0) / (k * WATER);
			lit *= front * front / (0.979 * SKY_GAIN);
		}
	}
	float cosine = dot(NORMAL, LIGHT);
	vec3 white_power = power;
	if (lid_shadow > 0.0) {
		white_power *= past_lids(place, to_light, -0.16, 0.08); // The white scatters light, so its shadows are soft.
		power *= past_lids(entry, to_light, -0.03, 0.05);
	}
	// Light goes a little way through the white.
	vec3 soft = vec3(0.2, 0.1, 0.06) * sclera_softness;
	vec3 white = max(vec3(cosine) + soft, 0.0) / ((1.0 + soft) * (1.0 + soft));
	DIFFUSE_LIGHT += mix(white * white_power, vec3(lit) * power, iris_share);

	if (cosine > 0.0) {
		vec3 half_way = normalize(LIGHT + VIEW);
		float cos_half = clamp(dot(NORMAL, half_way), 0.0, 1.0);
		float cos_view = max(dot(NORMAL, VIEW), 1e-4);
		float a2 = lamp_alpha * lamp_alpha;
		float f = cos_half * cos_half * (a2 - 1.0) + 1.0;
		float fresnel = 0.0207 + 0.9793 * pow(1.0 - clamp(dot(LIGHT, half_way), 0.0, 1.0), 5.0);
		float visible = 0.5 / max(mix(2.0 * cosine * cos_view, cosine + cos_view, lamp_alpha), 1e-4);
		SPECULAR_LIGHT += a2 / (f * f) * visible * fresnel * cosine * power * SPECULAR_AMOUNT;
	}
}
)");
	}
}

void MathdotEyeMaterial::_bind_methods() {
	ClassDB::bind_method(D_METHOD("set_eye_radius", "radius"), &MathdotEyeMaterial::set_eye_radius);
	ClassDB::bind_method(D_METHOD("get_eye_radius"), &MathdotEyeMaterial::get_eye_radius);
	ClassDB::bind_method(D_METHOD("set_sclera_color", "color"), &MathdotEyeMaterial::set_sclera_color);
	ClassDB::bind_method(D_METHOD("get_sclera_color"), &MathdotEyeMaterial::get_sclera_color);
	ClassDB::bind_method(D_METHOD("set_sclera_texture", "texture"), &MathdotEyeMaterial::set_sclera_texture);
	ClassDB::bind_method(D_METHOD("get_sclera_texture"), &MathdotEyeMaterial::get_sclera_texture);
	ClassDB::bind_method(D_METHOD("set_sclera_softness", "softness"), &MathdotEyeMaterial::set_sclera_softness);
	ClassDB::bind_method(D_METHOD("get_sclera_softness"), &MathdotEyeMaterial::get_sclera_softness);
	ClassDB::bind_method(D_METHOD("set_iris_color", "color"), &MathdotEyeMaterial::set_iris_color);
	ClassDB::bind_method(D_METHOD("get_iris_color"), &MathdotEyeMaterial::get_iris_color);
	ClassDB::bind_method(D_METHOD("set_iris_texture", "texture"), &MathdotEyeMaterial::set_iris_texture);
	ClassDB::bind_method(D_METHOD("get_iris_texture"), &MathdotEyeMaterial::get_iris_texture);
	ClassDB::bind_method(D_METHOD("set_iris_size", "size"), &MathdotEyeMaterial::set_iris_size);
	ClassDB::bind_method(D_METHOD("get_iris_size"), &MathdotEyeMaterial::get_iris_size);
	ClassDB::bind_method(D_METHOD("set_iris_depth", "depth"), &MathdotEyeMaterial::set_iris_depth);
	ClassDB::bind_method(D_METHOD("get_iris_depth"), &MathdotEyeMaterial::get_iris_depth);
	ClassDB::bind_method(D_METHOD("set_pupil_size", "size"), &MathdotEyeMaterial::set_pupil_size);
	ClassDB::bind_method(D_METHOD("get_pupil_size"), &MathdotEyeMaterial::get_pupil_size);
	ClassDB::bind_method(D_METHOD("set_rim_darkness", "darkness"), &MathdotEyeMaterial::set_rim_darkness);
	ClassDB::bind_method(D_METHOD("get_rim_darkness"), &MathdotEyeMaterial::get_rim_darkness);
	ClassDB::bind_method(D_METHOD("set_rim_width", "width"), &MathdotEyeMaterial::set_rim_width);
	ClassDB::bind_method(D_METHOD("get_rim_width"), &MathdotEyeMaterial::get_rim_width);
	ClassDB::bind_method(D_METHOD("set_cornea_bulge", "bulge"), &MathdotEyeMaterial::set_cornea_bulge);
	ClassDB::bind_method(D_METHOD("get_cornea_bulge"), &MathdotEyeMaterial::get_cornea_bulge);
	ClassDB::bind_method(D_METHOD("set_wet_roughness", "roughness"), &MathdotEyeMaterial::set_wet_roughness);
	ClassDB::bind_method(D_METHOD("get_wet_roughness"), &MathdotEyeMaterial::get_wet_roughness);
	ClassDB::bind_method(D_METHOD("set_lid_shadow", "shadow"), &MathdotEyeMaterial::set_lid_shadow);
	ClassDB::bind_method(D_METHOD("get_lid_shadow"), &MathdotEyeMaterial::get_lid_shadow);
	ClassDB::bind_method(D_METHOD("set_lid_corner_left", "corner_left"), &MathdotEyeMaterial::set_lid_corner_left);
	ClassDB::bind_method(D_METHOD("get_lid_corner_left"), &MathdotEyeMaterial::get_lid_corner_left);
	ClassDB::bind_method(D_METHOD("set_lid_corner_right", "corner_right"), &MathdotEyeMaterial::set_lid_corner_right);
	ClassDB::bind_method(D_METHOD("get_lid_corner_right"), &MathdotEyeMaterial::get_lid_corner_right);
	ClassDB::bind_method(D_METHOD("set_lid_upper", "upper"), &MathdotEyeMaterial::set_lid_upper);
	ClassDB::bind_method(D_METHOD("get_lid_upper"), &MathdotEyeMaterial::get_lid_upper);
	ClassDB::bind_method(D_METHOD("set_lid_lower", "lower"), &MathdotEyeMaterial::set_lid_lower);
	ClassDB::bind_method(D_METHOD("get_lid_lower"), &MathdotEyeMaterial::get_lid_lower);
	ClassDB::bind_method(D_METHOD("set_lid_thickness", "thickness"), &MathdotEyeMaterial::set_lid_thickness);
	ClassDB::bind_method(D_METHOD("get_lid_thickness"), &MathdotEyeMaterial::get_lid_thickness);
	ClassDB::bind_method(D_METHOD("set_lid_turn", "turn"), &MathdotEyeMaterial::set_lid_turn);
	ClassDB::bind_method(D_METHOD("get_lid_turn"), &MathdotEyeMaterial::get_lid_turn);
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "eye_radius", PROPERTY_HINT_RANGE, "0.001,1,0.0001,or_greater,suffix:m"), "set_eye_radius", "get_eye_radius");

	ADD_GROUP("Sclera", "sclera_");
	ADD_PROPERTY(PropertyInfo(Variant::COLOR, "sclera_color", PROPERTY_HINT_COLOR_NO_ALPHA), "set_sclera_color", "get_sclera_color");
	ADD_PROPERTY(PropertyInfo(Variant::OBJECT, "sclera_texture", PROPERTY_HINT_RESOURCE_TYPE, Texture2D::get_class_static()), "set_sclera_texture", "get_sclera_texture");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "sclera_softness", PROPERTY_HINT_RANGE, "0,1,0.01"), "set_sclera_softness", "get_sclera_softness");

	ADD_GROUP("Iris", "iris_");
	ADD_PROPERTY(PropertyInfo(Variant::COLOR, "iris_color", PROPERTY_HINT_COLOR_NO_ALPHA), "set_iris_color", "get_iris_color");
	ADD_PROPERTY(PropertyInfo(Variant::OBJECT, "iris_texture", PROPERTY_HINT_RESOURCE_TYPE, Texture2D::get_class_static()), "set_iris_texture", "get_iris_texture");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "iris_size", PROPERTY_HINT_RANGE, "0.2,0.8,0.01"), "set_iris_size", "get_iris_size");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "iris_depth", PROPERTY_HINT_RANGE, "0,0.3,0.001"), "set_iris_depth", "get_iris_depth");

	ADD_GROUP("Pupil and Rim", "");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "pupil_size", PROPERTY_HINT_RANGE, "0.05,0.9,0.01"), "set_pupil_size", "get_pupil_size");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "rim_darkness", PROPERTY_HINT_RANGE, "0,1,0.01"), "set_rim_darkness", "get_rim_darkness");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "rim_width", PROPERTY_HINT_RANGE, "0.01,0.5,0.01"), "set_rim_width", "get_rim_width");

	ADD_GROUP("Cornea", "");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "cornea_bulge", PROPERTY_HINT_RANGE, "0.5,1,0.01"), "set_cornea_bulge", "get_cornea_bulge");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "wet_roughness", PROPERTY_HINT_RANGE, "0.02,0.5,0.01"), "set_wet_roughness", "get_wet_roughness");

	ADD_GROUP("Lids", "lid_");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "lid_shadow", PROPERTY_HINT_RANGE, "0,1,0.01"), "set_lid_shadow", "get_lid_shadow");
	ADD_PROPERTY(PropertyInfo(Variant::VECTOR2, "lid_corner_left", PROPERTY_HINT_RANGE, "-1,1,0.001"), "set_lid_corner_left", "get_lid_corner_left");
	ADD_PROPERTY(PropertyInfo(Variant::VECTOR2, "lid_corner_right", PROPERTY_HINT_RANGE, "-1,1,0.001"), "set_lid_corner_right", "get_lid_corner_right");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "lid_upper", PROPERTY_HINT_RANGE, "-1,1,0.001"), "set_lid_upper", "get_lid_upper");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "lid_lower", PROPERTY_HINT_RANGE, "-1,1,0.001"), "set_lid_lower", "get_lid_lower");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "lid_thickness", PROPERTY_HINT_RANGE, "0,0.5,0.001"), "set_lid_thickness", "get_lid_thickness");
	ADD_PROPERTY(PropertyInfo(Variant::QUATERNION, "lid_turn"), "set_lid_turn", "get_lid_turn");
}

MathdotEyeMaterial::MathdotEyeMaterial() {
	_set_material(RS::get_singleton()->material_create());
	set_eye_radius(eye_radius);
	set_sclera_color(sclera_color);
	set_sclera_softness(sclera_softness);
	set_iris_color(iris_color);
	set_iris_size(iris_size);
	set_iris_depth(iris_depth);
	set_pupil_size(pupil_size);
	set_rim_darkness(rim_darkness);
	set_rim_width(rim_width);
	set_cornea_bulge(cornea_bulge);
	set_wet_roughness(wet_roughness);
	set_lid_shadow(lid_shadow);
	set_lid_corner_left(lid_corner_left);
	set_lid_corner_right(lid_corner_right);
	set_lid_upper(lid_upper);
	set_lid_lower(lid_lower);
	set_lid_thickness(lid_thickness);
	set_lid_turn(lid_turn);
}
