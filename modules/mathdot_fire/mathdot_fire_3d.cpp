/**************************************************************************/
/*  mathdot_fire_3d.cpp                                                    */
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

#include "mathdot_fire_3d.h"

#include "core/config/engine.h"
#include "core/config/project_settings.h"
#include "core/object/class_db.h"
#include "fire_shaders.gen.h"
#include "scene/3d/camera_3d.h"
#include "scene/3d/light_3d.h"
#include "scene/3d/mesh_instance_3d.h"
#include "scene/main/scene_tree.h"
#include "scene/main/viewport.h"
#include "scene/resources/3d/primitive_meshes.h"
#include "scene/resources/material.h"
#include "scene/resources/3d/world_3d.h"
#include "scene/resources/shader.h"
#include "servers/rendering/rendering_server.h"

static const int SHARED_KINDS = 3; // Fires that share their gas still come in this many variants.
static const double LONGEST_STEP = 1.0 / 30.0;
static const double SHORTEST_STEP = 1.0 / 72.0;

// Gas that several nodes use, by everything that shapes it. The nodes own it, this only finds it.
static HashMap<String, ObjectID> shared_gas;

// Whether the renderer sorts see-through things for each pixel. It can't change while running.
static bool _sorts_layers() {
	static const bool sorted = GLOBAL_GET("rendering/mathdot/sorted_layers/enabled") && RenderingServer::get_singleton()->get_current_rendering_method() == "forward_plus";
	return sorted;
}

static Ref<Shader> _get_shader(int p_which) {
	// The nodes' materials keep the shaders alive.
	static ObjectID kept[4];
	static bool kept_smoke_light[4] = {};
	const bool smoke_light = p_which < 2 && GLOBAL_GET("rendering/mathdot/smoke_light/enabled") && RenderingServer::get_singleton()->get_current_rendering_method() == "forward_plus";
	Ref<Shader> shader = Ref<Shader>(ObjectDB::get_instance<Shader>(kept[p_which]));
	if (shader.is_null() || kept_smoke_light[p_which] != smoke_light) {
		const unsigned char *codes[4] = { fire_volume_gdshader, fire_shadow_gdshader, fire_sparks_gdshader, fire_haze_gdshader };
		shader.instantiate();
		String code = String::utf8((const char *)codes[p_which]);
		if (smoke_light) {
			code = code.replace_first("shader_type spatial;", "shader_type spatial;\n#define SMOKE_LIGHT");
		}
		if (_sorts_layers()) {
			code = code.replace_first("shader_type spatial;", "shader_type spatial;\n#define SORTED_LAYERS");
		}
		shader->set_code(code);
		kept_smoke_light[p_which] = smoke_light;
		kept[p_which] = shader->get_instance_id();
	}
	return shader;
}

// ---------------------------------------------------------------- building

Vector3i MathdotFire3D::get_grid_size() const {
	const Vector3 cells = box_size / MAX(cell_size, 0.002f);
	return Vector3i(CLAMP((int)Math::round(cells.x), 8, 256), CLAMP((int)Math::round(cells.y), 8, 256), CLAMP((int)Math::round(cells.z), 8, 256));
}

int64_t MathdotFire3D::get_memory_size() const {
	const Vector3i g = get_grid_size();
	const Vector3i half = (g + Vector3i(1, 1, 1)) / 2;
	// Six fine maps with four numbers, three with one, two coarse ones with four; two bytes each.
	// Walls take one more fine map with four, hot air two coarse ones with one.
	return int64_t(g.x) * g.y * g.z * (6 * 8 + 3 * 2 + (collision_mask != 0 ? 8 : 0)) + int64_t(half.x) * half.y * half.z * (16 + (heat_haze > 0.0f ? 4 : 0));
}

String MathdotFire3D::_get_share_key() const {
	String key = vformat("%d %s %s %f %d %d %d %s %s %d %f", (int)(heat_haze > 0.0f), box_size, box_position, cell_size, (int)on_floor, (int)source_shape, spark_count, source_position, source_push, pressure_rounds, speed_scale);
#define X(m_name, m_value, m_hint) key += " " + rtos(m_name);
	MATHDOT_FIRE_SOURCE(X)
	MATHDOT_FIRE_GAS(X)
	MATHDOT_FIRE_SPARKS(X)
#undef X
	return key;
}

void MathdotFire3D::_drop() {
	gas.unref();
	gas_is_shared = false;
	has_last_transform = false;
	stir_places.clear();
	walls.clear();
	said_cut = false;
}

