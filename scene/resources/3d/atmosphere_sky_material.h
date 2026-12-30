/**************************************************************************/
/*  atmosphere_sky_material.h                                               */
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

#pragma once

#include "scene/resources/material.h"

class AtmosphereSkyMaterial : public Material {
	GDCLASS(AtmosphereSkyMaterial, Material);

private:
	static Mutex shader_mutex;
	static RID shader;

	float air_density = 1.0f;
	float dust_density = 1.0f;
	float ozone_density = 1.0f;
	float haze_density = 0.03f;
	float haze_height = 300.0f;
	float sun_disk_scale = 1.0f;
	float sun_disk_brightness = 60.0f;
	float cloud_coverage = 0.45f;
	float cloud_density = 1.0f;
	float cloud_height = 1400.0f;
	float cloud_thickness = 2200.0f;
	float cloud_size = 1.0f;
	float cloud_growth = 0.6f;
	float cloud_detail = 0.5f;
	float cloud_shadow_strength = 1.0f;
	float cloud_shadow_distance = 6000.0f;
	float cloud_steps = 64.0f;
	float ground_level = 0.0f;
	float meters_per_unit = 1.0f;
	float star_brightness = 1.0f;
	float night_glow = 1.0f;
	Color haze_color = Color(0.97, 0.98, 1.0);
	Color ground_color = Color(0.42, 0.4, 0.36);
	Vector2 cloud_wind = Vector2(12, 5);
	Vector2 cloud_offset;
	bool color_sun_light = true;

	static void _update_shader();
	mutable bool shader_set = false;

protected:
	static void _bind_methods();

public:
	void set_air_density(float p_value);
	float get_air_density() const;

	void set_dust_density(float p_value);
	float get_dust_density() const;

	void set_ozone_density(float p_value);
	float get_ozone_density() const;

	void set_haze_density(float p_value);
	float get_haze_density() const;

	void set_haze_height(float p_value);
	float get_haze_height() const;

	void set_sun_disk_scale(float p_value);
	float get_sun_disk_scale() const;

	void set_sun_disk_brightness(float p_value);
	float get_sun_disk_brightness() const;

	void set_cloud_coverage(float p_value);
	float get_cloud_coverage() const;

	void set_cloud_density(float p_value);
	float get_cloud_density() const;

	void set_cloud_height(float p_value);
	float get_cloud_height() const;

	void set_cloud_thickness(float p_value);
	float get_cloud_thickness() const;

	void set_cloud_size(float p_value);
	float get_cloud_size() const;

	void set_cloud_growth(float p_value);
	float get_cloud_growth() const;

	void set_cloud_detail(float p_value);
	float get_cloud_detail() const;

	void set_cloud_shadow_strength(float p_value);
	float get_cloud_shadow_strength() const;

	void set_cloud_shadow_distance(float p_value);
	float get_cloud_shadow_distance() const;

	void set_cloud_steps(float p_value);
	float get_cloud_steps() const;

	void set_ground_level(float p_value);
	float get_ground_level() const;

	void set_meters_per_unit(float p_value);
	float get_meters_per_unit() const;

	void set_star_brightness(float p_value);
	float get_star_brightness() const;

	void set_night_glow(float p_value);
	float get_night_glow() const;

	void set_haze_color(const Color &p_color);
	Color get_haze_color() const;

	void set_ground_color(const Color &p_color);
	Color get_ground_color() const;

	void set_cloud_wind(const Vector2 &p_value);
	Vector2 get_cloud_wind() const;

	void set_cloud_offset(const Vector2 &p_value);
	Vector2 get_cloud_offset() const;

	void set_color_sun_light(bool p_enable);
	bool is_color_sun_light() const;

	virtual Shader::Mode get_shader_mode() const override;
	virtual RID get_shader_rid() const override;
	virtual RID get_rid() const override;

	static void cleanup_shader();

	AtmosphereSkyMaterial();
	~AtmosphereSkyMaterial();
};
