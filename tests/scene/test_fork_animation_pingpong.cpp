/**************************************************************************/
/*  test_fork_animation_pingpong.cpp                                      */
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

TEST_FORCE_LINK(test_fork_animation_pingpong)

#ifndef _3D_DISABLED

#include "scene/3d/node_3d.h"
#include "scene/animation/animation_blend_tree.h"
#include "scene/animation/animation_player.h"
#include "scene/animation/animation_tree.h"
#include "scene/main/scene_tree.h"
#include "scene/main/window.h"

namespace TestForkAnimationPingpong {

// A clip that moves, turns and grows from its first to its last second.
Ref<Animation> make_clip(double p_length, const Vector3 &p_end, Animation::LoopMode p_loop_mode = Animation::LOOP_PINGPONG) {
	Ref<Animation> animation;
	animation.instantiate();
	animation->set_length(p_length);
	animation->set_loop_mode(p_loop_mode);
	animation->add_track(Animation::TYPE_POSITION_3D);
	animation->add_track(Animation::TYPE_ROTATION_3D);
	animation->add_track(Animation::TYPE_SCALE_3D);
	for (int i = 0; i < 3; i++) {
		animation->track_set_path(i, NodePath("Target"));
	}
	animation->position_track_insert_key(0, 0.0, Vector3());
	animation->position_track_insert_key(0, p_length, p_end);
	animation->rotation_track_insert_key(1, 0.0, Quaternion());
	animation->rotation_track_insert_key(1, p_length, Quaternion(Vector3(0, 1, 0), 1.0));
	animation->scale_track_insert_key(2, 0.0, Vector3(1, 1, 1));
	animation->scale_track_insert_key(2, p_length, Vector3(2, 3, 4));
	return animation;
}

template <typename T>
struct Stage {
	Node3D *root = memnew(Node3D);
	Node3D *target = memnew(Node3D);
	T *mixer = memnew(T);
	Ref<AnimationLibrary> library;