void MathdotFire3D::_build() {
	rebuild = false;
	_drop();
	if (!is_inside_tree()) {
		return;
	}
#ifdef RD_ENABLED
	if (RenderingDevice::get_singleton() == nullptr) {
		return; // The Compatibility renderer, or no picture at all.
	}
#else
	return;
#endif
	if (!turned) {
		turned = memnew(Node3D);
		add_child(turned, false, INTERNAL_MODE_FRONT);
		volume = memnew(MeshInstance3D);
		volume->set_cast_shadows_setting(GeometryInstance3D::SHADOW_CASTING_SETTING_OFF);
		volume->set_gi_mode(GeometryInstance3D::GI_MODE_DISABLED);
		turned->add_child(volume);
		caster = memnew(MeshInstance3D);
		caster->set_cast_shadows_setting(GeometryInstance3D::SHADOW_CASTING_SETTING_SHADOWS_ONLY);
		caster->set_gi_mode(GeometryInstance3D::GI_MODE_DISABLED);
		turned->add_child(caster);
		haze = memnew(MeshInstance3D);
		haze->set_cast_shadows_setting(GeometryInstance3D::SHADOW_CASTING_SETTING_OFF);
		haze->set_gi_mode(GeometryInstance3D::GI_MODE_DISABLED);
		turned->add_child(haze);
		spark_mesh = memnew(MeshInstance3D);
		spark_mesh->set_cast_shadows_setting(GeometryInstance3D::SHADOW_CASTING_SETTING_OFF);
		spark_mesh->set_gi_mode(GeometryInstance3D::GI_MODE_DISABLED);
		turned->add_child(spark_mesh);
		lamp = memnew(OmniLight3D);
		lamp->set_param(Light3D::PARAM_ENERGY, 0.0);
		turned->add_child(lamp);

		volume_material.instantiate();
		volume_material->set_shader(_get_shader(0));
		shadow_material.instantiate();
		shadow_material->set_shader(_get_shader(1));
		spark_material.instantiate();
		spark_material->set_shader(_get_shader(2));
		spark_material->set_render_priority(_sorts_layers() ? 0 : 1);
		haze_material.instantiate();
		haze_material->set_shader(_get_shader(3));
		haze_material->set_render_priority(_sorts_layers() ? 0 : -1);
	}

	// Fires that burn forever and stand still can use the same gas. Turning them hides it.
	const bool square = Math::is_equal_approx(box_size.x, box_size.z);
	const bool upright = get_global_basis().get_column(1).normalized().dot(Vector3(0, 1, 0)) > 0.999;
	turned->set_transform(Transform3D());
	if (share_gas && collision_mask == 0 && duration <= 0.0f && upright && wind == Vector3()) {
		const uint32_t own = hash_murmur3_one_64(get_instance_id());
		share_key = _get_share_key() + itos(own % SHARED_KINDS);
		if (square && Math::is_zero_approx(source_position.x) && Math::is_zero_approx(source_position.z) && Math::is_zero_approx(source_push.x) && Math::is_zero_approx(source_push.z)) {
			turned->set_rotation(Vector3(0, (own / SHARED_KINDS % 4) * Math::PI * 0.5, 0));
		}
		if (const ObjectID *known = shared_gas.getptr(share_key)) {
			gas = Ref<MathdotFireGas>(ObjectDB::get_instance<MathdotFireGas>(*known));
		}
		gas_is_shared = true;
	}
	if (gas.is_null()) {
		gas.instantiate();
		// Different fires shouldn't move in step.
		gas->time = Math::fposmod((double)hash_murmur3_one_64(gas->get_instance_id()) * 0.001, 50.0);
		gas->start(get_grid_size(), MAX(spark_count, 0), collision_mask != 0, heat_haze > 0.0f);
		if (gas_is_shared) {
			shared_gas[share_key] = gas->get_instance_id();
		}
	}
	TypedArray<RID> materials;
	materials.push_back(volume_material->get_rid());
	materials.push_back(shadow_material->get_rid());
	materials.push_back(spark_material->get_rid());
	materials.push_back(haze_material->get_rid());
	gas->attach(materials);
	_update_meshes();
	look_dirty = true;
	burst = true;
	emit_time = 0.0;
	quiet_time = 0.0;
	said_finished = false;
	full_flames = 0.0;
	shown_flames = 0.0;
}

void MathdotFire3D::_update_meshes() {
	const Vector3 size = Vector3(get_grid_size()) * cell_size;
	const Vector3 low = box_position - Vector3(size.x * 0.5, 0, size.z * 0.5);
	Ref<BoxMesh> box;
	box.instantiate();
	box->set_size(size);
	for (MeshInstance3D *node : { volume, caster, haze }) {
		node->set_mesh(box);
		node->set_position(low + size * 0.5);
	}
	volume->set_material_override(volume_material);
	caster->set_material_override(shadow_material);
	volume_material->set_shader_parameter("box_min", size * -0.5);
	volume_material->set_shader_parameter("box_size", size);
	shadow_material->set_shader_parameter("box_min", size * -0.5);
	shadow_material->set_shader_parameter("box_size", size);
	haze->set_material_override(haze_material);
	haze_material->set_shader_parameter("box_min", size * -0.5);
	haze_material->set_shader_parameter("box_size", size);

	if (spark_count > 0) {
		PackedVector3Array points;
		PackedVector2Array corners;
		PackedVector2Array numbers;
		PackedInt32Array indices;
		for (int i = 0; i < spark_count; i++) {
			for (const Vector2 &corner : { Vector2(-1, -1), Vector2(1, -1), Vector2(1, 1), Vector2(-1, 1) }) {
				points.push_back(Vector3());
				corners.push_back(corner);
				numbers.push_back(Vector2(i, 0));
			}
			for (int n : { 0, 1, 2, 0, 2, 3 }) {
				indices.push_back(i * 4 + n);
			}
		}
		Array arrays;
		arrays.resize(Mesh::ARRAY_MAX);
		arrays[Mesh::ARRAY_VERTEX] = points;
		arrays[Mesh::ARRAY_TEX_UV] = corners;
		arrays[Mesh::ARRAY_TEX_UV2] = numbers;
		arrays[Mesh::ARRAY_INDEX] = indices;
		Ref<ArrayMesh> mesh;
		mesh.instantiate();
		mesh->add_surface_from_arrays(Mesh::PRIMITIVE_TRIANGLES, arrays);
		spark_mesh->set_mesh(mesh);
		spark_mesh->set_custom_aabb(AABB(low, size).grow(MAX(1.0f, spark_speed * spark_life * 0.5f)));
		spark_mesh->set_material_override(spark_material);
	} else {
		spark_mesh->set_mesh(Ref<Mesh>());
	}
}

