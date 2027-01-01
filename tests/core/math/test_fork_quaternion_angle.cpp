/**************************************************************************/
/*  test_fork_quaternion_angle.cpp                                        */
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

TEST_FORCE_LINK(test_fork_quaternion_angle)

#include "core/math/basis.h"
#include "core/math/quaternion.h"
#include "core/math/random_pcg.h"

namespace TestForkQuaternionAngle {

static double exact_angle(const Quaternion &p_q) {
	const double x = p_q.x, y = p_q.y, z = p_q.z;
	return 2.0 * std::atan2(std::sqrt(x * x + y * y + z * z), (double)p_q.w);
}

static double exact_angle_between(const Quaternion &p_a, const Quaternion &p_b) {
	const double ax = -p_a.x, ay = -p_a.y, az = -p_a.z, aw = p_a.w;
	const double bx = p_b.x, by = p_b.y, bz = p_b.z, bw = p_b.w;
	const double x = aw * bx + ax * bw + ay * bz - az * by;
	const double y = aw * by + ay * bw + az * bx - ax * bz;
	const double z = aw * bz + az * bw + ax * by - ay * bx;
	const double w = aw * bw - ax * bx - ay * by - az * bz;
	return 2.0 * std::atan2(std::sqrt(x * x + y * y + z * z), std::abs(w));
}

TEST_CASE("[Fork][Quaternion] Angles and axes are accurate at every size") {
	RandomPCG rng(11);
	double worst_angle = 0.0;
	double worst_between = 0.0;
	double worst_axis = 0.0;
	double worst_pair_axis = 0.0;
	double worst_basis = 0.0;
	for (int i = 0; i < 20000; i++) {
		const Vector3 axis = Vector3(rng.randfn(0.0f, 1.0f), rng.randfn(0.0f, 1.0f), rng.randfn(0.0f, 1.0f)).normalized();
		// From 0.00001 to 359 degrees, spread evenly over the orders of magnitude.
		const double degrees = std::pow(10.0, -5.0 + rng.randd() * 7.555);
		const Quaternion q(axis, Math::deg_to_rad(degrees));
		worst_angle = MAX(worst_angle, std::abs(q.get_angle() - exact_angle(q)));
		worst_axis = MAX(worst_axis, (double)(q.get_axis() - axis).length());
		Vector3 pair_axis;
		real_t pair_angle;
		q.get_axis_angle(pair_axis, pair_angle);
		worst_pair_axis = MAX(worst_pair_axis, (double)(pair_axis - axis).length() + std::abs(pair_angle - exact_angle(q)));

		const Quaternion from = Quaternion(Vector3(rng.randfn(0.0f, 1.0f), rng.randfn(0.0f, 1.0f), rng.randfn(0.0f, 1.0f)).normalized(), rng.randf() * 6.0f);
		const Quaternion to = q * from;
		worst_between = MAX(worst_between, std::abs(from.angle_to(to) - exact_angle_between(from, to)));

		if (degrees > 0.001 && degrees < 179.9) {
			Vector3 basis_axis;
			real_t basis_angle;
			Basis(axis, Math::deg_to_rad(degrees)).get_axis_angle(basis_axis, basis_angle);
			worst_basis = MAX(worst_basis, std::abs(basis_angle - Math::deg_to_rad(degrees)));
		}
	}
	CHECK(Math::rad_to_deg(worst_angle) < 1e-4);
	CHECK(Math::rad_to_deg(worst_between) < 1e-4);
	CHECK(Math::rad_to_deg(worst_basis) < 1e-4);
	CHECK(worst_axis < 1e-4);
	CHECK(worst_pair_axis < 1e-4);

	const Quaternion identity;
	Vector3 axis;
	real_t angle;
	identity.get_axis_angle(axis, angle);
	CHECK(angle == 0);
	CHECK(axis.is_finite());
	CHECK(identity.get_axis() == Vector3());
	CHECK(identity.angle_to(Quaternion(0, 0, 0, -1)) == 0);
}

} // namespace TestForkQuaternionAngle
