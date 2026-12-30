/**************************************************************************/
/*  mathdot_tree_sway.cpp                                                 */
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

#include "mathdot_tree_sway.h"

#include "core/object/class_db.h"

// Turns the symmetric p_matrix into its eigenvalues, on its diagonal, and gives the eigenvectors in the
// rows of r_vectors (cyclic Jacobi rotations: slower than others, but exact for close eigenvalues too).
static void _find_eigenvectors(LocalVector<double> &p_matrix, LocalVector<double> &r_vectors, int p_size) {
	const int n = p_size;
	r_vectors.resize(n * n);
	for (int i = 0; i < n * n; i++) {
		r_vectors[i] = i % (n + 1) == 0 ? 1.0 : 0.0;
	}
	double *a = p_matrix.ptr();
	double *v = r_vectors.ptr();
	for (int sweep = 0; sweep < 60; sweep++) {
		bool changed = false;
		for (int p = 0; p < n - 1; p++) {
			for (int q = p + 1; q < n; q++) {
				const double off = a[p * n + q];
				if (Math::abs(off) <= 1e-15 * Math::sqrt(Math::abs(a[p * n + p] * a[q * n + q])) || Math::abs(off) < 1e-300) {
					continue;
				}
				changed = true;
				const double theta = (a[q * n + q] - a[p * n + p]) / (2.0 * off);
				const double t = (theta < 0.0 ? -1.0 : 1.0) / (Math::abs(theta) + Math::sqrt(theta * theta + 1.0));
				const double c = 1.0 / Math::sqrt(t * t + 1.0);
				const double s = t * c;
				for (int i = 0; i < n; i++) {
					const double x = a[p * n + i];
					const double y = a[q * n + i];
					a[p * n + i] = c * x - s * y;
					a[q * n + i] = s * x + c * y;
				}
				for (int i = 0; i < n; i++) {
					const double x = a[i * n + p];
					const double y = a[i * n + q];
					a[i * n + p] = c * x - s * y;
					a[i * n + q] = s * x + c * y;
				}
				a[p * n + q] = 0.0;
				a[q * n + p] = 0.0;
				for (int i = 0; i < n; i++) {
					const double x = v[p * n + i];
					const double y = v[q * n + i];
					v[p * n + i] = c * x - s * y;
					v[q * n + i] = s * x + c * y;
				}
			}
		}
		if (!changed) {
			return;
		}
	}
}

// Bends a branch evenly along its length: it leaves its parent in the parent's direction, and
// arrives at its end with its own. The shader piece "swaying_tree" does the same.
static double _get_turn(double p_along) {
	return p_along * (2.0 - p_along);
}

static double _get_along(const Vector3 &p_start, const Vector3 &p_end, const Vector3 &p_point) {
	const Vector3 way = p_end - p_start;
	return CLAMP((p_point - p_start).dot(way) / way.length_squared(), 0.0, 1.0);
}

void MathdotTreeSway::set_modes(int p_modes) {
	ERR_FAIL_COND_MSG(p_modes < 1, "At least one vibration is needed.");
	modes = p_modes;
}

void MathdotTreeSway::set_tree_count(int p_count) {
	ERR_FAIL_COND_MSG(p_count < 1 || p_count > 4096, "The number of trees must be from 1 to 4,096.");
	tree_count = p_count;
	if (!branches.is_empty()) {
		_reset_states();
	}
}

void MathdotTreeSway::set_frequency(double p_frequency) {
	ERR_FAIL_COND_MSG(!(p_frequency > 0.0), "The frequency must be above 0.");
	frequency = p_frequency;
}

void MathdotTreeSway::set_damping(double p_damping) {
	ERR_FAIL_COND_MSG(!(p_damping >= 0.0 && p_damping < 1.0), "The damping must be from 0 to below 1.");
	damping = p_damping;
}

void MathdotTreeSway::set_bend(double p_bend) {
	ERR_FAIL_COND_MSG(!(p_bend >= 0.0), "The bend can't be negative.");
	bend = p_bend;
}

