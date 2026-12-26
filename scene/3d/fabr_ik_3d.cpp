/**************************************************************************/
/*  fabr_ik_3d.cpp                                                        */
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

#include "fabr_ik_3d.h"

#include "core/object/class_db.h"

void FABRIK3D::_solve_iteration(double p_delta, Skeleton3D *p_skeleton, IterateIK3DSetting *p_setting, const Vector3 &p_destination) {
	int joint_size = (int)p_setting->joints.size();

	bool predict = accelerated;
	for (int i = 0; predict && i < joint_size; i++) {
		// Limits bend the path of the solver too sharply to predict where it leads.
		predict = p_setting->joint_settings[i]->rotation_axis == ROTATION_AXIS_ALL && p_setting->joint_settings[i]->limitation.is_null();
	}
	LocalVector<Vector3> previous;
	if (predict) {
		previous = LocalVector<Vector3>(p_setting->chain);
	}

	// Backwards.
	bool first = true;
	for (int i = joint_size - 1; i >= 0; i--) {
		IKModifier3DSolverInfo *solver_info = p_setting->solver_info_list[i];
		if (!solver_info || Math::is_zero_approx(solver_info->length)) {
			continue;
		}

		int HEAD = i;
		int TAIL = i + 1;

		if (first) {
			p_setting->update_chain_coordinate_bw(p_skeleton, TAIL, p_destination);
			first = false;
		}

		p_setting->update_chain_coordinate_bw(p_skeleton, HEAD, limit_length(p_setting->chain[TAIL], p_setting->chain[HEAD], solver_info->length));

		if (p_setting->joint_settings[HEAD]->rotation_axis != ROTATION_AXIS_ALL) {
			p_setting->update_chain_coordinate_bw(p_skeleton, HEAD, p_setting->chain[TAIL] + p_setting->joint_settings[HEAD]->get_projected_rotation(solver_info->current_grest, p_setting->chain[HEAD] - p_setting->chain[TAIL]));
		}
		if (p_setting->joint_settings[HEAD]->limitation.is_valid()) {
			p_setting->update_chain_coordinate_bw(p_skeleton, HEAD, p_setting->chain[TAIL] + p_setting->joint_settings[HEAD]->get_limited_rotation(solver_info->current_grest, p_setting->chain[HEAD] - p_setting->chain[TAIL], solver_info->forward_vector));
		}
	}

	_reach_forward(p_skeleton, p_setting);

	if (predict) {
		_accelerate(p_skeleton, p_setting, p_destination, previous);
	}
}

void FABRIK3D::_reach_forward(Skeleton3D *p_skeleton, IterateIK3DSetting *p_setting) {
	int joint_size = (int)p_setting->joints.size();

	bool first = true;
	for (int i = 0; i < joint_size; i++) {
		IKModifier3DSolverInfo *solver_info = p_setting->solver_info_list[i];
		if (!solver_info || Math::is_zero_approx(solver_info->length)) {
			continue;
		}

		int HEAD = i;
		int TAIL = i + 1;

		if (first) {
			p_setting->update_chain_coordinate_fw(p_skeleton, HEAD, p_skeleton->get_bone_global_pose(p_setting->joints[HEAD].bone).origin);
			first = false;
		}

		p_setting->update_chain_coordinate_fw(p_skeleton, TAIL, limit_length(p_setting->chain[HEAD], p_setting->chain[TAIL], solver_info->length));

		if (p_setting->joint_settings[HEAD]->rotation_axis != ROTATION_AXIS_ALL) {
			p_setting->update_chain_coordinate_fw(p_skeleton, TAIL, p_setting->chain[HEAD] + p_setting->joint_settings[HEAD]->get_projected_rotation(solver_info->current_grest, p_setting->chain[TAIL] - p_setting->chain[HEAD]));
		}
		if (p_setting->joint_settings[HEAD]->limitation.is_valid()) {
			p_setting->update_chain_coordinate_fw(p_skeleton, TAIL, p_setting->chain[HEAD] + p_setting->joint_settings[HEAD]->get_limited_rotation(solver_info->current_grest, p_setting->chain[TAIL] - p_setting->chain[HEAD], solver_info->forward_vector));
		}
	}
}

