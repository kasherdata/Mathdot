/**************************************************************************/
/*  test_fork_bvh.cpp                                                     */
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

TEST_FORCE_LINK(test_fork_bvh)

#include "core/math/dynamic_bvh.h"
#include "core/math/random_pcg.h"
#include "core/os/os.h"
#include "core/templates/hash_set.h"

namespace TestForkBVH {

struct Collector {
	LocalVector<int> found;
	bool operator()(void *p_data) {
		found.push_back((int)(intptr_t)p_data - 1);
		return false;
	}
};

static LocalVector<AABB> make_boxes(int p_scene, int p_count) {
	RandomPCG random(7);
	LocalVector<AABB> boxes;
	for (int i = 0; i < p_count; i++) {
		if (p_scene == 0) { // Scattered objects.
			boxes.push_back(AABB(Vector3(random.randf() * 400, random.randf() * 20, random.randf() * 400), Vector3(random.randf(), random.randf(), random.randf()) * 3));
		} else { // Rooms with walls, floors and things in them.
			const Vector3 room(random.rand(20) * 10, random.rand(3) * 4, random.rand(20) * 10);
			switch (random.rand(8)) {
				case 0:
					boxes.push_back(AABB(room, Vector3(10, 0.2, 10)));
					break;
				case 1:
					boxes.push_back(AABB(room, Vector3(0.2, 4, 10)));
					break;
				case 2:
					boxes.push_back(AABB(room, Vector3(10, 4, 0.2)));
					break;
				default:
					boxes.push_back(AABB(room + Vector3(random.randf() * 9, 0.2, random.randf() * 9), Vector3(0.3, 0.3, 0.3) + Vector3(random.randf(), random.randf(), random.randf())));
					break;
			}
		}
	}
	return boxes;
}

TEST_CASE("[Fork][DynamicBVH] Rays pass through few boxes, and nothing is missed") {
	const double limits[2] = { 23.0, 32.0 };
	for (int scene = 0; scene < 2; scene++) {
		LocalVector<AABB> boxes = make_boxes(scene, 5000);
		DynamicBVH tree;
		LocalVector<DynamicBVH::ID> ids;
		for (uint32_t i = 0; i < boxes.size(); i++) {
			ids.push_back(tree.insert(boxes[i], (void *)(intptr_t)(i + 1)));
		}
		CHECK(tree.get_average_ray_cost() < limits[scene]);
		CHECK(tree.get_max_depth() < 50);

		// Move, remove and settle some of them.
		RandomPCG random(3);
		HashSet<int> removed;
		for (uint32_t i = 0; i < boxes.size(); i += 3) {
			boxes[i].position += Vector3(random.randf(), random.randf(), random.randf()) * 20;
			tree.update(ids[i], boxes[i]);
		}
		for (uint32_t i = 1; i < boxes.size(); i += 7) {
			tree.remove(ids[i]);
			removed.insert(i);
		}
		tree.optimize_incremental(5000);
		CHECK(tree.get_max_depth() < 50);
		CHECK(tree.get_leaf_count() == (int)(boxes.size() - removed.size()));

		for (int i = 0; i < 100; i++) {
			const AABB region(Vector3(random.randf() * 300, 0, random.randf() * 300), Vector3(20, 10, 20));
			const Vector3 from(random.randf() * 400, random.randf() * 20, random.randf() * 400);
			const Vector3 to(random.randf() * 400, random.randf() * 20, random.randf() * 400);
			Collector by_region;
			Collector by_ray;
			tree.aabb_query(region, by_region);
			tree.ray_query(from, to, by_ray);
			by_region.found.sort();
			HashSet<int> ray_found;
			for (int found : by_ray.found) {
				ray_found.insert(found);
			}
			uint32_t next = 0;
			bool same = true;
			for (uint32_t box = 0; box < boxes.size(); box++) {
				if (removed.has(box)) {
					continue;
				}
				if (boxes[box].intersects_inclusive(region)) {
					same = same && next < by_region.found.size() && by_region.found[next] == (int)box;
					next++;
				}
				if (boxes[box].grow(-0.01).intersects_segment(from, to)) {
					same = same && ray_found.has(box);
				}
			}
			CHECK(same);
			CHECK(next == by_region.found.size());
		}
	}
}

TEST_CASE("[Fork][DynamicBVH] Boxes inside each other don't turn the tree into a list") {
	for (int kind = 0; kind < 3; kind++) {
		DynamicBVH tree;
		for (int i = 0; i < 5000; i++) {
			const double size = kind == 0 ? 1.0 : (kind == 1 ? i + 1.0 : 5000.0 - i);
			tree.insert(AABB(Vector3(-size, -size, -size), Vector3(size, size, size) * 2), (void *)(intptr_t)(i + 1));
		}
		CHECK(tree.get_max_depth() < 200);
	}
}

} // namespace TestForkBVH