void MathdotFire3D::_update_look() {
	look_dirty = false;
	Ref<ShaderMaterial> m = volume_material;
	m->set_shader_parameter("cell", cell_size);
	m->set_shader_parameter("has_floor", on_floor ? 1.0 : 0.0);
	m->set_shader_parameter("flame_core", flame_core);
	m->set_shader_parameter("flame_middle", flame_middle);
	m->set_shader_parameter("flame_edge", flame_edge);
	m->set_shader_parameter("tone_color", tone_color);
	m->set_shader_parameter("tone_amount", tone_amount);
	m->set_shader_parameter("flame_energy", flame_energy);
	m->set_shader_parameter("flame_opacity", flame_opacity);
	m->set_shader_parameter("smoke_color", smoke_color);
	m->set_shader_parameter("glow_on_smoke", glow_on_smoke);
	m->set_shader_parameter("detail", detail);
	m->set_shader_parameter("detail_size", MAX(detail_size, 0.001f));
	m->set_shader_parameter("detail_rise", detail_rise);
	m->set_shader_parameter("max_steps", max_steps);
	m->set_shader_parameter("speed_scale", speed_scale);
	shadow_material->set_shader_parameter("shadow_amount", smoke_shadow);
	caster->set_visible(smoke_shadow > 0.0f);
	if ((heat_haze > 0.0f) != gas->has_air()) {
		rebuild = true;
	}
	haze->set_visible(heat_haze > 0.0f);
	haze_material->set_shader_parameter("haze", heat_haze);
	haze_material->set_shader_parameter("haze_size", MAX(heat_haze_size, 0.001f));
	haze_material->set_shader_parameter("detail_rise", detail_rise);
	haze_material->set_shader_parameter("has_floor", on_floor ? 1.0 : 0.0);
	shadow_material->set_shader_parameter("has_floor", on_floor ? 1.0 : 0.0);
	spark_material->set_shader_parameter("spark_color", spark_color);
	spark_material->set_shader_parameter("spark_energy", spark_energy);
	spark_material->set_shader_parameter("spark_size", spark_size);
	spark_material->set_shader_parameter("spark_stretch", spark_stretch);
	lamp->set_visible(light_energy > 0.0f && light_range > 0.0f);
	lamp->set_param(Light3D::PARAM_RANGE, MAX(light_range, 0.01f));
	lamp->set_color(flame_middle.lerp(flame_core, 0.35).lerp(tone_color, tone_amount * 0.4));
	lamp->set_shadow(light_shadows);
}

// ---------------------------------------------------------------- time

void MathdotFire3D::_find_walls(double p_delta) {
	const Ref<World3D> world = get_world_3d();
	if (world.is_null() || !volume || (walls.is_known() && (!volume->is_visible() || !_is_seen()))) {
		return;
	}
	const Transform3D box = volume->get_global_transform();
	const Vector3 scale = box.basis.get_scale();
	walls.find(world->get_space(), box.orthonormalized(), Vector3(gas->get_grid()) * cell_size * 0.5 * scale, collision_mask, this, p_delta);
}

bool MathdotFire3D::_is_seen() const {
	if (Engine::get_singleton()->is_editor_hint()) {
		return is_visible_in_tree();
	}
	if (!is_visible_in_tree()) {
		return false;
	}
	const Camera3D *camera = get_viewport()->get_camera_3d();
	if (!camera) {
		return true;
	}
	const AABB box = get_global_transform().xform(AABB(_get_box_min(), box_size)).grow(0.5);
	const Vector<Plane> planes = camera->get_frustum();
	for (const Plane &plane : planes) {
		if (plane.is_point_over(box.get_support(-plane.normal))) {
			return false;
		}
	}
	return true;
}

void MathdotFire3D::_step(double p_delta, const Vector3 &p_moved, const Vector3 &p_velocity) {
	MathdotGasParams n;
	memset(&n, 0, sizeof(n));
	const Vector3i grid = gas->get_grid();
	const Vector3 size = Vector3(grid) * cell_size;
	const Vector3 low = box_position - Vector3(size.x * 0.5, 0, size.z * 0.5);
	const Basis to_box = turned->get_global_basis().inverse();
	const Vector3 up = to_box.xform(Vector3(0, 1, 0)).normalized();
	auto set3 = [](float *r_to, const Vector3 &p_from, float p_w) {
		r_to[0] = p_from.x;
		r_to[1] = p_from.y;
		r_to[2] = p_from.z;
		r_to[3] = p_w;
	};
	auto set4 = [](float *r_to, float p_x, float p_y, float p_z, float p_w) {
		r_to[0] = p_x;
		r_to[1] = p_y;
		r_to[2] = p_z;
		r_to[3] = p_w;
	};
	set3(n.box_min, low, cell_size);
	set3(n.box_size, size, p_delta);
	n.grid[0] = grid.x;
	n.grid[1] = grid.y;
	n.grid[2] = grid.z;
	n.grid[3] = step_number++;
	set3(n.up, up, Math::fposmod(gas->time, 512.0));
	set3(n.shift, p_moved, on_floor ? 1.0 : 0.0);
	set3(n.wind, to_box.xform(wind), drag);
	set4(n.forces, lift, weight, curl, turbulence);
	set4(n.flow, MAX(turbulence_size, 0.01f), turbulence_speed, swirl, pull);
	set4(n.burn, cooling, burn_rate, smoke_fade, expansion);
	set4(n.yields, fuel_heat, fuel_smoke, 1.0, 1.0);
	float radius = source_radius + source_growth * emit_time;
	if (source_end_radius > 0.0f) {
		radius = source_growth >= 0.0f ? MIN(radius, source_end_radius) : MAX(radius, source_end_radius);
	}
	set4(n.source, source_shape, radius, source_height, MAX(source_softness, 0.001f));
	set3(n.source_at, source_position, source_outward_speed);
	set3(n.source_push, source_push + p_velocity * source_follow, source_patchiness);
	const bool burning = emitting && (duration <= 0.0f || emit_time < duration);
	set4(n.source_rate, fuel, smoke, heat, burning ? 1.0 : 0.0);
	set4(n.sparks, spark_speed, spark_gravity, MAX(spark_life, 0.02f), spark_drag);
	n.counts[0] = MAX(spark_count, 0);
	n.counts[2] = duration > 0.0f && burst ? 1 : 0;
	burst = false;

	if (!gas_is_shared && stir_group != StringName()) {
		const Vector<Node *> nodes = get_tree()->get_nodes_in_group(stir_group);
		const Transform3D to_local = turned->get_global_transform().affine_inverse();
		const AABB nearby = AABB(low, size).grow(1.0);
		HashMap<ObjectID, Vector3> places;
		int count = 0;
		for (Node *node : nodes) {
			Node3D *body = Object::cast_to<Node3D>(node);
			if (!body || body == this || count == MathdotGasParams::MAX_STIRS) {
				continue;
			}
			const Vector3 place = to_local.xform(body->get_global_position());
			if (!nearby.has_point(place)) {
				continue;
			}
			places[body->get_instance_id()] = place;
			const Vector3 *before = stir_places.getptr(body->get_instance_id());
			const Vector3 velocity = before ? (place - *before) / MAX(p_delta, 0.001) : Vector3();
			set3(n.stir_at[count], place, 0.38);
			set3(n.stir_push[count], velocity.limit_length(15.0), 1.6);
			count++;
		}
		stir_places = places;
		n.counts[1] = count;
	}
	PackedByteArray changed;
	if (gas->has_walls()) {
		changed = walls.pack(turned->get_global_transform().affine_inverse(), cell_size);
		n.counts[3] = walls.get_count() > 0 ? 1 : 0;
		if (walls.is_cut() && !said_cut) {
			said_cut = true;
			WARN_PRINT(vformat("More solid shapes are near %s than the gas can flow around. Some let it through. Put detailed ones on another physics layer.", get_path()));
		}
	}
	gas->step(n, CLAMP(pressure_rounds, 1, 64), changed);
	gas->time += p_delta;
}

