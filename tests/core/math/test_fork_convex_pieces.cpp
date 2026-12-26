/**************************************************************************/
/*  test_fork_convex_pieces.cpp                                           */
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

TEST_FORCE_LINK(test_fork_convex_pieces)

#include "core/math/geometry_2d.h"
#include "core/math/random_pcg.h"

namespace TestForkConvexPieces {

static double get_area(const Vector<Vector2> &p_polygon) {
	double area = 0.0;
	for (int i = 0; i < p_polygon.size(); i++) {
		area += p_polygon[i].cross(p_polygon[(i + 1) % p_polygon.size()]) * 0.5;
	}
	return area;
}

static double get_deepest_dent(const Vector<Vector2> &p_polygon, double p_area) {
	double deepest = 0.0;
	const int count = p_polygon.size();
	for (int i = 0; i < count; i++) {
		const Vector2 a = p_polygon[(i + 1) % count] - p_polygon[i];
		const Vector2 b = p_polygon[(i + 2) % count] - p_polygon[(i + 1) % count];
		deepest = MAX(deepest, -a.cross(b) * SIGN(p_area));
	}
	return deepest;
}

TEST_CASE("[Fork][Geometry2D] Polygons are split into the fewest convex pieces") {
	// A row of teeth, with as many notches between them.
	Vector<Vector2> comb = { Vector2(0, 0), Vector2(10, 0) };
	for (int i = 9; i > 0; i--) {
		comb.push_back(Vector2(i + 0.5, 3));
		comb.push_back(Vector2(i, 1 + 0.01 * i * (10 - i)));
	}
	comb.push_back(Vector2(0.5, 3));
	CHECK(Geometry2D::decompose_polygon_in_convex(comb).size() == 11);

	RandomPCG random(1);
	int pieces = 0;
	double worst_area = 0.0;
	double worst_dent = 0.0;
	for (int test = 0; test < 2000; test++) {
		// Random outlines that never cross themselves, both ways around.
		const int count = 8 + random.rand(33);
		const double scale = test % 3 == 0 ? 0.05 : (test % 3 == 1 ? 1.0 : 100.0);
		Vector<Vector2> polygon;
		for (int i = 0; i < count; i++) {
			const double angle = Math::TAU * (i + 0.8 * random.randf()) / count;
			polygon.push_back(Vector2::from_angle(test % 2 ? angle : -angle) * (0.3 + 0.7 * random.randf()) * scale);
		}
		const Vector<Vector<Vector2>> parts = Geometry2D::decompose_polygon_in_convex(polygon);
		pieces += parts.size();
		double area = 0.0;
		for (const Vector<Vector2> &part : parts) {
			const double part_area = get_area(part);
			area += Math::abs(part_area);
			worst_dent = MAX(worst_dent, get_deepest_dent(part, part_area) / (scale * scale));
		}
		worst_area = MAX(worst_area, Math::abs(area / Math::abs(get_area(polygon)) - 1.0));
	}
	CHECK(worst_area < 0.0001);
	CHECK(worst_dent < 0.0001);
	// The quick method needs more than 20,000.
	CHECK(pieces < 18000);
}

} // namespace TestForkConvexPieces