// Predicts where the steps lead from how the latest ones changed.
void FABRIK3D::_accelerate(Skeleton3D *p_skeleton, IterateIK3DSetting *p_setting, const Vector3 &p_destination, const LocalVector<Vector3> &p_previous) {
	static constexpr uint32_t MEMORY = 3;
	LocalVector<Vector3> &chain = p_setting->chain;
	LocalVector<Vector3> &results = p_setting->step_history; // Of each step, the oldest one first.
	LocalVector<Vector3> &changes = p_setting->change_history; // How far each step moved the joints.
	const uint32_t size = chain.size();
	if (size == 0 || p_previous.size() != size) {
		return;
	}

	if (results.size() == size * (MEMORY + 1)) {
		for (uint32_t i = 0; i < size * MEMORY; i++) {
			results[i] = results[i + size];
			changes[i] = changes[i + size];
		}
		results.resize(size * MEMORY);
		changes.resize(size * MEMORY);
	}
	for (uint32_t i = 0; i < size; i++) {
		results.push_back(chain[i]);
		changes.push_back(chain[i] - p_previous[i]);
	}
	const uint32_t latest = results.size() / size - 1;
	if (latest == 0) {
		return;
	}

	// Find the mix of the earlier steps that cancels the latest change best.
	double matrix[MEMORY][MEMORY + 1] = {};
	double trace = 0.0;
	for (uint32_t row = 0; row < latest; row++) {
		for (uint32_t i = 0; i < size; i++) {
			const Vector3 a = changes[(row + 1) * size + i] - changes[row * size + i];
			for (uint32_t column = 0; column < latest; column++) {
				matrix[row][column] += a.dot(changes[(column + 1) * size + i] - changes[column * size + i]);
			}
			matrix[row][MEMORY] += a.dot(changes[latest * size + i]);
		}
		trace += matrix[row][row];
	}
	if (trace <= 0.0) {
		return;
	}
	for (uint32_t i = 0; i < latest; i++) {
		matrix[i][i] += trace * 1e-7;
	}
	double mix[MEMORY] = {};
	for (uint32_t i = 0; i < latest; i++) {
		if (matrix[i][i] <= trace * 1e-12) {
			return;
		}
		for (uint32_t row = i + 1; row < latest; row++) {
			const double factor = matrix[row][i] / matrix[i][i];
			for (uint32_t column = i; column <= MEMORY; column++) {
				matrix[row][column] -= factor * matrix[i][column];
			}
		}
	}
	for (int i = (int)latest - 1; i >= 0; i--) {
		double sum = matrix[i][MEMORY];
		for (uint32_t column = i + 1; column < latest; column++) {
			sum -= matrix[i][column] * mix[column];
		}
		mix[i] = sum / matrix[i][i];
	}

	LocalVector<Vector3> old_vectors;
	for (IKModifier3DSolverInfo *solver_info : p_setting->solver_info_list) {
		old_vectors.push_back(solver_info ? solver_info->current_vector : Vector3());
	}
	const real_t old_distance = chain[size - 1].distance_squared_to(p_destination);

	for (uint32_t i = 0; i < size; i++) {
		for (uint32_t step = 0; step < latest; step++) {
			chain[i] -= (results[(step + 1) * size + i] - results[step * size + i]) * mix[step];
		}
	}
	p_setting->cache_current_vectors(p_skeleton);
	_reach_forward(p_skeleton, p_setting); // Restores the lengths of the bones and keeps the limits.

	if (!chain[size - 1].is_finite() || chain[size - 1].distance_squared_to(p_destination) >= old_distance) {
		// The usual step was better.
		for (uint32_t i = 0; i < size; i++) {
			chain[i] = results[latest * size + i];
		}
		for (uint32_t i = 0; i < p_setting->solver_info_list.size(); i++) {
			if (p_setting->solver_info_list[i]) {
				p_setting->solver_info_list[i]->current_vector = old_vectors[i];
			}
		}
	}
}

void FABRIK3D::set_accelerated(bool p_accelerated) {
	accelerated = p_accelerated;
}

bool FABRIK3D::is_accelerated() const {
	return accelerated;
}

void FABRIK3D::_bind_methods() {
	ClassDB::bind_method(D_METHOD("set_accelerated", "accelerated"), &FABRIK3D::set_accelerated);
	ClassDB::bind_method(D_METHOD("is_accelerated"), &FABRIK3D::is_accelerated);

	ADD_PROPERTY(PropertyInfo(Variant::BOOL, "accelerated"), "set_accelerated", "is_accelerated");
}