void MathdotFire3D::_advance(double p_delta) {
	if (gas->has_walls() && !walls.is_known()) {
		return; // The first look at the walls comes with the next physics step.
	}
	const Transform3D now = get_global_transform();
	if (!has_last_transform) {
		last_transform = now;
		has_last_transform = true;
	}
	Vector3 moved = now.origin - last_transform.origin;
	if (moved.length() > 30.0) {
		moved = Vector3(); // Set down somewhere else, not flown there.
	}

	const bool burning = emitting && (duration <= 0.0f || emit_time < duration);
	const double tail = CLAMP(3.5 / MAX(smoke_fade, 0.3f), 0.4, 8.0) + (spark_count > 0 ? spark_life : 0.0f);
	quiet_time = burning ? 0.0 : quiet_time + p_delta;
	const bool over = quiet_time > tail;
	volume->set_visible(!over);
	spark_mesh->set_visible(!over);
	caster->set_visible(!over && smoke_shadow > 0.0f);
	haze->set_visible(!over && heat_haze > 0.0f);
	if (over) {
		last_transform = now;
		emit_time += p_delta;
		if (!said_finished && duration > 0.0f && emitting) {
			said_finished = true;
			emitting = false;
			emit_signal(SNAME("finished"));
		}
		return;
	}

	const uint64_t frame = Engine::get_singleton()->get_process_frames();
	const bool seen = _is_seen();
	if (seen && !(gas_is_shared && gas->last_frame == frame)) {
		gas->last_frame = frame;
		if (!gas->warm) {
			gas->warm = true;
			if (duration <= 0.0f && emitting) {
				const int rounds = CLAMP((int)(warm_up * 40.0f), 0, 400);
				for (int i = 0; i < rounds; i++) {
					_step(1.0 / 40.0, Vector3(), Vector3());
				}
			}
		}
		gas->waiting += p_delta;
		// A box that moves needs a step for every picture. One that stands can skip some at high frame rates.
		if (moved.length_squared() > 1e-10 || gas->waiting > SHORTEST_STEP) {
			const double todo = MIN(gas->waiting, 0.1);
			const int steps = MAX(1, (int)Math::ceil(todo / LONGEST_STEP - 0.01));
			const Basis to_box = turned->get_global_basis().inverse();
			const Vector3 moved_box = to_box.xform(moved);
			const Vector3 velocity = moved_box / MAX(todo, 0.001);
			for (int i = 0; i < steps; i++) {
				_step(todo / steps, moved_box / steps, velocity);
				emit_time += todo / steps;
			}
			gas->waiting = 0.0;
			last_transform = now;
		}
	} else if (!seen || gas_is_shared) {
		emit_time += p_delta;
		last_transform = now;
	}
	volume_material->set_shader_parameter("gas_time", Math::fposmod(gas->time, 256.0));
	haze_material->set_shader_parameter("gas_time", Math::fposmod(gas->time, 256.0));
}

