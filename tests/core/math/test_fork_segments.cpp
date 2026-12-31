/**************************************************************************/
/*  test_fork_segments.cpp                                                */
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

TEST_FORCE_LINK(test_fork_segments)

#include "core/math/geometry_3d.h"
#include "core/math/random_pcg.h"

namespace TestForkSegments {

struct Vec {
	double x, y, z;
	Vec(double p_x, double p_y, double p_z) :
			x(p_x), y(p_y), z(p_z) {}
	Vec(const Vector3 &p_v) :
			x(p_v.x), y(p_v.y), z(p_v.z) {}
	Vec operator-(const Vec &p_o) const { return Vec(x - p_o.x, y - p_o.y, z - p_o.z); }
	Vec along(const Vec &p_dir, double p_t) const { return Vec(x + p_dir.x * p_t, y + p_dir.y * p_t, z + p_dir.z * p_t); }
	double dot(const Vec &p_o) const { return x * p_o.x + y * p_o.y + z * p_o.z; }
	double length() const { return std::sqrt(dot(*this)); }
};

static double point_to_segment(const Vec &p_point, const Vec &p_a, const Vec &p_b) {
	const Vec d = p_b - p_a;
	const double len = d.dot(d);
	const double t = len > 0 ? CLAMP((p_point - p_a).dot(d) / len, 0.0, 1.0) : 0.0;
	return (p_point - p_a.along(d, t)).length();
}

// The closest pair either includes an endpoint or is where the two lines pass each other.
static double reference_distance(const Vec &p_p0, const Vec &p_p1, const Vec &p_q0, const Vec &p_q1) {
	double best = MIN(MIN(point_to_segment(p_p0, p_q0, p_q1), point_to_segment(p_p1, p_q0, p_q1)),
			MIN(point_to_segment(p_q0, p_p0, p_p1), point_to_segment(p_q1, p_p0, p_p1)));
	const Vec p = p_p1 - p_p0, q = p_q1 - p_q0, r = p_p0 - p_q0;
	const double a = p.dot(p), b = p.dot(q), c = q.dot(q), d = p.dot(r), e = q.dot(r);
	const double det = a * c - b * b;
	if (det > 0) {
		const double s = (b * e - c * d) / det;
		const double t = (a * e - b * d) / det;
		if (s >= 0 && s <= 1 && t >= 0 && t <= 1) {
			best = MIN(best, (p_p0.along(p, s) - p_q0.along(q, t)).length());
		}
	}
	return best;
}

TEST_CASE("[Fork][Geometry3D] Closest points between segments at every scale") {
	RandomPCG rng(3);
	for (const double size : { 0.001, 0.01, 0.05, 0.1, 1.0, 10.0, 1000.0 }) {
		double worst = 0.0;
		for (int i = 0; i < 20000; i++) {
			auto point = [&]() { return Vector3(rng.randf(), rng.randf(), rng.randf()) * size; };
			const Vector3 p0 = point(), p1 = point(), q0 = point();
			Vector3 q1 = point();
			if (i % 2) {
				// Nearly parallel, down to exactly parallel.
				q1 = q0 + (p1 - p0) * (rng.randf() * 2.0f - 1.0f) + (q1 - q0) * std::pow(10.0, -1.0 - rng.randd() * 7.0);
			}
			Vector3 on_p, on_q;
			Geometry3D::get_closest_points_between_segments(p0, p1, q0, q1, on_p, on_q);
			worst = MAX(worst, (Vec(on_p) - Vec(on_q)).length() - reference_distance(p0, p1, q0, q1));
			worst = MAX(worst, point_to_segment(on_p, p0, p1));
			worst = MAX(worst, point_to_segment(on_q, q0, q1));
		}
		CHECK_MESSAGE(worst / size < 5e-5, vformat("Box size %f, worst error %f of the box.", size, worst / size));
	}
}

TEST_CASE("[Fork][Geometry3D] Closest points when a segment is a single point") {
	Vector3 on_p, on_q;
	const Vector3 a(1, 2, 3), b(0, 0, 0), c(4, 0, 0);
	Geometry3D::get_closest_points_between_segments(a, a, b, b, on_p, on_q);
	CHECK(on_p == a);
	CHECK(on_q == b);
	Geometry3D::get_closest_points_between_segments(a, a, b, c, on_p, on_q);
	CHECK(on_p == a);
	CHECK(on_q.is_equal_approx(Vector3(1, 0, 0)));
	Geometry3D::get_closest_points_between_segments(b, c, a, a, on_p, on_q);
	CHECK(on_p.is_equal_approx(Vector3(1, 0, 0)));
	CHECK(on_q == a);
}

} // namespace TestForkSegments
