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

#include "scene/3d/mathdot_cloth_solver.h"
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
	float teleport_distance = 1.0f;

	Vector3 wind;
	float wind_gusts = 0.5f;
	float wind_grip = 2.0f;

	bool collide_with_body = true;
	float thickness = 0.015f;
	float friction = 0.3f;

	// One vertex of the mesh that is written every frame.
	struct Vertex {
		uint32_t index = 0; // In the surface.
		uint32_t point = 0;
		Vector3 normal;
		Vector3 tangent;
		float tangent_sign = 1.0f;
	};

	// A point of the cloth. Vertices at the same place share one.
	struct Point {
		Vector3 rest;
		uint32_t bone_from = 0;
		uint32_t bone_count = 0;
		Transform3D pose; // From the mesh to the world, blended from its bones.
		Vector3 rest_normal; // Of the triangles around it, before the cloth moves.
		Vector3 normal; // The same, after.
	};

	struct Influence {
		uint32_t bind = 0;
		float weight = 0.0f;
	};

	struct Piece {
		int surface = 0;
		uint32_t vertex_count = 0;
		uint32_t normal_offset = 0;
		uint32_t normal_stride = 0;
		bool has_normal = false;
		bool has_tangent = false;
		LocalVector<Vertex> vertices;
		uint32_t first = 0;
		uint32_t last = 0;
		Vector<uint8_t> positions; // Of the vertices from first to last.
		Vector<uint8_t> normals;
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
	LocalVector<Piece> pieces;
	LocalVector<Body> bodies;
	LocalVector<float> rest_distance; // From each point to each body, as modeled.
	LocalVector<int> bind_bones;
	LocalVector<Transform3D> bind_poses;

	ObjectID mesh_instance_id;
	Ref<Mesh> source_mesh;
	Ref<ArrayMesh> own_mesh;
	bool dirty = true;
	bool built = false;
	bool first_frame = true;
	Transform3D last_place;
	double time = 0.0;

	void _make_dirty();
	void _clear();
	bool _build(MeshInstance3D *p_mesh_instance);
	void _find_bodies(const LocalVector<int> &p_main_bone, const LocalVector<float> &p_loose);
	void _find_room();
	void _find_outer_layers();
	bool _get_body_ends(const Body &p_body, Skeleton3D *p_skeleton, bool p_rest, Vector3 *r_ends) const;
	void _update_poses(MeshInstance3D *p_mesh_instance);
	void _update_normals(const LocalVector<Vector3> &p_positions, bool p_rest);
	void _write(MeshInstance3D *p_mesh_instance);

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
	PackedVector3Array get_points() const;
	PackedVector3Array get_animated_points() const;
};

VARIANT_ENUM_CAST(MathdotCloth3D::LooseFrom);