Error MathdotTreeSway::build(const PackedInt32Array &p_parents, const PackedVector3Array &p_starts, const PackedVector3Array &p_ends, const PackedFloat32Array &p_radii, const PackedFloat32Array &p_leaf_areas) {
	const int count = p_parents.size();
	ERR_FAIL_COND_V_MSG(count < 1 || count > MAX_BRANCHES, ERR_INVALID_PARAMETER, vformat("A tree needs from 1 to %d branches. Leave out the thinnest: twigs move with the branch they grow from.", MAX_BRANCHES));
	ERR_FAIL_COND_V_MSG(p_starts.size() != count || p_ends.size() != count || p_radii.size() != count || (!p_leaf_areas.is_empty() && p_leaf_areas.size() != count), ERR_INVALID_PARAMETER, "Every branch needs a parent, a start, an end and a radius, and a leaf area if there are any.");
	for (int i = 0; i < count; i++) {
		ERR_FAIL_COND_V_MSG(p_parents[i] < -1 || p_parents[i] >= i, ERR_INVALID_PARAMETER, vformat("Branch %d must come after its parent. A trunk has the parent -1.", i));
		ERR_FAIL_COND_V_MSG(!p_starts[i].is_finite() || !p_ends[i].is_finite() || !(p_starts[i].distance_squared_to(p_ends[i]) > 1e-12), ERR_INVALID_PARAMETER, vformat("Branch %d has no length.", i));
		ERR_FAIL_COND_V_MSG(!(p_radii[i] > 0.0f) || !Math::is_finite(p_radii[i]), ERR_INVALID_PARAMETER, vformat("Branch %d has no thickness.", i));
		ERR_FAIL_COND_V_MSG(!p_leaf_areas.is_empty() && (!(p_leaf_areas[i] >= 0.0f) || !Math::is_finite(p_leaf_areas[i])), ERR_INVALID_PARAMETER, vformat("The leaf area of branch %d can't be negative.", i));
	}

	branches.clear();
	branches.resize(count);
	const int n = count * 2;
	LocalVector<double> mass;
	LocalVector<double> softness; // One divided by the square root of the stiffness.
	mass.resize(count);
	softness.resize(n);
	for (int i = 0; i < count; i++) {
		Branch &branch = branches[i];
		branch.parent = p_parents[i];
		branch.start = p_starts[i];
		branch.end = p_ends[i];
		branch.radius = p_radii[i];
		if (branch.parent >= 0) {
			branch.start_weight = _get_turn(_get_along(branches[branch.parent].start, branches[branch.parent].end, branch.start));
		}
		const Vector3 way = branch.end - branch.start;
		const double length = way.length();
		branch.axes[0] = way.get_any_perpendicular();
		branch.axes[1] = way.normalized().cross(branch.axes[0]);
		const double leaves = p_leaf_areas.is_empty() ? 0.0 : p_leaf_areas[i];
		mass[i] = Math::PI * branch.radius * branch.radius * length + 0.075 * leaves;
		const double stiffness = Math::PI * Math::pow(branch.radius, 4.0) / (4.0 * length);
		softness[i * 2] = 1.0 / Math::sqrt(stiffness);
		softness[i * 2 + 1] = softness[i * 2];
	}

	// How far each angle moves the end of each branch, for small angles.
	LocalVector<Vector3> moves;
	moves.resize(count * n);
	for (int i = 0; i < count; i++) {
		for (int j = 0; j < n; j++) {
			moves[i * n + j] = Vector3();
		}
		for (int j = i; j >= 0; j = branches[j].parent) {
			for (int k = 0; k < 2; k++) {
				moves[i * n + j * 2 + k] = branches[j].axes[k].cross(branches[i].end - branches[j].start);
			}
		}
	}

	// The vibrations are the solutions of stiffness * shape = speed² * inertia * shape.
	// The stiffness is diagonal, which leaves a plain symmetric matrix. Its largest eigenvalue is the slowest vibration.
	LocalVector<double> inertia;
	inertia.resize(n * n);
	for (int j = 0; j < n; j++) {
		for (int k = j; k < n; k++) {
			double sum = 0.0;
			for (int i = MAX(j, k) / 2; i < count; i++) {
				sum += mass[i] * moves[i * n + j].dot(moves[i * n + k]);
			}
			if (j == k) {
				sum += 0.05 * mass[j / 2] * branches[j / 2].start.distance_squared_to(branches[j / 2].end);
			}
			inertia[j * n + k] = sum;
			inertia[k * n + j] = sum;
		}
	}
	LocalVector<double> matrix;
	matrix.resize(n * n);
	for (int j = 0; j < n; j++) {
		for (int k = 0; k < n; k++) {
			matrix[j * n + k] = inertia[j * n + k] * softness[j] * softness[k];
		}
	}
	LocalVector<double> vectors;
	_find_eigenvectors(matrix, vectors, n);
	LocalVector<int> order;
	for (int j = 0; j < n; j++) {
		order.push_back(j);
	}
	struct Slowest {
		const double *matrix;
		int size;
		bool operator()(int p_a, int p_b) const { return matrix[p_a * (size + 1)] > matrix[p_b * (size + 1)]; }
	};
	SortArray<int, Slowest> sorter{ Slowest{ matrix.ptr(), n } };
	sorter.sort(order.ptr(), n);

	const double slowest = matrix[order[0] * (n + 1)];
	ERR_FAIL_COND_V_MSG(!(slowest > 0.0) || !Math::is_finite(slowest), ERR_INVALID_PARAMETER, "The branches are too thin, too thick or too long to work with.");
	const double stiffness_scale = Math::pow(Math::TAU * frequency, 2.0) * slowest;

	// The push of a wind along X, Y and Z on each angle, and how far it turns the angle when it is steady.
	LocalVector<double> push;
	LocalVector<double> steady;
	push.resize(n * 3);
	steady.resize(n * 3);
	for (int j = 0; j < n; j++) {
		Vector3 sum;
		for (int i = j / 2; i < count; i++) {
			const Vector3 way = branches[i].end - branches[i].start;
			const double area = 2.0 * branches[i].radius * way.length() + (p_leaf_areas.is_empty() ? 0.0 : p_leaf_areas[i]);
			sum += moves[i * n + j].slide(way.normalized()) * area;
		}
		for (int axis = 0; axis < 3; axis++) {
			push[j * 3 + axis] = sum[axis];
			steady[j * 3 + axis] = sum[axis] * softness[j] * softness[j] / stiffness_scale;
		}
	}
	double largest = 0.0;
	for (int i = 0; i < count; i++) {
		// The longest turn that a wind of length 1 can cause (the largest singular value of a 2 by 3 matrix).
		const Vector3 a(steady[i * 6], steady[i * 6 + 1], steady[i * 6 + 2]);
		const Vector3 b(steady[i * 6 + 3], steady[i * 6 + 4], steady[i * 6 + 5]);
		const double half = (a.length_squared() + b.length_squared()) * 0.5;
		const double difference = (a.length_squared() - b.length_squared()) * 0.5;
		largest = MAX(largest, Math::sqrt(half + Math::sqrt(difference * difference + a.dot(b) * a.dot(b))));
	}
	const double wind_scale = largest > 0.0 ? bend / largest : 0.0;
	for (int j = 0; j < n * 3; j++) {
		push[j] *= wind_scale;
		steady[j] *= wind_scale;
	}

	used_modes = MIN(modes, n);
	shapes.resize(n * used_modes);
	pushes.resize(used_modes * 3);
	speeds.resize(used_modes + 1);
	for (int mode = 0; mode < used_modes; mode++) {
		const int which = order[mode];
		const double value = MAX(matrix[which * (n + 1)], slowest * 1e-14);
		speeds[mode] = Math::sqrt(stiffness_scale / value);
		for (int j = 0; j < n; j++) {
			shapes[j * used_modes + mode] = vectors[which * n + j] * softness[j] / Math::sqrt(value);
		}
		for (int axis = 0; axis < 3; axis++) {
			double sum = 0.0;
			for (int j = 0; j < n; j++) {
				sum += shapes[j * used_modes + mode] * push[j * 3 + axis];
			}
			pushes[mode * 3 + axis] = sum / (speeds[mode] * speeds[mode]);
		}
	}

	// What the steady wind does beyond these vibrations. It moves as one more, whose speed follows from its energy.
	rest_shapes.resize(n * 3);
	double elastic = 0.0;
	double kinetic = 0.0;
	for (int axis = 0; axis < 3; axis++) {
		for (int j = 0; j < n; j++) {
			double rest = steady[j * 3 + axis];
			for (int mode = 0; mode < used_modes; mode++) {
				rest -= shapes[j * used_modes + mode] * pushes[mode * 3 + axis];
			}
			rest_shapes[j * 3 + axis] = used_modes < n ? rest : 0.0;
		}
		for (int j = 0; j < n; j++) {
			const double x = rest_shapes[j * 3 + axis];
			elastic += x * x * stiffness_scale / (softness[j] * softness[j]);
			for (int k = 0; k < n; k++) {
				kinetic += x * inertia[j * n + k] * rest_shapes[k * 3 + axis];
			}
		}
	}
	speeds[used_modes] = kinetic > 0.0 ? MAX(Math::sqrt(elastic / kinetic), speeds[used_modes - 1]) : speeds[used_modes - 1];

	steps_delta = -1.0;
	_reset_states();
	return OK;
}

