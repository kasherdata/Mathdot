/**************************************************************************/
/*  mathdot_flesh_3d.cpp                                                  */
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

#include "mathdot_flesh_3d.h"

#include "mathdot_flesh.glsl.gen.h"

#include "core/config/engine.h"
#include "core/object/callable_mp.h"
#include "core/object/class_db.h"
#include "core/os/os.h"
#include "scene/3d/camera_3d.h"
#include "scene/3d/mesh_instance_3d.h"
#include "scene/3d/physics/collision_shape_3d.h"
#include "scene/3d/skeleton_3d.h"
#include "scene/main/viewport.h"
#include "scene/resources/3d/box_shape_3d.h"
#include "scene/resources/3d/capsule_shape_3d.h"
#include "scene/resources/3d/cylinder_shape_3d.h"
#include "scene/resources/3d/sphere_shape_3d.h"
#include "scene/resources/3d/world_boundary_shape_3d.h"
#include "servers/rendering/rendering_device_binds.h"
#include "servers/rendering/rendering_server.h"

namespace {

constexpr float SQUEEZE = 8.0f; // Resistance against a change of volume, compared with shear.
constexpr float TOUCH_SQUEEZE = 20.0f; // For fine cells, so that flesh pushed aside rises beside the hand.
constexpr float TOUCH_BEND = 3.0f; // Keeps creases out of the skin where fine cells are pressed hard.
constexpr float LAG = 0.012f; // Seconds. Flesh dampens a vibration by pi * its frequency * this.
constexpr int MAX_STEPS = 128;
constexpr float LONGEST_FRAME = 0.05f;
constexpr float FIRM = 4e5f; // Newtons per meter and kilogram. Whatever bone holds like this moves by less than a tenth of a millimeter.
constexpr float TOUCH_MARGIN = 0.04f; // Meters.
// Flesh pressed for longer than TOUCH_KEEP_TIME resists like 50 instead of TOUCH_SQUEEZE. More, or sooner, and it swings by itself.
constexpr float TOUCH_KEEP = 1.5f;
constexpr float TOUCH_KEEP_TIME = 0.2f; // Seconds.
// Lean flesh hangs on the bone by fibers and sheaths, so it swings fast and hardly at all. The harder a muscle pulls, the faster and shorter it swings (Wakeling and Nigg 2001).
constexpr float LEAN_HOLD = 14000.0f; // Newtons per meter and kilogram, for a softness of 1.
constexpr float LEAN_TENSE = 4.0f; // So much firmer than in an average body a tense muscle holds, and so much weaker below a thick layer of fat.
constexpr float FAT_TENSE = 0.3f;
constexpr float FAT_SOFTER = 0.65f; // Softer than that, arms crumple when they are shaken.
// Meters that flesh moves before skin and sheaths are taut.
constexpr float REACH = 0.12f; // Any less, and flesh moves less than in the reference physics.
constexpr float REACH_LEAN = 0.012f;
constexpr float REACH_CHEST = 0.045f;
constexpr float REACH_FAT = 0.055f; // Any more, and soft arms crumple when they are shaken.
// How much of a part is muscle that bone holds, in a lean body.
const float MUSCULAR[MathdotFleshBody::PART_MAX] = { 0.0f, 0.3f, 1.0f, 1.0f, 1.0f, 1.0f, 0.7f, 0.6f, 1.0f, 1.0f, 1.0f, 1.0f };
constexpr float MUSCLE_HOLD = 9000.0f; // Newtons per meter and kilogram, for a fully tense muscle: alone, it would swing 15 times a second.
constexpr float FLAT_PRESS = 4.0f; // Large cells sink into a flat surface with less, and hover before it with more.

template <typename T>
Vector<uint8_t> as_bytes(const T *p_data, uint32_t p_count) {
	Vector<uint8_t> bytes;
	bytes.resize(p_count * sizeof(T));
	if (p_count > 0) {
		memcpy(bytes.ptrw(), p_data, p_count * sizeof(T));
	}
	return bytes;
}

} // namespace

// ---- On the rendering thread

void MathdotFleshSolver::create(const Ref<RefCounted> &p_setup) {
	RenderingDevice *rd = RD::get_singleton();
	ERR_FAIL_NULL(rd);
	if (users == 0) {
		Ref<RDShaderFile> file;
		file.instantiate();
		const Error error = file->parse_versions_from_text(mathdot_flesh_shader_glsl);
		if (error != OK) {
			file->print_errors("mathdot_flesh_shader");
			ERR_FAIL_MSG("Can't compile the shader of MathdotFlesh3D.");
		}
		const char *names[PIPE_MAX] = { "prepare", "cells", "points", "show", "prepare_patch", "gather_patch", "cells_patch", "points_patch", "show_patch", "points_glide", "points_patch_glide" };
		for (int i = 0; i < PIPE_MAX; i++) {
			shaders[i] = rd->shader_create_from_spirv(file->get_spirv_stages(names[i]));
			ERR_FAIL_COND(shaders[i].is_null());
			pipelines[i] = rd->compute_pipeline_create(shaders[i]);
		}
		turn = rd->storage_buffer_create(16);
	}
	users++;
	joined = true;
	for (int i = 0; i < CAGE_MAX; i++) {
		if (!setups[i].points.is_empty()) {
			cages[i].ready = _create_cage(i);
			setups[i] = Setup();
		}
	}
}

bool MathdotFleshSolver::_create_cage(int p_cage) {
	RenderingDevice *rd = RD::get_singleton();
	Setup &setup = setups[p_cage];
	Cage &cage = cages[p_cage];
	const uint32_t points = setup.point_cells.size() / (8 * sizeof(uint32_t));
	const uint32_t cells = setup.stiffness.size() / sizeof(float);
	cage.points = points;

	if (trace_generation > 0) {
		MutexLock lock(saved_mutex);
		Dictionary record;
		record["cage"] = p_cage;
		record["points"] = setup.points;
		record["point_cells"] = setup.point_cells;
		record["cell_points"] = setup.cell_points;
		record["stiffness"] = setup.stiffness;
		record["point_muscles"] = setup.point_muscles;
		record["links"] = setup.links;
		record["bone_count"] = setup.bone_count;
		record["drawn_points"] = points;
		const int64_t setup_bytes = int64_t(setup.points.size()) + setup.point_cells.size() + setup.cell_points.size() + setup.stiffness.size() + setup.point_muscles.size() + setup.links.size();
		// Limit even setup capture; failure never changes the simulation.
		if (setup_bytes > 16 * 1024 * 1024) {
			trace_failed++;
			trace_setup_faults++;
		} else {
			trace_setup.push_back(record);
			trace_current_stiffness[p_cage] = setup.stiffness;
		}
	}

	const auto empty = [&](uint32_t p_size) {
		Vector<uint8_t> zero;
		zero.resize_initialized(p_size);
		return rd->storage_buffer_create(p_size, zero);
	};
	const auto filled = [&](const Vector<uint8_t> &p_data) { return rd->storage_buffer_create(p_data.size(), p_data); };
	const uint32_t vec4_size = 4 * sizeof(float);
	cage.buffers[BUFFER_POINTS] = filled(setup.points);
	cage.buffers[BUFFER_POINT_CELLS] = filled(setup.point_cells);
	cage.buffers[BUFFER_CELL_POINTS] = filled(setup.cell_points);
	cage.buffers[BUFFER_STIFFNESS] = filled(setup.stiffness);
	cage.buffers[BUFFER_MOTIONS] = empty(points * 2 * vec4_size);
	cage.buffers[BUFFER_FORCES] = empty(cells * 24 * sizeof(float));
	cage.buffers[BUFFER_SHOWN] = empty((points + MathdotFleshMuscles::MAX_MUSCLES) * vec4_size); // The muscles come last.
	cage.buffers[BUFFER_PULLS] = empty(points * vec4_size);
	cage.buffers[BUFFER_WALLS] = empty(points * 3 * vec4_size);
	cage.buffers[BUFFER_LASTS] = empty(points * 2 * vec4_size);
	cage.buffers[BUFFER_TURN] = turn;
	cage.buffers[BUFFER_PRESSURES] = empty(cells * sizeof(float));
	cage.buffers[BUFFER_POINT_MUSCLES] = setup.point_muscles.is_empty() ? empty(vec4_size) : filled(setup.point_muscles);
	// Only opt-in, explicitly supported cages allocate the extra record.
	cage.glide_count = 0;
	if (!setup.glide_interface.is_empty()) {
		ERR_FAIL_COND_V(setup.glide_count == 0 || setup.glide_count > points || uint64_t(setup.glide_count) * vec4_size != uint64_t(setup.glide_interface.size()), false);
		cage.buffers[BUFFER_GLIDE_INTERFACE] = filled(setup.glide_interface);
		ERR_FAIL_COND_V(cage.buffers[BUFFER_GLIDE_INTERFACE].is_null(), false);
		cage.glide_count = setup.glide_count;
	}
	if (p_cage == CAGE_BODY) {
		cage.buffers[BUFFER_BONES] = empty(setup.bone_count * 48);
		cage.buffers[BUFFER_SHAPES] = empty(MAX_SHAPES * SHAPE_FLOATS * sizeof(float));
		cage.buffers[BUFFER_MUSCLES] = empty(MathdotFleshMuscles::MAX_MUSCLES * vec4_size);
	} else {
		const uint32_t blocks = (points + 63) / 64 + (cells + 63) / 64;
		cage.buffers[BUFFER_BONES] = cages[CAGE_BODY].buffers[BUFFER_BONES];
		cage.buffers[BUFFER_SHAPES] = cages[CAGE_BODY].buffers[BUFFER_SHAPES];
		cage.buffers[BUFFER_MUSCLES] = cages[CAGE_BODY].buffers[BUFFER_MUSCLES];
		cage.buffers[BUFFER_GUIDE_MOTIONS] = cages[CAGE_BODY].buffers[BUFFER_MOTIONS];
		cage.buffers[BUFFER_LINKS] = filled(setup.links);
		cage.buffers[BUFFER_GUIDES] = empty(points * vec4_size);
		cage.buffers[BUFFER_AWAKE] = empty(blocks * sizeof(uint32_t));
		cage.buffers[BUFFER_BLOCKS] = empty(blocks * sizeof(uint32_t));
		cage.buffers[BUFFER_COUNTS] = rd->storage_buffer_create(6 * sizeof(uint32_t), Vector<uint8_t>(), RD::STORAGE_BUFFER_USAGE_DISPATCH_INDIRECT);
	}
	// Each shader sees only the buffers that it uses.
	const auto bits = [](std::initializer_list<int> p_buffers) {
		uint32_t sum = 0;
		for (const int buffer : p_buffers) {
			sum |= 1u << buffer;
		}
		return sum;
	};
	const uint32_t prepare = bits({ BUFFER_POINTS, BUFFER_BONES, BUFFER_SHAPES, BUFFER_MOTIONS, BUFFER_PULLS, BUFFER_WALLS, BUFFER_LASTS, BUFFER_TURN, BUFFER_POINT_MUSCLES, BUFFER_MUSCLES });
	const uint32_t cell = bits({ BUFFER_CELL_POINTS, BUFFER_STIFFNESS, BUFFER_MOTIONS, BUFFER_FORCES, BUFFER_PRESSURES });
	const uint32_t point = bits({ BUFFER_POINT_CELLS, BUFFER_MOTIONS, BUFFER_FORCES, BUFFER_PULLS, BUFFER_WALLS });
	const uint32_t show = bits({ BUFFER_MOTIONS, BUFFER_SHOWN, BUFFER_TURN });
	const uint32_t uses[PIPE_MAX] = {
		prepare,
		cell,
		point,
		show,
		prepare | bits({ BUFFER_POINT_CELLS, BUFFER_CELL_POINTS, BUFFER_LINKS, BUFFER_GUIDE_MOTIONS, BUFFER_GUIDES, BUFFER_AWAKE }),
		bits({ BUFFER_AWAKE, BUFFER_BLOCKS, BUFFER_COUNTS }),
		cell | bits({ BUFFER_BLOCKS }),
		point | bits({ BUFFER_BLOCKS }),
		show | bits({ BUFFER_PULLS }),
		point | bits({ BUFFER_GLIDE_INTERFACE }),
		point | bits({ BUFFER_BLOCKS, BUFFER_GLIDE_INTERFACE }),
	};
	const int first = p_cage == CAGE_BODY ? PIPE_PREPARE : PIPE_PREPARE_PATCH;
	const int last = p_cage == CAGE_BODY ? PIPE_SHOW : PIPE_SHOW_PATCH;
	const auto make_set = [&](int p_pipe) {
		Vector<RD::Uniform> uniforms;
		for (int b = 0; b < BUFFER_MAX; b++) {
			if (uses[p_pipe] & (1u << b)) {
				uniforms.push_back(RD::Uniform(RD::UNIFORM_TYPE_STORAGE_BUFFER, b, cage.buffers[b]));
			}
		}
		sets[p_pipe] = rd->uniform_set_create(uniforms, shaders[p_pipe], 0);
		return sets[p_pipe].is_valid();
	};
	for (int i = first; i <= last; i++) {
		ERR_FAIL_COND_V(!make_set(i), false);
	}
	if (cage.glide_count > 0) {
		ERR_FAIL_COND_V(!make_set(p_cage == CAGE_BODY ? PIPE_POINTS_GLIDE : PIPE_POINTS_PATCH_GLIDE), false);
	}
	return true;
}

void MathdotFleshSolver::set_stiffness(const Vector<uint8_t> &p_stiffness, int p_cage) {
	if (cages[p_cage].ready) {
		RD::get_singleton()->buffer_update(cages[p_cage].buffers[BUFFER_STIFFNESS], 0, p_stiffness.size(), p_stiffness.ptr());

		if (trace_generation > 0) {
			MutexLock lock(saved_mutex);
			trace_stiffness_revision[p_cage]++;
			if (p_stiffness.size() > 16 * 1024 * 1024) {
				trace_failed++;
				trace_setup_faults++;
			} else {
				trace_current_stiffness[p_cage] = p_stiffness;
			}
		}
	}
}

RID MathdotFleshSolver::_get_shown() const {
	return cages[cages[CAGE_TOUCH].ready ? CAGE_TOUCH : CAGE_BODY].buffers[BUFFER_SHOWN];
}

