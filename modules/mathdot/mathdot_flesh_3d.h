/**************************************************************************/
/*  mathdot_flesh_3d.h                                                    */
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

#include "mathdot_flesh_body.h"
#include "mathdot_flesh_muscles.h"

#include "scene/3d/node_3d.h"
#include "scene/resources/mesh.h"
#include "servers/rendering/rendering_device.h"

class CollisionShape3D;
class MeshInstance3D;
class Skeleton3D;

// The part of a figure's flesh that lives on the graphics card. Used on the rendering thread only.
class MathdotFleshSolver : public RefCounted {
	GDCLASS(MathdotFleshSolver, RefCounted);

public:
	struct Push {
		uint32_t point_count = 0;
		uint32_t cell_count = 0;
		uint32_t shape_count = 0;
		uint32_t flags = 0;
		float origin_shift[3] = {};
		float frame_time = 0.0f;
		float step_time = 0.0f;
		float squeeze = 0.0f;
		float lag = 0.0f;
		float cell_size = 0.0f;
		float gravity[3] = {};
		float scale = 1.0f;
		float rest_gravity[3] = {};
		float strength = 1.0f;
		float limit = 0.0f;
		float drag = 0.0f;
		float rub = 0.0f;
		float margin = 0.0f;
		float bend = 1.0f;
		float keep = 0.0f;
		float keep_time = 1.0f;
		float flat_press = 0.0f;
	};
	static_assert(sizeof(Push) == 112);

	struct Setup {
		Vector<uint8_t> points;
		Vector<uint8_t> point_cells;
		Vector<uint8_t> cell_points;
		Vector<uint8_t> stiffness;
		Vector<uint8_t> point_muscles; // Empty without muscles.
		Vector<uint8_t> links; // How the points of the second cage go along with the first one.
		uint32_t bone_count = 0;
		Vector<uint8_t> glide_interface; // Optional neutral planar interface: normal + reducible structural hold.
		Vector<int> glide_bones;
		PackedInt32Array glide_indices;
		uint32_t glide_count = 0;
		uint32_t glide_selected = 0;
		uint32_t glide_recipe_mask = 0;

	};

	// The first cage fills the body. The second one, of finer cells, works only where something touches.
	enum { CAGE_BODY,
		CAGE_TOUCH,
		CAGE_MAX };

	enum { MAX_SHAPES = 96,
		SHAPE_FLOATS = 16 };

private:
	enum { PIPE_PREPARE,
		PIPE_CELLS,
		PIPE_POINTS,
		PIPE_SHOW,
		PIPE_PREPARE_PATCH,
		PIPE_GATHER_PATCH,
		PIPE_CELLS_PATCH,
		PIPE_POINTS_PATCH,
		PIPE_SHOW_PATCH,
		PIPE_POINTS_GLIDE,
		PIPE_POINTS_PATCH_GLIDE,
		PIPE_MAX };
	enum { BUFFER_POINTS,
		BUFFER_POINT_CELLS,
		BUFFER_CELL_POINTS,
		BUFFER_STIFFNESS,
		BUFFER_BONES,
		BUFFER_SHAPES,
		BUFFER_MOTIONS,
		BUFFER_FORCES,
		BUFFER_SHOWN,
		BUFFER_PULLS,
		BUFFER_WALLS,
		BUFFER_LASTS,
		BUFFER_LINKS,
		BUFFER_GUIDE_MOTIONS, // Belongs to the first cage.
		BUFFER_GUIDES,
		BUFFER_AWAKE,
		BUFFER_BLOCKS,
		BUFFER_COUNTS,
		BUFFER_TURN, // Shared by all figures.
		BUFFER_PRESSURES,
		BUFFER_POINT_MUSCLES,
		BUFFER_MUSCLES,
		BUFFER_GLIDE_INTERFACE,
		BUFFER_MAX };

	// Shared by all figures.
	static inline RID shaders[PIPE_MAX];
	static inline RID pipelines[PIPE_MAX];
	static inline RID turn;
	static inline int users = 0;

	struct Cage {
		RID buffers[BUFFER_MAX];
		uint32_t points = 0;
		uint32_t glide_count = 0;
		bool ready = false;
	};
	Cage cages[CAGE_MAX];
	RID sets[PIPE_MAX];
	LocalVector<RID> shown_on;
	Mutex saved_mutex;
	Vector<float> saved;
	uint32_t saved_awake[2] = {};
	uint64_t saved_glide_dispatches = 0;
	bool joined = false; // Counted in users.