PackedFloat32Array MathdotTreeSway::get_frequencies() const {
	PackedFloat32Array result;
	for (int i = 0; i < used_modes; i++) {
		result.push_back(speeds[i] / Math::TAU);
	}
	return result;
}

void MathdotTreeSway::_prepare_steps(double p_delta) {
	if (p_delta == steps_delta) {
		return;
	}
	steps_delta = p_delta;
	steps.resize(speeds.size());
	const double ring = Math::sqrt(1.0 - damping * damping);
	for (uint32_t i = 0; i < speeds.size(); i++) {
		const double w = speeds[i];
		const double kept = Math::exp(-damping * w * p_delta);
		const double c = Math::cos(w * ring * p_delta);
		const double s = Math::sin(w * ring * p_delta) / ring;
		steps[i].position_from_position = kept * (c + damping * s);
		steps[i].position_from_speed = kept * s / w;
		steps[i].speed_from_position = -kept * s * w;
		steps[i].speed_from_speed = kept * (c - damping * s);
	}
}

void MathdotTreeSway::_reset_states() {
	states.clear();
	states.resize(_get_state_size() * tree_count);
	for (double &value : states) {
		value = 0.0;
	}
	poses.resize(branches.size() * tree_count);
	for (int i = 0; i < tree_count; i++) {
		_update_pose(i);
	}
	image.unref();
	if (texture.is_valid()) {
		_update_texture();
	}
}

