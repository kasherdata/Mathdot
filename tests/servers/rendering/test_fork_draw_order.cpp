/**************************************************************************/
/*  test_fork_draw_order.cpp                                              */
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

TEST_FORCE_LINK(test_fork_draw_order)

#include "core/math/projection.h"
#include "core/math/random_pcg.h"
#include "core/templates/digit_sort.h"
#include "servers/rendering/renderer_scene_cull.h"

namespace TestForkDrawOrder {

struct Surface {
	uint64_t low = 0;
	uint64_t high = 0;
	int index = 0;
};

struct Compare {
	bool operator()(const Surface *p_a, const Surface *p_b) const {
		if (p_a->high != p_b->high) {
			return p_a->high < p_b->high;
		}
		return p_a->low != p_b->low ? p_a->low < p_b->low : p_a->index < p_b->index;
	}
};

TEST_CASE("[Fork][DigitSort] Sorts as comparing does, and keeps the order of equal keys") {
	RandomPCG random(1);
	DigitSort<Surface> digit_sort;
	for (int count : { 5000, 0, 1, 2, 300 }) {
		for (int kind = 0; kind < 3; kind++) {
			LocalVector<Surface> surfaces;
			surfaces.resize(count);
			for (int i = 0; i < count; i++) {
				if (kind == 0) { // All bits.
					surfaces[i].low = ((uint64_t)random.rand() << 32) | random.rand();
					surfaces[i].high = ((uint64_t)random.rand() << 32) | random.rand();
				} else if (kind == 1) { // Few different ones.
					surfaces[i].low = (uint64_t)random.rand(5) << 40;
					surfaces[i].high = (uint64_t)random.rand(3) << 60;
				}
				surfaces[i].index = i;
			}
			LocalVector<Surface *> by_digits;
			LocalVector<Surface *> by_comparing;
			for (Surface &surface : surfaces) {
				by_digits.push_back(&surface);
				by_comparing.push_back(&surface);
			}
			digit_sort.sort(by_digits.ptr(), count, [](const Surface *p_surface, uint64_t &r_low, uint64_t &r_high) {
				r_low = p_surface->low;
				r_high = p_surface->high;
			});
			by_comparing.sort_custom<Compare>();
			bool same = true;
			for (int i = 0; i < count; i++) {
				same = same && by_digits[i] == by_comparing[i];
			}
			CHECK(same);
		}
	}
}

TEST_CASE("[Fork][RendererSceneCull] Testing four planes at once finds the same boxes") {
	RandomPCG random(2);
	const auto vector = [&](double p_size) {
		return Vector3(random.randf() - 0.5, random.randf() - 0.5, random.randf() - 0.5) * p_size;
	};
	int seen = 0;
	int wrong = 0;
	for (int view = 0; view < 60; view++) {
		Vector<Plane> planes;
		const int count = view % 10; // From none to more than fit into the groups.
		if (count == 6) {
			planes = Projection::create_perspective(70.0, 1.6, 0.1, 100.0).get_projection_planes(Transform3D(Basis::from_euler(vector(6.0)), vector(20.0)));
		} else {
			for (int i = 0; i < count; i++) {
				planes.push_back(Plane(vector(2.0).normalized(), random.randf() * 30.0));
			}
		}
		const RendererSceneCull::Frustum original(planes);
		const RendererSceneCull::Frustum frustum(original);
		for (int i = 0; i < 2000; i++) {
			AABB box(vector(100.0), (vector(1.0) + Vector3(0.5, 0.5, 0.5)) * 10.0);
			bool inside = true;
			for (const Plane &plane : planes) {
				const Vector3 end = box.position + box.size;
				const Vector3 nearest(plane.normal.x > 0 ? box.position.x : end.x, plane.normal.y > 0 ? box.position.y : end.y, plane.normal.z > 0 ? box.position.z : end.z);
				inside = inside && plane.distance_to(nearest) < 0.0;
			}
			seen += inside ? 1 : 0;
			wrong += RendererSceneCull::InstanceBounds(box).in_frustum(frustum) != inside ? 1 : 0;
		}
	}
	CHECK(seen > 1000);
	CHECK(wrong == 0);
}

} // namespace TestForkDrawOrder
