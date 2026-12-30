/**************************************************************************/
/*  atmosphere_sky_material.cpp                                             */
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

#include "atmosphere_sky_material.h"

#include "core/object/class_db.h"
#include "core/version.h"
#include "servers/rendering/rendering_server.h"

Mutex AtmosphereSkyMaterial::shader_mutex;
RID AtmosphereSkyMaterial::shader;

void AtmosphereSkyMaterial::set_air_density(float p_value) {
	air_density = p_value;
	RS::get_singleton()->material_set_param(_get_material(), "air_density", air_density);
}

float AtmosphereSkyMaterial::get_air_density() const {
	return air_density;
}

void AtmosphereSkyMaterial::set_dust_density(float p_value) {
	dust_density = p_value;
	RS::get_singleton()->material_set_param(_get_material(), "dust_density", dust_density);
}

float AtmosphereSkyMaterial::get_dust_density() const {
	return dust_density;
}

void AtmosphereSkyMaterial::set_ozone_density(float p_value) {
	ozone_density = p_value;
	RS::get_singleton()->material_set_param(_get_material(), "ozone_density", ozone_density);
}

float AtmosphereSkyMaterial::get_ozone_density() const {
	return ozone_density;
}

void AtmosphereSkyMaterial::set_haze_density(float p_value) {
	haze_density = p_value;
	RS::get_singleton()->material_set_param(_get_material(), "haze_density", haze_density);
}

float AtmosphereSkyMaterial::get_haze_density() const {
	return haze_density;
}

void AtmosphereSkyMaterial::set_haze_height(float p_value) {
	haze_height = p_value;
	RS::get_singleton()->material_set_param(_get_material(), "haze_height", haze_height);
}

float AtmosphereSkyMaterial::get_haze_height() const {
	return haze_height;
}

void AtmosphereSkyMaterial::set_sun_disk_scale(float p_value) {
	sun_disk_scale = p_value;
	RS::get_singleton()->material_set_param(_get_material(), "sun_disk_scale", sun_disk_scale);
}

float AtmosphereSkyMaterial::get_sun_disk_scale() const {
	return sun_disk_scale;
}

void AtmosphereSkyMaterial::set_sun_disk_brightness(float p_value) {
	sun_disk_brightness = p_value;
	RS::get_singleton()->material_set_param(_get_material(), "sun_disk_brightness", sun_disk_brightness);
}

float AtmosphereSkyMaterial::get_sun_disk_brightness() const {
	return sun_disk_brightness;
}

void AtmosphereSkyMaterial::set_cloud_coverage(float p_value) {
	cloud_coverage = p_value;
	RS::get_singleton()->material_set_param(_get_material(), "cloud_coverage", cloud_coverage);
}

float AtmosphereSkyMaterial::get_cloud_coverage() const {
	return cloud_coverage;
}

void AtmosphereSkyMaterial::set_cloud_density(float p_value) {
	cloud_density = p_value;
	RS::get_singleton()->material_set_param(_get_material(), "cloud_density", cloud_density);
}

float AtmosphereSkyMaterial::get_cloud_density() const {
	return cloud_density;
}

void AtmosphereSkyMaterial::set_cloud_height(float p_value) {
	cloud_height = p_value;
	RS::get_singleton()->material_set_param(_get_material(), "cloud_height", cloud_height);
}

float AtmosphereSkyMaterial::get_cloud_height() const {
	return cloud_height;
}

void AtmosphereSkyMaterial::set_cloud_thickness(float p_value) {
	cloud_thickness = p_value;
	RS::get_singleton()->material_set_param(_get_material(), "cloud_thickness", cloud_thickness);
}

float AtmosphereSkyMaterial::get_cloud_thickness() const {
	return cloud_thickness;
}

void AtmosphereSkyMaterial::set_cloud_size(float p_value) {
	cloud_size = p_value;
	RS::get_singleton()->material_set_param(_get_material(), "cloud_size", cloud_size);
}

float AtmosphereSkyMaterial::get_cloud_size() const {
	return cloud_size;
}