void MathdotTreeSway::reset() {
	if (!branches.is_empty()) {
		_reset_states();
	}
}

void MathdotTreeSway::advance(const PackedVector3Array &p_winds, double p_delta) {
	ERR_FAIL_COND_MSG(branches.is_empty(), "Call build() first.");
	ERR_FAIL_COND_MSG(!(p_delta >= 0.0) || !Math::is_finite(p_delta), "The time can't be negative.");
	ERR_FAIL_COND_MSG(p_winds.size() != 1 && p_winds.size() != tree_count, "Give one wind for all trees, or one for each.");
	for (const Vector3 &wind : p_winds) {
		ERR_FAIL_COND_MSG(!wind.is_finite(), "The wind must be a finite number.");
	}
	_prepare_steps(p_delta);
	const Step &rest_step = steps[used_modes];
	for (int tree = 0; tree < tree_count; tree++) {
		const Vector3 wind = p_winds[p_winds.size() == 1 ? 0 : tree];
		double *state = &states[tree * _get_state_size()];
		for (int i = 0; i < used_modes + 3; i++) {
			const Step &step = i < used_modes ? steps[i] : rest_step;
			const double goal = i < used_modes ? pushes[i * 3] * wind.x + pushes[i * 3 + 1] * wind.y + pushes[i * 3 + 2] * wind.z : wind[i - used_modes];
			const double from = state[i * 2] - goal;
			const double speed = state[i * 2 + 1];
			state[i * 2] = goal + step.position_from_position * from + step.position_from_speed * speed;
			state[i * 2 + 1] = step.speed_from_position * from + step.speed_from_speed * speed;
		}
		_update_pose(tree);
	}
	if (texture.is_valid()) {
		_update_texture();
	}
}