void MathdotFleshSolver::step(const Vector<uint8_t> &p_push, const Vector<uint8_t> &p_bones, const Vector<uint8_t> &p_shapes, const Vector<uint8_t> &p_muscles, const Vector2i &p_steps, bool p_save) {
	const Cage &whole = cages[CAGE_BODY];
	const Cage &patch = cages[CAGE_TOUCH];
	if (!whole.ready) {
		return;
	}
	RenderingDevice *rd = RD::get_singleton();
	rd->buffer_update(whole.buffers[BUFFER_BONES], 0, p_bones.size(), p_bones.ptr());
	if (!p_shapes.is_empty()) {
		rd->buffer_update(whole.buffers[BUFFER_SHAPES], 0, p_shapes.size(), p_shapes.ptr());
	}
	if (!p_muscles.is_empty()) {
		rd->buffer_update(whole.buffers[BUFFER_MUSCLES], 0, p_muscles.size(), p_muscles.ptr());
		const Cage &drawn = patch.ready ? patch : whole;
		rd->buffer_update(drawn.buffers[BUFFER_SHOWN], drawn.points * 4 * sizeof(float), p_muscles.size(), p_muscles.ptr());
	}
	const Push *push = reinterpret_cast<const Push *>(p_push.ptr());
	// Bit 8 is an opt-in dispatch selector only; the legacy shader uses its
	// existing flags. Never run an unmatched coarse/fine pair.
	const bool glide_step = (push[0].flags & 8u) != 0 && whole.glide_count > 0 && whole.glide_count == push[0].point_count &&
			(!patch.ready || (patch.glide_count > 0 && patch.glide_count == push[1].point_count));
	rd->draw_command_begin_label("Mathdot Flesh");
	RD::ComputeListID list = rd->compute_list_begin();
	const auto bind = [&](int p_pipe, int p_cage) {
		rd->compute_list_bind_compute_pipeline(list, pipelines[p_pipe]);
		rd->compute_list_bind_uniform_set(list, sets[p_pipe], 0);
		rd->compute_list_set_push_constant(list, &push[p_cage], sizeof(Push));
	};
	const auto run = [&](int p_pipe, int p_cage, uint32_t p_count) {
		bind(p_pipe, p_cage);
		rd->compute_list_dispatch_threads(list, p_count, 1, 1);
		rd->compute_list_add_barrier(list);
	};
	run(PIPE_PREPARE, CAGE_BODY, push[0].point_count);
	for (int i = 0; i < p_steps[0]; i++) {
		run(PIPE_CELLS, CAGE_BODY, push[0].cell_count);
		run(glide_step ? PIPE_POINTS_GLIDE : PIPE_POINTS, CAGE_BODY, push[0].point_count);
	}
	run(PIPE_SHOW, CAGE_BODY, push[0].point_count);
	rd->compute_list_end();
	if (patch.ready) {
		const uint32_t none[6] = { 0, 1, 1, 0, 1, 1 };
		rd->buffer_update(patch.buffers[BUFFER_COUNTS], 0, sizeof(none), none);
		list = rd->compute_list_begin();
		run(PIPE_PREPARE_PATCH, CAGE_TOUCH, push[1].point_count);
		run(PIPE_GATHER_PATCH, CAGE_TOUCH, (push[1].point_count + 63) / 64 + (push[1].cell_count + 63) / 64);
		for (int i = 0; i < p_steps[1]; i++) {
			bind(PIPE_CELLS_PATCH, CAGE_TOUCH);
			rd->compute_list_dispatch_indirect(list, patch.buffers[BUFFER_COUNTS], 3 * sizeof(uint32_t));
			rd->compute_list_add_barrier(list);
			bind(glide_step ? PIPE_POINTS_PATCH_GLIDE : PIPE_POINTS_PATCH, CAGE_TOUCH);
			rd->compute_list_dispatch_indirect(list, patch.buffers[BUFFER_COUNTS], 0);
			rd->compute_list_add_barrier(list);
		}
		run(PIPE_SHOW_PATCH, CAGE_TOUCH, push[1].point_count);
		rd->compute_list_end();
	}
	rd->draw_command_end_label();
	if (p_save) {
		if (whole.glide_count > 0 && glide_step) {
			MutexLock lock(saved_mutex);
			saved_glide_dispatches += p_steps[0] + (patch.ready ? p_steps[1] : 0);
		}
		if (trace_active_sequence > 0) {
			_trace_enqueue_readback(rd, p_push, p_bones, p_shapes, p_muscles, p_steps);
		} else {
			rd->buffer_get_data_async(_get_shown(), callable_mp(this, &MathdotFleshSolver::_saved));
		}
		if (patch.ready) {
			rd->buffer_get_data_async(patch.buffers[BUFFER_COUNTS], callable_mp(this, &MathdotFleshSolver::_saved_counts));
		}
	}
}

uint64_t MathdotFleshSolver::get_glide_dispatches() {
	MutexLock lock(saved_mutex);
	return saved_glide_dispatches;
}

void MathdotFleshSolver::_saved_counts(const Vector<uint8_t> &p_data) {
	MutexLock lock(saved_mutex);
	const uint32_t *counts = reinterpret_cast<const uint32_t *>(p_data.ptr());
	saved_awake[0] = counts[0] * 64;
	saved_awake[1] = counts[3] * 64;
}

Vector2i MathdotFleshSolver::get_awake() {
	MutexLock lock(saved_mutex);
	return Vector2i(saved_awake[0], saved_awake[1]);
}

void MathdotFleshSolver::_saved(const Vector<uint8_t> &p_data) {
	MutexLock lock(saved_mutex);
	saved.resize(p_data.size() / sizeof(float));
	memcpy(saved.ptrw(), p_data.ptr(), saved.size() * sizeof(float));
}


// The normal step and its dispatches remain unchanged. This wrapper only labels
// opt-in copies already requested by the normal saving path.
void MathdotFleshSolver::trace_step(const Vector<uint8_t> &p_push, const Vector<uint8_t> &p_bones, const Vector<uint8_t> &p_shapes, const Vector<uint8_t> &p_muscles, const Vector2i &p_steps, bool p_save, int64_t p_sequence, int64_t p_marker) {
	trace_active_sequence = p_sequence;
	trace_active_marker = p_marker;
	{
		MutexLock lock(saved_mutex);
		trace_executed++;
		if (p_sequence != trace_last_sequence + 1 || !p_save) {
			trace_failed++;
			trace_sequence_faults++;
		}
		if (!cages[CAGE_BODY].ready) {
			trace_failed++;
			trace_not_ready++;
		}
		trace_last_sequence = p_sequence;
	}
	step(p_push, p_bones, p_shapes, p_muscles, p_steps, p_save);
	trace_active_sequence = 0;
}

void MathdotFleshSolver::_trace_enqueue_readback(RenderingDevice *p_rd, const Vector<uint8_t> &p_push, const Vector<uint8_t> &p_bones, const Vector<uint8_t> &p_shapes, const Vector<uint8_t> &p_muscles, const Vector2i &p_steps) {
	const int64_t seq = trace_active_sequence;
	const int cage = cages[CAGE_TOUCH].ready ? CAGE_TOUCH : CAGE_BODY;
	const int64_t expected = (int64_t(cages[cage].points) + MathdotFleshMuscles::MAX_MUSCLES) * 4 * sizeof(float);
	bool accepted = false;
	{
		MutexLock lock(saved_mutex);
		const int64_t byte_cost = expected + int64_t(p_push.size()) + p_bones.size() + p_shapes.size() + p_muscles.size() + trace_current_stiffness[0].size() + trace_current_stiffness[1].size();
		if (seq <= 0 || trace_pending.has(seq)) {
			trace_failed++;
			trace_sequence_faults++;
		} else if (trace_pending.size() + trace_queue.size() >= 64 || byte_cost < 0 || trace_buffered_bytes + byte_cost > 64 * 1024 * 1024) {
			trace_failed++;
			trace_capacity_faults++;
		} else {
			Dictionary record;
			record["generation"] = trace_generation;
			record["sequence"] = seq;
			record["marker"] = trace_active_marker;
			record["cage"] = cage;
			record["point_count"] = cages[cage].points;
			record["expected_bytes"] = expected;
			record["byte_cost"] = byte_cost;
			record["push"] = p_push;
			record["bones"] = p_bones;
			record["shapes"] = p_shapes;
			record["muscles"] = p_muscles;
			record["steps"] = p_steps;
			record["body_stiffness"] = trace_current_stiffness[0];
			record["touch_stiffness"] = trace_current_stiffness[1];
			record["body_stiffness_revision"] = trace_stiffness_revision[0];
			record["touch_stiffness_revision"] = trace_stiffness_revision[1];
			trace_pending[seq] = record;
			trace_buffered_bytes += byte_cost;
			trace_submitted++;
			accepted = true;
		}
	}
	if (!accepted) {
		// Keep the legacy latest-saved behavior on diagnostic failure.
		p_rd->buffer_get_data_async(_get_shown(), callable_mp(this, &MathdotFleshSolver::_saved));
		return;
	}
	// The callback may be invoked before RD returns from this call. No lock held.
	const Error err = p_rd->buffer_get_data_async(_get_shown(), callable_mp(this, &MathdotFleshSolver::_trace_saved).bind(seq, Ref<RefCounted>(this)));
	if (err != OK) {
		MutexLock lock(saved_mutex);
		trace_failed++;
		trace_rd_errors++;
		if (trace_pending.has(seq)) {
			const Dictionary record = trace_pending[seq];
			trace_buffered_bytes -= int64_t(record["byte_cost"]);
			trace_pending.erase(seq);
		}
	}
}

void MathdotFleshSolver::_trace_saved(const Vector<uint8_t> &p_data, int64_t p_sequence, const Ref<RefCounted> &p_keep_alive) {
	(void)p_keep_alive;
	_saved(p_data); // Preserve the existing latest saved display.
	MutexLock lock(saved_mutex);
	if (!trace_pending.has(p_sequence)) {
		trace_failed++;
		trace_unknown_callbacks++;
		return;
	}
	Dictionary record = trace_pending[p_sequence];
	trace_pending.erase(p_sequence);
	if (p_sequence <= trace_last_callback) {
		trace_out_of_order++;
	}
	trace_last_callback = MAX(trace_last_callback, p_sequence);
	if (p_data.size() != int64_t(record["expected_bytes"])) {
		trace_failed++;
		trace_size_faults++;
		trace_buffered_bytes -= int64_t(record["byte_cost"]);
		return;
	}
	record["arrival"] = ++trace_arrival;
	record["data"] = p_data;
	trace_queue.push_back(record);
	trace_completed++;
}

Dictionary MathdotFleshSolver::drain_trace() {
	MutexLock lock(saved_mutex);
	Dictionary result;
	result["generation"] = trace_generation;
	result["executed"] = trace_executed;
	result["submitted"] = trace_submitted;
	result["completed"] = trace_completed;
	result["failed"] = trace_failed;
	result["not_ready"] = trace_not_ready;
	result["sequence_faults"] = trace_sequence_faults;
	result["capacity_faults"] = trace_capacity_faults;
	result["rd_errors"] = trace_rd_errors;
	result["unknown_callbacks"] = trace_unknown_callbacks;
	result["size_faults"] = trace_size_faults;
	result["setup_faults"] = trace_setup_faults;
	result["pending"] = trace_pending.size();
	result["out_of_order"] = trace_out_of_order;
	result["last_sequence"] = trace_last_sequence;
	// Assignment creates a new Array, so the drained reference is not mutated.
	result["samples"] = trace_queue;
	for (int i = 0; i < trace_queue.size(); i++) {
		const Dictionary record = trace_queue[i];
		trace_buffered_bytes -= int64_t(record["byte_cost"]);
	}
	trace_queue = Array();
	result["setup"] = trace_setup.duplicate();
	return result;
}

Dictionary MathdotFlesh3D::drain_trace_readback() {
	Dictionary result;
	if (trace_readback && solver.is_valid()) {
		result = solver->drain_trace();
		result["queued_sequence"] = trace_sequence;
		result["front"] = front;
	}
	return result;
}

Vector<float> MathdotFleshSolver::get_saved() {
	MutexLock lock(saved_mutex);
	return saved;
}

void MathdotFleshSolver::show(const PackedInt64Array &p_instances) {
	for (const int64_t instance : p_instances) {
		RS::get_singleton()->instance_set_flesh_cage(RID::from_uint64(instance), _get_shown());
	}
}

void MathdotFleshSolver::free_all() {
	RenderingDevice *rd = RD::get_singleton();
	if (!rd) {
		return;
	}
	for (int i = 0; i < CAGE_MAX; i++) {
		for (int b = 0; b < BUFFER_MAX; b++) {
			RID &buffer = cages[i].buffers[b];
			const bool shared = b == BUFFER_TURN || (i == CAGE_TOUCH && (b == BUFFER_BONES || b == BUFFER_SHAPES || b == BUFFER_MUSCLES || b == BUFFER_GUIDE_MOTIONS));
			if (buffer.is_valid() && !shared) {
				rd->free_rid(buffer); // Takes its sets along.
			}
			buffer = RID();
		}
		cages[i].ready = false;
		cages[i].glide_count = 0;
	}
	if (joined) {
		joined = false;
		users--;
		if (users == 0) {
			for (int i = 0; i < PIPE_MAX; i++) {
				if (shaders[i].is_valid()) {
					rd->free_rid(shaders[i]); // Takes its pipeline along.
				}
				shaders[i] = RID();
				pipelines[i] = RID();
			}
			if (turn.is_valid()) {
				rd->free_rid(turn);
				turn = RID();
			}
		}
	}
}

// ---- The node

Skeleton3D *MathdotFlesh3D::_get_skeleton() const {
	return is_inside_tree() ? Object::cast_to<Skeleton3D>(get_node_or_null(skeleton_path)) : nullptr;
}

void MathdotFlesh3D::_take_pose() {
	const Skeleton3D *skeleton = ObjectDB::get_instance<Skeleton3D>(skeleton_id);
	if (!skeleton || !built || skeleton->get_bone_count() != int(pose.size())) {
		return;
	}
	for (uint32_t i = 0; i < pose.size(); i++) {
		pose[i] = skeleton->get_bone_global_pose(i);
	}
}