void AtmosphereSkyMaterial::set_cloud_growth(float p_value) {
	cloud_growth = p_value;
	RS::get_singleton()->material_set_param(_get_material(), "cloud_growth", cloud_growth);
}

float AtmosphereSkyMaterial::get_cloud_growth() const {
	return cloud_growth;
}

void AtmosphereSkyMaterial::set_cloud_detail(float p_value) {
	cloud_detail = p_value;
	RS::get_singleton()->material_set_param(_get_material(), "cloud_detail", cloud_detail);
}

float AtmosphereSkyMaterial::get_cloud_detail() const {
	return cloud_detail;
}

void AtmosphereSkyMaterial::set_cloud_shadow_strength(float p_value) {
	cloud_shadow_strength = p_value;
	RS::get_singleton()->material_set_param(_get_material(), "cloud_shadow_strength", cloud_shadow_strength);
}

float AtmosphereSkyMaterial::get_cloud_shadow_strength() const {
	return cloud_shadow_strength;
}

void AtmosphereSkyMaterial::set_cloud_shadow_distance(float p_value) {
	cloud_shadow_distance = p_value;
	RS::get_singleton()->material_set_param(_get_material(), "cloud_shadow_distance", cloud_shadow_distance);
}

float AtmosphereSkyMaterial::get_cloud_shadow_distance() const {
	return cloud_shadow_distance;
}

void AtmosphereSkyMaterial::set_cloud_steps(float p_value) {
	cloud_steps = p_value;
	RS::get_singleton()->material_set_param(_get_material(), "cloud_steps", cloud_steps);
}

float AtmosphereSkyMaterial::get_cloud_steps() const {
	return cloud_steps;
}

void AtmosphereSkyMaterial::set_ground_level(float p_value) {
	ground_level = p_value;
	RS::get_singleton()->material_set_param(_get_material(), "ground_level", ground_level);
}

float AtmosphereSkyMaterial::get_ground_level() const {
	return ground_level;
}

void AtmosphereSkyMaterial::set_meters_per_unit(float p_value) {
	meters_per_unit = p_value;
	RS::get_singleton()->material_set_param(_get_material(), "meters_per_unit", meters_per_unit);
}

float AtmosphereSkyMaterial::get_meters_per_unit() const {
	return meters_per_unit;
}

void AtmosphereSkyMaterial::set_star_brightness(float p_value) {
	star_brightness = p_value;
	RS::get_singleton()->material_set_param(_get_material(), "star_brightness", star_brightness);
}

float AtmosphereSkyMaterial::get_star_brightness() const {
	return star_brightness;
}

void AtmosphereSkyMaterial::set_night_glow(float p_value) {
	night_glow = p_value;
	RS::get_singleton()->material_set_param(_get_material(), "night_glow", night_glow);
}

float AtmosphereSkyMaterial::get_night_glow() const {
	return night_glow;
}

void AtmosphereSkyMaterial::set_haze_color(const Color &p_color) {
	haze_color = p_color;
	RS::get_singleton()->material_set_param(_get_material(), "haze_color", haze_color);
}

Color AtmosphereSkyMaterial::get_haze_color() const {
	return haze_color;
}

void AtmosphereSkyMaterial::set_ground_color(const Color &p_color) {
	ground_color = p_color;
	RS::get_singleton()->material_set_param(_get_material(), "ground_color", ground_color);
}

Color AtmosphereSkyMaterial::get_ground_color() const {
	return ground_color;
}

void AtmosphereSkyMaterial::set_cloud_wind(const Vector2 &p_value) {
	cloud_wind = p_value;
	RS::get_singleton()->material_set_param(_get_material(), "wind_x", cloud_wind.x);
	RS::get_singleton()->material_set_param(_get_material(), "wind_z", cloud_wind.y);
}

Vector2 AtmosphereSkyMaterial::get_cloud_wind() const {
	return cloud_wind;
}

void AtmosphereSkyMaterial::set_cloud_offset(const Vector2 &p_value) {
	cloud_offset = p_value;
	RS::get_singleton()->material_set_param(_get_material(), "cloud_offset_x", cloud_offset.x);
	RS::get_singleton()->material_set_param(_get_material(), "cloud_offset_z", cloud_offset.y);
}