void MathdotTreeSway::_update_pose(int p_tree) {
	const double *state = &states[p_tree * _get_state_size()];
	Pose *pose = &poses[p_tree * branches.size()];
	for (uint32_t i = 0; i < branches.size(); i++) {
		const Branch &branch = branches[i];
		Vector3 turn;
		for (int k = 0; k < 2; k++) {
			const int j = i * 2 + k;
			const double *shape = &shapes[j * used_modes];
			double angle = 0.0;
			for (int mode = 0; mode < used_modes; mode++) {
				angle += shape[mode] * state[mode * 2];
			}
			for (int axis = 0; axis < 3; axis++) {
				angle += rest_shapes[j * 3 + axis] * state[(used_modes + axis) * 2];
			}
			turn += branch.axes[k] * angle;
		}
		if (branch.parent < 0) {
			pose[i].socket = Motion();
		} else {
			// Where and how the parent has turned at the place where this branch grows.
			const Pose &parent = pose[branch.parent];
			const real_t weight = branch.start_weight;
			const Vector3 at = parent.socket.apply(branch.start).lerp(parent.own.apply(branch.start), weight);
			pose[i].socket.rotation = weight == 1 ? parent.own.rotation : parent.socket.rotation.slerp(parent.own.rotation, weight);
			pose[i].socket.offset = at - pose[i].socket.rotation.xform(branch.start);
		}
		const real_t angle = turn.length();
		const Quaternion local = angle > 0 ? Quaternion(turn / angle, angle) : Quaternion();
		pose[i].own.rotation = (pose[i].socket.rotation * local).normalized();
		pose[i].own.offset = pose[i].socket.apply(branch.start) - pose[i].own.rotation.xform(branch.start);
	}
}

void MathdotTreeSway::_update_texture() {
	const int width = branches.size();
	Vector<uint8_t> data;
	data.resize(width * tree_count * 4 * 4 * sizeof(float));
	float *pixels = reinterpret_cast<float *>(data.ptrw());
	for (int tree = 0; tree < tree_count; tree++) {
		for (int i = 0; i < width; i++) {
			const Pose &pose = poses[tree * width + i];
			for (int row = 0; row < 4; row++) {
				const Motion &motion = row < 2 ? pose.socket : pose.own;
				float *pixel = pixels + ((tree * 4 + row) * width + i) * 4;
				if (row % 2 == 0) {
					pixel[0] = motion.rotation.x;
					pixel[1] = motion.rotation.y;
					pixel[2] = motion.rotation.z;
					pixel[3] = motion.rotation.w;
				} else {
					pixel[0] = motion.offset.x;
					pixel[1] = motion.offset.y;
					pixel[2] = motion.offset.z;
					pixel[3] = 0.0f;
				}
			}
		}
	}
	const bool same_size = image.is_valid();
	if (!same_size) {
		image.instantiate();
	}
	image->set_data(width, tree_count * 4, false, Image::FORMAT_RGBAF, data);
	if (same_size) {
		texture->update(image);
	} else {
		texture->set_image(image);
	}
}

Ref<ImageTexture> MathdotTreeSway::get_texture() {
	ERR_FAIL_COND_V_MSG(branches.is_empty(), Ref<ImageTexture>(), "Call build() first.");
	if (texture.is_null()) {
		texture.instantiate();
		_update_texture();
	}
	return texture;
}

