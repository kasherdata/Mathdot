/**************************************************************************/
/*  mathdot_cloth_3d.h                                                    */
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

#include "core/object/worker_thread_pool.h"
#include "scene/3d/mathdot_cloth_solver.h"
#include "scene/3d/skeleton_3d.h"
#include "scene/3d/skeleton_modifier_3d.h"
#include "scene/resources/mesh.h"
#include "scene/resources/texture.h"

class MeshInstance3D;

// Lets a part of a skinned mesh move as cloth, for example a cape or the skirt
// of a robe. The rest of the mesh, or the bones, hold it.
class MathdotCloth3D : public SkeletonModifier3D {
	GDCLASS(MathdotCloth3D, SkeletonModifier3D);

public:
	enum LooseFrom {
		LOOSE_FROM_VERTEX_COLOR,
		LOOSE_FROM_TEXTURE,
		LOOSE_FROM_BONES,
		LOOSE_FROM_HEIGHT,
	};

private:
	NodePath mesh_instance_path;
	int surface = -1;

	LooseFrom loose_from = LOOSE_FROM_VERTEX_COLOR;
	Ref<Texture2D> loose_texture;
	PackedStringArray loose_bones;
	float loose_height = 1.0f;
	float loose_fade = 0.3f;
	float reach = 0.35f;
	float follow = 10.0f;

	float stiffness = 0.1f;
	float stretch = 0.0f;
	float damping = 0.5f;
	float gravity_scale = 1.0f;
	float body_motion = 0.5f;
	int substeps = 5;
	int most_points = 5000;
	bool ahead = true;
	bool rest_out_of_sight = true;
	float teleport_distance = 1.0f;

	Vector3 wind;
	float wind_gusts = 0.5f;
	float wind_grip = 2.0f;

	bool collide_with_body = true;
	float thickness = 0.015f;
	float friction = 0.3f;

	// A point that is simulated. The mesh around it follows it.
	struct Point {
		Vector3 rest;
		uint32_t bone_from = 0;
		uint32_t bone_count = 0;
		uint32_t side[2] = {}; // The way from one to the other tells how it turns.
	};

	// A place on the mesh where one or more vertices of the cloth are.
	struct Place {
		Vector3 rest;
		uint32_t bone_from = 0;
		uint32_t bone_count = 0;
		uint32_t follow_from = 0; // The points that it follows too.
		uint32_t follow_count = 0;
	};

	struct Influence {
		uint32_t bind = 0;
		float weight = 0.0f;
	};

	struct Heavier {
		_FORCE_INLINE_ bool operator()(const Influence &p_a, const Influence &p_b) const { return p_a.weight != p_b.weight ? p_a.weight > p_b.weight : p_a.bind < p_b.bind; }
	};

	struct Body {
		int bone = -1;
		Vector3 ends[2]; // In the space of the bone.
		float radius[2] = {}; // At its two ends.
		ObjectID node; // A SpringBoneCollision3D instead of a bone.
	};

	MathdotClothSolver solver;
	LocalVector<Point> points;
	LocalVector<Influence> influences;
	LocalVector<Place> places;
	LocalVector<Influence> follows;
	float spacing = 0.0f; // Between the points, 0 if there is one for each place.
	LocalVector<Body> bodies;
	LocalVector<float> rest_distance; // From each point to each body, as modeled.
	LocalVector<int> bind_bones;
	LocalVector<Transform3D> bind_poses;
	LocalVector<Vector3> target_normals;
	LocalVector<Vector3> normals;

	// The bones that move the mesh: first those of the skin, then the offsets of the points.
	RID own_skeleton;
	LocalVector<Transform3D> poses; // From the mesh to the world at each point, as the animation has it.
	Vector<float> offsets; // What the cloth adds to that, as the rendering server takes it: 12 for each point.
	Vector<float> offsets_drawn; // The ones it has.
	LocalVector<Transform3D> known_poses; // Of the bones, in the frame that is drawn while the simulation runs.
	LocalVector<Transform3D> poses_before; // Of the bones.
	LocalVector<Vector3> ends; // Of the bodies.
	LocalVector<Vector3> ends_before;
	ObjectID skeleton_id;
	Ref<SkinReference> skin_reference;