void MathdotFire3D::_update_lamp(double p_delta) {
	if (!lamp->is_visible()) {
		return;
	}
	const Vector4 flames = gas->get_flames();
	if (!gas->has_flames()) {
		return;
	}
	const bool over = !volume->is_visible();
	const float now = over ? 0.0 : flames.w;
	if (duration > 0.0f) {
		// Brightest when there is most flame.
		full_flames = MAX(full_flames, now);
	} else {
		full_flames = full_flames <= 0.0f ? now : Math::lerp(full_flames, now, (float)MIN(1.0, p_delta * (now > full_flames ? 2.0 : 0.4)));
	}
	const float share = full_flames > 1e-7f ? CLAMP(now / full_flames, 0.0f, 1.6f) : 0.0f;
	shown_flames = Math::lerp(shown_flames, share, (float)(1.0 - Math::exp(-p_delta * 30.0)));
	const bool burning = emitting && duration <= 0.0f;
	lamp->set_param(Light3D::PARAM_ENERGY, light_energy * (burning ? Math::lerp(1.0f, shown_flames, light_flicker) : shown_flames));
	// A little above the flames, or it burns a white spot into the floor under them.
	const Vector3 middle(flames.x, flames.y + box_size.y * 0.2, flames.z);
	if (now > 0.0f) {
		lamp->set_position(shown_flames <= 0.02f ? middle : lamp->get_position().lerp(middle, 1.0 - Math::exp(-p_delta * 20.0)));
	}
	const Vector3 in_box = lamp->get_position() - volume->get_position();
	volume_material->set_shader_parameter("own_lamp", Vector4(in_box.x, in_box.y, in_box.z, MIN(box_size.x, box_size.z) * 0.35));
	shadow_material->set_shader_parameter("own_lamp", Vector4(in_box.x, in_box.y, in_box.z, MIN(box_size.x, box_size.z) * 0.35));
}

void MathdotFire3D::_notification(int p_what) {
	switch (p_what) {
		case NOTIFICATION_ENTER_TREE: {
			rebuild = true;
			set_process_internal(true);
			set_physics_process_internal(collision_mask != 0);
		} break;
		case NOTIFICATION_EXIT_TREE: {
			set_process_internal(false);
			set_physics_process_internal(false);
			_drop();
		} break;
		case NOTIFICATION_INTERNAL_PHYSICS_PROCESS: {
			if (gas.is_valid() && gas->has_walls() && !rebuild) {
				_find_walls(get_physics_process_delta_time());
			}
		} break;
		case NOTIFICATION_INTERNAL_PROCESS: {
			if (rebuild) {
				_build();
			}
			if (gas.is_null()) {
				return;
			}
			if (look_dirty) {
				_update_look();
			}
			const double delta = get_process_delta_time() * speed_scale;
			_advance(delta);
			_update_lamp(delta);
		} break;
	}
}

// ---------------------------------------------------------------- what people set

void MathdotFire3D::_changed(bool p_rebuild) {
	rebuild = rebuild || p_rebuild;
	look_dirty = true;
}

#define X(m_name, m_value, m_hint) \
	void MathdotFire3D::set_##m_name(float p_value) { \
		m_name = p_value; \
		_changed(gas_is_shared); \
	}
MATHDOT_FIRE_SOURCE(X)
MATHDOT_FIRE_GAS(X)
MATHDOT_FIRE_SPARKS(X)
#undef X
#define X(m_name, m_value, m_hint) \
	void MathdotFire3D::set_##m_name(float p_value) { \
		m_name = p_value; \
		_changed(false); \
	}
MATHDOT_FIRE_LOOK(X)
MATHDOT_FIRE_LIGHT(X)
#undef X
#define X(m_name, m_value) \
	void MathdotFire3D::set_##m_name(const Color &p_value) { \
		m_name = p_value; \
		_changed(false); \
	}
MATHDOT_FIRE_COLORS(X)
#undef X

#define PLAIN(m_arg, m_name, m_rebuild) \
	void MathdotFire3D::set_##m_name(m_arg p_value) { \
		if (m_name == p_value) { \
			return; \
		} \
		m_name = p_value; \
		_changed(m_rebuild); \
	}
PLAIN(const Vector3 &, box_size, true)
PLAIN(const Vector3 &, box_position, true)
PLAIN(float, cell_size, true)
PLAIN(float, duration, true)
PLAIN(float, speed_scale, gas_is_shared)
PLAIN(float, warm_up, false)
PLAIN(int, pressure_rounds, gas_is_shared)
PLAIN(SourceShape, source_shape, gas_is_shared)
PLAIN(const Vector3 &, source_position, gas_is_shared)
PLAIN(const Vector3 &, source_push, gas_is_shared)
PLAIN(const Vector3 &, wind, share_gas)
PLAIN(const StringName &, stir_group, false)
PLAIN(int, max_steps, false)
PLAIN(int, spark_count, true)
PLAIN(bool, on_floor, true)
PLAIN(bool, share_gas, true)
PLAIN(bool, light_shadows, false)
#undef PLAIN

void MathdotFire3D::set_collision_mask(uint32_t p_value) {
	if (collision_mask == p_value) {
		return;
	}
	_changed((collision_mask == 0) != (p_value == 0));
	collision_mask = p_value;
	set_physics_process_internal(is_inside_tree() && collision_mask != 0);
}

void MathdotFire3D::set_emitting(bool p_value) {
	if (emitting == p_value) {
		return;
	}
	emitting = p_value;
	if (gas_is_shared) {
		// The others go on burning, so this one needs gas of its own to go out.
		set_share_gas(false);
	}
	if (emitting) {
		emit_time = 0.0;
		burst = true;
		said_finished = false;
	}
}

void MathdotFire3D::restart() {
	emitting = true;
	emit_time = 0.0;
	quiet_time = 0.0;
	burst = true;
	said_finished = false;
	full_flames = 0.0;
	has_last_transform = false;
}

void MathdotFire3D::_set_preset(int p_preset) {
	if (p_preset >= 0 && p_preset < PRESET_MAX) {
		apply_preset((Preset)p_preset);
	}
}