TypedArray<Transform3D> MathdotTreeSway::get_branch_transforms(int p_tree) const {
	TypedArray<Transform3D> result;
	ERR_FAIL_COND_V_MSG(branches.is_empty(), result, "Call build() first.");
	ERR_FAIL_INDEX_V(p_tree, tree_count, result);
	for (uint32_t i = 0; i < branches.size(); i++) {
		const Motion &motion = poses[p_tree * branches.size() + i].own;
		result.push_back(Transform3D(Basis(motion.rotation), motion.offset));
	}
	return result;
}

PackedFloat32Array MathdotTreeSway::make_vertex_data(const PackedVector3Array &p_points) const {
	PackedFloat32Array result;
	ERR_FAIL_COND_V_MSG(branches.is_empty(), result, "Call build() first.");
	result.resize(p_points.size() * 2);
	float *write = result.ptrw();
	for (int i = 0; i < p_points.size(); i++) {
		double closest = Math::INF;
		write[i * 2] = 0.0f;
		write[i * 2 + 1] = 0.0f;
		for (uint32_t j = 0; j < branches.size(); j++) {
			const Branch &branch = branches[j];
			const double along = _get_along(branch.start, branch.end, p_points[i]);
			const double distance = p_points[i].distance_to(branch.start.lerp(branch.end, along)) - branch.radius;
			if (distance < closest) {
				closest = distance;
				write[i * 2] = j;
				write[i * 2 + 1] = along;
			}
		}
	}
	return result;
}

void MathdotTreeSway::_bind_methods() {
	ClassDB::bind_method(D_METHOD("set_modes", "modes"), &MathdotTreeSway::set_modes);
	ClassDB::bind_method(D_METHOD("get_modes"), &MathdotTreeSway::get_modes);
	ClassDB::bind_method(D_METHOD("set_tree_count", "count"), &MathdotTreeSway::set_tree_count);
	ClassDB::bind_method(D_METHOD("get_tree_count"), &MathdotTreeSway::get_tree_count);
	ClassDB::bind_method(D_METHOD("set_frequency", "frequency"), &MathdotTreeSway::set_frequency);
	ClassDB::bind_method(D_METHOD("get_frequency"), &MathdotTreeSway::get_frequency);
	ClassDB::bind_method(D_METHOD("set_damping", "damping"), &MathdotTreeSway::set_damping);
	ClassDB::bind_method(D_METHOD("get_damping"), &MathdotTreeSway::get_damping);
	ClassDB::bind_method(D_METHOD("set_bend", "bend"), &MathdotTreeSway::set_bend);
	ClassDB::bind_method(D_METHOD("get_bend"), &MathdotTreeSway::get_bend);
	ClassDB::bind_method(D_METHOD("build", "parents", "starts", "ends", "radii", "leaf_areas"), &MathdotTreeSway::build, DEFVAL(PackedFloat32Array()));
	ClassDB::bind_method(D_METHOD("get_branch_count"), &MathdotTreeSway::get_branch_count);
	ClassDB::bind_method(D_METHOD("get_frequencies"), &MathdotTreeSway::get_frequencies);
	ClassDB::bind_method(D_METHOD("advance", "winds", "delta"), &MathdotTreeSway::advance);
	ClassDB::bind_method(D_METHOD("reset"), &MathdotTreeSway::reset);
	ClassDB::bind_method(D_METHOD("get_branch_transforms", "tree"), &MathdotTreeSway::get_branch_transforms, DEFVAL(0));
	ClassDB::bind_method(D_METHOD("get_texture"), &MathdotTreeSway::get_texture);
	ClassDB::bind_method(D_METHOD("make_vertex_data", "points"), &MathdotTreeSway::make_vertex_data);

	ADD_PROPERTY(PropertyInfo(Variant::INT, "modes"), "set_modes", "get_modes");
	ADD_PROPERTY(PropertyInfo(Variant::INT, "tree_count"), "set_tree_count", "get_tree_count");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "frequency"), "set_frequency", "get_frequency");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "damping"), "set_damping", "get_damping");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "bend"), "set_bend", "get_bend");
}
