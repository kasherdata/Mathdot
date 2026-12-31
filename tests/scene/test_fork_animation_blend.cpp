/**************************************************************************/
/*  test_fork_animation_blend.cpp                                         */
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

TEST_FORCE_LINK(test_fork_animation_blend)

#ifndef _3D_DISABLED

#include "core/math/random_pcg.h"
#include "scene/3d/node_3d.h"
#include "scene/animation/animation_blend_tree.h"
#include "scene/animation/animation_tree.h"
#include "scene/main/scene_tree.h"
#include "scene/main/window.h"

namespace TestForkAnimationBlend {

// Plays one-key rotation animations named "a", "b", "c" and "d" through a blend tree.
struct Blender {
	Node3D *root = memnew(Node3D);
	Node3D *target = memnew(Node3D);
	AnimationTree *tree = memnew(AnimationTree);
	Ref<AnimationLibrary> library;
	Ref<AnimationNodeBlendTree> blend_tree;
	Quaternion rest;

	void set_rotation(const StringName &p_name, const Quaternion &p_rotation) {
		Ref<Animation> animation = library->has_animation(p_name) ? library->get_animation(p_name) : Ref<Animation>();
		if (animation.is_null()) {
			animation.instantiate();
			animation->add_track(Animation::TYPE_ROTATION_3D);
			animation->track_set_path(0, NodePath("Target"));
			library->add_animation(p_name, animation);
		}
		animation->rotation_track_insert_key(0, 0.0, p_rotation);
	}

	// Rotations are given relative to the rest.
	void set_clip(const StringName &p_name, const Quaternion &p_rotation) {
		set_rotation(p_name, (rest * p_rotation).normalized());
	}

	void add_node(const StringName &p_name, const Ref<AnimationNode> &p_node, const Vector<StringName> &p_inputs) {
		blend_tree->add_node(p_name, p_node);
		for (int i = 0; i < p_inputs.size(); i++) {
			blend_tree->connect_node(p_name, i, p_inputs[i]);
		}
	}

	Quaternion get_result() {
		tree->advance(0.0);
		return (rest.inverse() * target->get_quaternion()).normalized();
	}

	Blender(const Quaternion &p_rest = Quaternion()) :
			rest(p_rest) {
		SceneTree::get_singleton()->get_root()->add_child(root);
		target->set_name("Target");
		root->add_child(target);
		root->add_child(tree);
		tree->set_callback_mode_process(AnimationMixer::ANIMATION_CALLBACK_MODE_PROCESS_MANUAL);
		library.instantiate();
		tree->add_animation_library("", library);
		set_rotation("RESET", rest);
		blend_tree.instantiate();
		for (const char *name : { "a", "b", "c", "d" }) {
			set_clip(name, Quaternion());
			Ref<AnimationNodeAnimation> node;
			node.instantiate();
			node->set_animation(name);
			blend_tree->add_node(name, node);
		}
	}

	void start(const StringName &p_last) {
		blend_tree->connect_node("output", 0, p_last);
		tree->set_root_animation_node(blend_tree);
		tree->set_active(true);
	}