Vector2 AtmosphereSkyMaterial::get_cloud_offset() const {
	return cloud_offset;
}

void AtmosphereSkyMaterial::set_color_sun_light(bool p_enable) {
	color_sun_light = p_enable;
	RS::get_singleton()->material_set_param(_get_material(), "color_sun_light", color_sun_light ? 1.0f : 0.0f);
}

bool AtmosphereSkyMaterial::is_color_sun_light() const {
	return color_sun_light;
}

Shader::Mode AtmosphereSkyMaterial::get_shader_mode() const {
	return Shader::MODE_SKY;
}

RID AtmosphereSkyMaterial::get_rid() const {
	_update_shader();
	if (!shader_set) {
		RS::get_singleton()->material_set_shader(_get_material(), shader);
		shader_set = true;
	}
	return _get_material();
}

RID AtmosphereSkyMaterial::get_shader_rid() const {
	_update_shader();
	return shader;
}

void AtmosphereSkyMaterial::cleanup_shader() {
	if (shader.is_valid()) {
		RS::get_singleton()->free_rid(shader);
		shader = RID();
	}
}

void AtmosphereSkyMaterial::_update_shader() {
	MutexLock shader_lock(shader_mutex);
	if (shader.is_valid()) {
		return;
	}
	shader = RS::get_singleton()->shader_create();
	RS::get_singleton()->shader_set_code(shader, R"(
// The sky() function draws what is outside the air. The renderer adds air, haze, the sun and the clouds
// in front of it, because of the render mode use_atmosphere. It reads the other settings by their names.

shader_type sky;
render_mode use_atmosphere, use_debanding;

uniform float star_brightness = 1.0;
uniform float night_glow = 1.0;

vec3 star_hash(vec3 p) {
	p = fract(p * vec3(0.1031, 0.1030, 0.0973));
	p += dot(p, p.yxz + 33.33);
	return fract((p.xxy + p.yxx) * p.zyx);
}

void sky() {
	// Daylight hides all of this.
	float night = LIGHT0_ENABLED ? smoothstep(0.03, -0.12, LIGHT0_DIRECTION.y) : 1.0;
	COLOR = vec3(0.012, 0.019, 0.04) * night * night_glow;
	if (!AT_CUBEMAP_PASS && star_brightness * night > 0.0) {
		vec3 p = EYEDIR * 160.0;
		vec3 cell = floor(p);
		vec3 h = star_hash(cell + 200.0);
		if (h.x > 0.965) {
			vec3 center = normalize(cell + 0.3 + 0.4 * star_hash(cell + 431.0));
			float d = length(EYEDIR - center) * 160.0;
			float size = 0.12 + 0.12 * h.y * h.y;
			vec3 tint = mix(vec3(1.0, 0.82, 0.62), vec3(0.72, 0.84, 1.0), h.z);
			COLOR += tint * exp(-d * d / (size * size)) * pow(h.y, 4.0) * 0.35 * night * star_brightness;
		}
	}
}
)");
}