void MathdotFlesh3D::_find_meshes(Node *p_node, const Skeleton3D *p_skeleton, LocalVector<MeshInstance3D *> &r_meshes) const {
	MeshInstance3D *mesh = Object::cast_to<MeshInstance3D>(p_node);
	if (mesh && mesh->get_mesh().is_valid() && !mesh->get_skeleton_path().is_empty() && mesh->get_node_or_null(mesh->get_skeleton_path()) == p_skeleton) {
		bool left_out = false;
		for (int i = 0; i < leave_out.size(); i++) {
			left_out = left_out || get_node_or_null(leave_out[i]) == mesh;
		}
		if (!left_out) {
			r_meshes.push_back(mesh);
		}
	}
	for (int i = 0; i < p_node->get_child_count(); i++) {
		_find_meshes(p_node->get_child(i), p_skeleton, r_meshes);
	}
}

namespace {

// Bind pose of each bind of a mesh, and its bone.
void get_binds(const MeshInstance3D *p_mesh, const Skeleton3D *p_skeleton, const Basis &p_front, LocalVector<int> &r_bones, LocalVector<Transform3D> &r_to_rest) {
	const Ref<SkinReference> reference = p_mesh->get_skin_reference();
	if (reference.is_null() || reference->get_skin().is_null()) {
		return;
	}
	const Ref<Skin> skin = reference->get_skin();
	for (int i = 0; i < skin->get_bind_count(); i++) {
		const StringName name = skin->get_bind_name(i);
		const int bone = CLAMP(name != StringName() ? p_skeleton->find_bone(name) : skin->get_bind_bone(i), 0, p_skeleton->get_bone_count() - 1);
		r_bones.push_back(bone);
		r_to_rest.push_back(Transform3D(p_front, Vector3()) * p_skeleton->get_bone_global_rest(bone) * skin->get_bind_pose(i));
	}
}

} // namespace

void MathdotFlesh3D::_fill_setup(const MathdotFleshBody &p_body, float p_scale, MathdotFleshSolver::Setup &r_setup, Dictionary &r_grid_diagnostics) const {
	// What the graphics card has to know.
	struct GpuPoint {
		float rest[3];
		float outside;
		uint16_t bones[4];
		uint16_t weights[4];
		float inverse_mass;
		float hold;
		uint32_t skip;
		uint32_t near_skin;
	};
	static_assert(sizeof(GpuPoint) == 48);
	// Lengths are meters in the shader. The mass grows with the third power of the scale, and the hold with the first.
	const float mass_scale = p_scale * p_scale * p_scale;
	LocalVector<GpuPoint> points;
	LocalVector<uint32_t> point_cells;
	LocalVector<uint32_t> cell_points;
	points.resize(p_body.points.size());
	point_cells.resize(p_body.points.size() * 8);
	for (uint32_t &one : point_cells) {
		one = 0xFFFFFFFF;
	}
	for (uint32_t i = 0; i < points.size(); i++) {
		const MathdotFleshBody::Point &from = p_body.points[i];
		GpuPoint &to = points[i];
		for (int k = 0; k < 3; k++) {
			to.rest[k] = from.at[k];
		}
		for (int k = 0; k < 4; k++) {
			to.bones[k] = from.weights.bones[k];
			to.weights[k] = Math::round(from.weights.weights[k] * 65535.0f);
		}
		to.outside = from.outside * p_scale;
		to.inverse_mass = 1.0f / MAX(from.mass * mass_scale, 1e-9f);
		to.hold = from.hold * p_scale * to.inverse_mass;
		for (int k = 0; k < 4; k++) {
			const int part = p_body.bones[from.weights.bones[k]].part;
			const float lean = MAX(_get_lean(part), 0.0f);
			to.hold += lean * from.weights.weights[k] * from.muscle * MUSCULAR[part] * LEAN_HOLD / MAX(part_softness[part] * softness, 0.05f);
		}
		to.skip = from.skip;
		float reach = 0.0f;
		for (int k = 0; k < 4; k++) {
			const float lean = _get_lean(p_body.bones[from.weights.bones[k]].part);
			reach += from.weights.weights[k] * (lean > 0.0f ? Math::lerp(REACH, Math::lerp(REACH_CHEST, REACH_LEAN, from.muscle), lean) : Math::lerp(REACH, REACH_FAT, -lean));
		}
		to.near_skin = (from.near_skin ? 1 : 0) | CLAMP(int(Math::round(reach / 0.004f)), 1, 31) << 1;
	}
	for (uint32_t c = 0; c < p_body.cells.size(); c++) {
		for (int k = 0; k < 8; k++) {
			const uint32_t point = p_body.cells[c].points[k];
			cell_points.push_back(point);
			point_cells[point * 8 + 7 - k] = c * 8 + k; // The place of the cell around the point makes this unique.
		}
	}
	r_setup.points = as_bytes(points.ptr(), points.size());
	r_setup.point_cells = as_bytes(point_cells.ptr(), point_cells.size());
	r_setup.cell_points = as_bytes(cell_points.ptr(), cell_points.size());
	r_setup.bone_count = p_body.bones.size();
	// First, deliberately narrow mechanical interface study. The neutral
	// fixture supplies the exact circular base and rest plane as metadata.
	// Never infer a support from the outer skin or from the scalar hold alone.
	// Without a unique validated recipe this first variant remains legacy.
	bool wants_glide = false;
	for (int part = 0; part < MathdotFleshBody::PART_MAX; part++) {
		wants_glide = wants_glide || _get_glide(part) > 0.0f;
	}
	// Record the exact CPU build partition even on opt-in refusal. This does
	// not change the moving prefix, stiffness, support test or GPU buffers.
	if (wants_glide) {
		r_grid_diagnostics["point_count"] = p_body.points.size();
		r_grid_diagnostics["moving_point_count"] = p_body.moving_points;
		r_grid_diagnostics["still_point_count"] = p_body.points.size() - p_body.moving_points;
		r_grid_diagnostics["cell_size_rest"] = p_body.cell_size;
		r_grid_diagnostics["firm_threshold"] = FIRM;
		r_grid_diagnostics["has_recipe_metadata"] = has_meta("_mathdot_glide_planes");
		r_grid_diagnostics["recipe_valid"] = false;
		r_grid_diagnostics["scan_performed"] = false;
	}
	if (wants_glide && has_meta("_mathdot_glide_planes") && p_body.moving_points > 0) {
		struct PlaneSupport {
			Vector3 center;
			Vector3 normal;
			float radius = 0.0f;
			int bone = -1;
		};
		LocalVector<PlaneSupport> supports;
		Vector3 low = p_body.points[0].at, high = low;
		for (const MathdotFleshBody::Point &point : p_body.points) {
			for (int axis = 0; axis < 3; axis++) {
				low[axis] = MIN(low[axis], point.at[axis]);
				high[axis] = MAX(high[axis], point.at[axis]);
			}
		}
		const Vector3 extent = high - low;
		const float largest = MAX(extent.x, MAX(extent.y, extent.z));
		const Variant raw = get_meta("_mathdot_glide_planes");
		bool valid = raw.get_type() == Variant::ARRAY && low.is_finite() && high.is_finite() && Math::is_finite(largest) && Math::is_finite(p_scale) && p_scale > 0.0f && Math::is_finite(p_body.cell_size) && p_body.cell_size > 0.0f;
		Array recipes;
		if (valid) {
			recipes = raw;
		}
		valid = valid && recipes.size() > 0 && recipes.size() <= 8;
		for (int j = 0; valid && j < recipes.size(); j++) {
			if (recipes[j].get_type() != Variant::DICTIONARY) {
				valid = false;
				break;
			}
			const Dictionary recipe = recipes[j];
			if (recipe.size() != 4 || !recipe.has("center") || !recipe.has("normal") || !recipe.has("radius") || !recipe.has("support_bone")) {
				valid = false;
				break;
			}
			const Variant cv = recipe["center"], nv = recipe["normal"], rv = recipe["radius"], bv = recipe["support_bone"];
			if (cv.get_type() != Variant::VECTOR3 || nv.get_type() != Variant::VECTOR3 || (rv.get_type() != Variant::FLOAT && rv.get_type() != Variant::INT) || (bv.get_type() != Variant::STRING && bv.get_type() != Variant::STRING_NAME)) {
				valid = false;
				break;
			}
			PlaneSupport support;
			const Vector3 center = cv, normal = nv;
			support.center = front.xform(center);
			support.normal = front.xform(normal);
			support.radius = float(rv);
			const String bone_name = bv;
			for (uint32_t b = 0; b < p_body.bones.size(); b++) {
				if (p_body.bones[b].name == bone_name && p_body.bones[b].part == MathdotFleshBody::PART_FIRM) {
					support.bone = int(b);
					break;
				}
			}
			bool center_in_bounds = true;
			for (int axis = 0; axis < 3; axis++) {
				center_in_bounds = center_in_bounds && support.center[axis] >= low[axis] - p_body.cell_size && support.center[axis] <= high[axis] + p_body.cell_size;
			}
			if (!support.center.is_finite() || !center_in_bounds || !support.normal.is_finite() || !Math::is_finite(support.radius) || support.radius <= 0.5f * p_body.cell_size || support.radius > largest || !Math::is_finite(support.radius * support.radius) || Math::abs(support.normal.length_squared() - 1.0f) > 1e-4f || support.bone < 0 || (!supports.is_empty() && supports[0].bone != support.bone)) {
				valid = false;
				break;
			}
			support.normal.normalize();
			supports.push_back(support);
		}
		r_grid_diagnostics["recipe_count"] = recipes.size();
		r_grid_diagnostics["validated_recipe_count"] = supports.size();
		r_grid_diagnostics["recipe_valid"] = valid;
		if (valid) {
			// Independent, read-only aggregate pass over the whole sorted cage.
			// Histogram bins: nonfinite, nonpositive, positive below FIRM, >= FIRM.
			struct BandStats {
				uint32_t count[2] = {};
				uint32_t base_hold[2][4] = {};
				uint32_t gpu_hold[2][4] = {};
				uint32_t selected = 0;
			};
			LocalVector<BandStats> band_stats;
			band_stats.resize_initialized(supports.size());
			const auto hold_bin = [](float p_hold) {
				if (!Math::is_finite(p_hold)) {
					return 0;
				}
				if (!(p_hold > 0.0f)) {
					return 1;
				}
				return p_hold < FIRM ? 2 : 3;
			};
			uint32_t geometry_unique[2] = {};
			uint32_t geometry_ambiguous[2] = {};
			for (uint32_t i = 0; i < p_body.points.size(); i++) {
				const MathdotFleshBody::Point &point = p_body.points[i];
				const uint32_t partition = i < p_body.moving_points ? 0 : 1;
				const float base_hold = point.hold * p_scale * points[i].inverse_mass;
				const float band = 0.5f * p_body.cell_size;
				uint32_t matches = 0;
				for (uint32_t j = 0; j < supports.size(); j++) {
					const PlaneSupport &support = supports[j];
					const Vector3 delta = point.at - support.center;
					const float d = delta.dot(support.normal);
					const float radial2 = (delta - support.normal * d).length_squared();
					const float inside = support.radius - band;
					if (Math::is_finite(d) && Math::is_finite(radial2) && d >= -p_body.cell_size * 1e-6f && d <= band && radial2 <= inside * inside) {
						matches++;
						BandStats &stats = band_stats[j];
						stats.count[partition]++;
						stats.base_hold[partition][hold_bin(base_hold)]++;
						stats.gpu_hold[partition][hold_bin(points[i].hold)]++;
					}
				}
				geometry_unique[partition] += matches == 1;
				geometry_ambiguous[partition] += matches > 1;
			}
			r_grid_diagnostics["scan_performed"] = true;
			r_grid_diagnostics["geometry_unique_moving"] = geometry_unique[0];
			r_grid_diagnostics["geometry_unique_still"] = geometry_unique[1];
			r_grid_diagnostics["geometry_ambiguous_moving"] = geometry_ambiguous[0];
			r_grid_diagnostics["geometry_ambiguous_still"] = geometry_ambiguous[1];
			uint32_t rejected_nonpositive_base = 0, rejected_firm = 0;
			uint32_t rejected_no_match = 0, rejected_ambiguous = 0;
			uint32_t rejected_weight_or_amount = 0, rejected_reducible = 0;
			struct GlidePoint {
				float normal[3] = {};
				float reducible = 0.0f;
			};
			static_assert(sizeof(GlidePoint) == 16);
			LocalVector<GlidePoint> glide_points;
			glide_points.resize_initialized(p_body.moving_points);
			r_setup.glide_bones.push_back(supports[0].bone);
			uint32_t selected = 0;
			uint32_t support_mask = 0;
			for (uint32_t i = 0; i < p_body.moving_points; i++) {
				const MathdotFleshBody::Point &point = p_body.points[i];
				const float base_hold = point.hold * p_scale * points[i].inverse_mass;
				if (!(base_hold > 0.0f) || points[i].hold >= FIRM) {
					// Mutually exclusive first-failing gates, matching the original OR order.
					if (!(base_hold > 0.0f)) {
						rejected_nonpositive_base++;
					} else {
						rejected_firm++;
					}
					continue; // Firm and unheld points remain scalar.
				}
				const float band = 0.5f * p_body.cell_size;
				const PlaneSupport *match = nullptr;
				float local_depth = 0.0f;
				bool ambiguous = false;
				for (const PlaneSupport &support : supports) {
					const Vector3 delta = point.at - support.center;
					const float d = delta.dot(support.normal);
					const float radial2 = (delta - support.normal * d).length_squared();
					const float inside = support.radius - band;
					if (Math::is_finite(d) && Math::is_finite(radial2) && d >= -p_body.cell_size * 1e-6f && d <= band && radial2 <= inside * inside) {
						if (match) {
							ambiguous = true;
							break;
						}
						match = &support;
						// Exact neutral hemisphere thickness, not distance to skin.
						local_depth = Math::sqrt(MAX(support.radius * support.radius - radial2, 0.0f)) * p_scale;
					}
				}
				if (!match || ambiguous) {
					if (!match) {
						rejected_no_match++;
					} else {
						rejected_ambiguous++;
					}
					continue;
				}
				float soft_weight = 0.0f, amount = 0.0f;
				for (int b = 0; b < 4; b++) {
					const int bone = point.weights.bones[b];
					const float w = point.weights.weights[b];
					if (w <= 0.0f) {
						continue;
					}
					const int part = p_body.bones[bone].part;
					if (part != MathdotFleshBody::PART_FIRM) {
						const float fat = CLAMP(0.5f * (1.0f - _get_lean(part)), 0.0f, 1.0f);
						amount += w * _get_glide(part) * Math::lerp(0.25f, 1.0f, fat);
						soft_weight += w;
					}
				}
				if (soft_weight <= 0.0f || amount <= 0.0f) {
					rejected_weight_or_amount++;
					continue;
				}
				// Declared sensitivity (not material calibration): preserve at
				// least 5% of structural tangential hold; less glide on a thin
				// layer and at lean weights. Normal/lean/muscle/sheath unchanged.
				const float fraction = 0.95f * CLAMP(amount, 0.0f, 1.0f) * Math::smoothstep(0.01f, 0.05f, local_depth);
				const float reducible = Math::floor(base_hold) * fraction;
				if (!(reducible > 0.0f)) {
					rejected_reducible++;
					continue;
				}
				glide_points[i].normal[0] = match->normal.x;
				glide_points[i].normal[1] = match->normal.y;
				glide_points[i].normal[2] = match->normal.z;
				glide_points[i].reducible = reducible;
				selected++;
				band_stats[uint32_t(match - supports.ptr())].selected++;
				r_setup.glide_indices.push_back(i);
				support_mask |= 1u << uint32_t(match - supports.ptr());
				for (int b = 0; b < 4; b++) {
					if (point.weights.weights[b] > 0.0f && !r_setup.glide_bones.has(point.weights.bones[b])) {
						r_setup.glide_bones.push_back(point.weights.bones[b]);
					}
				}
			}
			r_grid_diagnostics["rejected_nonpositive_or_nan_base"] = rejected_nonpositive_base;
			r_grid_diagnostics["rejected_firm"] = rejected_firm;
			r_grid_diagnostics["rejected_no_match"] = rejected_no_match;
			r_grid_diagnostics["rejected_ambiguous"] = rejected_ambiguous;
			r_grid_diagnostics["rejected_weight_or_amount"] = rejected_weight_or_amount;
			r_grid_diagnostics["rejected_reducible"] = rejected_reducible;
			r_grid_diagnostics["selected_before_cage_gate"] = selected;
			r_grid_diagnostics["selected_recipe_mask"] = support_mask;
			r_grid_diagnostics["required_recipe_mask"] = (1u << supports.size()) - 1u;
			Array recipe_stats;
			for (uint32_t j = 0; j < supports.size(); j++) {
				const BandStats &stats = band_stats[j];
				Dictionary one;
				one["recipe_index"] = j;
				one["geometry_moving"] = stats.count[0];
				one["geometry_still"] = stats.count[1];
				one["selected"] = stats.selected;
				const auto histogram = [](const uint32_t *p_bins) {
					Dictionary bins;
					bins["nonfinite"] = p_bins[0];
					bins["nonpositive"] = p_bins[1];
					bins["positive_below_firm"] = p_bins[2];
					bins["at_or_above_firm"] = p_bins[3];
					return bins;
				};
				one["base_hold_moving"] = histogram(stats.base_hold[0]);
				one["base_hold_still"] = histogram(stats.base_hold[1]);
				one["gpu_hold_moving"] = histogram(stats.gpu_hold[0]);
				one["gpu_hold_still"] = histogram(stats.gpu_hold[1]);
				recipe_stats.push_back(one);
			}
			r_grid_diagnostics["per_recipe"] = recipe_stats;
			if (selected > 0 && support_mask == (1u << supports.size()) - 1u) {
				r_setup.glide_recipe_mask = support_mask;
				r_setup.glide_count = p_body.moving_points;
				r_setup.glide_selected = selected;
				r_setup.glide_interface = as_bytes(glide_points.ptr(), glide_points.size());
			}
		}
	}
	if (has_muscles) {
		LocalVector<uint32_t> mine;
		mine.resize_initialized(p_body.points.size() * 4);
		LocalVector<MathdotFleshMuscles::Influence> influences;
		for (uint32_t i = 0; i < p_body.moving_points; i++) {
			anatomy.give(p_body.points[i].at, Vector3(), influences);
			for (uint32_t k = 0; k < influences.size(); k++) {
				const MathdotFleshMuscles::Influence &one = influences[k];
				float firm = 0.0f;
				for (int b = 0; b < 4; b++) {
					const float lean = _get_lean(p_body.bones[p_body.points[i].weights.bones[b]].part);
					firm += p_body.points[i].weights.weights[b] * (lean > 0.0f ? Math::lerp(1.0f, LEAN_TENSE, lean) : Math::lerp(1.0f, FAT_TENSE, -lean));
				}
				const uint32_t share = CLAMP(int(Math::round(one.share * firm / LEAN_TENSE * 4095.0f)), 1, 4095);
				const uint32_t height = CLAMP(int(Math::round((one.height * p_scale / 0.064f + 0.5f) * 4095.0f)), 0, 4095);
				mine[i * 4 + k] = one.muscle | share << 8 | height << 20;
			}
		}
		r_setup.point_muscles = as_bytes(mine.ptr(), mine.size());
	}
}

