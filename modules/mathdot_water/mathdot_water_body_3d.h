/**************************************************************************/
/*  mathdot_water_body_3d.h                                               */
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

#include "scene/3d/visual_instance_3d.h"
#include "scene/resources/curve.h"
#include "scene/resources/mesh.h"
#include "water_ground.h"
#include "water_waves.h"

class DirectionalLight3D;

class MathdotWaterBody3D : public GeometryInstance3D {
	GDCLASS(MathdotWaterBody3D, GeometryInstance3D);

public:
	enum Shape {
		SHAPE_SEA,
		SHAPE_LAKE,
		SHAPE_RIVER,
	};
	enum Look {
		LOOK_REALISTIC,
		LOOK_PAINTED,
	};

private:
	Shape shape = SHAPE_SEA;
	Look look = LOOK_REALISTIC;
	Vector2 size = Vector2(100, 100);
	Ref<Curve3D> curve;
	float river_width = 10.0;
	float flow_speed = 1.5;

	float wind_speed = 8.0;
	float wind_direction = 0.0;
	float fetch = 0.0;
	float swell = 0.3;
	float choppiness = 1.0;
	float wave_scale = 1.0;
	int wave_seed = 1;
	float surf_height = 0.0;
	float surf_period = 7.0;

	Color deep_color = Color(0.03, 0.2, 0.22);
	Color clear_color = Color(0.4, 0.74, 0.74);
	float clarity = 4.0;
	float refraction = 1.0;
	float reflections = 1.0;
	float light_pattern = 1.0;
	float light_sharpness = 1.6;
	float foam_amount = 1.0;
	float whitecaps = 1.0;
	float shore_foam = 0.3;

	bool ground_enabled = true;
	Vector2 ground_size = Vector2(200, 200);
	int ground_resolution = 512;
	uint32_t ground_mask = 0xFFFFFFFF;
	float default_depth = 20.0;
	NodePath sun;

	RID mesh;
	RID shader;
	RID material;
	RID bed_texture;
	RID flow_texture;
	RID pattern_texture;
	Ref<MathdotWaterWaves> waves;
	MathdotWaterGround ground;
	double time = 0.0;
	double last_time = 0.0;
	bool settled = false;
	bool spectrum_dirty = true;
	bool mesh_dirty = true;
	bool ground_dirty = true;
	ObjectID sun_id;

	void _build_mesh();
	void _build_rings();
	void _build_river();
	void _update_shader();
	void _update_material();
	void _update_spectrum();
	void _update_waves();
	void _curve_changed();
	float _get_effective_fetch() const;
	Rect2 _get_ground_area() const;
	Vector3 _get_sun_direction();
	DirectionalLight3D *_find_sun(Node *p_node) const;
	void _collect_ground(Node *p_node, const Transform3D &p_to_local);
	void _add_mesh(const Ref<Mesh> &p_mesh, const Transform3D &p_transform);

protected:
	static void _bind_methods();
	void _notification(int p_what);
	void _validate_property(PropertyInfo &p_property) const;

public:
	AABB get_aabb() const override;
	PackedStringArray get_configuration_warnings() const override;

	void set_shape(Shape p_shape);
	Shape get_shape() const { return shape; }
	void set_look(Look p_look);
	Look get_look() const { return look; }
	void set_size(const Vector2 &p_size);
	Vector2 get_size() const { return size; }
	void set_curve(const Ref<Curve3D> &p_curve);
	Ref<Curve3D> get_curve() const { return curve; }

#define WATER_PROPERTY(m_type, m_name, m_after)          \
	void set_##m_name(m_type p_value) {                  \
		m_name = p_value;                                \
		m_after;                                         \
	}                                                    \
	m_type get_##m_name() const {                        \
		return m_name;                                   \
	}

	WATER_PROPERTY(float, river_width, mesh_dirty = ground_dirty = spectrum_dirty = true)
	WATER_PROPERTY(float, flow_speed, ground_dirty = true)
	WATER_PROPERTY(float, wind_speed, spectrum_dirty = true)
	WATER_PROPERTY(float, wind_direction, spectrum_dirty = ground_dirty = true)
	WATER_PROPERTY(float, fetch, spectrum_dirty = true)
	WATER_PROPERTY(float, swell, spectrum_dirty = true)
	WATER_PROPERTY(float, choppiness, )
	WATER_PROPERTY(float, wave_scale, spectrum_dirty = true)
	WATER_PROPERTY(int, wave_seed, spectrum_dirty = true)
	WATER_PROPERTY(float, surf_height, _update_material())
	WATER_PROPERTY(float, surf_period, ground_dirty = true)
	WATER_PROPERTY(Color, deep_color, _update_material())
	WATER_PROPERTY(Color, clear_color, _update_material())
	WATER_PROPERTY(float, clarity, _update_material())
	WATER_PROPERTY(float, refraction, _update_material())
	WATER_PROPERTY(float, reflections, _update_material())
	WATER_PROPERTY(float, light_pattern, _update_material())
	WATER_PROPERTY(float, light_sharpness, )
	WATER_PROPERTY(float, foam_amount, _update_material())
	WATER_PROPERTY(float, whitecaps, )
	WATER_PROPERTY(float, shore_foam, _update_material())
	WATER_PROPERTY(bool, ground_enabled, ground_dirty = true)
	WATER_PROPERTY(Vector2, ground_size, ground_dirty = true)
	WATER_PROPERTY(int, ground_resolution, ground_dirty = true)
	WATER_PROPERTY(uint32_t, ground_mask, ground_dirty = true)
	WATER_PROPERTY(float, default_depth, ground_dirty = spectrum_dirty = true)
	WATER_PROPERTY(NodePath, sun, sun_id = ObjectID())
#undef WATER_PROPERTY

	void set_water_time(double p_time);
	double get_water_time() const { return time; }
	void update_ground();
	Vector3 get_flow(const Vector3 &p_position) const;
	RID get_surface_shader() const { return shader; }

	MathdotWaterBody3D();
	~MathdotWaterBody3D();
};

VARIANT_ENUM_CAST(MathdotWaterBody3D::Shape);
VARIANT_ENUM_CAST(MathdotWaterBody3D::Look);
