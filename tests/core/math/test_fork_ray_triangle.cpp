/**************************************************************************/
/*  test_fork_ray_triangle.cpp                                            */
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

TEST_FORCE_LINK(test_fork_ray_triangle)

#include "core/math/geometry_3d.h"
#include "core/math/random_pcg.h"

namespace TestForkRayTriangle {

TEST_CASE("[Fork][Geometry3D] Rays and segments hit triangles of every size") {
	RandomPCG rng(5);
	for (const double size : { 0.0001, 0.001, 0.003, 0.01, 1.0, 1000.0 }) {
		int ray_missed = 0;
		int segment_missed = 0;
		int false_hits = 0;
		double worst = 0.0;
		for (int i = 0; i < 2000; i++) {
			const Basis turn = Basis(Quaternion(Vector3(rng.randfn(0.0f, 1.0f), rng.randfn(0.0f, 1.0f), rng.randfn(0.0f, 1.0f)).normalized(), rng.randf() * 6.0f));
			const Vector3 v0 = turn.xform(Vector3(0, 0, 0));
			const Vector3 v1 = turn.xform(Vector3(size, 0, 0));
			const Vector3 v2 = turn.xform(Vector3(0, size, 0));
			const Vector3 target = turn.xform(Vector3(size * 0.3, size * 0.3, 0));
			const Vector3 outside = turn.xform(Vector3(size * 0.7, size * 0.7, 0));
			const Vector3 dir = turn.xform(Vector3(rng.randf() - 0.5f, rng.randf() - 0.5f, -1).normalized());
			Vector3 hit;
			if (Geometry3D::ray_intersects_triangle(target - dir * size, dir, v0, v1, v2, &hit)) {
				worst = MAX(worst, (double)hit.distance_to(target));
			} else {
				ray_missed++;
			}
			segment_missed += !Geometry3D::segment_intersects_triangle(target - dir * size, target + dir * size, v0, v1, v2, &hit);
			false_hits += Geometry3D::ray_intersects_triangle(outside - dir * size, dir, v0, v1, v2, &hit);
			// Parallel to the triangle's plane, and a triangle without area.
			false_hits += Geometry3D::ray_intersects_triangle(turn.xform(Vector3(-size, size * 0.3, size)), turn.xform(Vector3(1, 0, 0)), v0, v1, v2, &hit);
			false_hits += Geometry3D::ray_intersects_triangle(target - dir * size, dir, v0, v0, v2, &hit);
		}
		CHECK_MESSAGE(ray_missed == 0, vformat("Triangle size %f, rays missed %d of 2000.", size, ray_missed));
		CHECK_MESSAGE(segment_missed == 0, vformat("Triangle size %f, segments missed %d of 2000.", size, segment_missed));
		CHECK(false_hits == 0);
		CHECK(worst / size < 1e-4);
	}
}

} // namespace TestForkRayTriangle
