/**************************************************************************/
/*  test_fork_delaunay_2d.cpp                                             */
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

TEST_FORCE_LINK(test_fork_delaunay_2d)

#include "core/math/geometry_2d.h"
#include "core/math/random_pcg.h"

namespace TestForkDelaunay2d {

static double twice_area(const Vector2 &p_a, const Vector2 &p_b, const Vector2 &p_c) {
	return ((double)p_b.x - p_a.x) * ((double)p_c.y - p_a.y) - ((double)p_b.y - p_a.y) * ((double)p_c.x - p_a.x);
}

static double hull_area(const Vector<Vector2> &p_points) {
	Vector<Vector2> hull = Geometry2D::convex_hull(p_points);
	double area = 0.0;
	for (int i = 1; i + 1 < hull.size(); i++) {
		area += twice_area(hull[0], hull[i], hull[i + 1]) * 0.5;
	}
	return std::abs(area);
}

// How far inside a triangle's circle the deepest other point lies, relative to the circle's size.
static double worst_intrusion(const Vector<Vector2> &p_points, const Vector<int> &p_indices) {
	double worst = 0.0;
	for (int i = 0; i < p_indices.size(); i += 3) {
		const Vector2 a = p_points[p_indices[i]], b = p_points[p_indices[i + 1]], c = p_points[p_indices[i + 2]];
		const double bx = (double)b.x - a.x, by = (double)b.y - a.y, cx = (double)c.x - a.x, cy = (double)c.y - a.y;
		const double d = 2.0 * (bx * cy - by * cx);
		const double ux = (cy * (bx * bx + by * by) - by * (cx * cx + cy * cy)) / d;
		const double uy = (bx * (cx * cx + cy * cy) - cx * (bx * bx + by * by)) / d;
		const double radius = std::sqrt(ux * ux + uy * uy);
		for (const Vector2 &p : p_points) {
			const double x = (double)p.x - a.x - ux, y = (double)p.y - a.y - uy;
			worst = MAX(worst, 1.0 - std::sqrt(x * x + y * y) / radius);
		}
	}
	return worst;
}

static bool is_correct(const Vector<Vector2> &p_points) {
	const Vector<int> indices = Geometry2D::triangulate_delaunay(p_points);
	double area = 0.0;
	for (int i = 0; i < indices.size(); i += 3) {
		area += std::abs(twice_area(p_points[indices[i]], p_points[indices[i + 1]], p_points[indices[i + 2]])) * 0.5;
	}
	return !indices.is_empty() && std::abs(area / hull_area(p_points) - 1.0) < 1e-6 && worst_intrusion(p_points, indices) < 1e-7;
}

TEST_CASE("[Fork][Geometry2D] Delaunay triangulation is always valid") {
	RandomPCG rng(1);
	for (const double offset : { 0.0, 5000.0 }) {
		const Vector2 shift(offset, -offset);
		int wrong_circle = 0, wrong_random = 0, wrong_grid = 0, wrong_duplicates = 0;
		for (int i = 0; i < 100; i++) {
			Vector<Vector2> circle, random, grid, duplicates;
			const int count = 4 + i % 27;
			for (int j = 0; j < count; j++) {
				circle.push_back(shift + Vector2::from_angle(j * Math::TAU / count + i));
			}
			for (int j = 0; j < 100; j++) {
				random.push_back(shift + Vector2(rng.randf(), rng.randf()));
			}
			const int columns = 2 + i % 9;
			for (int j = 0; j < columns * 6; j++) {
				grid.push_back(shift + Vector2(j % columns, j / columns) * 0.25f);
			}
			duplicates = random;
			duplicates.append_array(random);
			duplicates.append_array(grid);
			wrong_circle += !is_correct(circle);
			wrong_random += !is_correct(random);
			wrong_grid += !is_correct(grid);
			wrong_duplicates += !is_correct(duplicates);
		}
		CHECK_MESSAGE(wrong_circle == 0, vformat("Circles wrong: %d of 100.", wrong_circle));
		CHECK_MESSAGE(wrong_random == 0, vformat("Random sets wrong: %d of 100.", wrong_random));
		CHECK_MESSAGE(wrong_grid == 0, vformat("Grids wrong: %d of 100.", wrong_grid));
		CHECK_MESSAGE(wrong_duplicates == 0, vformat("Sets with duplicates wrong: %d of 100.", wrong_duplicates));
	}
}

TEST_CASE("[Fork][Geometry2D] Delaunay triangulation of degenerate input") {
	CHECK(Geometry2D::triangulate_delaunay({}).is_empty());
	CHECK(Geometry2D::triangulate_delaunay({ Vector2(), Vector2(1, 0) }).is_empty());
	CHECK(Geometry2D::triangulate_delaunay({ Vector2(1, 1), Vector2(1, 1), Vector2(1, 1), Vector2(1, 1) }).is_empty());
	Vector<Vector2> line;
	for (int i = 0; i < 20; i++) {
		line.push_back(Vector2(i, i * 2));
	}
	CHECK(Geometry2D::triangulate_delaunay(line).is_empty());
	// One point off the line makes a fan.
	line.push_back(Vector2(5, 0));
	CHECK(Geometry2D::triangulate_delaunay(line).size() == 19 * 3);
}

TEST_CASE("[Fork][Geometry2D] Delaunay triangulation of many points") {
	RandomPCG rng(2);
	Vector<Vector2> points;
	for (int i = 0; i < 2000; i++) {
		points.push_back(Vector2(rng.randf(), rng.randf()) * 100);
	}
	CHECK(is_correct(points));
}

} // namespace TestForkDelaunay2d