	bool _create_cage(int p_cage);
	RID _get_shown() const;
	void _saved(const Vector<uint8_t> &p_data);
	void _saved_counts(const Vector<uint8_t> &p_data);

	// Opt-in measurement only. One immutable generation per solver object.
	int64_t trace_generation = 0;
	int64_t trace_active_sequence = 0;
	int64_t trace_active_marker = 0;
	int64_t trace_arrival = 0;
	int64_t trace_executed = 0;
	int64_t trace_submitted = 0;
	int64_t trace_completed = 0;
	int64_t trace_failed = 0;
	int64_t trace_not_ready = 0;
	int64_t trace_sequence_faults = 0;
	int64_t trace_capacity_faults = 0;
	int64_t trace_rd_errors = 0;
	int64_t trace_unknown_callbacks = 0;
	int64_t trace_size_faults = 0;
	int64_t trace_setup_faults = 0;
	int64_t trace_last_sequence = 0;
	int64_t trace_last_callback = 0;
	int64_t trace_out_of_order = 0;
	int64_t trace_buffered_bytes = 0;
	int64_t trace_stiffness_revision[CAGE_MAX] = {};
	Dictionary trace_pending;
	Array trace_queue;
	Array trace_setup;
	Vector<uint8_t> trace_current_stiffness[CAGE_MAX];

	void _trace_saved(const Vector<uint8_t> &p_data, int64_t p_sequence, const Ref<RefCounted> &p_keep_alive);
	void _trace_enqueue_readback(RenderingDevice *p_rd, const Vector<uint8_t> &p_push, const Vector<uint8_t> &p_bones, const Vector<uint8_t> &p_shapes, const Vector<uint8_t> &p_muscles, const Vector2i &p_steps);


public:
	void create(const Ref<RefCounted> &p_setup);
	void set_stiffness(const Vector<uint8_t> &p_stiffness, int p_cage);
	// p_push holds one Push for each cage.
	// p_muscles holds four numbers for each: how much thicker, how firm, and two that are free.
	void step(const Vector<uint8_t> &p_push, const Vector<uint8_t> &p_bones, const Vector<uint8_t> &p_shapes, const Vector<uint8_t> &p_muscles, const Vector2i &p_steps, bool p_save);
	void show(const PackedInt64Array &p_instances);
	void free_all();
	Vector<float> get_saved();
	Vector2i get_awake();
	uint64_t get_glide_dispatches();

	Setup setups[CAGE_MAX];

	void configure_trace(int64_t p_generation) { trace_generation = p_generation; }
	void trace_step(const Vector<uint8_t> &p_push, const Vector<uint8_t> &p_bones, const Vector<uint8_t> &p_shapes, const Vector<uint8_t> &p_muscles, const Vector2i &p_steps, bool p_save, int64_t p_sequence, int64_t p_marker);
	Dictionary drain_trace();

};

class MathdotFlesh3D : public Node {
	GDCLASS(MathdotFlesh3D, Node);

	NodePath skeleton_path = NodePath("..");
	bool active = true;
	float softness = 1.7f;
	float part_softness[MathdotFleshBody::PART_MAX];
	float body_fat = -1.0f; // Negative: guessed.
	float part_body_fat[MathdotFleshBody::PART_MAX]; // Negative: like the whole body.
	float guessed_fat = 0.5f;
	float glide = 0.0f;
	float part_glide[MathdotFleshBody::PART_MAX];
	Vector<int> glide_bones;
	uint32_t glide_selected[MathdotFleshSolver::CAGE_MAX] = {};
	PackedInt32Array glide_indices;
	bool glide_refused = false;
	String glide_reason;
	Dictionary glide_grid_diagnostics[MathdotFleshSolver::CAGE_MAX]; // CPU build observations only.
	float _get_glide(int p_part) const;
	float _get_lean(int p_part) const; // 1 is lean, 0 average, -1 heavy.
	float damping = 1.0f;
	float gravity = 1.0f;
	float strength = 1.0f;
	float friction = 0.3f;
	float limit = 0.12f;
	float cell_size = 0.0f;
	float touch_cell_size = 0.0f;
	float touch_skin_size = 0.005f;
	bool touch_itself = true;
	float steps_scale = 1.0f;
	float fade_begin = 8.0f;
	float fade_end = 12.0f;
	float teleport_distance = 1.0f;
	float muscles = 0.0f;
	float muscle_firmness = 1.0f;
	float muscle_effort = 0.0f;
	float muscle_strength = 1.0f;
	bool muscles_automatic = true;
	float load[2] = {};
	TypedArray<NodePath> colliders;
	TypedArray<NodePath> leave_out;
	Dictionary bone_parts;