	~Blender() {
		memdelete(root);
	}
};

template <typename T>
Ref<T> make_node() {
	Ref<T> node;
	node.instantiate();
	return node;
}

Quaternion random_rotation(RandomPCG &p_rng, real_t p_max_angle) {
	const Vector3 axis = Vector3(p_rng.randfn(0.0, 1.0), p_rng.randfn(0.0, 1.0), p_rng.randfn(0.0, 1.0)).normalized();
	return Quaternion(axis, p_rng.random(0.0f, (float)p_max_angle));
}

real_t get_difference(const Quaternion &p_a, const Quaternion &p_b) {
	const Quaternion d = p_a.inverse() * p_b;
	return Math::rad_to_deg(2 * Math::atan2(Vector3(d.x, d.y, d.z).length(), Math::abs(d.w)));
}

TEST_CASE("[SceneTree][Fork][AnimationTree] Blending two rotations is a slerp, whichever comes first") {
	RandomPCG rng(1);
	Blender blender(Quaternion(Vector3(1, 2, 3).normalized(), 1.0));
	blender.add_node("blend", make_node<AnimationNodeBlend2>(), { "a", "b" });
	blender.start("blend");

	real_t worst = 0.0;
	real_t worst_swapped = 0.0;
	for (int i = 0; i < 200; i++) {
		const Quaternion a = random_rotation(rng, Math::PI / 2);
		const Quaternion b = random_rotation(rng, Math::PI / 2);
		const real_t amount = rng.randf();
		blender.set_clip("a", a);
		blender.set_clip("b", b);
		blender.tree->set("parameters/blend/blend_amount", amount);
		const Quaternion result = blender.get_result();
		worst = MAX(worst, get_difference(result, a.slerp(b, amount)));

		blender.set_clip("a", b);
		blender.set_clip("b", a);
		blender.tree->set("parameters/blend/blend_amount", 1.0 - amount);
		worst_swapped = MAX(worst_swapped, get_difference(result, blender.get_result()));
	}
	CHECK_MESSAGE(worst < 0.01, "Degrees away from slerp: ", worst);
	CHECK_MESSAGE(worst_swapped < 0.01, "Degrees between both orders: ", worst_swapped);
}

TEST_CASE("[SceneTree][Fork][AnimationTree] Blending four rotations gives their average in any order") {
	RandomPCG rng(2);
	Blender blender;
	blender.add_node("ab", make_node<AnimationNodeBlend2>(), { "a", "b" });
	blender.add_node("cd", make_node<AnimationNodeBlend2>(), { "c", "d" });
	blender.add_node("blend", make_node<AnimationNodeBlend2>(), { "ab", "cd" });
	blender.start("blend");
	const StringName names[4] = { "a", "b", "c", "d" };

	real_t worst = 0.0;
	real_t worst_swapped = 0.0;
	for (int i = 0; i < 100; i++) {
		Quaternion rotations[4];
		real_t weights[4];
		real_t total = 0.0;
		for (int j = 0; j < 4; j++) {
			rotations[j] = random_rotation(rng, Math::PI / 2);
			weights[j] = 0.05 + rng.randf();
			total += weights[j];
		}
		Quaternion results[2];
		for (int order = 0; order < 2; order++) {
			real_t w[4];
			for (int j = 0; j < 4; j++) {
				const int from = order == 0 ? j : 3 - j;
				blender.set_clip(names[j], rotations[from]);
				w[j] = weights[from] / total;
			}
			blender.tree->set("parameters/ab/blend_amount", w[1] / (w[0] + w[1]));
			blender.tree->set("parameters/cd/blend_amount", w[3] / (w[2] + w[3]));
			blender.tree->set("parameters/blend/blend_amount", w[2] + w[3]);
			results[order] = blender.get_result();
		}
		worst_swapped = MAX(worst_swapped, get_difference(results[0], results[1]));

		// Seen from the average, the weighted differences cancel out.
		Vector3 sum;
		for (int j = 0; j < 4; j++) {
			Quaternion d = results[0].inverse() * rotations[j];
			d = d.w < 0 ? -d : d;
			sum += d.get_axis() * d.get_angle() * (weights[j] / total);
		}
		worst = MAX(worst, Math::rad_to_deg(sum.length()));
	}
	CHECK_MESSAGE(worst < 0.05, "Degrees away from the average: ", worst);
	CHECK_MESSAGE(worst_swapped < 0.01, "Degrees between both orders: ", worst_swapped);
}

TEST_CASE("[SceneTree][Fork][AnimationTree] Blending goes through the rest, not through the inverted rest") {
	Blender blender;
	blender.set_clip("a", Quaternion(Vector3(1, 0, 0), Math::deg_to_rad(170.0)));
	blender.set_clip("b", Quaternion(Vector3(1, 0, 0), Math::deg_to_rad(-170.0)));
	blender.add_node("blend", make_node<AnimationNodeBlend2>(), { "a", "b" });
	blender.start("blend");
	blender.tree->set("parameters/blend/blend_amount", 0.5);
	CHECK(get_difference(blender.get_result(), Quaternion()) < 0.01);
	blender.tree->set("parameters/blend/blend_amount", 0.25);
	CHECK(get_difference(blender.get_result(), Quaternion(Vector3(1, 0, 0), Math::deg_to_rad(85.0))) < 0.01);
}

TEST_CASE("[SceneTree][Fork][AnimationTree] Added and subtracted rotations keep their side") {
	const Quaternion a = Quaternion(Vector3(1, 0, 0), 1.2);
	const Quaternion b = Quaternion(Vector3(0, 1, 0), 0.9);
	const Quaternion c = Quaternion(Vector3(0, 0, 1), 1.1);
	const Quaternion identity;

	{
		Blender blender;
		blender.set_clip("a", a);
		blender.set_clip("b", b);
		blender.add_node("add", make_node<AnimationNodeAdd2>(), { "a", "b" });
		blender.start("add");
		blender.tree->set("parameters/add/add_amount", 0.4);
		CHECK(get_difference(blender.get_result(), a * identity.slerp(b, 0.4)) < 0.01);
		blender.tree->set("parameters/add/add_amount", -0.4);
		CHECK(get_difference(blender.get_result(), a * identity.slerp(b, -0.4)) < 0.01);
	}
	{
		Blender blender;
		blender.set_clip("a", a);
		blender.set_clip("b", b);
		blender.add_node("sub", make_node<AnimationNodeSub2>(), { "a", "b" });
		blender.start("sub");
		blender.tree->set("parameters/sub/sub_amount", 0.4);
		CHECK(get_difference(blender.get_result(), identity.slerp(b, -0.4) * a) < 0.01);
	}
	{
		Blender blender;
		blender.set_clip("a", a);
		blender.set_clip("b", b);
		blender.set_clip("c", c);
		blender.add_node("add", make_node<AnimationNodeAdd3>(), { "a", "b", "c" });
		blender.start("add");
		blender.tree->set("parameters/add/add_amount", -0.4);
		CHECK(get_difference(blender.get_result(), identity.slerp(a, 0.4) * b) < 0.01);
		blender.tree->set("parameters/add/add_amount", 0.4);
		CHECK(get_difference(blender.get_result(), b * identity.slerp(c, 0.4)) < 0.01);
	}
}

TEST_CASE("[SceneTree][Fork][AnimationTree] Adding to a blended pose starts without a jump") {
	const Quaternion a = Quaternion(Vector3(1, 0, 0), 1.4);
	const Quaternion b = Quaternion(Vector3(0, 1, 0), 1.4);
	const Quaternion c = Quaternion(Vector3(0, 0, 1), 1.1);
	Blender blender;
	blender.set_clip("a", a);
	blender.set_clip("b", b);
	blender.set_clip("c", c);
	blender.add_node("blend", make_node<AnimationNodeBlend2>(), { "a", "b" });
	blender.add_node("add", make_node<AnimationNodeAdd2>(), { "blend", "c" });
	blender.start("add");
	blender.tree->set("parameters/blend/blend_amount", 0.5);

	const Quaternion pose = a.slerp(b, 0.5);
	for (const double amount : { -0.5, -0.001, 0.0, 0.001, 0.5, 1.0 }) {
		blender.tree->set("parameters/add/add_amount", amount);
		CHECK_MESSAGE(get_difference(blender.get_result(), pose * Quaternion().slerp(c, amount)) < 0.01, "Amount: ", amount);
	}
}

} // namespace TestForkAnimationBlend

#endif // _3D_DISABLED
