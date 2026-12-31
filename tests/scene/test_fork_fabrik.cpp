/**************************************************************************/
/*  test_fork_fabrik.cpp                                                  */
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

#include "tests/test_macros.h"

TEST_FORCE_LINK(test_fork_fabrik)

#include "core/math/random_pcg.h"

#ifndef _3D_DISABLED

#include "scene/3d/fabr_ik_3d.h"
#include "scene/3d/skeleton_3d.h"
#include "scene/main/scene_tree.h"
#include "scene/main/window.h"
#include "scene/resources/3d/joint_limitation_cone_3d.h"

namespace TestForkFABRIK {

// Remembers where the tip was, because a skeleton puts its bones back once all modifiers are done.
class TipRecorder : public SkeletonModifier3D {
	GDSOFTCLASS(TipRecorder, SkeletonModifier3D);

public:
	Vector3 tip;
	Vector<Quaternion> pose;

protected:
	virtual void _process_modification(double p_delta) override {
		const Skeleton3D *skeleton = get_skeleton();
		tip = skeleton->get_bone_global_pose(skeleton->get_bone_count() - 1).origin;
		pose.clear();
		for (int i = 0; i < skeleton->get_bone_count(); i++) {
			pose.push_back(skeleton->get_bone_pose_rotation(i));
		}
	}
};

// Bends a chain of ten bones, 1 m long in total, towards a target. Returns how far away from it the tip stays.
static double reach(const Vector3 &p_target, int p_iterations, bool p_accelerated, bool p_limited, Vector<Quaternion> *r_pose = nullptr) {
	const int bones = 11;
	Skeleton3D *skeleton = memnew(Skeleton3D);
	for (int i = 0; i < bones; i++) {
		skeleton->add_bone("bone" + itos(i));
		if (i > 0) {
			skeleton->set_bone_parent(i, i - 1);
		}
		skeleton->set_bone_rest(i, Transform3D(Basis(Vector3(0, 0, 1), i == 1 || i == 6 ? 0.2 : 0.05), Vector3(i > 0 ? 0.1 : 0.0, 0, 0)));
	}
	skeleton->reset_bone_poses();
	skeleton->set_modifier_callback_mode_process(Skeleton3D::MODIFIER_CALLBACK_MODE_PROCESS_MANUAL);
	SceneTree::get_singleton()->get_root()->add_child(skeleton);
	Node3D *target = memnew(Node3D);
	target->set_position(p_target);
	skeleton->add_child(target);

	FABRIK3D *ik = memnew(FABRIK3D);
	ik->set_max_iterations(p_iterations);
	ik->set_min_distance(0.0001);
	ik->set_angular_delta_limit(Math::PI);
	ik->set_accelerated(p_accelerated);
	skeleton->add_child(ik);
	ik->set_setting_count(1);
	ik->set_root_bone(0, 0);
	ik->set_end_bone(0, bones - 1);
	TipRecorder *recorder = memnew(TipRecorder);
	skeleton->add_child(recorder);
	SceneTree::get_singleton()->process(0);
	if (p_limited) {
		Ref<JointLimitationCone3D> cone;
		cone.instantiate();
		cone->set_angle(Math::deg_to_rad(50.0));
		for (int i = 0; i < ik->get_joint_count(0); i++) {
			ik->set_joint_limitation(0, i, cone);
		}
	}
	ik->set_target_node(0, ik->get_path_to(target));
	skeleton->advance(1.0 / 60.0);
	SceneTree::get_singleton()->process(0);
	const double distance = recorder->tip.distance_to(p_target);
	if (r_pose) {
		*r_pose = recorder->pose;
	}
	skeleton->queue_free();
	SceneTree::get_singleton()->process(0);
	return distance;
}

TEST_CASE("[SceneTree][Fork][FABRIK3D] An accelerated limb reaches far targets sooner") {
	RandomPCG random(5);
	double worst = 0.0;
	double worst_limited = 0.0;
	double sum = 0.0;
	double sum_accelerated = 0.0;
	for (int i = 0; i < 40; i++) {
		const Vector3 target = Vector3(random.randf() - 0.2, random.randf() - 0.5, random.randf() - 0.5).normalized() * 0.97;
		const double usual = reach(target, 10, false, false);
		const double accelerated = reach(target, 10, true, false);
		sum += usual;
		sum_accelerated += accelerated;
		worst = MAX(worst, accelerated - usual);
		worst_limited = MAX(worst_limited, Math::abs(reach(target, 10, true, true) - reach(target, 10, false, true)));
	}
	CHECK(sum_accelerated < sum * 0.2);
	CHECK(worst < 0.001);
	CHECK(worst_limited == 0.0); // Limbs with limits are solved as usual.
}

TEST_CASE("[SceneTree][Fork][FABRIK3D] An accelerated limb always takes the same pose") {
	Vector<Quaternion> a;
	Vector<Quaternion> b;
	reach(Vector3(0.5, 0.7, 0.4), 6, true, false, &a);
	reach(Vector3(0.5, 0.7, 0.4), 6, true, false, &b);
	REQUIRE(a.size() == 11);
	CHECK(a == b);
}

} // namespace TestForkFABRIK

#endif // _3D_DISABLED
