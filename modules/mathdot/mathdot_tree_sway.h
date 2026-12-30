/**************************************************************************/
/*  mathdot_tree_sway.h                                                   */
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

#include "core/object/ref_counted.h"
#include "core/templates/local_vector.h"
#include "core/variant/typed_array.h"
#include "scene/resources/image_texture.h"

// Trees of one kind that sway in the wind by their own natural vibrations (modal analysis of a branch skeleton).
// The slowest vibrations are followed one by one, and all the faster ones together as a single one.
class MathdotTreeSway : public RefCounted {
	GDCLASS(MathdotTreeSway, RefCounted);

public:
	static constexpr int MAX_BRANCHES = 128;

private:
	struct Branch {
		int parent = -1;
		Vector3 start;
		Vector3 end;
		double radius = 0.0;
		double start_weight = 1.0; // How far the parent has turned where this branch grows from it.
		Vector3 axes[2];
	};

	// Turns and then moves a point of the tree at rest.
	struct Motion {
		Quaternion rotation;
		Vector3 offset;

		_FORCE_INLINE_ Vector3 apply(const Vector3 &p_point) const { return rotation.xform(p_point) + offset; }
	};

	struct Pose {
		Motion socket; // Where the branch grows from its parent.
		Motion own;
	};

	// Moves one vibration over a frame, exactly for a wind that holds still during it.
	struct Step {
		double position_from_position = 1.0;
		double position_from_speed = 0.0;
		double speed_from_position = 0.0;
		double speed_from_speed = 1.0;
	};

	int modes = 12;
	int tree_count = 1;
	double frequency = 0.4;
	double damping = 0.06;
	double bend = 0.005;

	LocalVector<Branch> branches;
	int used_modes = 0;
	LocalVector<double> shapes; // For each angle, how far each vibration turns it.
	LocalVector<double> rest_shapes; // For each angle, how far the faster vibrations turn it for a wind along X, Y and Z.
	LocalVector<double> pushes; // For each vibration, how far a steady wind along X, Y and Z moves it.
	LocalVector<double> speeds; // In radians per second. The last one stands for all the faster vibrations.
	LocalVector<Step> steps;
	double steps_delta = -1.0;

	LocalVector<double> states; // For each tree, the position and speed of each vibration, then of the rest along X, Y and Z.
	LocalVector<Pose> poses;
	Ref<Image> image;
	Ref<ImageTexture> texture;

	int _get_state_size() const { return (used_modes + 3) * 2; }
	void _prepare_steps(double p_delta);
	void _update_pose(int p_tree);
	void _update_texture();
	void _reset_states();

protected:
	static void _bind_methods();

public:
	void set_modes(int p_modes);
	int get_modes() const { return modes; }
	void set_tree_count(int p_count);
	int get_tree_count() const { return tree_count; }
	void set_frequency(double p_frequency);
	double get_frequency() const { return frequency; }
	void set_damping(double p_damping);
	double get_damping() const { return damping; }
	void set_bend(double p_bend);
	double get_bend() const { return bend; }

	Error build(const PackedInt32Array &p_parents, const PackedVector3Array &p_starts, const PackedVector3Array &p_ends, const PackedFloat32Array &p_radii, const PackedFloat32Array &p_leaf_areas);
	int get_branch_count() const { return branches.size(); }
	PackedFloat32Array get_frequencies() const;

	void advance(const PackedVector3Array &p_winds, double p_delta);
	void reset();
	TypedArray<Transform3D> get_branch_transforms(int p_tree = 0) const;
	Ref<ImageTexture> get_texture();
	PackedFloat32Array make_vertex_data(const PackedVector3Array &p_points) const;
};