void MathdotFlesh3D::_build() {
	Skeleton3D *skeleton = _get_skeleton();
	if (!skeleton || skeleton->get_bone_count() == 0) {
		return;
	}
	if (!RD::get_singleton()) {
		failed = true;
		WARN_PRINT_ONCE("MathdotFlesh3D needs the Forward+ or Mobile renderer. Bodies stay stiff.");
		return;
	}
	const uint64_t start = OS::get_singleton()->get_ticks_usec();
	LocalVector<MeshInstance3D *> found;
	_find_meshes(skeleton, skeleton, found);
	if (skeleton->get_parent()) {
		for (int i = 0; i < skeleton->get_parent()->get_child_count(); i++) {
			if (skeleton->get_parent()->get_child(i) != skeleton) {
				_find_meshes(skeleton->get_parent()->get_child(i), skeleton, found);
			}
		}
	}

	body.bones.clear();
	for (int i = 0; i < skeleton->get_bone_count(); i++) {
		MathdotFleshBody::Bone bone;
		bone.name = skeleton->get_bone_name(i);
		bone.parent = skeleton->get_bone_parent(i);
		bone.rest = skeleton->get_bone_global_rest(i).origin;
		body.bones.push_back(bone);
	}
	body.name_parts(bone_parts);
	front = body.find_front();
	for (MathdotFleshBody::Bone &bone : body.bones) {
		bone.rest = front.xform(bone.rest);
	}

	LocalVector<MathdotFleshBody::Skin> skin;
	LocalVector<uint32_t> triangles;
	for (const MeshInstance3D *mesh : found) {
		LocalVector<int> bind_bones;
		LocalVector<Transform3D> to_rest;
		get_binds(mesh, skeleton, front, bind_bones, to_rest);
		if (bind_bones.is_empty()) {
			continue;
		}
		const Ref<Mesh> resource = mesh->get_mesh();
		for (int s = 0; s < resource->get_surface_count(); s++) {
			if (resource->surface_get_primitive_type(s) != Mesh::PRIMITIVE_TRIANGLES || !(resource->surface_get_format(s) & Mesh::ARRAY_FORMAT_BONES)) {
				continue;
			}
			const Array arrays = resource->surface_get_arrays(s);
			const Vector<Vector3> at = arrays[Mesh::ARRAY_VERTEX];
			const Vector<int> bones = arrays[Mesh::ARRAY_BONES];
			const Vector<float> weights = arrays[Mesh::ARRAY_WEIGHTS];
			const Vector<int> index = arrays[Mesh::ARRAY_INDEX];
			if (at.is_empty() || bones.size() != weights.size()) {
				continue;
			}
			const int each = bones.size() / at.size();
			const uint32_t first = skin.size();
			for (int i = 0; i < at.size(); i++) {
				MathdotFleshBody::Skin one;
				float sum = 0.0f;
				for (int b = 0; b < MIN(each, 8); b++) {
					const int bind = bones[i * each + b];
					const float weight = weights[i * each + b];
					if (weight > 0.0f && bind < int(bind_bones.size())) {
						one.bones[b] = bind_bones[bind];
						one.weights[b] = weight;
						one.at += to_rest[bind].xform(at[i]) * weight;
						sum += weight;
					}
				}
				one.at = sum > 0.0f ? one.at / sum : at[i];
				skin.push_back(one);
			}
			if (index.is_empty()) {
				for (int i = 0; i < at.size() / 3 * 3; i++) {
					triangles.push_back(first + i);
				}
			} else {
				for (const int i : index) {
					triangles.push_back(first + i);
				}
			}
		}
	}

	const float scale = MAX(skeleton->get_global_basis().get_uniform_scale(), 1e-6f);
	const String wrong = body.build(skin, triangles, cell_size / scale);
	if (!wrong.is_empty()) {
		failed = true;
		WARN_PRINT("MathdotFlesh3D: " + wrong);
		return;
	}
	body.sort(FIRM * scale * scale);
	touch_body = MathdotFleshBody();
	if (touch_cell_size > 0.0f && touch_cell_size / scale < body.cell_size * 0.9f && body.points.size() < 65536) {
		touch_body.bones = body.bones;
		const String touch_wrong = touch_body.build(skin, triangles, touch_cell_size / scale);
		if (touch_wrong.is_empty()) {
			touch_body.sort(FIRM * scale * scale);
		} else {
			WARN_PRINT("MathdotFlesh3D works without fine cells: " + touch_wrong);
			touch_body = MathdotFleshBody();
		}
	}
	built_scale = scale;
	guessed_fat = body.guess_fat(skin);
	has_muscles = false;
	if (muscles > 0.0f) {
		float fat[MathdotFleshBody::PART_MAX];
		for (int i = 0; i < MathdotFleshBody::PART_MAX; i++) {
			fat[i] = MAX(-_get_lean(i), 0.0f);
		}
		const String missing = anatomy.build(body, skin, scale, fat);
		has_muscles = missing.is_empty();
		_give_tensions();
		if (!has_muscles) {
			WARN_PRINT("MathdotFlesh3D works without muscles: " + missing);
		}
	}

	skeleton_id = skeleton->get_instance_id();
	pose.resize(body.bones.size());
	rest_inverse.resize(body.bones.size());
	last_heads.resize(body.bones.size());
	for (uint32_t i = 0; i < pose.size(); i++) {
		pose[i] = skeleton->get_bone_global_pose(i);
		rest_inverse[i] = skeleton->get_bone_global_rest(i).affine_inverse() * Transform3D(front.inverse(), Vector3());
	}

	glide_bones.clear();
	glide_indices.clear();
	glide_selected[0] = glide_selected[1] = 0;
	glide_refused = false;
	glide_reason = String();
	for (int cage = 0; cage < MathdotFleshSolver::CAGE_MAX; cage++) {
		glide_grid_diagnostics[cage].clear();
	}
	solver.instantiate();
	if (trace_readback) {
		solver->configure_trace(++trace_generation);
		trace_sequence = 0;
	}
	_fill_setup(body, scale, solver->setups[MathdotFleshSolver::CAGE_BODY], glide_grid_diagnostics[MathdotFleshSolver::CAGE_BODY]);
	solver->setups[MathdotFleshSolver::CAGE_BODY].stiffness = _make_stiffness(body, stiffest[0]);
	if (!touch_body.points.is_empty()) {
		MathdotFleshSolver::Setup &setup = solver->setups[MathdotFleshSolver::CAGE_TOUCH];
		_fill_setup(touch_body, scale, setup, glide_grid_diagnostics[MathdotFleshSolver::CAGE_TOUCH]);
		setup.stiffness = _make_stiffness(touch_body, stiffest[1]);
		LocalVector<uint32_t> links;
		LocalVector<uint32_t> entries;
		LocalVector<MathdotFleshBody::Follow> follow;
		for (uint32_t i = 0; i < touch_body.moving_points; i++) {
			links.push_back(touch_body.moving_points + 1 + entries.size());
			body.follow(touch_body.points[i].at, follow);
			for (const MathdotFleshBody::Follow &one : follow) {
				const uint32_t share = CLAMP(int(Math::round(one.share * 65535.0f)), 0, 65535);
				if (share > 0 && one.point < body.moving_points) {
					entries.push_back(one.point | share << 16);
				}
			}
		}
		links.push_back(touch_body.moving_points + 1 + entries.size());
		for (const uint32_t one : entries) {
			links.push_back(one);
		}
		setup.links = as_bytes(links.ptr(), links.size());
	}
	bool wants_glide = false;
	for (int part = 0; part < MathdotFleshBody::PART_MAX; part++) {
		wants_glide = wants_glide || _get_glide(part) > 0.0f;
	}
	if (wants_glide) {
		const bool both_supported = solver->setups[0].glide_selected > 0 && (touch_body.points.is_empty() || (solver->setups[1].glide_selected > 0 && solver->setups[0].glide_recipe_mask == solver->setups[1].glide_recipe_mask));
		if (both_supported) {
			glide_indices = solver->setups[touch_body.points.is_empty() ? 0 : 1].glide_indices;
			for (int cage = 0; cage < MathdotFleshSolver::CAGE_MAX; cage++) {
				glide_selected[cage] = solver->setups[cage].glide_selected;
				for (const int bone : solver->setups[cage].glide_bones) {
					if (!glide_bones.has(bone)) {
						glide_bones.push_back(bone);
					}
				}
			}
		} else {
			glide_refused = true;
			glide_reason = "No unique supported planar interface in every active cage";
			for (int cage = 0; cage < MathdotFleshSolver::CAGE_MAX; cage++) {
				MathdotFleshSolver::Setup &setup = solver->setups[cage];
				setup.glide_interface.clear();
				setup.glide_bones.clear();
				setup.glide_indices.clear();
				setup.glide_count = setup.glide_selected = setup.glide_recipe_mask = 0;
			}
		}
	}
	RS::get_singleton()->call_on_render_thread(callable_mp(solver.ptr(), &MathdotFleshSolver::create).bind(Ref<RefCounted>(solver)));

	meshes.clear();
	for (MeshInstance3D *mesh : found) {
		if (_give_mesh(mesh, skeleton)) {
			meshes.push_back(mesh->get_instance_id());
		}
	}
	const Callable take = callable_mp(this, &MathdotFlesh3D::_take_pose);
	if (!skeleton->is_connected("skeleton_updated", take)) {
		skeleton->connect("skeleton_updated", take);
	}
	built = true;
	restart = true;
	shown = false;
	build_usec = OS::get_singleton()->get_ticks_usec() - start;
}

