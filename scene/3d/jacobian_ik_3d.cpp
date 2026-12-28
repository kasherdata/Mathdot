/**************************************************************************/
/*  jacobian_ik_3d.cpp                                                    */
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

#include "jacobian_ik_3d.h"

#include "core/object/class_db.h"

#include <limits>

void JacobianIK3D::_bind_methods() {
	ClassDB::bind_method(D_METHOD("set_normalize_small_chains", "enabled"), &JacobianIK3D::set_normalize_small_chains);
	ClassDB::bind_method(D_METHOD("is_normalizing_small_chains"), &JacobianIK3D::is_normalizing_small_chains);
	ADD_PROPERTY(PropertyInfo(Variant::BOOL, "normalize_small_chains"), "set_normalize_small_chains", "is_normalizing_small_chains");
}

void JacobianIK3D::set_normalize_small_chains(bool p_enabled) {
	normalize_small_chains = p_enabled;
}

bool JacobianIK3D::is_normalizing_small_chains() const {
	return normalize_small_chains;
}

void JacobianIK3D::_solve_iteration(double p_delta, Skeleton3D *p_skeleton, IterateIK3DSetting *p_setting, const Vector3 &p_destination) {
	int joint_size = (int)p_setting->joints.size();
	int chain_size = (int)p_setting->chain.size();

	// Keep the original path for ordinary/larger chains and unsupported settings.
	// An opt-in sub-unit rigid chain uses the same epsilon policy as a unit chain.
	real_t normalization_scale = 1.0;
	if (normalize_small_chains && chain_size >= 2 && chain_size == joint_size && !p_setting->extend_end_bone && p_destination.is_finite()) {
		double total_length = 0.0;
		double max_coordinate = 0.0;
		for (int axis = 0; axis < 3; axis++) {
			max_coordinate = MAX(max_coordinate, (double)Math::abs(p_destination[axis]));
		}
		bool supported = true;
		for (int i = 0; i < joint_size; i++) {
			if (!p_setting->joint_settings[i] || p_setting->joint_settings[i]->rotation_axis != ROTATION_AXIS_ALL || p_setting->joint_settings[i]->limitation.is_valid() ||
					!p_setting->chain[i].is_finite() || !p_skeleton->get_bone_global_pose(p_setting->joints[i].bone).basis.is_rotation()) {
				supported = false;
				break;
			}
			for (int axis = 0; axis < 3; axis++) {
				max_coordinate = MAX(max_coordinate, (double)Math::abs(p_setting->chain[i][axis]));
			}
			if (i == chain_size - 1) {
				continue;
			}
			IKModifier3DSolverInfo *solver_info = p_setting->solver_info_list[i];
			if (!solver_info || !Math::is_finite(solver_info->length) || solver_info->length < 2.0 * CMP_EPSILON) {
				supported = false;
				break;
			}
			const real_t measured_length = p_setting->chain[i].distance_to(p_setting->chain[i + 1]);
			if (!Math::is_finite(measured_length) || Math::abs(measured_length - solver_info->length) > 0.0001 * solver_info->length) {
				supported = false;
				break;
			}
			total_length += solver_info->length;
		}
		// Leave headroom for representable coordinate deltas at the normalized epsilon.
		// This is a conservative eligibility heuristic, not a proof at epsilon ties.
		const double coordinate_roundoff_budget = 8.0 * std::numeric_limits<real_t>::epsilon() * (max_coordinate + 2.0 * total_length);
		// Very distant or numerically unsupported targets retain the original behavior.
		if (supported && Math::is_finite(total_length) && total_length > 0.0 && total_length < 1.0 &&
				coordinate_roundoff_budget <= CMP_EPSILON * total_length &&
				p_destination.distance_to(p_setting->chain[0]) <= 10000.0 * total_length) {
			normalization_scale = total_length;
		}
	}

	// Forwards.
	for (int i = 0; i < joint_size; i++) {
		IKModifier3DSolverInfo *solver_info = p_setting->solver_info_list[i];
		if (!solver_info || (normalization_scale == 1.0 ? Math::is_zero_approx(solver_info->length) : Math::is_zero_approx(solver_info->length / normalization_scale))) {
			continue;
		}

		int HEAD = i;
		int TAIL = i + 1;

		Vector3 current_head = p_setting->chain[HEAD];
		Vector3 current_effector = p_setting->chain[chain_size - 1];
		Vector3 head_to_effector = current_effector - current_head;
		Vector3 effector_to_destination = p_destination - current_effector;
		if (normalization_scale != 1.0) {
			head_to_effector /= normalization_scale;
			effector_to_destination /= normalization_scale;
		}
		Vector3 axis = head_to_effector.cross(effector_to_destination);

		if (Math::is_zero_approx(axis.length_squared())) {
			continue;
		}

		Quaternion to_rot = Quaternion(axis.normalized(), MIN(axis.length() / MAX(CMP_EPSILON, head_to_effector.length_squared()), angular_delta_limit)); // Clip by angular_delta_limit for stability.

		for (int j = TAIL; j < chain_size; j++) {
			Vector3 to_tail = p_setting->chain[j] - current_head;
			p_setting->update_chain_coordinate_fw(p_skeleton, j, current_head + to_rot.xform(to_tail), normalization_scale);

			int k = j - 1;
			IKModifier3DSolverInfo *limited_joint_solver_info = p_setting->solver_info_list[k];
			if (!limited_joint_solver_info) {
				continue;
			}
			if (p_setting->joint_settings[k]->rotation_axis != ROTATION_AXIS_ALL) {
				p_setting->update_chain_coordinate_fw(p_skeleton, j, p_setting->chain[k] + p_setting->joint_settings[k]->get_projected_rotation(limited_joint_solver_info->current_grest, p_setting->chain[j] - p_setting->chain[k]));
			}
			if (p_setting->joint_settings[k]->limitation.is_valid()) {
				p_setting->update_chain_coordinate_fw(p_skeleton, j, p_setting->chain[k] + p_setting->joint_settings[k]->get_limited_rotation(limited_joint_solver_info->current_grest, p_setting->chain[j] - p_setting->chain[k], limited_joint_solver_info->forward_vector));
			}
		}
	}
}
