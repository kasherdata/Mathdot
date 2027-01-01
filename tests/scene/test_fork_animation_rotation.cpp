/**************************************************************************/
/*  test_fork_animation_rotation.cpp                                      */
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

TEST_FORCE_LINK(test_fork_animation_rotation)

#include "core/math/random_pcg.h"
#include "scene/resources/animation.h"

namespace TestForkAnimationRotation {

static Vector3 random_axis(RandomPCG &r_rng) {
	return Vector3(r_rng.randfn(0.0f, 1.0f), r_rng.randfn(0.0f, 1.0f), r_rng.randfn(0.0f, 1.0f)).normalized();
}

static Ref<Animation> make_rotation(const Quaternion &p_a, const Quaternion &p_b, const Quaternion &p_c) {
	Ref<Animation> animation;
	animation.instantiate();
	animation->set_length(2);
	animation->add_track(Animation::TYPE_ROTATION_3D);
	animation->rotation_track_insert_key(0, 0, p_a);
	animation->rotation_track_insert_key(0, 1, p_b);
	animation->rotation_track_insert_key(0, 2, p_c);
	return animation;
}

TEST_CASE("[Fork][Animation] Optimize compares the real relative rotations") {
	RandomPCG rng(7);
	double worst = 0.0;
	int spin_kept = 0;
	int flipped_kept = 0;
	int turn_dropped = 0;
	for (int i = 0; i < 300; i++) {
		const Quaternion q0 = Quaternion(random_axis(rng), rng.randf() * 6.0f);
		const Quaternion q1 = (Quaternion(random_axis(rng), 0.5) * q0).normalized();
		const Quaternion q2 = (Quaternion(random_axis(rng), 0.5) * q1).normalized();
		Ref<Animation> animation = make_rotation(q0, q1, q2);
		animation->optimize();
		const Quaternion got = animation->rotation_track_interpolate(0, 1.0);
		const Quaternion diff = got.inverse() * q1;
		worst = MAX(worst, 2.0 * Math::atan2((double)Vector3(diff.x, diff.y, diff.z).length(), (double)Math::abs(diff.w)));

		// A steady spin needs only its first and last keys.
		const Vector3 axis = random_axis(rng);
		const Quaternion s1 = (Quaternion(axis, 0.3) * q0).normalized();
		const Quaternion s2 = (Quaternion(axis, 0.6) * q0).normalized();
		animation = make_rotation(q0, s1, s2);
		animation->optimize();
		spin_kept += animation->track_get_key_count(0) == 3;
		// q and -q are the same rotation.
		animation = make_rotation(q0, Quaternion(-s1.x, -s1.y, -s1.z, -s1.w), s2);
		animation->optimize();
		flipped_kept += animation->track_get_key_count(0) == 3;
		// More than half a turn in total can't be stored in two keys.
		animation = make_rotation(q0, (Quaternion(axis, 2.0) * q0).normalized(), (Quaternion(axis, 4.0) * q0).normalized());
		animation->optimize();
		turn_dropped += animation->track_get_key_count(0) != 3;
	}
	// The default allowed angular error is 0.01 radians.
	CHECK(Math::rad_to_deg(worst) < 0.6);
	CHECK(spin_kept == 0);
	CHECK(flipped_kept == 0);
	CHECK(turn_dropped == 0);
}

TEST_CASE("[Fork][Animation] Optimize keeps long rotation tracks within the allowed error") {
	RandomPCG rng(12);
	for (const double degrees_per_key : { 0.02, 0.5, 6.0, 30.0, 45.0, 90.0, 120.0 }) {
		for (const bool wander : { false, true }) {
			double worst = 0.0;
			int kept = 0;
			for (int track = 0; track < 10; track++) {
				Ref<Animation> animation;
				animation.instantiate();
				animation->set_length(10);
				animation->add_track(Animation::TYPE_ROTATION_3D);
				Vector<Quaternion> keys;
				Quaternion q(random_axis(rng), rng.randf());
				Vector3 axis = random_axis(rng);
				for (int i = 0; i < 300; i++) {
					keys.push_back(q);
					animation->rotation_track_insert_key(0, i / 30.0, q);
					if (wander) {
						axis = (axis + random_axis(rng) * 0.2).normalized();
					}
					q = (Quaternion(axis, Math::deg_to_rad(degrees_per_key)) * q).normalized();
				}
				animation->optimize();
				kept += animation->track_get_key_count(0);
				for (int i = 0; i < 300; i++) {
					const Quaternion got = animation->rotation_track_interpolate(0, i / 30.0);
					const Quaternion diff = got.inverse() * keys[i];
					worst = MAX(worst, 2.0 * Math::atan2((double)Vector3(diff.x, diff.y, diff.z).length(), (double)Math::abs(diff.w)));
				}
			}
			CHECK_MESSAGE(Math::rad_to_deg(worst) < 0.6, vformat("%f degrees per key, wander %s: worst error %f degrees.", degrees_per_key, wander, Math::rad_to_deg(worst)));
			if (!wander && degrees_per_key < 80.0) {
				CHECK_MESSAGE(kept < 10 * 300 * 0.7, vformat("%f degrees per key: kept %d of 3000.", degrees_per_key, kept));
			}
		}
	}
}

} // namespace TestForkAnimationRotation