Ref<ArrayMesh> MathdotFlesh3D::refine_mesh(const Ref<Mesh> &p_mesh, const LocalVector<LocalVector<bool>> &p_moves, float p_longest) {
	Ref<ArrayMesh> fine;
	fine.instantiate();
	bool any = false;
	for (int s = 0; s < p_mesh->get_surface_count(); s++) {
		Array arrays = p_mesh->surface_get_arrays(s);
		const uint64_t format = p_mesh->surface_get_format(s);
		uint64_t flags = format & (uint64_t(Mesh::ARRAY_FLAG_USE_8_BONE_WEIGHTS) | Mesh::ARRAY_FLAG_USE_2D_VERTICES);
		for (int i = 0; i < 4; i++) {
			flags |= format & (uint64_t(Mesh::ARRAY_FORMAT_CUSTOM_MASK) << (Mesh::ARRAY_FORMAT_CUSTOM_BASE + i * Mesh::ARRAY_FORMAT_CUSTOM_BITS));
		}
		if (p_mesh->surface_get_primitive_type(s) == Mesh::PRIMITIVE_TRIANGLES && s < int(p_moves.size()) && !p_moves[s].is_empty()) {
			LocalVector<Vector3> at;
			for (const Vector3 &one : Vector<Vector3>(arrays[Mesh::ARRAY_VERTEX])) {
				at.push_back(one);
			}
			const uint32_t before = at.size();
			LocalVector<bool> moves(p_moves[s]);
			LocalVector<Vector2i> parents; // Of each new point.
			LocalVector<uint32_t> triangles;
			const Vector<int> index = arrays[Mesh::ARRAY_INDEX];
			for (int i = 0; i < (index.is_empty() ? int(before) : index.size()) / 3 * 3; i++) {
				triangles.push_back(index.is_empty() ? i : index[i]);
			}
			for (int round = 0; round < 4; round++) {
				HashMap<uint64_t, uint32_t> middles;
				const auto middle_of = [&](uint32_t p_a, uint32_t p_b) -> int {
					// Both triangles at an edge have to decide alike, so only the edge itself counts.
					if ((!moves[p_a] && !moves[p_b]) || at[p_a].distance_to(at[p_b]) <= p_longest) {
						return -1;
					}
					const uint64_t key = uint64_t(MIN(p_a, p_b)) << 32 | MAX(p_a, p_b);
					const HashMap<uint64_t, uint32_t>::Iterator known = middles.find(key);
					if (known) {
						return known->value;
					}
					const uint32_t which = at.size();
					at.push_back((at[p_a] + at[p_b]) * 0.5f);
					moves.push_back(moves[p_a] || moves[p_b]);
					parents.push_back(Vector2i(p_a, p_b));
					middles.insert(key, which);
					return which;
				};
				LocalVector<uint32_t> next;
				const auto add = [&](uint32_t p_a, uint32_t p_b, uint32_t p_c) {
					next.push_back(p_a);
					next.push_back(p_b);
					next.push_back(p_c);
				};
				for (uint32_t t = 0; t < triangles.size(); t += 3) {
					uint32_t v[3] = { triangles[t], triangles[t + 1], triangles[t + 2] };
					int m[3] = { middle_of(v[0], v[1]), middle_of(v[1], v[2]), middle_of(v[2], v[0]) };
					const int split = (m[0] >= 0) + (m[1] >= 0) + (m[2] >= 0);
					// Turned until the first edge is split, and the last one is not (if there is such an edge).
					for (int i = 0; i < 3 && split > 0 && split < 3 && !(m[0] >= 0 && m[2] < 0); i++) {
						const uint32_t first = v[0];
						const int first_middle = m[0];
						v[0] = v[1];
						v[1] = v[2];
						v[2] = first;
						m[0] = m[1];
						m[1] = m[2];
						m[2] = first_middle;
					}
					if (split == 0) {
						add(v[0], v[1], v[2]);
					} else if (split == 1) {
						add(v[0], m[0], v[2]);
						add(m[0], v[1], v[2]);
					} else if (split == 2) {
						add(m[0], v[1], m[1]);
						add(v[0], m[0], m[1]);
						add(v[0], m[1], v[2]);
					} else {
						add(v[0], m[0], m[2]);
						add(m[0], v[1], m[1]);
						add(m[2], m[1], v[2]);
						add(m[0], m[1], m[2]);
					}
				}
				const bool same = next.size() == triangles.size();
				SWAP(triangles, next);
				if (same) {
					break;
				}
			}
			if (!parents.is_empty()) {
				any = true;
				const auto mix = [&](auto p_array, auto p_mix) {
					// p_array holds several numbers for each point.
					const int each = p_array.size() / before;
					if (each == 0) {
						return p_array;
					}
					p_array.resize(at.size() * each);
					auto *data = p_array.ptrw();
					for (uint32_t i = 0; i < parents.size(); i++) {
						p_mix(data + parents[i].x * each, data + parents[i].y * each, data + (before + i) * each, each);
					}
					return p_array;
				};
				const auto half = [](const auto *p_a, const auto *p_b, auto *r_to, int p_each) {
					for (int i = 0; i < p_each; i++) {
						r_to[i] = (p_a[i] + p_b[i]) * 0.5f;
					}
				};
				const auto half_bytes = [](const uint8_t *p_a, const uint8_t *p_b, uint8_t *r_to, int p_each) {
					for (int i = 0; i < p_each; i++) {
						r_to[i] = (p_a[i] + p_b[i] + 1) / 2;
					}
				};
				arrays[Mesh::ARRAY_VERTEX] = mix(Vector<Vector3>(arrays[Mesh::ARRAY_VERTEX]), half);
				arrays[Mesh::ARRAY_NORMAL] = mix(Vector<Vector3>(arrays[Mesh::ARRAY_NORMAL]), [](const Vector3 *p_a, const Vector3 *p_b, Vector3 *r_to, int) {
					const Vector3 sum = *p_a + *p_b;
					*r_to = sum.length_squared() > 1e-12f ? sum.normalized() : *p_a;
				});
				arrays[Mesh::ARRAY_TANGENT] = mix(Vector<float>(arrays[Mesh::ARRAY_TANGENT]), [](const float *p_a, const float *p_b, float *r_to, int) {
					const Vector3 sum = Vector3(p_a[0] + p_b[0], p_a[1] + p_b[1], p_a[2] + p_b[2]).normalized();
					r_to[0] = sum.x;
					r_to[1] = sum.y;
					r_to[2] = sum.z;
					r_to[3] = p_a[3];
				});
				arrays[Mesh::ARRAY_COLOR] = mix(Vector<Color>(arrays[Mesh::ARRAY_COLOR]), half);
				arrays[Mesh::ARRAY_TEX_UV] = mix(Vector<Vector2>(arrays[Mesh::ARRAY_TEX_UV]), half);
				arrays[Mesh::ARRAY_TEX_UV2] = mix(Vector<Vector2>(arrays[Mesh::ARRAY_TEX_UV2]), half);
				for (int i = 0; i < 4; i++) {
					Variant &custom = arrays[Mesh::ARRAY_CUSTOM0 + i];
					const uint32_t kind = format >> (Mesh::ARRAY_FORMAT_CUSTOM_BASE + i * Mesh::ARRAY_FORMAT_CUSTOM_BITS) & Mesh::ARRAY_FORMAT_CUSTOM_MASK;
					if (custom.get_type() == Variant::PACKED_FLOAT32_ARRAY) {
						custom = mix(Vector<float>(custom), half);
					} else if (custom.get_type() == Variant::PACKED_BYTE_ARRAY && (kind == Mesh::ARRAY_CUSTOM_RGBA8_UNORM || kind == Mesh::ARRAY_CUSTOM_RGBA8_SNORM)) {
						custom = mix(Vector<uint8_t>(custom), half_bytes);
					} else if (custom.get_type() == Variant::PACKED_BYTE_ARRAY) {
						custom = mix(Vector<uint8_t>(custom), [](const uint8_t *p_a, const uint8_t *, uint8_t *r_to, int p_each) { memcpy(r_to, p_a, p_each); });
					}
				}
				// The heaviest bones of both ends.
				Vector<int> bones = arrays[Mesh::ARRAY_BONES];
				Vector<float> weights = arrays[Mesh::ARRAY_WEIGHTS];
				const int each = bones.size() / before;
				bones.resize(at.size() * each);
				weights.resize(at.size() * each);
				int *bone = bones.ptrw();
				float *weight = weights.ptrw();
				for (uint32_t i = 0; i < parents.size(); i++) {
					LocalVector<Pair<float, int>> sums;
					for (int end = 0; end < 2; end++) {
						for (int b = 0; b < each; b++) {
							const int from = (end ? parents[i].y : parents[i].x) * each + b;
							if (weight[from] <= 0.0f) {
								continue;
							}
							bool found = false;
							for (Pair<float, int> &one : sums) {
								if (one.second == bone[from]) {
									one.first += weight[from];
									found = true;
								}
							}
							if (!found) {
								sums.push_back({ weight[from], bone[from] });
							}
						}
					}
					sums.sort_custom<PairSort<float, int>>();
					float total = 0.0f;
					for (int b = 0; b < each && b < int(sums.size()); b++) {
						total += sums[sums.size() - 1 - b].first;
					}
					for (int b = 0; b < each; b++) {
						const int to = (before + i) * each + b;
						const bool used = b < int(sums.size());
						bone[to] = used ? sums[sums.size() - 1 - b].second : 0;
						weight[to] = used ? sums[sums.size() - 1 - b].first / total : 0.0f;
					}
				}
				arrays[Mesh::ARRAY_BONES] = bones;
				arrays[Mesh::ARRAY_WEIGHTS] = weights;
				Vector<int> all;
				all.resize(triangles.size());
				memcpy(all.ptrw(), triangles.ptr(), triangles.size() * sizeof(int));
				arrays[Mesh::ARRAY_INDEX] = all;
			}
		}
		for (int i = 0; i < arrays.size(); i++) {
			// Empty lists would count as given.
			if (arrays[i].is_array() && Variant(arrays[i]).call("size") == Variant(0)) {
				arrays[i] = Variant();
			}
		}
		fine->add_surface_from_arrays(p_mesh->surface_get_primitive_type(s), arrays, TypedArray<Array>(), Dictionary(), flags);
		fine->surface_set_material(s, p_mesh->surface_get_material(s));
	}
	return any ? fine : Ref<ArrayMesh>();
}

// What is drawn. The node keeps its own mesh.
void MathdotFlesh3D::_set_base(const MeshInstance3D *p_mesh, const Ref<Mesh> &p_drawn) {
	RS::get_singleton()->instance_set_base(p_mesh->get_instance(), p_drawn->get_rid());
	for (int s = 0; s < p_drawn->get_surface_count(); s++) {
		const Ref<Material> material = p_mesh->get_surface_override_material(s);
		if (material.is_valid()) {
			RS::get_singleton()->instance_set_surface_override_material(p_mesh->get_instance(), s, material->get_rid());
		}
	}
}