void AtmosphereSkyMaterial::_bind_methods() {
	ClassDB::bind_method(D_METHOD("set_air_density", "value"), &AtmosphereSkyMaterial::set_air_density);
	ClassDB::bind_method(D_METHOD("get_air_density"), &AtmosphereSkyMaterial::get_air_density);
	ClassDB::bind_method(D_METHOD("set_dust_density", "value"), &AtmosphereSkyMaterial::set_dust_density);
	ClassDB::bind_method(D_METHOD("get_dust_density"), &AtmosphereSkyMaterial::get_dust_density);
	ClassDB::bind_method(D_METHOD("set_ozone_density", "value"), &AtmosphereSkyMaterial::set_ozone_density);
	ClassDB::bind_method(D_METHOD("get_ozone_density"), &AtmosphereSkyMaterial::get_ozone_density);
	ClassDB::bind_method(D_METHOD("set_haze_density", "value"), &AtmosphereSkyMaterial::set_haze_density);
	ClassDB::bind_method(D_METHOD("get_haze_density"), &AtmosphereSkyMaterial::get_haze_density);
	ClassDB::bind_method(D_METHOD("set_haze_height", "value"), &AtmosphereSkyMaterial::set_haze_height);
	ClassDB::bind_method(D_METHOD("get_haze_height"), &AtmosphereSkyMaterial::get_haze_height);
	ClassDB::bind_method(D_METHOD("set_sun_disk_scale", "value"), &AtmosphereSkyMaterial::set_sun_disk_scale);
	ClassDB::bind_method(D_METHOD("get_sun_disk_scale"), &AtmosphereSkyMaterial::get_sun_disk_scale);
	ClassDB::bind_method(D_METHOD("set_sun_disk_brightness", "value"), &AtmosphereSkyMaterial::set_sun_disk_brightness);
	ClassDB::bind_method(D_METHOD("get_sun_disk_brightness"), &AtmosphereSkyMaterial::get_sun_disk_brightness);
	ClassDB::bind_method(D_METHOD("set_cloud_coverage", "value"), &AtmosphereSkyMaterial::set_cloud_coverage);
	ClassDB::bind_method(D_METHOD("get_cloud_coverage"), &AtmosphereSkyMaterial::get_cloud_coverage);
	ClassDB::bind_method(D_METHOD("set_cloud_density", "value"), &AtmosphereSkyMaterial::set_cloud_density);
	ClassDB::bind_method(D_METHOD("get_cloud_density"), &AtmosphereSkyMaterial::get_cloud_density);
	ClassDB::bind_method(D_METHOD("set_cloud_height", "value"), &AtmosphereSkyMaterial::set_cloud_height);
	ClassDB::bind_method(D_METHOD("get_cloud_height"), &AtmosphereSkyMaterial::get_cloud_height);
	ClassDB::bind_method(D_METHOD("set_cloud_thickness", "value"), &AtmosphereSkyMaterial::set_cloud_thickness);
	ClassDB::bind_method(D_METHOD("get_cloud_thickness"), &AtmosphereSkyMaterial::get_cloud_thickness);
	ClassDB::bind_method(D_METHOD("set_cloud_size", "value"), &AtmosphereSkyMaterial::set_cloud_size);
	ClassDB::bind_method(D_METHOD("get_cloud_size"), &AtmosphereSkyMaterial::get_cloud_size);
	ClassDB::bind_method(D_METHOD("set_cloud_growth", "value"), &AtmosphereSkyMaterial::set_cloud_growth);
	ClassDB::bind_method(D_METHOD("get_cloud_growth"), &AtmosphereSkyMaterial::get_cloud_growth);
	ClassDB::bind_method(D_METHOD("set_cloud_detail", "value"), &AtmosphereSkyMaterial::set_cloud_detail);
	ClassDB::bind_method(D_METHOD("get_cloud_detail"), &AtmosphereSkyMaterial::get_cloud_detail);
	ClassDB::bind_method(D_METHOD("set_cloud_shadow_strength", "value"), &AtmosphereSkyMaterial::set_cloud_shadow_strength);
	ClassDB::bind_method(D_METHOD("get_cloud_shadow_strength"), &AtmosphereSkyMaterial::get_cloud_shadow_strength);
	ClassDB::bind_method(D_METHOD("set_cloud_shadow_distance", "value"), &AtmosphereSkyMaterial::set_cloud_shadow_distance);
	ClassDB::bind_method(D_METHOD("get_cloud_shadow_distance"), &AtmosphereSkyMaterial::get_cloud_shadow_distance);
	ClassDB::bind_method(D_METHOD("set_cloud_steps", "value"), &AtmosphereSkyMaterial::set_cloud_steps);
	ClassDB::bind_method(D_METHOD("get_cloud_steps"), &AtmosphereSkyMaterial::get_cloud_steps);
	ClassDB::bind_method(D_METHOD("set_ground_level", "value"), &AtmosphereSkyMaterial::set_ground_level);
	ClassDB::bind_method(D_METHOD("get_ground_level"), &AtmosphereSkyMaterial::get_ground_level);
	ClassDB::bind_method(D_METHOD("set_meters_per_unit", "value"), &AtmosphereSkyMaterial::set_meters_per_unit);
	ClassDB::bind_method(D_METHOD("get_meters_per_unit"), &AtmosphereSkyMaterial::get_meters_per_unit);
	ClassDB::bind_method(D_METHOD("set_star_brightness", "value"), &AtmosphereSkyMaterial::set_star_brightness);
	ClassDB::bind_method(D_METHOD("get_star_brightness"), &AtmosphereSkyMaterial::get_star_brightness);
	ClassDB::bind_method(D_METHOD("set_night_glow", "value"), &AtmosphereSkyMaterial::set_night_glow);
	ClassDB::bind_method(D_METHOD("get_night_glow"), &AtmosphereSkyMaterial::get_night_glow);
	ClassDB::bind_method(D_METHOD("set_haze_color", "color"), &AtmosphereSkyMaterial::set_haze_color);
	ClassDB::bind_method(D_METHOD("get_haze_color"), &AtmosphereSkyMaterial::get_haze_color);
	ClassDB::bind_method(D_METHOD("set_ground_color", "color"), &AtmosphereSkyMaterial::set_ground_color);
	ClassDB::bind_method(D_METHOD("get_ground_color"), &AtmosphereSkyMaterial::get_ground_color);
	ClassDB::bind_method(D_METHOD("set_cloud_wind", "value"), &AtmosphereSkyMaterial::set_cloud_wind);
	ClassDB::bind_method(D_METHOD("get_cloud_wind"), &AtmosphereSkyMaterial::get_cloud_wind);
	ClassDB::bind_method(D_METHOD("set_cloud_offset", "value"), &AtmosphereSkyMaterial::set_cloud_offset);
	ClassDB::bind_method(D_METHOD("get_cloud_offset"), &AtmosphereSkyMaterial::get_cloud_offset);
	ClassDB::bind_method(D_METHOD("set_color_sun_light", "enable"), &AtmosphereSkyMaterial::set_color_sun_light);
	ClassDB::bind_method(D_METHOD("is_color_sun_light"), &AtmosphereSkyMaterial::is_color_sun_light);

	ADD_GROUP("Air", "");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "air_density", PROPERTY_HINT_RANGE, "0,10,0.01,or_greater"), "set_air_density", "get_air_density");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "dust_density", PROPERTY_HINT_RANGE, "0,20,0.01,or_greater"), "set_dust_density", "get_dust_density");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "ozone_density", PROPERTY_HINT_RANGE, "0,10,0.01,or_greater"), "set_ozone_density", "get_ozone_density");
	ADD_GROUP("Haze", "haze_");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "haze_density", PROPERTY_HINT_RANGE, "0,20,0.001,or_greater,suffix:1/km"), "set_haze_density", "get_haze_density");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "haze_height", PROPERTY_HINT_RANGE, "1,5000,1,or_greater,suffix:m"), "set_haze_height", "get_haze_height");
	ADD_PROPERTY(PropertyInfo(Variant::COLOR, "haze_color", PROPERTY_HINT_COLOR_NO_ALPHA), "set_haze_color", "get_haze_color");
	ADD_GROUP("Sun", "sun_");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "sun_disk_scale", PROPERTY_HINT_RANGE, "0,20,0.01,or_greater"), "set_sun_disk_scale", "get_sun_disk_scale");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "sun_disk_brightness", PROPERTY_HINT_RANGE, "0,1000,0.1,or_greater"), "set_sun_disk_brightness", "get_sun_disk_brightness");
	ADD_GROUP("", "");
	ADD_PROPERTY(PropertyInfo(Variant::BOOL, "color_sun_light"), "set_color_sun_light", "is_color_sun_light");
	ADD_GROUP("Clouds", "cloud_");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "cloud_coverage", PROPERTY_HINT_RANGE, "0,1,0.01"), "set_cloud_coverage", "get_cloud_coverage");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "cloud_density", PROPERTY_HINT_RANGE, "0,4,0.01,or_greater"), "set_cloud_density", "get_cloud_density");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "cloud_height", PROPERTY_HINT_RANGE, "10,10000,1,or_greater,suffix:m"), "set_cloud_height", "get_cloud_height");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "cloud_thickness", PROPERTY_HINT_RANGE, "10,10000,1,or_greater,suffix:m"), "set_cloud_thickness", "get_cloud_thickness");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "cloud_size", PROPERTY_HINT_RANGE, "0.05,4,0.01,or_greater"), "set_cloud_size", "get_cloud_size");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "cloud_growth", PROPERTY_HINT_RANGE, "0,1,0.01"), "set_cloud_growth", "get_cloud_growth");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "cloud_detail", PROPERTY_HINT_RANGE, "0,0.95,0.01"), "set_cloud_detail", "get_cloud_detail");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "cloud_shadow_strength", PROPERTY_HINT_RANGE, "0,1,0.01"), "set_cloud_shadow_strength", "get_cloud_shadow_strength");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "cloud_shadow_distance", PROPERTY_HINT_RANGE, "100,40000,1,or_greater,suffix:m"), "set_cloud_shadow_distance", "get_cloud_shadow_distance");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "cloud_steps", PROPERTY_HINT_RANGE, "8,256,1"), "set_cloud_steps", "get_cloud_steps");
	ADD_PROPERTY(PropertyInfo(Variant::VECTOR2, "cloud_wind", PROPERTY_HINT_NONE, "suffix:m/s"), "set_cloud_wind", "get_cloud_wind");
	ADD_PROPERTY(PropertyInfo(Variant::VECTOR2, "cloud_offset", PROPERTY_HINT_NONE, "suffix:m"), "set_cloud_offset", "get_cloud_offset");
	ADD_GROUP("World", "");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "ground_level", PROPERTY_HINT_RANGE, "-10000,10000,0.01,or_greater,or_less"), "set_ground_level", "get_ground_level");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "meters_per_unit", PROPERTY_HINT_RANGE, "0.01,100,0.01,or_greater"), "set_meters_per_unit", "get_meters_per_unit");
	ADD_PROPERTY(PropertyInfo(Variant::COLOR, "ground_color", PROPERTY_HINT_COLOR_NO_ALPHA), "set_ground_color", "get_ground_color");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "star_brightness", PROPERTY_HINT_RANGE, "0,16,0.01,or_greater"), "set_star_brightness", "get_star_brightness");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "night_glow", PROPERTY_HINT_RANGE, "0,16,0.01,or_greater"), "set_night_glow", "get_night_glow");
}

