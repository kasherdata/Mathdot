/**************************************************************************/
/*  mathdot_fire_3d.h                                                     */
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

#include "fire_gas.h"
#include "fire_walls.h"
#include "scene/3d/node_3d.h"

class MeshInstance3D;
class OmniLight3D;
class QuadMesh;
class ShaderMaterial;
class Shader;
class ArrayMesh;

// Every plain number of the node: name, value for a small fire, range in the editor.
// Kept in one list, so that the member, its functions and its property can't disagree.
#define MATHDOT_FIRE_SOURCE(X) \
	X(source_radius, 0.19, "0,10,0.01,or_greater,suffix:m") \
	X(source_height, 0.05, "0.01,5,0.01,or_greater,suffix:m") \
	X(source_softness, 0.05, "0.005,1,0.005,or_greater,suffix:m") \
	X(source_patchiness, 0.8, "0,1,0.01") \
	X(source_outward_speed, 0.0, "-20,20,0.1,or_less,or_greater,suffix:m/s") \
	X(source_growth, 0.0, "0,50,0.1,or_greater,suffix:m/s") \
	X(source_end_radius, 0.0, "0,20,0.1,or_greater,suffix:m") \
	X(source_follow, 0.3, "0,1,0.01") \
	X(fuel, 10.0, "0,100,0.1,or_greater") \
	X(smoke, 0.0, "0,100,0.1,or_greater") \
	X(heat, 0.0, "0,50,0.1,or_greater")

#define MATHDOT_FIRE_GAS(X) \
	X(burn_rate, 7.0, "0.1,60,0.1,or_greater") \
	X(fuel_heat, 1.6, "0,10,0.01,or_greater") \
	X(fuel_smoke, 0.8, "0,50,0.01,or_greater") \
	X(expansion, 0.4, "0,20,0.01,or_greater") \
	X(cooling, 2.6, "0,20,0.01,or_greater") \
	X(smoke_fade, 0.9, "0,10,0.01,or_greater") \
	X(lift, 7.0, "-20,60,0.1,or_greater") \
	X(weight, 0.0, "-10,20,0.01,or_greater") \
	X(curl, 9.0, "0,60,0.1,or_greater") \
	X(turbulence, 9.0, "0,100,0.1,or_greater") \
	X(turbulence_size, 0.16, "0.02,5,0.01,or_greater,suffix:m") \
	X(turbulence_speed, 1.2, "0,10,0.01,or_greater,suffix:m/s") \
	X(swirl, 0.0, "-60,60,0.1,or_less,or_greater") \
	X(pull, 0.0, "-60,60,0.1,or_less,or_greater") \
	X(drag, 0.4, "0,20,0.01,or_greater")

#define MATHDOT_FIRE_LOOK(X) \
	X(flame_energy, 8.0, "0,60,0.1,or_greater") \
	X(flame_opacity, 5.0, "0,60,0.1,or_greater") \
	X(tone_amount, 0.0, "0,1,0.01") \
	X(glow_on_smoke, 0.6, "0,4,0.01,or_greater") \
	X(detail, 0.012, "0,0.5,0.001,or_greater,suffix:m") \
	X(detail_size, 0.09, "0.01,2,0.01,or_greater,suffix:m") \
	X(detail_rise, 1.0, "-5,10,0.01,or_greater,suffix:m/s") \
	X(smoke_shadow, 1.0, "0,2,0.01,or_greater") \
	X(heat_haze, 0.0, "0,4,0.01,or_greater") \
	X(heat_haze_size, 0.12, "0.01,2,0.01,or_greater,suffix:m")

#define MATHDOT_FIRE_LIGHT(X) \
	X(light_energy, 3.0, "0,60,0.01,or_greater") \
	X(light_range, 7.0, "0,60,0.1,or_greater,suffix:m") \
	X(light_flicker, 1.0, "0,2,0.01")

#define MATHDOT_FIRE_SPARKS(X) \
	X(spark_energy, 14.0, "0,100,0.1,or_greater") \
	X(spark_size, 0.018, "0.001,0.5,0.001,or_greater,suffix:m") \
	X(spark_stretch, 0.02, "0,0.2,0.001,or_greater,suffix:s") \
	X(spark_speed, 1.2, "0,40,0.1,or_greater,suffix:m/s") \
	X(spark_gravity, 0.2, "-10,30,0.1,or_greater") \
	X(spark_life, 1.1, "0.05,10,0.05,or_greater,suffix:s") \
	X(spark_drag, 3.0, "0,30,0.1,or_greater")

#define MATHDOT_FIRE_FLOATS(X) \
	MATHDOT_FIRE_SOURCE(X) \
	MATHDOT_FIRE_GAS(X) \
	MATHDOT_FIRE_LOOK(X) \
	MATHDOT_FIRE_LIGHT(X) \
	MATHDOT_FIRE_SPARKS(X)

#define MATHDOT_FIRE_COLORS(X) \
	X(flame_core, Color(1.0, 0.745, 0.31)) \
	X(flame_middle, Color(1.0, 0.35, 0.03)) \
	X(flame_edge, Color(0.69, 0.06, 0.0)) \
	X(tone_color, Color(0.4, 0.5, 1.0)) \
	X(smoke_color, Color(0.33, 0.31, 0.3)) \
	X(spark_color, Color(1.0, 0.58, 0.2))