// Tells a mesh which points of the cage each of its points follows.
bool MathdotFlesh3D::_give_mesh(MeshInstance3D *p_mesh, const Skeleton3D *p_skeleton) {
	LocalVector<int> bind_bones;
	LocalVector<Transform3D> to_rest;
	get_binds(p_mesh, p_skeleton, front, bind_bones, to_rest);
	Ref<Mesh> mesh = p_mesh->get_mesh();
	if (bind_bones.is_empty()) {
		return false;
	}
	if ((has_muscles || !touch_body.points.is_empty()) && touch_skin_size > 0.0f && mesh->get_blend_shape_count() == 0) {
		// Dents can't be seen in skin whose triangles are as large as the dents.
		LocalVector<LocalVector<bool>> moves;
		moves.resize(mesh->get_surface_count());
		LocalVector<MathdotFleshBody::Follow> around;
		for (int s = 0; s < mesh->get_surface_count(); s++) {
			if (!(mesh->surface_get_format(s) & Mesh::ARRAY_FORMAT_BONES)) {
				continue;
			}
			const Array arrays = mesh->surface_get_arrays(s);
			const Vector<Vector3> at = arrays[Mesh::ARRAY_VERTEX];
			for (const Vector3 &one : at) {
				body.follow(to_rest[0].xform(one), around);
				bool any = false;
				for (const MathdotFleshBody::Follow &point : around) {
					const MathdotFleshBody::Point &of = body.points[point.point];
					any = any || of.hold < of.mass * FIRM * built_scale * built_scale;
				}
				moves[s].push_back(any);
			}
		}
		const Ref<ArrayMesh> fine = refine_mesh(mesh, moves, touch_skin_size / built_scale / MAX(to_rest[0].basis.get_uniform_scale(), 1e-9f));
		if (fine.is_valid()) {
			mesh = fine;
			fine_skins.push_back(fine);
			_set_base(p_mesh, fine);
		}
	}
	const Basis turn = to_rest[0].basis.orthonormalized();
	const float to_mesh = 1.0f / MAX(to_rest[0].basis.get_uniform_scale(), 1e-9f);
	const MathdotFleshBody &cage = _get_finest();
	bool any = false;
	LocalVector<MathdotFleshBody::Follow> follow;
	for (int s = 0; s < mesh->get_surface_count(); s++) {
		if (!(mesh->surface_get_format(s) & Mesh::ARRAY_FORMAT_BONES)) {
			continue;
		}
		const Array arrays = mesh->surface_get_arrays(s);
		const Vector<Vector3> at = arrays[Mesh::ARRAY_VERTEX];
		const Vector<int> bones = arrays[Mesh::ARRAY_BONES];
		const Vector<float> weights = arrays[Mesh::ARRAY_WEIGHTS];
		if (at.is_empty()) {
			continue;
		}
		const int each = bones.size() / at.size();
		LocalVector<uint32_t> starts;
		LocalVector<uint32_t> entries;
		LocalVector<uint32_t> muscle_starts;
		LocalVector<uint32_t> muscle_entries;
		LocalVector<MathdotFleshMuscles::Influence> influences;
		const Vector<Vector3> normals = arrays[Mesh::ARRAY_NORMAL];
		const float muscle_move = 0.064f / built_scale; // The largest that fits, for each whole that a muscle thickens by.
		const float muscle_slope = 4.0f;
		const float slope_scale = 1.0f / cage.cell_size;
		for (int i = 0; i < at.size(); i++) {
			starts.push_back(entries.size() / 2);
			muscle_starts.push_back(muscle_entries.size() / 3);
			Vector3 rest;
			float sum = 0.0f;
			for (int b = 0; b < each; b++) {
				const int bind = bones[i * each + b];
				if (bind < int(to_rest.size())) {
					rest += to_rest[bind].xform(at[i]) * weights[i * each + b];
					sum += weights[i * each + b];
				}
			}
			rest = sum > 0.0f ? rest / sum : at[i];
			if (has_muscles && i < normals.size()) {
				const auto pack = [](const Vector3 &p_way, float p_most) {
					uint32_t packed = 0;
					for (int k = 0; k < 3; k++) {
						packed |= uint32_t(CLAMP(int(Math::round((p_way[k] / p_most + 1.0f) * 511.0f)), 0, 1022)) << (k * 10);
					}
					return packed;
				};
				anatomy.give(rest, turn.xform(normals[i]).normalized(), influences);
				for (const MathdotFleshMuscles::Influence &one : influences) {
					muscle_entries.push_back(cage.points.size() + one.muscle);
					muscle_entries.push_back(pack(one.move, muscle_move));
					muscle_entries.push_back(pack(one.slope, muscle_slope));
				}
			}
			cage.follow(rest, follow);
			// Where bone holds all points around, there is nothing to add.
			bool moves = false;
			for (const MathdotFleshBody::Follow &one : follow) {
				moves = moves || one.point < cage.moving_points;
			}
			if (!moves) {
				continue;
			}
			for (const MathdotFleshBody::Follow &one : follow) {
				const uint32_t share = CLAMP(int(Math::round(one.share * 16383.0f)), 0, 16383);
				entries.push_back(one.point | share << 18);
				uint32_t packed = 0;
				for (int k = 0; k < 3; k++) {
					packed |= uint32_t(CLAMP(int(Math::round((one.slope[k] / slope_scale + 1.0f) * 511.0f)), 0, 1022)) << (k * 10);
				}
				entries.push_back(packed);
			}
		}
		starts.push_back(entries.size() / 2);
		muscle_starts.push_back(muscle_entries.size() / 3);
		if (entries.is_empty() && muscle_entries.is_empty()) {
			continue;
		}
		LocalVector<uint32_t> data;
		data.resize(16);
		memset(data.ptr(), 0, 64);
		float *numbers = reinterpret_cast<float *>(data.ptr());
		data[0] = at.size();
		numbers[1] = slope_scale;
		numbers[2] = to_mesh;
		data[3] = muscle_entries.is_empty() ? 0 : starts.size() + entries.size(); // Where the muscles start.
		numbers[11] = muscle_move;
		numbers[15] = muscle_slope;
		for (int row = 0; row < 3; row++) {
			for (int column = 0; column < 3; column++) {
				numbers[4 + row * 4 + column] = turn.rows[row][column];
			}
		}
		for (const uint32_t one : starts) {
			data.push_back(one);
		}
		for (const uint32_t one : entries) {
			data.push_back(one);
		}
		if (!muscle_entries.is_empty()) {
			for (const uint32_t one : muscle_starts) {
				data.push_back(one);
			}
			for (const uint32_t one : muscle_entries) {
				data.push_back(one);
			}
		}
		RS::get_singleton()->mesh_surface_set_flesh(mesh->get_rid(), s, as_bytes(data.ptr(), data.size()));
		any = true;
	}
	return any;
}

Vector<uint8_t> MathdotFlesh3D::_make_stiffness(const MathdotFleshBody &p_body, float &r_stiffest) const {
	LocalVector<float> stiffness;
	r_stiffest = 100.0f;
	for (const MathdotFleshBody::Cell &cell : p_body.cells) {
		float sum = 0.0f;
		for (int i = 0; i < MathdotFleshBody::PART_MAX; i++) {
			sum += cell.stiffness[i] / MAX(part_softness[i] * softness, 0.05f) * Math::lerp(1.0f, FAT_SOFTER, MAX(-_get_lean(i), 0.0f));
		}
		stiffness.push_back(sum);
		if (cell.loose && cell.full > 0.0f) {
			// Cells that are half empty are half as stiff, but half as heavy, too. So they vibrate as fast as full ones.
			r_stiffest = MAX(r_stiffest, sum / cell.full);
		}
	}
	return as_bytes(stiffness.ptr(), stiffness.size());
}

int MathdotFlesh3D::_get_steps(int p_cage, float p_frame, MathdotFleshSolver::Push &r_push) const {
	// The longest step that stays stable: sound must not cross half a cell, nor must friction inside turn a movement around.
	const float sound = r_push.cell_size / Math::sqrt(stiffest[p_cage] * (r_push.squeeze + 2.0f) / 1000.0f);
	const float thick = r_push.cell_size * r_push.cell_size / MAX(stiffest[p_cage] * r_push.lag / 1000.0f, 1e-9f);
	const float longest = 1.0f / (1.0f / (0.65f * sound) + 1.0f / (0.15f * thick));
	r_push.step_time = longest;
	if (restart) {
		r_push.step_time = longest / MAX(steps_scale, 1.0f);
		return 120; // Settles before it is seen.
	}
	const int steps = CLAMP(int(Math::ceil(p_frame / longest * steps_scale)), 2, int(MAX_STEPS * MAX(steps_scale, 1.0f)));
	r_push.step_time = MIN(p_frame / steps, longest);
	return steps;
}

float MathdotFlesh3D::_get_sight(const Skeleton3D *p_skeleton) const {
	if (!p_skeleton->is_visible_in_tree()) {
		return 0.0f;
	}
	const Camera3D *camera = get_viewport()->get_camera_3d();
	if (!camera) {
		return 1.0f;
	}
	const Vector3 middle = p_skeleton->get_global_transform().xform(front.xform_inv(body.points[body.points.size() / 2].at));
	const float radius = body.height * built_scale;
	const float distance = camera->get_global_position().distance_to(middle);
	if (distance > radius * 2.0f) {
		for (const Plane &plane : camera->get_frustum()) {
			if (plane.distance_to(middle) > radius * 1.5f) { // Its shadow might still be seen.
				return 0.0f;
			}
		}
	}
	return fade_end <= 0.0f ? 1.0f : 1.0f - CLAMP((distance - fade_begin) / MAX(fade_end - fade_begin, 0.001f), 0.0f, 1.0f);
}

void MathdotFlesh3D::_hide() {
	if (!shown) {
		return;
	}
	shown = false;
	for (const ObjectID id : meshes) {
		const MeshInstance3D *mesh = ObjectDB::get_instance<MeshInstance3D>(id);
		if (mesh) {
			RS::get_singleton()->instance_set_flesh_cage(mesh->get_instance(), RID());
		}
	}
}

void MathdotFlesh3D::_before_draw() {
	if (!is_inside_tree()) {
		return;
	}
	if (!active) {
		_hide();
		restart = true;
		waiting = 0.0;
		return;
	}
	if (!built) {
		if (!failed) {
			_build();
		}
		if (!built) {
			return;
		}
	}
	const uint64_t start = OS::get_singleton()->get_ticks_usec();
	const Skeleton3D *skeleton = ObjectDB::get_instance<Skeleton3D>(skeleton_id);
	if (!skeleton || !skeleton->is_inside_tree()) {
		_clear();
		return;
	}
	const float sight = _get_sight(skeleton) * strength;
	if (sight <= 0.0f) {
		_hide();
		restart = true;
		waiting = 0.0;
		return;
	}
	const double passed = waiting;
	waiting = 0.0;
	if (passed <= 0.0 && !restart) {
		return; // Paused. The last picture stays.
	}
	if (stiffness_dirty) {
		stiffness_dirty = false;
		RS::get_singleton()->call_on_render_thread(callable_mp(solver.ptr(), &MathdotFleshSolver::set_stiffness).bind(_make_stiffness(body, stiffest[0]), 0));
		if (!touch_body.points.is_empty()) {
			RS::get_singleton()->call_on_render_thread(callable_mp(solver.ptr(), &MathdotFleshSolver::set_stiffness).bind(_make_stiffness(touch_body, stiffest[1]), 1));
		}
	}

	const Transform3D to_world = skeleton->get_global_transform();
	// Counted from the skeleton, so that numbers stay small far from the middle of the world.
	const Vector3 shift = to_world.origin - origin;
	LocalVector<float> matrices;
	matrices.resize(pose.size() * 12);
	bool jumped = false;
	for (uint32_t i = 0; i < pose.size(); i++) {
		const Transform3D bone = Transform3D(to_world.basis, Vector3()) * pose[i];
		jumped = jumped || (bone.origin - (last_heads[i] - shift)).length() > teleport_distance;
		last_heads[i] = bone.origin;
		const Transform3D matrix = bone * rest_inverse[i];
		for (int row = 0; row < 3; row++) {
			for (int column = 0; column < 3; column++) {
				matrices[i * 12 + row * 4 + column] = matrix.basis.rows[row][column];
			}
			matrices[i * 12 + row * 4 + 3] = matrix.origin[row];
		}
	}
	origin = to_world.origin;

	// The shader displacements live in the skinning frame. Admit a plane
	// only while every affected influence co-moves rigidly with its
	// designated support. Latch refusal on a violation rather than switching
	// an interface on and off. The legacy solver retains local motion history.
	if (!glide_refused && !glide_bones.is_empty()) {
		const int first = glide_bones[0];
		const float *base = matrices.ptr() + first * 12;
		const Vector3 r0(base[0], base[1], base[2]), r1(base[4], base[5], base[6]), r2(base[8], base[9], base[10]);
		const float scale2 = built_scale * built_scale;
		const float tol = MAX(scale2 * 1e-4f, 1e-12f);
		bool valid = r0.is_finite() && r1.is_finite() && r2.is_finite() && Math::abs(r0.length_squared() - scale2) <= tol && Math::abs(r1.length_squared() - scale2) <= tol && Math::abs(r2.length_squared() - scale2) <= tol && Math::abs(r0.dot(r1)) <= tol && Math::abs(r0.dot(r2)) <= tol && Math::abs(r1.dot(r2)) <= tol && r0.dot(r1.cross(r2)) > 0.0f;
		for (const int bone : glide_bones) {
			const float *test = matrices.ptr() + bone * 12;
			for (int k = 0; k < 12; k++) {
				valid = valid && Math::is_finite(test[k]) && Math::abs(test[k] - base[k]) <= (k % 4 == 3 ? 1e-5f : MAX(built_scale * 1e-5f, 1e-8f));
			}
		}
		if (!valid) {
			glide_refused = true;
			glide_reason = "Planar support bone influences no longer share a rigid frame";
		}
	}

	LocalVector<float> muscle_numbers;
	if (has_muscles) {
		LocalVector<Transform3D> moves;
		for (uint32_t i = 0; i < pose.size(); i++) {
			moves.push_back(Transform3D(to_world.basis, to_world.origin) * pose[i] * rest_inverse[i]);
		}
		MathdotFleshMuscles::Settings settings;
		settings.amount = muscles;
		settings.effort = muscle_effort;
		settings.load[0] = load[0];
		settings.load[1] = load[1];
		settings.strength = muscle_strength;
		settings.automatic = muscles_automatic ? 1.0f : 0.0f;
		anatomy.update(moves, passed, settings, restart || jumped);
		for (const MathdotFleshMuscles::Muscle &muscle : anatomy.muscles) {
			muscle_numbers.push_back(muscle.thicker * MIN(sight, strength));
			muscle_numbers.push_back(muscle.firm * muscle_firmness * MUSCLE_HOLD * LEAN_TENSE);
			muscle_numbers.push_back(muscle.tension);
			muscle_numbers.push_back(0.0f);
		}
	}

	LocalVector<float> shapes;
	const auto add_shape = [&](const float(&p_shape)[MathdotFleshSolver::SHAPE_FLOATS]) {
		if (shapes.size() < MathdotFleshSolver::MAX_SHAPES * MathdotFleshSolver::SHAPE_FLOATS) {
			for (const float number : p_shape) {
				shapes.push_back(number);
			}
		}
	};
	if (touch_itself) {
		for (const MathdotFleshBody::Limb &limb : body.limbs) {
			const Transform3D bone = Transform3D(to_world.basis, Vector3()) * pose[limb.bone] * rest_inverse[limb.bone];
			const Vector3 a = bone.xform(limb.from);
			const Vector3 b = (Transform3D(to_world.basis, Vector3()) * pose[limb.bone_to] * rest_inverse[limb.bone_to]).xform(limb.to);
			add_shape({ float(a.x), float(a.y), float(a.z), limb.radius_from * built_scale, float(b.x), float(b.y), float(b.z), limb.radius_to * built_scale,
					float(limb.from.x), float(limb.from.y), float(limb.from.z), 0.0f, float(limb.to.x), float(limb.to.y), float(limb.to.z), body.bones[limb.bone].part == MathdotFleshBody::PART_FIRM ? 2.0f : 1.0f });
		}
	} else {
		// The first 32 places belong to the body.
		shapes.resize(body.limbs.size() * MathdotFleshSolver::SHAPE_FLOATS);
		for (float &number : shapes) {
			number = 0.0f;
		}
		for (uint32_t i = 0; i < body.limbs.size(); i++) {
			shapes[i * MathdotFleshSolver::SHAPE_FLOATS + 3] = -1000.0f;
			shapes[i * MathdotFleshSolver::SHAPE_FLOATS + 7] = -1000.0f;
		}
	}
	while (shapes.size() < 32 * MathdotFleshSolver::SHAPE_FLOATS && !colliders.is_empty()) {
		const float unused = -1000.0f; // The radius of a shape that touches nothing.
		add_shape({ 0, 0, 0, unused, 0, 0, 0, unused, 0, 0, 0, 0, 0, 0, 0, 0 });
	}
	for (int i = 0; i < colliders.size(); i++) {
		const CollisionShape3D *collider = Object::cast_to<CollisionShape3D>(get_node_or_null(colliders[i]));
		if (!collider || collider->is_disabled() || collider->get_shape().is_null()) {
			continue;
		}
		const Ref<Shape3D> shape = collider->get_shape();
		Transform3D at = collider->get_global_transform().orthonormalized();
		at.origin -= origin;
		const Ref<SphereShape3D> sphere = shape;
		const Ref<CapsuleShape3D> capsule = shape;
		const Ref<CylinderShape3D> cylinder = shape;
		const Ref<BoxShape3D> box = shape;
		const Ref<WorldBoundaryShape3D> plane = shape;
		if (sphere.is_valid() || capsule.is_valid() || cylinder.is_valid()) {
			float radius = 0.0f;
			float half = 0.0f;
			if (sphere.is_valid()) {
				radius = sphere->get_radius();
			} else if (capsule.is_valid()) {
				radius = capsule->get_radius();
				half = capsule->get_height() * 0.5f - radius;
			} else {
				radius = cylinder->get_radius();
				half = MAX(cylinder->get_height() * 0.5f - radius, 0.0f);
			}
			const Vector3 a = at.xform(Vector3(0, -half, 0));
			const Vector3 b = at.xform(Vector3(0, half, 0));
			add_shape({ float(a.x), float(a.y), float(a.z), radius, float(b.x), float(b.y), float(b.z), radius, 0, 0, 0, 0, 0, 0, 0, 0 });
		} else if (box.is_valid() || plane.is_valid()) {
			Vector3 size;
			if (box.is_valid()) {
				size = box->get_size() * 0.5f;
			} else {
				const Plane flat = plane->get_plane();
				at = at * Transform3D(Basis(Quaternion(Vector3(0, 1, 0), flat.normal.normalized())), flat.normal * flat.d);
			}
			const Transform3D in = at.affine_inverse();
			add_shape({ float(in.basis.rows[0].x), float(in.basis.rows[0].y), float(in.basis.rows[0].z), float(in.origin.x), float(in.basis.rows[1].x), float(in.basis.rows[1].y), float(in.basis.rows[1].z), float(in.origin.y),
					float(in.basis.rows[2].x), float(in.basis.rows[2].y), float(in.basis.rows[2].z), box.is_valid() ? 1.0f : 2.0f, float(size.x), float(size.y), float(size.z), float(in.origin.z) });
		}
	}

	MathdotFleshSolver::Push pushes[MathdotFleshSolver::CAGE_MAX];
	MathdotFleshSolver::Push &push = pushes[0];
	const float frame = MIN(float(passed > 0.0 ? passed : 1.0 / 60.0), LONGEST_FRAME);
	push.point_count = body.moving_points;
	push.cell_count = body.moving_cells;
	push.shape_count = shapes.size() / MathdotFleshSolver::SHAPE_FLOATS;
	push.flags = (restart ? 1 : 0) | (jumped ? 2 : 0) | (has_muscles ? 4 : 0) | ((!glide_refused && glide_selected[0] > 0) ? 8 : 0);
	push.cell_size = body.cell_size * built_scale;
	push.squeeze = SQUEEZE;
	push.lag = LAG * damping;
	push.scale = built_scale;
	push.strength = MIN(sight, strength);
	push.limit = limit;
	push.rub = friction;
	push.origin_shift[0] = shift.x;
	push.origin_shift[1] = shift.y;
	push.origin_shift[2] = shift.z;
	push.gravity[1] = -9.81f * gravity;
	push.rest_gravity[1] = -9.81f * gravity;
	push.frame_time = MAX(float(passed), 1e-4f);
	push.margin = TOUCH_MARGIN;
	push.flat_press = FLAT_PRESS;
	push.drag = restart ? 20.0f : 0.0f;
	pushes[1] = push;
	last_steps[0] = _get_steps(0, frame, push);
	last_steps[1] = 0;
	if (!touch_body.points.is_empty()) {
		pushes[1].point_count = touch_body.moving_points;
		pushes[1].cell_count = touch_body.moving_cells;
		pushes[1].squeeze = TOUCH_SQUEEZE;
		pushes[1].bend = TOUCH_BEND;
		pushes[1].keep = TOUCH_KEEP;
		pushes[1].keep_time = TOUCH_KEEP_TIME;
		pushes[1].flat_press = 0.0f; // Small cells follow a flat surface by themselves.
		pushes[1].cell_size = touch_body.cell_size * built_scale;
		last_steps[1] = _get_steps(1, frame, pushes[1]);
	}
	if (trace_readback && saving) {
		RS::get_singleton()->call_on_render_thread(callable_mp(solver.ptr(), &MathdotFleshSolver::trace_step).bind(as_bytes(pushes, 2), as_bytes(matrices.ptr(), matrices.size()), as_bytes(shapes.ptr(), shapes.size()), as_bytes(muscle_numbers.ptr(), muscle_numbers.size()), Vector2i(last_steps[0], last_steps[1]), saving, ++trace_sequence, trace_marker));
	} else {
		RS::get_singleton()->call_on_render_thread(callable_mp(solver.ptr(), &MathdotFleshSolver::step).bind(as_bytes(pushes, 2), as_bytes(matrices.ptr(), matrices.size()), as_bytes(shapes.ptr(), shapes.size()), as_bytes(muscle_numbers.ptr(), muscle_numbers.size()), Vector2i(last_steps[0], last_steps[1]), saving));
	}
	PackedInt64Array instances;
	for (const ObjectID id : meshes) {
		const MeshInstance3D *mesh = ObjectDB::get_instance<MeshInstance3D>(id);
		if (mesh) {
			instances.push_back(mesh->get_instance().get_id());
		}
	}
	RS::get_singleton()->call_on_render_thread(callable_mp(solver.ptr(), &MathdotFleshSolver::show).bind(instances));
	shown = true;
	restart = false;
	frame_usec = OS::get_singleton()->get_ticks_usec() - start;
}