	MathdotFleshBody body;
	MathdotFleshBody touch_body; // Empty without fine cells.
	HashMap<String, float> own_tensions; // Set from outside.
	void _give_tensions();
	MathdotFleshMuscles anatomy;
	bool has_muscles = false; // Built with them.
	Ref<MathdotFleshSolver> solver;
	ObjectID skeleton_id;
	LocalVector<ObjectID> meshes;
	LocalVector<Ref<Mesh>> fine_skins; // Drawn instead of the figure's own.
	LocalVector<Transform3D> pose; // Bones after all modifiers, in the space of the skeleton.
	Basis front; // Turns the figure at rest so that it looks along positive Z. Flesh is counted in that space.
	LocalVector<Transform3D> rest_inverse; // From there to each bone.
	LocalVector<Vector3> last_heads;
	Vector3 origin;
	float built_scale = 1.0f;
	float stiffest[MathdotFleshSolver::CAGE_MAX] = {};
	double waiting = 0.0;
	bool built = false;
	bool failed = false;
	bool stiffness_dirty = false;
	bool restart = true;
	bool shown = false;
	bool saving = false;

	bool trace_readback = false;
	int64_t trace_generation = 0;
	int64_t trace_sequence = 0;
	int64_t trace_marker = -1;

	int build_usec = 0;
	int last_steps[MathdotFleshSolver::CAGE_MAX] = {};
	uint64_t frame_usec = 0;

	Skeleton3D *_get_skeleton() const;
	void _take_pose();
	void _build();
	void _clear();
	void _hide();
	const MathdotFleshBody &_get_finest() const { return touch_body.points.is_empty() ? body : touch_body; }
	void _fill_setup(const MathdotFleshBody &p_body, float p_scale, MathdotFleshSolver::Setup &r_setup, Dictionary &r_grid_diagnostics) const;
	Vector<uint8_t> _make_stiffness(const MathdotFleshBody &p_body, float &r_stiffest) const;
	int _get_steps(int p_cage, float p_frame, MathdotFleshSolver::Push &r_push) const;
	static void _set_base(const MeshInstance3D *p_mesh, const Ref<Mesh> &p_drawn);
	bool _give_mesh(MeshInstance3D *p_mesh, const Skeleton3D *p_skeleton);
	void _find_meshes(Node *p_node, const Skeleton3D *p_skeleton, LocalVector<MeshInstance3D *> &r_meshes) const;
	float _get_sight(const Skeleton3D *p_skeleton) const;
	void _before_draw();

protected:
	static void _bind_methods();
	void _notification(int p_what);

public:
	void set_skeleton(const NodePath &p_path);
	NodePath get_skeleton() const { return skeleton_path; }
	void set_active(bool p_active);
	bool is_active() const { return active; }
	void set_softness(float p_softness);
	float get_softness() const { return softness; }
	void set_body_fat(float p_fat);
	float get_body_fat() const { return body_fat; }
	void set_part_body_fat(int p_part, float p_fat);
	float get_part_body_fat(int p_part) const;
	void set_glide(float p_glide);
	float get_glide() const { return glide; }
	void set_part_glide(int p_part, float p_glide);
	float get_part_glide(int p_part) const;
	void set_part_softness(int p_part, float p_softness);
	float get_part_softness(int p_part) const;
	void set_damping(float p_damping) { damping = CLAMP(p_damping, 0.0f, 3.0f); }
	float get_damping() const { return damping; }
	void set_gravity(float p_gravity) { gravity = p_gravity; }
	float get_gravity() const { return gravity; }
	void set_strength(float p_strength) { strength = CLAMP(p_strength, 0.0f, 3.0f); }
	float get_strength() const { return strength; }
	void set_friction(float p_friction) { friction = CLAMP(p_friction, 0.0f, 1.0f); }
	float get_friction() const { return friction; }
	void set_limit(float p_limit) { limit = MAX(p_limit, 0.0f); }
	float get_limit() const { return limit; }
	void set_cell_size(float p_size);
	float get_cell_size() const { return cell_size; }
	void set_touch_cell_size(float p_size);
	float get_touch_cell_size() const { return touch_cell_size; }
	// The same mesh with shorter edges, where the skin can move. At rest it looks the same. Null if no edge is longer.
	// p_moves tells for each point of a surface whether flesh moves it.
	static Ref<ArrayMesh> refine_mesh(const Ref<Mesh> &p_mesh, const LocalVector<LocalVector<bool>> &p_moves, float p_longest);