class MathdotFire3D : public Node3D {
	GDCLASS(MathdotFire3D, Node3D);

public:
	enum Preset {
		PRESET_FIRE,
		PRESET_FIRE_WHIRL,
		PRESET_FLYING_FIRE,
		PRESET_EXPLOSION,
		PRESET_RING,
		PRESET_SMOKE,
		PRESET_MIST,
		PRESET_MAX,
	};
	enum SourceShape {
		SOURCE_BALL,
		SOURCE_DISC,
		SOURCE_RING,
		SOURCE_WALL,
	};

private:
	// Box.
	Vector3 box_size = Vector3(0.95, 1.75, 0.95);
	Vector3 box_position = Vector3(0, -0.08, 0);
	float cell_size = 0.03;
	bool on_floor = false;
	// Time.
	bool emitting = true;
	float duration = 0.0;
	float speed_scale = 1.0;
	float warm_up = 1.5;
	int pressure_rounds = 6;
	bool share_gas = true;
	// Source.
	SourceShape source_shape = SOURCE_DISC;
	Vector3 source_position;
	Vector3 source_push = Vector3(0, 0.5, 0);
	Vector3 wind;
	StringName stir_group = "mathdot_stir";
	uint32_t collision_mask = 0;
	int max_steps = 64;
	bool light_shadows = false;
	int spark_count = 14;

#define X(m_name, m_value, m_hint) float m_name = m_value;
	MATHDOT_FIRE_FLOATS(X)
#undef X
#define X(m_name, m_value) Color m_name = m_value;
	MATHDOT_FIRE_COLORS(X)
#undef X

	Ref<MathdotFireGas> gas;
	MathdotFireWalls walls;
	bool said_cut = false;
	bool gas_is_shared = false;
	String share_key;
	Node3D *turned = nullptr;
	MeshInstance3D *volume = nullptr;
	MeshInstance3D *caster = nullptr;
	MeshInstance3D *haze = nullptr;
	MeshInstance3D *spark_mesh = nullptr;
	OmniLight3D *lamp = nullptr;
	Ref<ShaderMaterial> volume_material;
	Ref<ShaderMaterial> shadow_material;
	Ref<ShaderMaterial> haze_material;
	Ref<ShaderMaterial> spark_material;
	Transform3D last_transform;
	bool has_last_transform = false;
	double emit_time = 0.0;
	double quiet_time = 0.0;
	bool burst = true;
	bool rebuild = true;
	bool look_dirty = true;
	bool said_finished = false;
	float shown_flames = 0.0;
	float full_flames = 0.0;
	HashMap<ObjectID, Vector3> stir_places;
	int step_number = 0;

	void _build();
	void _drop();
	void _update_look();
	void _update_meshes();
	void _advance(double p_delta);
	void _step(double p_delta, const Vector3 &p_moved, const Vector3 &p_velocity);
	void _update_lamp(double p_delta);
	void _find_walls(double p_delta);
	bool _is_seen() const;
	String _get_share_key() const;
	Vector3 _get_box_min() const { return box_position - Vector3(box_size.x * 0.5, 0, box_size.z * 0.5); }
	int _get_preset() const { return PRESET_MAX; }
	void _set_preset(int p_preset);
	void _changed(bool p_rebuild);

protected:
	void _notification(int p_what);
	void _validate_property(PropertyInfo &p_property) const;
	static void _bind_methods();

public:
#define X(m_name, m_value, m_hint) \
	void set_##m_name(float p_value); \
	float get_##m_name() const { return m_name; }
	MATHDOT_FIRE_FLOATS(X)
#undef X
#define X(m_name, m_value) \
	void set_##m_name(const Color &p_value); \
	Color get_##m_name() const { return m_name; }
	MATHDOT_FIRE_COLORS(X)
#undef X

#define PLAIN(m_type, m_arg, m_name) \
	void set_##m_name(m_arg p_value); \
	m_type get_##m_name() const { return m_name; }
	PLAIN(Vector3, const Vector3 &, box_size)
	PLAIN(Vector3, const Vector3 &, box_position)
	PLAIN(float, float, cell_size)
	PLAIN(float, float, duration)
	PLAIN(float, float, speed_scale)
	PLAIN(float, float, warm_up)
	PLAIN(int, int, pressure_rounds)
	PLAIN(SourceShape, SourceShape, source_shape)
	PLAIN(Vector3, const Vector3 &, source_position)
	PLAIN(Vector3, const Vector3 &, source_push)
	PLAIN(Vector3, const Vector3 &, wind)
	PLAIN(StringName, const StringName &, stir_group)
	PLAIN(uint32_t, uint32_t, collision_mask)
	PLAIN(int, int, max_steps)
	PLAIN(int, int, spark_count)
#undef PLAIN
	void set_on_floor(bool p_value);
	bool is_on_floor() const { return on_floor; }
	void set_emitting(bool p_value);
	bool is_emitting() const { return emitting; }
	void set_share_gas(bool p_value);
	bool is_sharing_gas() const { return share_gas; }
	void set_light_shadows(bool p_value);
	bool has_light_shadows() const { return light_shadows; }

	void apply_preset(Preset p_preset);
	void restart();
	Vector3i get_grid_size() const;
	int64_t get_memory_size() const;
	OmniLight3D *get_light() const { return lamp; }
	PackedStringArray get_configuration_warnings() const override;

	MathdotFire3D();
};

VARIANT_ENUM_CAST(MathdotFire3D::Preset);
VARIANT_ENUM_CAST(MathdotFire3D::SourceShape);