void MathdotFlesh3D::_clear() {
	_hide();
	if (solver.is_valid()) {
		// Kept alive by the callable until it is done.
		RS::get_singleton()->call_on_render_thread(callable_mp(solver.ptr(), &MathdotFleshSolver::free_all));
		RS::get_singleton()->sync();
		solver.unref();
	}
	Skeleton3D *skeleton = ObjectDB::get_instance<Skeleton3D>(skeleton_id);
	const Callable take = callable_mp(this, &MathdotFlesh3D::_take_pose);
	if (skeleton && skeleton->is_connected("skeleton_updated", take)) {
		skeleton->disconnect("skeleton_updated", take);
	}
	if (!fine_skins.is_empty()) {
		for (const ObjectID id : meshes) {
			const MeshInstance3D *mesh = ObjectDB::get_instance<MeshInstance3D>(id);
			if (mesh && mesh->get_mesh().is_valid()) {
				_set_base(mesh, mesh->get_mesh());
			}
		}
		fine_skins.clear();
	}
	meshes.clear();
	for (int cage = 0; cage < MathdotFleshSolver::CAGE_MAX; cage++) {
		glide_grid_diagnostics[cage].clear();
	}
	glide_bones.clear();
	glide_indices.clear();
	glide_selected[0] = glide_selected[1] = 0;
	glide_refused = false;
	glide_reason = String();
	built = false;
	failed = false;
	restart = true;
}

void MathdotFlesh3D::_notification(int p_what) {
	if (Engine::get_singleton()->is_editor_hint()) {
		return;
	}
	switch (p_what) {
		case NOTIFICATION_ENTER_TREE: {
			set_process_internal(true);
			waiting = 0.0;
			RS::get_singleton()->connect("frame_pre_draw", callable_mp(this, &MathdotFlesh3D::_before_draw));
		} break;
		case NOTIFICATION_EXIT_TREE: {
			RS::get_singleton()->disconnect("frame_pre_draw", callable_mp(this, &MathdotFlesh3D::_before_draw));
			_clear();
		} break;
		case NOTIFICATION_INTERNAL_PROCESS: {
			waiting += get_process_delta_time();
		} break;
	}
}

void MathdotFlesh3D::set_skeleton(const NodePath &p_path) {
	skeleton_path = p_path;
	rebuild();
	update_configuration_warnings();
}

void MathdotFlesh3D::set_active(bool p_active) {
	active = p_active;
}

void MathdotFlesh3D::set_softness(float p_softness) {
	softness = CLAMP(p_softness, 0.05f, 5.0f);
	stiffness_dirty = true;
}

void MathdotFlesh3D::set_body_fat(float p_fat) {
	const float fat = p_fat < 0.0f ? -1.0f : MIN(p_fat, 1.0f);
	if (fat != body_fat) {
		body_fat = fat;
		rebuild();
	}
}

void MathdotFlesh3D::set_part_body_fat(int p_part, float p_fat) {
	ERR_FAIL_INDEX(p_part, MathdotFleshBody::PART_MAX);
	const float fat = p_fat < 0.0f ? -1.0f : MIN(p_fat, 1.0f);
	if (fat != part_body_fat[p_part]) {
		part_body_fat[p_part] = fat;
		rebuild();
	}
}

float MathdotFlesh3D::get_part_body_fat(int p_part) const {
	ERR_FAIL_INDEX_V(p_part, MathdotFleshBody::PART_MAX, -1.0f);
	return part_body_fat[p_part];
}

float MathdotFlesh3D::_get_lean(int p_part) const {
	const float fat = part_body_fat[p_part] >= 0.0f ? part_body_fat[p_part] : (body_fat >= 0.0f ? body_fat : guessed_fat);
	return 1.0f - 2.0f * fat;
}

void MathdotFlesh3D::set_glide(float p_glide) {
	ERR_FAIL_COND(!Math::is_finite(p_glide));
	const float value = CLAMP(p_glide, 0.0f, 1.0f);
	if (glide != value) {
		glide = value;
		rebuild();
	}
}

void MathdotFlesh3D::set_part_glide(int p_part, float p_glide) {
	ERR_FAIL_INDEX(p_part, MathdotFleshBody::PART_MAX);
	ERR_FAIL_COND(!Math::is_finite(p_glide));
	const float value = p_glide < 0.0f ? -1.0f : MIN(p_glide, 1.0f);
	if (part_glide[p_part] != value) {
		part_glide[p_part] = value;
		rebuild();
	}
}

float MathdotFlesh3D::get_part_glide(int p_part) const {
	ERR_FAIL_INDEX_V(p_part, MathdotFleshBody::PART_MAX, -1.0f);
	return part_glide[p_part];
}

float MathdotFlesh3D::_get_glide(int p_part) const {
	return p_part == MathdotFleshBody::PART_FIRM ? 0.0f : (part_glide[p_part] < 0.0f ? glide : part_glide[p_part]);
}

void MathdotFlesh3D::set_part_softness(int p_part, float p_softness) {
	ERR_FAIL_INDEX(p_part, MathdotFleshBody::PART_MAX);
	part_softness[p_part] = CLAMP(p_softness, 0.05f, 5.0f);
	stiffness_dirty = true;
}

float MathdotFlesh3D::get_part_softness(int p_part) const {
	ERR_FAIL_INDEX_V(p_part, MathdotFleshBody::PART_MAX, 1.0f);
	return part_softness[p_part];
}

void MathdotFlesh3D::set_cell_size(float p_size) {
	cell_size = MAX(p_size, 0.0f);
	rebuild();
}

void MathdotFlesh3D::set_touch_cell_size(float p_size) {
	touch_cell_size = MAX(p_size, 0.0f);
	rebuild();
}

void MathdotFlesh3D::set_muscles(float p_amount) {
	const bool other = (p_amount > 0.0f) != (muscles > 0.0f);
	muscles = CLAMP(p_amount, 0.0f, 4.0f);
	if (other) {
		rebuild();
	}
}

void MathdotFlesh3D::set_muscle_tension(const String &p_muscle, float p_tension) {
	const float tension = p_tension < 0.0f ? -1.0f : MIN(p_tension, 1.0f);
	const bool one_side = p_muscle.ends_with("_left") || p_muscle.ends_with("_right");
	const String name = one_side ? p_muscle.substr(0, p_muscle.rfind_char('_')) : p_muscle;
	ERR_FAIL_COND_MSG(!MathdotFleshMuscles::is_known(name), vformat("There is no muscle \"%s\".", p_muscle));
	if (!p_muscle.ends_with("_right")) {
		own_tensions[name + "_left"] = tension;
	}
	if (!p_muscle.ends_with("_left")) {
		own_tensions[name + "_right"] = tension;
	}
	_give_tensions();
}

void MathdotFlesh3D::_give_tensions() {
	for (MathdotFleshMuscles::Muscle &muscle : anatomy.muscles) {
		const float *own = own_tensions.getptr(muscle.name);
		muscle.own = own ? *own : -1.0f;
	}
}

Dictionary MathdotFlesh3D::get_muscle_ways() const {
	Dictionary ways;
	for (uint32_t i = 0; i < anatomy.muscles.size(); i++) {
		PackedVector3Array way;
		for (const Vector3 &at : anatomy.get_way(i)) {
			way.push_back(front.xform_inv(at));
		}
		ways[anatomy.muscles[i].name] = way;
	}
	return ways;
}

Dictionary MathdotFlesh3D::get_muscle_tensions() const {
	Dictionary tensions;
	for (const MathdotFleshMuscles::Muscle &muscle : anatomy.muscles) {
		tensions[muscle.name] = muscle.tension;
	}
	return tensions;
}

Dictionary MathdotFlesh3D::get_muscle_shapes() const {
	Dictionary shapes;
	for (const MathdotFleshMuscles::Muscle &muscle : anatomy.muscles) {
		shapes[muscle.name] = Vector2(muscle.length, muscle.thicker);
	}
	return shapes;
}

void MathdotFlesh3D::set_touch_skin_size(float p_size) {
	touch_skin_size = MAX(p_size, 0.0f);
	rebuild();
}

void MathdotFlesh3D::set_leave_out(const TypedArray<NodePath> &p_meshes) {
	leave_out = p_meshes;
	rebuild();
}