	void set_touch_skin_size(float p_size);
	float get_touch_skin_size() const { return touch_skin_size; }
	void set_steps_scale(float p_scale) { steps_scale = CLAMP(p_scale, 0.5f, 8.0f); }
	float get_steps_scale() const { return steps_scale; }
	void set_touch_itself(bool p_touch) { touch_itself = p_touch; }
	bool is_touching_itself() const { return touch_itself; }
	void set_fade_begin(float p_distance) { fade_begin = MAX(p_distance, 0.0f); }
	float get_fade_begin() const { return fade_begin; }
	void set_fade_end(float p_distance) { fade_end = MAX(p_distance, 0.0f); }
	float get_fade_end() const { return fade_end; }
	void set_teleport_distance(float p_distance) { teleport_distance = MAX(p_distance, 0.0f); }
	float get_teleport_distance() const { return teleport_distance; }
	void set_colliders(const TypedArray<NodePath> &p_colliders) { colliders = p_colliders; }
	TypedArray<NodePath> get_colliders() const { return colliders; }
	void set_leave_out(const TypedArray<NodePath> &p_meshes);
	TypedArray<NodePath> get_leave_out() const { return leave_out; }
	void set_bone_parts(const Dictionary &p_parts);
	Dictionary get_bone_parts() const { return bone_parts; }

	void set_muscles(float p_amount);
	float get_muscles() const { return muscles; }
	void set_muscle_firmness(float p_firmness) { muscle_firmness = CLAMP(p_firmness, 0.0f, 4.0f); }
	float get_muscle_firmness() const { return muscle_firmness; }
	void set_muscle_effort(float p_effort) { muscle_effort = CLAMP(p_effort, 0.0f, 1.0f); }
	float get_muscle_effort() const { return muscle_effort; }
	void set_muscle_strength(float p_strength) { muscle_strength = CLAMP(p_strength, 0.1f, 10.0f); }
	float get_muscle_strength() const { return muscle_strength; }
	void set_muscles_automatic(bool p_automatic) { muscles_automatic = p_automatic; }
	bool are_muscles_automatic() const { return muscles_automatic; }
	void set_load_left(float p_kilograms) { load[0] = MAX(p_kilograms, 0.0f); }
	float get_load_left() const { return load[0]; }
	void set_load_right(float p_kilograms) { load[1] = MAX(p_kilograms, 0.0f); }
	float get_load_right() const { return load[1]; }
	// Without "_left" or "_right", both sides. Negative: works by itself again.
	void set_muscle_tension(const String &p_muscle, float p_tension);
	Dictionary get_muscle_tensions() const;
	Dictionary get_muscle_shapes() const;
	Dictionary get_muscle_ways() const;

	void reset();
	void rebuild();
	Dictionary get_info() const;
	PackedInt32Array get_glide_selected_points() const { return glide_indices; }
	void set_saving(bool p_saving) { saving = p_saving; }
	bool is_saving() const { return saving; }
	PackedVector3Array get_saved_moves() const;

	// Test-only API; enable before build. No additional GPU copies are submitted.
	void set_trace_readback(bool p_enable) { ERR_FAIL_COND(built); trace_readback = p_enable; }
	void set_trace_marker(int64_t p_marker) { trace_marker = p_marker; }
	Dictionary drain_trace_readback();

	PackedVector3Array get_cage_points() const;

	PackedStringArray get_configuration_warnings() const override;

	MathdotFlesh3D();
	~MathdotFlesh3D();
};