	// What one step of the simulation needs. It runs next to everything else.
	struct Frame {
		Transform3D place;
		Transform3D last_place;
		float delta = 0.0f;
		float carried = 0.0f; // The part of the body's own way that the cloth is taken along.
		bool restart = false;
		bool seen = true;
		bool guessed = false; // If it is for the next frame.
		LocalVector<Transform3D> bind_poses; // From the mesh to its place.
	};
	Frame frame;
	Frame now; // What is drawn. The simulation may already be one frame ahead of it.
	WorkerThreadPool::TaskID simulating = WorkerThreadPool::INVALID_TASK_ID;
	bool draw_waits = false;
	uint64_t simulation_usec = 0;
	uint64_t frame_usec = 0; // What the frame waits for.
	uint64_t last_frame_usec = 0;
	int still_frames = 0;
	float fastest = 0.0f; // The farthest that any point went in the last step.

	ObjectID mesh_instance_id;
	Ref<Mesh> source_mesh;
	Ref<ArrayMesh> own_mesh;
	bool dirty = true;
	bool built = false;
	bool first_frame = true;
	double time = 0.0;

	void _make_dirty();
	void _clear();
	bool _build(MeshInstance3D *p_mesh_instance);
	void _find_bodies(const LocalVector<int> &p_main_bone, const LocalVector<float> &p_loose);
	void _choose_points(const LocalVector<Point> &p_places, const LocalVector<float> &p_loose, const LocalVector<uint32_t> &p_triangles);
	void _make_mesh(const LocalVector<Array> &p_arrays, const LocalVector<LocalVector<uint32_t>> &p_vertices, const LocalVector<uint32_t> &p_place);
	void _find_room();
	void _find_outer_layers();
	bool _get_body_ends(const Body &p_body, Skeleton3D *p_skeleton, bool p_rest, Vector3 *r_ends) const;
	void _find_sides();
	bool _read_poses();
	void _write_poses();
	bool _is_in_sight(const Transform3D &p_place) const;
	void _simulate(void *p_userdata);
	Transform3D _blend(const Point &p_point, const LocalVector<Transform3D> &p_poses) const;
	void _write_offsets();
	void _finish_simulation();
	void _start_frame(double p_delta);
	void _before_draw();
	PackedVector3Array _get_places(bool p_animated) const;

protected:
	static void _bind_methods();
	void _validate_property(PropertyInfo &p_property) const;
	void _notification(int p_what);

	virtual void _set_active(bool p_active) override;
	virtual void _skeleton_changed(Skeleton3D *p_old, Skeleton3D *p_new) override;
	virtual void _process_modification(double p_delta) override;

public:
	virtual bool has_process() const override { return true; }
	virtual PackedStringArray get_configuration_warnings() const override;

	void set_mesh_instance(const NodePath &p_path);
	NodePath get_mesh_instance() const;
	void set_surface(int p_surface);
	int get_surface() const;

	void set_loose_from(LooseFrom p_from);
	LooseFrom get_loose_from() const;
	void set_loose_texture(const Ref<Texture2D> &p_texture);
	Ref<Texture2D> get_loose_texture() const;
	void set_loose_bones(const PackedStringArray &p_bones);
	PackedStringArray get_loose_bones() const;
	void set_loose_height(float p_height);
	float get_loose_height() const;
	void set_loose_fade(float p_fade);
	float get_loose_fade() const;
	void set_reach(float p_reach);
	float get_reach() const;
	void set_follow(float p_follow);
	float get_follow() const;

	void set_stiffness(float p_stiffness);
	float get_stiffness() const;
	void set_stretch(float p_stretch);
	float get_stretch() const;
	void set_damping(float p_damping);
	float get_damping() const;
	void set_gravity_scale(float p_scale);
	float get_gravity_scale() const;
	void set_body_motion(float p_motion);
	float get_body_motion() const;
	void set_substeps(int p_substeps);
	int get_substeps() const;
	void set_most_points(int p_points);
	int get_most_points() const;
	void set_simulate_ahead(bool p_enable);
	bool is_simulating_ahead() const;
	void set_rest_out_of_sight(bool p_enable);
	bool is_resting_out_of_sight() const;
	void set_teleport_distance(float p_distance);
	float get_teleport_distance() const;

	void set_wind(const Vector3 &p_wind);
	Vector3 get_wind() const;
	void set_wind_gusts(float p_gusts);
	float get_wind_gusts() const;
	void set_wind_grip(float p_grip);
	float get_wind_grip() const;

	void set_collide_with_body(bool p_enable);
	bool is_colliding_with_body() const;
	void set_thickness(float p_thickness);
	float get_thickness() const;
	void set_friction(float p_friction);
	float get_friction() const;

	void reset();
	int get_point_count() const;
	int get_simulated_point_count() const;
	float get_simulation_time() const;
	float get_frame_time() const;
	PackedVector3Array get_points() const;
	PackedVector3Array get_animated_points() const;
};

VARIANT_ENUM_CAST(MathdotCloth3D::LooseFrom);