void MathdotFlesh3D::set_bone_parts(const Dictionary &p_parts) {
	bone_parts = p_parts;
	rebuild();
}

void MathdotFlesh3D::reset() {
	restart = true;
}

void MathdotFlesh3D::rebuild() {
	if (built || failed) {
		_clear();
	}
}

Dictionary MathdotFlesh3D::get_info() const {
	Dictionary info;
	info["ready"] = built;
	info["points"] = body.points.size();
	info["cells"] = body.cells.size();
	info["cell_size"] = body.cell_size * built_scale;
	info["moving_cells"] = body.moving_cells;
	info["steps"] = last_steps[0];
	if (!touch_body.points.is_empty()) {
		info["touch_cells"] = touch_body.cells.size();
		info["touch_steps"] = last_steps[1];
		info["touch_cells_awake"] = solver.is_valid() ? solver->get_awake().y : 0; // Known only while saving.
	}
	info["build_msec"] = build_usec / 1000.0;
	info["frame_msec"] = frame_usec / 1000.0;
	info["body_fat"] = body_fat >= 0.0f ? body_fat : guessed_fat;
	info["shown"] = shown;
	bool wants_glide = false;
	for (int part = 0; part < MathdotFleshBody::PART_MAX; part++) {
		wants_glide = wants_glide || _get_glide(part) > 0.0f;
	}
	if (wants_glide) {
		info["glide_configured"] = !glide_refused && glide_selected[0] > 0;
		info["glide_dispatched_steps"] = solver.is_valid() ? solver->get_glide_dispatches() : 0; // Submission count while saving; not a GPU completion timestamp.
		info["glide_body_points"] = glide_selected[0];
		info["glide_touch_points"] = glide_selected[1];
		info["glide_refused"] = glide_refused;
		info["glide_reason"] = glide_reason;
		// Deep copies keep callers from mutating retained build diagnostics.
		info["glide_body_grid"] = glide_grid_diagnostics[MathdotFleshSolver::CAGE_BODY].duplicate(true);
		if (!touch_body.points.is_empty()) {
			info["glide_touch_grid"] = glide_grid_diagnostics[MathdotFleshSolver::CAGE_TOUCH].duplicate(true);
		}
	}
	Array limbs;
	for (const MathdotFleshBody::Limb &limb : body.limbs) {
		Dictionary one;
		one["bone"] = body.bones[limb.bone].name;
		one["bone_to"] = body.bones[limb.bone_to].name;
		one["from"] = limb.from;
		one["to"] = limb.to;
		one["radius_from"] = limb.radius_from;
		one["radius_to"] = limb.radius_to;
		limbs.push_back(one);
	}
	info["limbs"] = limbs;
	return info;
}

PackedVector3Array MathdotFlesh3D::get_saved_moves() const {
	PackedVector3Array moves;
	if (solver.is_valid()) {
		const Vector<float> saved = solver->get_saved();
		moves.resize(MIN(saved.size() / 4, int(_get_finest().points.size())));
		Vector3 *to = moves.ptrw();
		for (int i = 0; i < moves.size(); i++) {
			to[i] = front.xform_inv(Vector3(saved[i * 4], saved[i * 4 + 1], saved[i * 4 + 2]));
		}
	}
	return moves;
}

PackedVector3Array MathdotFlesh3D::get_cage_points() const {
	PackedVector3Array points;
	for (const MathdotFleshBody::Point &point : _get_finest().points) {
		points.push_back(front.xform_inv(point.at));
	}
	return points;
}

PackedStringArray MathdotFlesh3D::get_configuration_warnings() const {
	PackedStringArray warnings = Node::get_configuration_warnings();
	if (is_inside_tree() && !_get_skeleton()) {
		warnings.push_back(RTR("Put this node under a Skeleton3D, or set the path to one."));
	}
	return warnings;
}

void MathdotFlesh3D::_bind_methods() {
#define BIND_PROPERTY(m_type, m_name, m_hint, m_hint_text) \
	ClassDB::bind_method(D_METHOD("set_" #m_name, #m_name), &MathdotFlesh3D::set_##m_name); \
	ClassDB::bind_method(D_METHOD("get_" #m_name), &MathdotFlesh3D::get_##m_name); \
	ADD_PROPERTY(PropertyInfo(m_type, #m_name, m_hint, m_hint_text), "set_" #m_name, "get_" #m_name);

	ClassDB::bind_method(D_METHOD("set_active", "active"), &MathdotFlesh3D::set_active);
	ClassDB::bind_method(D_METHOD("is_active"), &MathdotFlesh3D::is_active);
	ADD_PROPERTY(PropertyInfo(Variant::BOOL, "active"), "set_active", "is_active");
	BIND_PROPERTY(Variant::NODE_PATH, skeleton, PROPERTY_HINT_NODE_PATH_VALID_TYPES, "Skeleton3D");
	BIND_PROPERTY(Variant::FLOAT, softness, PROPERTY_HINT_RANGE, "0.05,5,0.01,exp");
	BIND_PROPERTY(Variant::FLOAT, body_fat, PROPERTY_HINT_RANGE, "-1,1,0.01");
	BIND_PROPERTY(Variant::FLOAT, glide, PROPERTY_HINT_RANGE, "0,1,0.01");
	BIND_PROPERTY(Variant::FLOAT, damping, PROPERTY_HINT_RANGE, "0,3,0.01");
	BIND_PROPERTY(Variant::FLOAT, gravity, PROPERTY_HINT_RANGE, "0,2,0.01,or_greater");
	BIND_PROPERTY(Variant::FLOAT, strength, PROPERTY_HINT_RANGE, "0,3,0.01");
	BIND_PROPERTY(Variant::FLOAT, friction, PROPERTY_HINT_RANGE, "0,1,0.01");
	BIND_PROPERTY(Variant::FLOAT, limit, PROPERTY_HINT_RANGE, "0,0.3,0.001,suffix:m");

	ClassDB::bind_method(D_METHOD("set_part_softness", "part", "softness"), &MathdotFlesh3D::set_part_softness);
	ClassDB::bind_method(D_METHOD("get_part_softness", "part"), &MathdotFlesh3D::get_part_softness);
	ADD_GROUP("Softness of Parts", "softness_");
	const Pair<const char *, int> parts[] = { { "head", MathdotFleshBody::PART_HEAD }, { "neck", MathdotFleshBody::PART_NECK }, { "shoulders", MathdotFleshBody::PART_SHOULDER }, { "chest", MathdotFleshBody::PART_CHEST },
		{ "ribs", MathdotFleshBody::PART_RIBS }, { "belly", MathdotFleshBody::PART_BELLY }, { "hips", MathdotFleshBody::PART_HIPS }, { "upper_arms", MathdotFleshBody::PART_UPPER_ARM },
		{ "forearms", MathdotFleshBody::PART_FOREARM }, { "thighs", MathdotFleshBody::PART_THIGH }, { "calves", MathdotFleshBody::PART_CALF } };
	for (const Pair<const char *, int> &part : parts) {
		ADD_PROPERTYI(PropertyInfo(Variant::FLOAT, String("softness_") + part.first, PROPERTY_HINT_RANGE, "0.05,5,0.01,exp"), "set_part_softness", "get_part_softness", part.second);
	}

	ClassDB::bind_method(D_METHOD("set_part_body_fat", "part", "fat"), &MathdotFlesh3D::set_part_body_fat);
	ClassDB::bind_method(D_METHOD("get_part_body_fat", "part"), &MathdotFlesh3D::get_part_body_fat);
	ADD_GROUP("Body Fat of Parts", "body_fat_");
	for (const Pair<const char *, int> &part : parts) {
		ADD_PROPERTYI(PropertyInfo(Variant::FLOAT, String("body_fat_") + part.first, PROPERTY_HINT_RANGE, "-1,1,0.01"), "set_part_body_fat", "get_part_body_fat", part.second);
	}

	ClassDB::bind_method(D_METHOD("set_part_glide", "part", "glide"), &MathdotFlesh3D::set_part_glide);
	ClassDB::bind_method(D_METHOD("get_part_glide", "part"), &MathdotFlesh3D::get_part_glide);
	ADD_GROUP("Glide of Parts", "glide_");
	for (const Pair<const char *, int> &part : parts) {
		ADD_PROPERTYI(PropertyInfo(Variant::FLOAT, String("glide_") + part.first, PROPERTY_HINT_RANGE, "-1,1,0.01"), "set_part_glide", "get_part_glide", part.second);
	}

	ADD_GROUP("Touch", "");
	ClassDB::bind_method(D_METHOD("set_touch_itself", "touch"), &MathdotFlesh3D::set_touch_itself);
	ClassDB::bind_method(D_METHOD("is_touching_itself"), &MathdotFlesh3D::is_touching_itself);
	ADD_PROPERTY(PropertyInfo(Variant::BOOL, "touch_itself"), "set_touch_itself", "is_touching_itself");
	BIND_PROPERTY(Variant::ARRAY, colliders, PROPERTY_HINT_TYPE_STRING, vformat("%d/%d:%s", Variant::NODE_PATH, PROPERTY_HINT_NODE_PATH_VALID_TYPES, "CollisionShape3D"));

	ADD_GROUP("Muscles", "");
	BIND_PROPERTY(Variant::FLOAT, muscles, PROPERTY_HINT_RANGE, "0,2,0.01,or_greater");
	BIND_PROPERTY(Variant::FLOAT, muscle_firmness, PROPERTY_HINT_RANGE, "0,4,0.01");
	BIND_PROPERTY(Variant::FLOAT, muscle_effort, PROPERTY_HINT_RANGE, "0,1,0.01");
	BIND_PROPERTY(Variant::FLOAT, muscle_strength, PROPERTY_HINT_RANGE, "0.1,10,0.01,exp");
	ClassDB::bind_method(D_METHOD("set_muscles_automatic", "automatic"), &MathdotFlesh3D::set_muscles_automatic);
	ClassDB::bind_method(D_METHOD("are_muscles_automatic"), &MathdotFlesh3D::are_muscles_automatic);
	ADD_PROPERTY(PropertyInfo(Variant::BOOL, "muscles_automatic"), "set_muscles_automatic", "are_muscles_automatic");
	BIND_PROPERTY(Variant::FLOAT, load_left, PROPERTY_HINT_RANGE, "0,50,0.1,or_greater,suffix:kg");
	BIND_PROPERTY(Variant::FLOAT, load_right, PROPERTY_HINT_RANGE, "0,50,0.1,or_greater,suffix:kg");
	ClassDB::bind_method(D_METHOD("set_muscle_tension", "muscle", "tension"), &MathdotFlesh3D::set_muscle_tension);
	ClassDB::bind_method(D_METHOD("get_muscle_tensions"), &MathdotFlesh3D::get_muscle_tensions);
	ClassDB::bind_method(D_METHOD("get_muscle_shapes"), &MathdotFlesh3D::get_muscle_shapes);
	ClassDB::bind_method(D_METHOD("get_muscle_ways"), &MathdotFlesh3D::get_muscle_ways);

	ADD_GROUP("Cage", "");
	BIND_PROPERTY(Variant::FLOAT, cell_size, PROPERTY_HINT_RANGE, "0,0.1,0.001,suffix:m");
	BIND_PROPERTY(Variant::FLOAT, touch_cell_size, PROPERTY_HINT_RANGE, "0,0.1,0.001,suffix:m");
	BIND_PROPERTY(Variant::FLOAT, touch_skin_size, PROPERTY_HINT_RANGE, "0,0.1,0.001,suffix:m");
	BIND_PROPERTY(Variant::FLOAT, steps_scale, PROPERTY_HINT_RANGE, "0.5,8,0.1");
	BIND_PROPERTY(Variant::ARRAY, leave_out, PROPERTY_HINT_TYPE_STRING, vformat("%d/%d:%s", Variant::NODE_PATH, PROPERTY_HINT_NODE_PATH_VALID_TYPES, "MeshInstance3D"));
	BIND_PROPERTY(Variant::DICTIONARY, bone_parts, PROPERTY_HINT_NONE, "");

	ADD_GROUP("Distance", "");
	BIND_PROPERTY(Variant::FLOAT, fade_begin, PROPERTY_HINT_RANGE, "0,100,0.1,or_greater,suffix:m");
	BIND_PROPERTY(Variant::FLOAT, fade_end, PROPERTY_HINT_RANGE, "0,100,0.1,or_greater,suffix:m");
	BIND_PROPERTY(Variant::FLOAT, teleport_distance, PROPERTY_HINT_RANGE, "0,10,0.01,or_greater,suffix:m");
#undef BIND_PROPERTY

	ClassDB::bind_method(D_METHOD("reset"), &MathdotFlesh3D::reset);
	ClassDB::bind_method(D_METHOD("rebuild"), &MathdotFlesh3D::rebuild);
	ClassDB::bind_method(D_METHOD("get_info"), &MathdotFlesh3D::get_info);
	ClassDB::bind_method(D_METHOD("get_glide_selected_points"), &MathdotFlesh3D::get_glide_selected_points);
	ClassDB::bind_method(D_METHOD("set_saving", "saving"), &MathdotFlesh3D::set_saving);
	ClassDB::bind_method(D_METHOD("is_saving"), &MathdotFlesh3D::is_saving);
	ClassDB::bind_method(D_METHOD("get_saved_moves"), &MathdotFlesh3D::get_saved_moves);
	ClassDB::bind_method(D_METHOD("set_trace_readback", "enabled"), &MathdotFlesh3D::set_trace_readback);
	ClassDB::bind_method(D_METHOD("set_trace_marker", "marker"), &MathdotFlesh3D::set_trace_marker);
	ClassDB::bind_method(D_METHOD("drain_trace_readback"), &MathdotFlesh3D::drain_trace_readback);
	ClassDB::bind_method(D_METHOD("get_cage_points"), &MathdotFlesh3D::get_cage_points);
}

MathdotFlesh3D::MathdotFlesh3D() {
	for (float &one : part_softness) {
		one = 1.0f;
	}
	for (float &one : part_body_fat) {
		one = -1.0f;
	}
	for (float &one : part_glide) {
		one = -1.0f;
	}
}

MathdotFlesh3D::~MathdotFlesh3D() {
	if (solver.is_valid()) {
		_clear();
	}
}