	Stage() {
		SceneTree::get_singleton()->get_root()->add_child(root);
		target->set_name("Target");
		root->add_child(target);
		root->add_child(mixer);
		mixer->set_callback_mode_process(AnimationMixer::ANIMATION_CALLBACK_MODE_PROCESS_MANUAL);
		mixer->set_root_motion_track(NodePath("Target"));
		library.instantiate();
		library->add_animation("a", make_clip(1.0, Vector3(1, 0, 0)));
		library->add_animation("b", make_clip(0.7, Vector3(0, 0, 3)));
		mixer->add_animation_library("", library);
	}
	~Stage() {
		memdelete(root);
	}
};

// Root motion has to be the way between the poses before and after a step.
void check_motion(AnimationMixer *p_mixer, double p_step, int p_steps, bool p_check_rotation = true) {
	real_t worst_position = 0.0;
	real_t worst_rotation = 0.0;
	real_t worst_scale = 0.0;
	Vector3 position = p_mixer->get_root_motion_position_accumulator();
	Quaternion rotation = p_mixer->get_root_motion_rotation_accumulator();
	Vector3 scale = p_mixer->get_root_motion_scale_accumulator();
	for (int i = 0; i < p_steps; i++) {
		p_mixer->advance(p_step);
		const Vector3 new_position = p_mixer->get_root_motion_position_accumulator();
		const Quaternion new_rotation = p_mixer->get_root_motion_rotation_accumulator();
		const Vector3 new_scale = p_mixer->get_root_motion_scale_accumulator();
		worst_position = MAX(worst_position, (new_position - position).distance_to(p_mixer->get_root_motion_position()));
		worst_rotation = MAX(worst_rotation, (rotation.inverse() * new_rotation).normalized().angle_to(p_mixer->get_root_motion_rotation().normalized()));
		worst_scale = MAX(worst_scale, (new_scale - scale).distance_to(p_mixer->get_root_motion_scale()));
		position = new_position;
		rotation = new_rotation;
		scale = new_scale;
	}
	CHECK(worst_position < 0.0001);
	if (p_check_rotation) {
		CHECK(worst_rotation < 0.002);
	}
	CHECK(worst_scale < 0.0001);
}

const double STEPS[] = { 1.0 / 60.0, 0.03, 0.125, 0.45, 1.3, 2.25, 5.6 };

// The direction fix comes from issue 17 of MrRenter.
TEST_CASE("[SceneTree][Fork][AnimationPlayer] A ping-pong animation goes on in the right direction after a long step") {
	for (const double speed : { 1.0, -1.0, 0.5 }) {
		for (const bool section : { false, true }) {
			for (int i = 1; i <= 48; i++) {
				const double step = i * 0.125;
				double positions[2];
				for (int partitioned = 0; partitioned < 2; partitioned++) {
					Stage<AnimationPlayer> stage;
					stage.mixer->set_speed_scale(speed);
					if (section) {
						stage.mixer->play_section("a", 0.25, 0.75);
					} else {
						stage.mixer->play("a");
					}
					stage.mixer->seek(0.3125, true);
					const int parts = partitioned ? i * 4 : 1;
					for (int j = 0; j < parts; j++) {
						stage.mixer->advance(step / parts);
					}
					stage.mixer->advance(0.03125);
					positions[partitioned] = stage.mixer->get_current_animation_position();
				}
				CHECK_MESSAGE(positions[0] == doctest::Approx(positions[1]), vformat("Speed %f, step %f.", speed, step));
			}
		}
	}
}

TEST_CASE("[SceneTree][Fork][AnimationTree] A ping-pong animation goes on in the right direction after a long step") {
	for (int i = 1; i <= 48; i++) {
		const double step = i * 0.125;
		double positions[2];
		for (int partitioned = 0; partitioned < 2; partitioned++) {
			Stage<AnimationTree> stage;
			Ref<AnimationNodeAnimation> node;
			node.instantiate();
			node->set_animation("a");
			stage.mixer->set_root_animation_node(node);
			stage.mixer->set_active(true);
			stage.mixer->advance(0.0);
			stage.mixer->advance(0.3125);
			const int parts = partitioned ? i * 4 : 1;
			for (int j = 0; j < parts; j++) {
				stage.mixer->advance(step / parts);
			}
			stage.mixer->advance(0.03125);
			positions[partitioned] = stage.mixer->get("parameters/current_position");
		}
		CHECK_MESSAGE(positions[0] == doctest::Approx(positions[1]), vformat("Step %f.", step));
	}
}

TEST_CASE("[SceneTree][Fork][AnimationPlayer] Root motion of a ping-pong animation turns with it") {
	for (const double step : STEPS) {
		for (const double speed : { 1.0, -1.0 }) {
			Stage<AnimationPlayer> stage;
			stage.mixer->set_speed_scale(speed);
			stage.mixer->play("a");
			stage.mixer->advance(0.0);
			check_motion(stage.mixer, step, 200);
			stage.mixer->play_section("a", 0.25, 0.75);
			stage.mixer->advance(0.0);
			check_motion(stage.mixer, step, 200);
		}
	}
}

TEST_CASE("[SceneTree][Fork][AnimationPlayer] Root motion has no jumps while two ping-pong animations fade") {
	Stage<AnimationPlayer> stage;
	stage.mixer->play("a");
	stage.mixer->advance(0.0);
	stage.mixer->advance(0.9);
	stage.mixer->play("b", 1.5);
	real_t longest = 0.0;
	for (int i = 0; i < 200; i++) {
		stage.mixer->advance(0.03);
		longest = MAX(longest, stage.mixer->get_root_motion_position().length());
	}
	// The faster animation moves 3 meters in 0.7 seconds.
	CHECK(longest <= 0.03 * 3.0 / 0.7 + 0.0001);
}

TEST_CASE("[SceneTree][Fork][AnimationTree] Root motion of a ping-pong animation turns with it") {
	for (const double step : STEPS) {
		for (const AnimationNodeAnimation::PlayMode play_mode : { AnimationNodeAnimation::PLAY_MODE_FORWARD, AnimationNodeAnimation::PLAY_MODE_BACKWARD }) {
			for (int timeline = 0; timeline < 3; timeline++) {
				Stage<AnimationTree> stage;
				Ref<AnimationNodeAnimation> node;
				node.instantiate();
				node->set_animation("a");
				node->set_play_mode(play_mode);
				if (timeline > 0) {
					node->set_use_custom_timeline(true);
					node->set_loop_mode(Animation::LOOP_PINGPONG);
					node->set_timeline_length(timeline == 1 ? 2.5 : 0.6);
					node->set_stretch_time_scale(timeline == 1);
					node->set_start_offset(timeline == 1 ? 0.0 : 0.2);
				}
				stage.mixer->set_root_animation_node(node);
				stage.mixer->set_active(true);
				stage.mixer->advance(0.0);
				check_motion(stage.mixer, step, 200);
			}
		}
	}
}

TEST_CASE("[SceneTree][Fork][AnimationTree] Root motion of blended ping-pong animations turns with them") {
	for (const double step : STEPS) {
		Stage<AnimationTree> stage;
		Ref<AnimationNodeBlendTree> blend_tree;
		blend_tree.instantiate();
		for (const char *name : { "a", "b" }) {
			Ref<AnimationNodeAnimation> node;
			node.instantiate();
			node->set_animation(name);
			blend_tree->add_node(name, node);
		}
		Ref<AnimationNodeBlend2> blend;
		blend.instantiate();
		blend_tree->add_node("blend", blend);
		blend_tree->connect_node("blend", 0, "a");
		blend_tree->connect_node("blend", 1, "b");
		blend_tree->connect_node("output", 0, "blend");
		stage.mixer->set_root_animation_node(blend_tree);
		stage.mixer->set("parameters/blend/blend_amount", 0.3);
		stage.mixer->set_active(true);
		stage.mixer->advance(0.0);
		check_motion(stage.mixer, step, 200, false); // Turns of two animations are added one by one, which isn't exact.
	}
}

TEST_CASE("[SceneTree][Fork][AnimationTree] Local root motion of a ping-pong animation has no jumps") {
	Stage<AnimationTree> stage;
	stage.mixer->set_root_motion_local(true);
	Ref<AnimationNodeAnimation> node;
	node.instantiate();
	node->set_animation("a");
	stage.mixer->set_root_animation_node(node);
	stage.mixer->set_active(true);
	stage.mixer->advance(0.0);
	real_t longest = 0.0;
	for (int i = 0; i < 200; i++) {
		stage.mixer->advance(0.03);
		longest = MAX(longest, stage.mixer->get_root_motion_position().length());
	}
	CHECK(longest <= 0.0301);
}

TEST_CASE("[SceneTree][Fork][AnimationMixer] Root motion of a repeating animation still goes on over its end") {
	for (const double step : STEPS) {
		Stage<AnimationPlayer> stage;
		stage.library->add_animation("walk", make_clip(1.0, Vector3(1, 0, 0), Animation::LOOP_LINEAR));
		stage.mixer->play("walk");
		stage.mixer->advance(0.0);
		real_t worst = 0.0;
		for (int i = 0; i < 100; i++) {
			stage.mixer->advance(step);
			worst = MAX(worst, Math::abs(stage.mixer->get_root_motion_position().x - (real_t)step));
		}
		CHECK(worst < 0.0001);
	}
}

} // namespace TestForkAnimationPingpong

#endif // _3D_DISABLED
