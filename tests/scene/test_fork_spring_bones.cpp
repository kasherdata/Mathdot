/**************************************************************************/
/*  test_fork_spring_bones.cpp                                            */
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

TEST_FORCE_LINK(test_fork_spring_bones)

#include "core/config/project_settings.h"
#include "core/object/message_queue.h"

#ifndef _3D_DISABLED

#include "scene/3d/skeleton_3d.h"
#include "scene/3d/spring_bone_collision_sphere_3d.h"
#include "scene/3d/spring_bone_simulator_3d.h"
#include "scene/main/scene_tree.h"
#include "scene/main/window.h"

namespace TestForkSpringBones {

const char *SETTING = "animation/spring_bones/frame_rate_independent";

struct FrameRateIndependent {
	const Variant previous = ProjectSettings::get_singleton()->get_setting(SETTING);
	FrameRateIndependent(bool p_enabled) { ProjectSettings::get_singleton()->set_setting(SETTING, p_enabled); }
	~FrameRateIndependent() { ProjectSettings::get_singleton()->set_setting(SETTING, previous); }
};

// Comes after the simulator, because a skeleton puts its bones back once all modifiers are done.
class Recorder : public SkeletonModifier3D {
	GDSOFTCLASS(Recorder, SkeletonModifier3D);

public:
	LocalVector<Vector3> directions;
	int every = 1;
	int frame = 0;

protected:
	virtual void _process_modification(double p_delta) override {
		const Skeleton3D *skeleton = get_skeleton();
		if (++frame % every == 0) {
			for (int i = 1; i < skeleton->get_bone_count(); i++) {
				directions.push_back((skeleton->get_bone_global_pose(i).origin - skeleton->get_bone_global_pose(i - 1).origin).normalized());
			}
		}
	}
};

struct Spring {
	float drag = 0.4;
	float stiffness = 1.0;
	float gravity = 0.3;
	int bones = 2; // One of them moves for every bone but the last.
	bool shake = true;
	bool obstacle = false;
};

// Swings a chain of bones for three seconds. Returns the directions of its bones, 10 times a second.
LocalVector<Vector3> swing(const Spring &p_spring, int p_fps) {
	Skeleton3D *skeleton = memnew(Skeleton3D);
	for (int i = 0; i < p_spring.bones; i++) {
		skeleton->add_bone("bone" + itos(i));
		if (i > 0) {
			skeleton->set_bone_parent(i, i - 1);
		}
		skeleton->set_bone_rest(i, Transform3D(Basis(), Vector3(i > 0 ? 0.1 : 0.0, 0, 0)));
	}
	skeleton->reset_bone_poses();
	skeleton->set_modifier_callback_mode_process(Skeleton3D::MODIFIER_CALLBACK_MODE_PROCESS_MANUAL);
	SceneTree::get_singleton()->get_root()->add_child(skeleton);

	SpringBoneSimulator3D *simulator = memnew(SpringBoneSimulator3D);
	skeleton->add_child(simulator);
	simulator->set_setting_count(1);
	simulator->set_root_bone(0, 0);
	simulator->set_end_bone(0, p_spring.bones - 1);
	simulator->set_drag(0, p_spring.drag);
	simulator->set_stiffness(0, p_spring.stiffness);
	simulator->set_gravity(0, p_spring.gravity);
	if (p_spring.obstacle) {
		SpringBoneCollisionSphere3D *sphere = memnew(SpringBoneCollisionSphere3D);
		sphere->set_radius(0.05);
		sphere->set_position(Vector3(0.05, -0.09, 0));
		simulator->add_child(sphere);
		simulator->set_enable_all_child_collisions(0, true);
	}
	SceneTree::get_singleton()->process(0);
	simulator->reset();
	Recorder *recorder = memnew(Recorder);
	recorder->every = p_fps / 10;
	skeleton->add_child(recorder);

	for (int frame = 1; frame <= p_fps * 3; frame++) {
		if (p_spring.shake) {
			skeleton->set_position(Vector3(0, 0, 0.05 * Math::sin(6.0 * frame / p_fps)));
		}
		skeleton->advance(1.0 / p_fps);
		SceneTree::get_singleton()->process(0); // The skeleton only takes the step now.
	}
	LocalVector<Vector3> directions(std::move(recorder->directions));
	skeleton->queue_free();
	SceneTree::get_singleton()->process(0);
	return LocalVector<Vector3>(std::move(directions));
}

// The typical angle between two swings, in degrees.
double difference(const LocalVector<Vector3> &p_a, const LocalVector<Vector3> &p_b) {
	REQUIRE(p_a.size() == p_b.size());
	REQUIRE(p_a.size() >= 30);
	double sum = 0.0;
	for (uint32_t i = 0; i < p_a.size(); i++) {
		sum += Math::pow(Math::rad_to_deg((double)p_a[i].angle_to(p_b[i])), 2.0);
	}
	return Math::sqrt(sum / p_a.size());
}

TEST_CASE("[SceneTree][Fork][SpringBoneSimulator3D] Spring bones move the same at any frame rate") {
	Spring loose;
	loose.drag = 0.1;
	loose.stiffness = 0.3;
	Spring loose_chain = loose;
	loose_chain.bones = 3;

	for (const int fps : { 30, 120, 240 }) {
		CAPTURE(fps);
		double official[2];
		double independent[2];
		{
			FrameRateIndependent setting(false);
			official[0] = difference(swing(loose, fps), swing(loose, 60));
			official[1] = difference(swing(loose_chain, fps), swing(loose_chain, 60));
		}
		{
			FrameRateIndependent setting(true);
			independent[0] = difference(swing(loose, fps), swing(loose, 60));
			independent[1] = difference(swing(loose_chain, fps), swing(loose_chain, 60));
		}
		INFO("One bone: ", official[0], " to ", independent[0], " degrees. Two bones: ", official[1], " to ", independent[1], " degrees.");
		CHECK(official[0] > 3.0);
		CHECK(independent[0] < 1.5);
		CHECK(independent[1] < official[1] * 0.4);
	}
}

TEST_CASE("[SceneTree][Fork][SpringBoneSimulator3D] The option changes nothing at 60 FPS") {
	Spring tests[5];
	tests[1].drag = 0.0;
	tests[2].drag = 1.0;
	tests[3].bones = 4;
	tests[4].obstacle = true;
	for (const Spring &spring : tests) {
		CAPTURE(spring.drag);
		LocalVector<Vector3> official;
		{
			FrameRateIndependent setting(false);
			official = LocalVector<Vector3>(swing(spring, 60));
		}
		FrameRateIndependent setting(true);
		CHECK(difference(swing(spring, 60), official) < 0.1);
	}
}

TEST_CASE("[SceneTree][Fork][SpringBoneSimulator3D] Spring bones come to rest in the same place") {
	Spring spring;
	spring.shake = false;
	spring.gravity = 1.0;
	for (const bool obstacle : { false, true }) {
		CAPTURE(obstacle);
		spring.obstacle = obstacle;
		LocalVector<Vector3> official;
		{
			FrameRateIndependent setting(false);
			official = LocalVector<Vector3>(swing(spring, 60));
		}
		// Long frames, and very short ones.
		FrameRateIndependent setting(true);
		for (const int fps : { 10, 30, 1000 }) {
			CAPTURE(fps);
			const LocalVector<Vector3> independent = swing(spring, fps);
			CHECK(independent[independent.size() - 1].is_finite());
			CHECK(Math::rad_to_deg(independent[independent.size() - 1].angle_to(official[official.size() - 1])) < 1.5);
		}
	}
}

} // namespace TestForkSpringBones

#endif // _3D_DISABLED