void MathdotFire3D::apply_preset(Preset p_preset) {
	ERR_FAIL_INDEX(p_preset, PRESET_MAX);
	// Start from a small fire, then change what is different.
#define X(m_name, m_value, m_hint) m_name = m_value;
	MATHDOT_FIRE_FLOATS(X)
#undef X
#define X(m_name, m_value) m_name = m_value;
	MATHDOT_FIRE_COLORS(X)
#undef X
	box_size = Vector3(0.95, 1.75, 0.95);
	box_position = Vector3(0, -0.08, 0);
	cell_size = 0.03;
	on_floor = false;
	duration = 0.0;
	warm_up = 1.5;
	source_shape = SOURCE_DISC;
	source_position = Vector3();
	source_push = Vector3(0, 0.5, 0);
	max_steps = 64;
	spark_count = 14;
	pressure_rounds = 6;
	emitting = true;

	switch (p_preset) {
		case PRESET_FIRE:
		case PRESET_MAX:
			break;
		case PRESET_FIRE_WHIRL:
			box_size = Vector3(3.6, 5.4, 3.6);
			box_position = Vector3();
			cell_size = 0.075;
			on_floor = true;
			source_radius = 0.8;
			source_height = 0.2;
			source_softness = 0.2;
			source_push = Vector3(0, 6.0, 0);
			fuel = 9.0;
			burn_rate = 3.5;
			cooling = 1.9;
			lift = 14.0;
			swirl = 34.0;
			pull = 26.0;
			curl = 14.0;
			turbulence = 14.0;
			turbulence_size = 0.5;
			fuel_smoke = 1.2;
			smoke_fade = 1.2;
			detail = 0.045;
			detail_size = 0.24;
			detail_rise = 5.0;
			flame_opacity = 5.0;
			light_energy = 9.0;
			light_range = 13.0;
			spark_count = 110;
			spark_speed = 4.0;
			spark_life = 1.3;
			spark_size = 0.026;
			flame_energy = 9.0;
			max_steps = 96;
			break;
		case PRESET_FLYING_FIRE:
			box_size = Vector3(1.3, 1.3, 3.6);
			box_position = Vector3(0, -0.65, 1.2);
			cell_size = 0.038;
			warm_up = 0.0;
			source_shape = SOURCE_BALL;
			source_radius = 0.17;
			source_softness = 0.17;
			source_patchiness = 0.45;
			source_push = Vector3();
			source_follow = 0.72;
			fuel = 75.0;
			burn_rate = 26.0;
			cooling = 8.0;
			lift = 5.0;
			curl = 16.0;
			turbulence = 90.0;
			turbulence_size = 0.16;
			fuel_smoke = 1.6;
			smoke_fade = 3.0;
			flame_energy = 9.0;
			flame_opacity = 5.0;
			detail = 0.02;
			detail_size = 0.1;
			light_energy = 4.0;
			light_range = 8.0;
			spark_count = 70;
			spark_speed = 2.2;
			spark_life = 0.5;
			fuel_heat = 1.2;
			break;
		case PRESET_EXPLOSION:
			box_size = Vector3(5.6, 4.6, 5.6);
			box_position = Vector3();
			cell_size = 0.082;
			on_floor = true;
			duration = 0.1;
			warm_up = 0.0;
			source_shape = SOURCE_BALL;
			source_position = Vector3(0, 0.55, 0);
			source_radius = 0.5;
			source_softness = 0.2;
			source_patchiness = 0.5;
			source_push = Vector3(0, 1.5, 0);
			source_outward_speed = 9.0;
			fuel = 21.0;
			burn_rate = 9.0;
			expansion = 1.2;
			fuel_heat = 1.0;
			fuel_smoke = 3.0;
			cooling = 1.7;
			smoke_fade = 1.3;
			lift = 7.0;
			drag = 1.6;
			curl = 26.0;
			turbulence = 60.0;
			turbulence_size = 0.4;
			detail = 0.1;
			detail_size = 0.28;
			flame_energy = 9.0;
			flame_opacity = 4.5;
			glow_on_smoke = 1.0;
			light_energy = 14.0;
			light_range = 13.0;
			spark_count = 170;
			spark_speed = 11.0;
			spark_life = 0.9;
			spark_drag = 2.2;
			spark_gravity = 6.0;
			spark_size = 0.032;
			max_steps = 96;
			break;
		case PRESET_RING:
			box_size = Vector3(9.8, 2.7, 9.8);
			box_position = Vector3();
			cell_size = 0.085;
			on_floor = true;
			duration = 0.34;
			warm_up = 0.0;
			source_shape = SOURCE_RING;
			source_position = Vector3(0, 0.16, 0);
			source_radius = 0.5;
			source_end_radius = 3.9;
			source_growth = 11.0;
			source_height = 0.16;
			source_softness = 0.14;
			source_patchiness = 0.6;
			source_push = Vector3(0, 1.6, 0);
			source_outward_speed = 6.0;
			fuel = 26.0;
			burn_rate = 7.0;
			expansion = 0.5;
			cooling = 2.6;
			fuel_smoke = 2.0;
			smoke_fade = 1.3;
			lift = 9.0;
			drag = 1.5;
			curl = 14.0;
			turbulence = 34.0;
			turbulence_size = 0.5;
			detail = 0.06;
			detail_size = 0.28;
			flame_energy = 8.0;
			light_energy = 10.0;
			light_range = 13.0;
			spark_count = 200;
			spark_speed = 3.5;
			spark_life = 0.9;
			spark_size = 0.03;
			max_steps = 96;
			break;
		case PRESET_SMOKE:
			box_size = Vector3(2.0, 4.0, 2.0);
			box_position = Vector3(0, -0.05, 0);
			cell_size = 0.062;
			source_radius = 0.26;
			source_height = 0.08;
			source_softness = 0.1;
			fuel = 0.0;
			smoke = 60.0;
			lift = 0.0;
			weight = -0.3;
			source_push = Vector3(0, 0.8, 0);
			cooling = 0.0;
			smoke_fade = 0.3;
			turbulence = 5.0;
			turbulence_size = 0.4;
			turbulence_speed = 0.6;
			curl = 6.0;
			warm_up = 4.0;
			detail = 0.03;
			detail_size = 0.2;
			detail_rise = 0.8;
			smoke_color = Color(0.5, 0.49, 0.48);
			light_energy = 0.0;
			spark_count = 0;
			break;
		case PRESET_MIST:
			box_size = Vector3(5.2, 1.7, 5.2);
			box_position = Vector3();
			cell_size = 0.08;
			on_floor = true;
			source_radius = 1.7;
			source_height = 0.12;
			source_softness = 0.3;
			source_patchiness = 1.0;
			source_push = Vector3(0, 0.35, 0);
			fuel = 0.0;
			smoke = 7.0;
			heat = 0.35;
			lift = 0.25;
			weight = 0.05;
			cooling = 0.5;
			smoke_fade = 0.9;
			turbulence = 3.5;
			turbulence_size = 0.6;
			turbulence_speed = 0.35;
			curl = 5.0;
			swirl = 1.0;
			warm_up = 4.0;
			detail = 0.06;
			detail_size = 0.3;
			detail_rise = 0.2;
			flame_core = Color(0.75, 1.0, 0.35);
			flame_middle = Color(0.42, 0.9, 0.12);
			flame_edge = Color(0.16, 0.45, 0.04);
			tone_color = Color(0.9, 0.85, 0.2);
			tone_amount = 0.5;
			flame_energy = 1.0;
			flame_opacity = 1.0;
			smoke_color = Color(0.5, 0.72, 0.22);
			glow_on_smoke = 1.0;
			light_energy = 0.5;
			light_range = 5.0;
			spark_count = 26;
			spark_color = Color(0.6, 1.0, 0.25);
			spark_energy = 5.0;
			spark_speed = 0.5;
			spark_life = 1.8;
			spark_gravity = -0.3;
			spark_stretch = 0.0;
			spark_size = 0.03;
			smoke_shadow = 0.0;
			break;
	}
	_changed(true);
	notify_property_list_changed();
	update_configuration_warnings();
}

