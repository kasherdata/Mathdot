/**************************************************************************/
/*  test_fork_curve_up_vectors.cpp                                        */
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

TEST_FORCE_LINK(test_fork_curve_up_vectors)

#include "scene/resources/curve.h"

namespace TestForkCurveUpVectors {

static Ref<Curve3D> make_curve(double p_interval) {
	Ref<Curve3D> curve;
	curve.instantiate();
	curve->set_bake_interval(p_interval);
	curve->add_point(Vector3(0, 0, 0), Vector3(), Vector3(0, 3, 4));
	curve->add_point(Vector3(8, 5, 2), Vector3(-1, -4, 3), Vector3(1, 4, -3));
	curve->add_point(Vector3(3, 12, -6), Vector3(4, 1, 1), Vector3(-4, -1, -1));
	curve->add_point(Vector3(-5, 4, -2), Vector3(-1, 5, -3), Vector3());
	return curve;
}

TEST_CASE("[Fork][Curve3D] Up vectors are the same with few and with many points") {
	const PackedVector3Array fine = make_curve(0.01)->get_baked_up_vectors();
	const PackedVector3Array coarse = make_curve(2.0)->get_baked_up_vectors();
	REQUIRE(coarse.size() < 60);
	CHECK(fine[fine.size() - 1].angle_to(coarse[coarse.size() - 1]) < Math::deg_to_rad(0.3));
}

TEST_CASE("[Fork][Curve3D] Up vectors stay upright and at right angles") {
	const Ref<Curve3D> curve = make_curve(0.2);
	const PackedVector3Array ups = curve->get_baked_up_vectors();
	const PackedVector3Array points = curve->get_baked_points();
	for (int i = 1; i < ups.size() - 1; i++) {
		CHECK(ups[i].length() == doctest::Approx(1.0));
		CHECK(Math::abs(ups[i].dot((points[i + 1] - points[i - 1]).normalized())) < 0.05);
	}
	// Corners and doubled points.
	Ref<Curve3D> corners;
	corners.instantiate();
	for (const Vector3 &point : { Vector3(0, 0, 0), Vector3(1, 0, 0), Vector3(1, 0, 0), Vector3(1, 0, 1), Vector3(0, 0, 1) }) {
		corners->add_point(point);
	}
	for (const Vector3 &up : corners->get_baked_up_vectors()) {
		CHECK(up.is_equal_approx(Vector3(0, 1, 0)));
	}
}

} // namespace TestForkCurveUpVectors
