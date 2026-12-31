/**************************************************************************/
/*  test_fork_triangulate_polygon.cpp                                     */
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

TEST_FORCE_LINK(test_fork_triangulate_polygon)

#include "core/math/geometry_2d.h"
#include "core/math/random_pcg.h"

namespace TestForkTriangulatePolygon {

TEST_CASE("[Fork][Geometry2D] Triangulate star polygons at every scale") {
	RandomPCG rng(9);
	for (const double size : { 0.0001, 0.001, 0.01, 0.03, 1.0, 1000.0 }) {
		int wrong = 0;
		for (int i = 0; i < 500; i++) {
			Vector<Vector2> polygon;
			const int count = 5 + (int)(rng.rand() % 20);
			for (int j = 0; j < count; j++) {
				polygon.push_back(Vector2::from_angle(j * Math::TAU / count) * size * (0.3 + 0.7 * rng.randd()));
			}
			double expected = 0.0;
			for (int j = 0; j < count; j++) {
				const Vector2 a = polygon[j], b = polygon[(j + 1) % count];
				expected += ((double)a.x * b.y - (double)a.y * b.x) * 0.5;
			}
			const Vector<int> indices = Geometry2D::triangulate_polygon(polygon);
			double area = 0.0;
			for (int j = 0; j < indices.size(); j += 3) {
				const Vector2 a = polygon[indices[j]], b = polygon[indices[j + 1]], c = polygon[indices[j + 2]];
				area += std::abs(((double)b.x - a.x) * ((double)c.y - a.y) - ((double)b.y - a.y) * ((double)c.x - a.x)) * 0.5;
			}
			if (indices.size() != (count - 2) * 3 || std::abs(area / expected - 1.0) > 1e-3) {
				wrong++;
			}
		}
		CHECK_MESSAGE(wrong == 0, vformat("Polygon size %f, wrong %d of 500.", size, wrong));
	}
}

TEST_CASE("[Fork][Geometry2D] Small polygons with aligned vertices still triangulate") {
	Vector<Vector2> polygon = { Vector2(0, 0), Vector2(0.005, 0), Vector2(0.01, 0), Vector2(0.01, 0.01), Vector2(0.005, 0.01), Vector2(0, 0.01) };
	CHECK(Geometry2D::triangulate_polygon(polygon).size() == 12);
}

} // namespace TestForkTriangulatePolygon