PackedStringArray MathdotFire3D::get_configuration_warnings() const {
	PackedStringArray warnings = Node3D::get_configuration_warnings();
#ifdef RD_ENABLED
	const bool can = RenderingDevice::get_singleton() != nullptr;
#else
	const bool can = false;
#endif
	if (!can) {
		warnings.push_back(RTR("The gas needs the Forward+ or Mobile renderer. In Compatibility this node shows nothing."));
	}
	const Vector3i g = get_grid_size();
	if (int64_t(g.x) * g.y * g.z > 700000) {
		warnings.push_back(vformat(RTR("This box has %d x %d x %d cells, which is a lot for one effect. Make Cell Size larger or the box smaller."), g.x, g.y, g.z));
	}
	return warnings;
}

void MathdotFire3D::_validate_property(PropertyInfo &p_property) const {
	if (p_property.name == "source_end_radius" && Math::is_zero_approx(source_growth)) {
		p_property.usage |= PROPERTY_USAGE_READ_ONLY;
	}
}

void MathdotFire3D::_bind_methods() {
	ClassDB::bind_method(D_METHOD("apply_preset", "preset"), &MathdotFire3D::apply_preset);
	ClassDB::bind_method(D_METHOD("restart"), &MathdotFire3D::restart);
	ClassDB::bind_method(D_METHOD("get_grid_size"), &MathdotFire3D::get_grid_size);
	ClassDB::bind_method(D_METHOD("get_memory_size"), &MathdotFire3D::get_memory_size);
	ClassDB::bind_method(D_METHOD("get_light"), &MathdotFire3D::get_light);
	ClassDB::bind_method(D_METHOD("_set_preset", "preset"), &MathdotFire3D::_set_preset);
	ClassDB::bind_method(D_METHOD("_get_preset"), &MathdotFire3D::_get_preset);

#define X(m_name, m_value, m_hint) \
	ClassDB::bind_method(D_METHOD("set_" #m_name, #m_name), &MathdotFire3D::set_##m_name); \
	ClassDB::bind_method(D_METHOD("get_" #m_name), &MathdotFire3D::get_##m_name);
	MATHDOT_FIRE_FLOATS(X)
#undef X
#define X(m_name, m_value) \
	ClassDB::bind_method(D_METHOD("set_" #m_name, #m_name), &MathdotFire3D::set_##m_name); \
	ClassDB::bind_method(D_METHOD("get_" #m_name), &MathdotFire3D::get_##m_name);
	MATHDOT_FIRE_COLORS(X)
#undef X
#define PLAIN(m_name, m_getter) \
	ClassDB::bind_method(D_METHOD("set_" #m_name, #m_name), &MathdotFire3D::set_##m_name); \
	ClassDB::bind_method(D_METHOD(#m_getter), &MathdotFire3D::m_getter);
	PLAIN(box_size, get_box_size)
	PLAIN(box_position, get_box_position)
	PLAIN(cell_size, get_cell_size)
	PLAIN(duration, get_duration)
	PLAIN(speed_scale, get_speed_scale)
	PLAIN(warm_up, get_warm_up)
	PLAIN(pressure_rounds, get_pressure_rounds)
	PLAIN(source_shape, get_source_shape)
	PLAIN(source_position, get_source_position)
	PLAIN(source_push, get_source_push)
	PLAIN(wind, get_wind)
	PLAIN(stir_group, get_stir_group)
	PLAIN(collision_mask, get_collision_mask)
	PLAIN(max_steps, get_max_steps)
	PLAIN(spark_count, get_spark_count)
	PLAIN(on_floor, is_on_floor)
	PLAIN(emitting, is_emitting)
	PLAIN(share_gas, is_sharing_gas)
	PLAIN(light_shadows, has_light_shadows)
#undef PLAIN

#define X(m_name, m_value, m_hint) ADD_PROPERTY(PropertyInfo(Variant::FLOAT, #m_name, PROPERTY_HINT_RANGE, m_hint), "set_" #m_name, "get_" #m_name);
#define COLOR(m_name) ADD_PROPERTY(PropertyInfo(Variant::COLOR, #m_name, PROPERTY_HINT_COLOR_NO_ALPHA), "set_" #m_name, "get_" #m_name);
	ADD_PROPERTY(PropertyInfo(Variant::INT, "preset", PROPERTY_HINT_ENUM, "Fire,Fire Whirl,Flying Fire,Explosion,Ring,Smoke,Mist,(pick one to start from)", PROPERTY_USAGE_EDITOR), "_set_preset", "_get_preset");
	ADD_PROPERTY(PropertyInfo(Variant::BOOL, "emitting"), "set_emitting", "is_emitting");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "duration", PROPERTY_HINT_RANGE, "0,10,0.01,or_greater,suffix:s"), "set_duration", "get_duration");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "speed_scale", PROPERTY_HINT_RANGE, "0,4,0.01,or_greater"), "set_speed_scale", "get_speed_scale");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "warm_up", PROPERTY_HINT_RANGE, "0,10,0.1,or_greater,suffix:s"), "set_warm_up", "get_warm_up");
	ADD_PROPERTY(PropertyInfo(Variant::BOOL, "share_gas"), "set_share_gas", "is_sharing_gas");

	ADD_GROUP("Box", "");
	ADD_PROPERTY(PropertyInfo(Variant::VECTOR3, "box_size", PROPERTY_HINT_NONE, "suffix:m"), "set_box_size", "get_box_size");
	ADD_PROPERTY(PropertyInfo(Variant::VECTOR3, "box_position", PROPERTY_HINT_NONE, "suffix:m"), "set_box_position", "get_box_position");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "cell_size", PROPERTY_HINT_RANGE, "0.005,0.5,0.001,or_greater,suffix:m"), "set_cell_size", "get_cell_size");
	ADD_PROPERTY(PropertyInfo(Variant::BOOL, "on_floor"), "set_on_floor", "is_on_floor");
	ADD_PROPERTY(PropertyInfo(Variant::INT, "pressure_rounds", PROPERTY_HINT_RANGE, "1,32,1"), "set_pressure_rounds", "get_pressure_rounds");

	ADD_GROUP("Source", "");
	ADD_PROPERTY(PropertyInfo(Variant::INT, "source_shape", PROPERTY_HINT_ENUM, "Ball,Disc,Ring,Wall"), "set_source_shape", "get_source_shape");
	ADD_PROPERTY(PropertyInfo(Variant::VECTOR3, "source_position", PROPERTY_HINT_NONE, "suffix:m"), "set_source_position", "get_source_position");
	ADD_PROPERTY(PropertyInfo(Variant::VECTOR3, "source_push", PROPERTY_HINT_NONE, "suffix:m/s"), "set_source_push", "get_source_push");
	MATHDOT_FIRE_SOURCE(X)

	ADD_GROUP("Gas", "");
	MATHDOT_FIRE_GAS(X)
	ADD_PROPERTY(PropertyInfo(Variant::VECTOR3, "wind", PROPERTY_HINT_NONE, "suffix:m/s"), "set_wind", "get_wind");
	ADD_PROPERTY(PropertyInfo(Variant::STRING_NAME, "stir_group"), "set_stir_group", "get_stir_group");
	ADD_PROPERTY(PropertyInfo(Variant::INT, "collision_mask", PROPERTY_HINT_LAYERS_3D_PHYSICS), "set_collision_mask", "get_collision_mask");

	ADD_GROUP("Look", "");
	COLOR(flame_core)
	COLOR(flame_middle)
	COLOR(flame_edge)
	COLOR(tone_color)
	COLOR(smoke_color)
	MATHDOT_FIRE_LOOK(X)
	ADD_PROPERTY(PropertyInfo(Variant::INT, "max_steps", PROPERTY_HINT_RANGE, "8,256,1"), "set_max_steps", "get_max_steps");

	ADD_GROUP("Light", "light_");
	MATHDOT_FIRE_LIGHT(X)
	ADD_PROPERTY(PropertyInfo(Variant::BOOL, "light_shadows"), "set_light_shadows", "has_light_shadows");

	ADD_GROUP("Sparks", "spark_");
	ADD_PROPERTY(PropertyInfo(Variant::INT, "spark_count", PROPERTY_HINT_RANGE, "0,512,1,or_greater"), "set_spark_count", "get_spark_count");
	COLOR(spark_color)
	MATHDOT_FIRE_SPARKS(X)
#undef X
#undef COLOR

	ADD_SIGNAL(MethodInfo("finished"));

	BIND_ENUM_CONSTANT(PRESET_FIRE);
	BIND_ENUM_CONSTANT(PRESET_FIRE_WHIRL);
	BIND_ENUM_CONSTANT(PRESET_FLYING_FIRE);
	BIND_ENUM_CONSTANT(PRESET_EXPLOSION);
	BIND_ENUM_CONSTANT(PRESET_RING);
	BIND_ENUM_CONSTANT(PRESET_SMOKE);
	BIND_ENUM_CONSTANT(PRESET_MIST);
	BIND_ENUM_CONSTANT(PRESET_MAX);
	BIND_ENUM_CONSTANT(SOURCE_BALL);
	BIND_ENUM_CONSTANT(SOURCE_DISC);
	BIND_ENUM_CONSTANT(SOURCE_RING);
	BIND_ENUM_CONSTANT(SOURCE_WALL);
}

MathdotFire3D::MathdotFire3D() {
}