AtmosphereSkyMaterial::AtmosphereSkyMaterial() {
	_set_material(RS::get_singleton()->material_create());
	set_air_density(air_density);
	set_dust_density(dust_density);
	set_ozone_density(ozone_density);
	set_haze_density(haze_density);
	set_haze_height(haze_height);
	set_sun_disk_scale(sun_disk_scale);
	set_sun_disk_brightness(sun_disk_brightness);
	set_cloud_coverage(cloud_coverage);
	set_cloud_density(cloud_density);
	set_cloud_height(cloud_height);
	set_cloud_thickness(cloud_thickness);
	set_cloud_size(cloud_size);
	set_cloud_growth(cloud_growth);
	set_cloud_detail(cloud_detail);
	set_cloud_shadow_strength(cloud_shadow_strength);
	set_cloud_shadow_distance(cloud_shadow_distance);
	set_cloud_steps(cloud_steps);
	set_ground_level(ground_level);
	set_meters_per_unit(meters_per_unit);
	set_star_brightness(star_brightness);
	set_night_glow(night_glow);
	set_haze_color(haze_color);
	set_ground_color(ground_color);
	set_cloud_wind(cloud_wind);
	set_cloud_offset(cloud_offset);
	set_color_sun_light(color_sun_light);
}

AtmosphereSkyMaterial::~AtmosphereSkyMaterial() {
	RS::get_singleton()->material_set_shader(_get_material(), RID());
}
