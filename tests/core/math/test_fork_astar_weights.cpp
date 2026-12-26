/**************************************************************************/
/*  test_fork_astar_weights.cpp                                           */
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

TEST_FORCE_LINK(test_fork_astar_weights)

#include "core/math/a_star.h"
#include "core/math/a_star_grid_2d.h"
#include "core/math/random_pcg.h"
#include "core/variant/typed_array.h"

namespace TestForkAStarWeights {

static constexpr int SIZE = 24;

// The lowest cost to get anywhere from one cell, without any estimate.
static double find_lowest_cost(const LocalVector<double> &p_weights, int p_from, int p_to) {
	LocalVector<double> costs;
	LocalVector<bool> done;
	for (int i = 0; i < SIZE * SIZE; i++) {
		costs.push_back(i == p_from ? 0.0 : 1e18);
		done.push_back(false);
	}
	while (true) {
		int at = -1;
		for (int i = 0; i < SIZE * SIZE; i++) {
			if (!done[i] && (at < 0 || costs[i] < costs[at])) {
				at = i;
			}
		}
		if (at == p_to) {
			return costs[at];
		}
		done[at] = true;
		for (int i = 0; i < 9; i++) {
			const int x = at % SIZE + i % 3 - 1;
			const int y = at / SIZE + i / 3 - 1;
			if (i != 4 && x >= 0 && y >= 0 && x < SIZE && y < SIZE) {
				const int to = y * SIZE + x;
				costs[to] = MIN(costs[to], costs[at] + (i % 2 == 0 ? Math::SQRT2 : 1.0) * p_weights[to]);
			}
		}
	}
}

static double get_cost(const LocalVector<double> &p_weights, const LocalVector<int> &p_path) {
	double cost = 0.0;
	for (uint32_t i = 1; i < p_path.size(); i++) {
		const Vector2 step(p_path[i] % SIZE - p_path[i - 1] % SIZE, p_path[i] / SIZE - p_path[i - 1] / SIZE);
		cost += step.length() * p_weights[p_path[i]];
	}
	return cost;
}

TEST_CASE("[Fork][AStar] Paths have the lowest cost, also over roads with a weight below 1") {
	RandomPCG random(1);
	int wrong_grid = 0;
	int wrong_2d = 0;
	int wrong_3d = 0;
	const int tests = 90;
	for (int test = 0; test < tests; test++) {
		const double road = test % 3 == 0 ? 0.8 : (test % 3 == 1 ? 0.5 : 0.25);
		LocalVector<double> weights;
		weights.resize(SIZE * SIZE);
		for (double &weight : weights) {
			weight = 1.0;
		}
		for (int i = 0; i < 5; i++) {
			const int line = random.rand(SIZE);
			for (int j = 0; j < SIZE; j++) {
				weights[i % 2 ? line * SIZE + j : j * SIZE + line] = road;
			}
		}
		Ref<AStarGrid2D> grid;
		grid.instantiate();
		grid->set_region(Rect2i(0, 0, SIZE, SIZE));
		grid->update();
		Ref<AStar2D> plane;
		plane.instantiate();
		Ref<AStar3D> space;
		space.instantiate();
		for (int i = 0; i < SIZE * SIZE; i++) {
			const Vector2i cell(i % SIZE, i / SIZE);
			grid->set_point_weight_scale(cell, weights[i]);
			plane->add_point(i, cell, weights[i]);
			space->add_point(i, Vector3(cell.x, 0, cell.y));
			space->set_point_weight_scale(i, weights[i]);
			for (const Vector2i &step : { Vector2i(-1, 0), Vector2i(-1, -1), Vector2i(0, -1), Vector2i(1, -1) }) {
				const Vector2i other = cell + step;
				if (other.x >= 0 && other.y >= 0 && other.x < SIZE) {
					plane->connect_points(i, other.y * SIZE + other.x);
					space->connect_points(i, other.y * SIZE + other.x);
				}
			}
		}
		const int from = random.rand(SIZE * SIZE);
		const int to = (from + 1 + random.rand(SIZE * SIZE - 1)) % (SIZE * SIZE);
		const double lowest = find_lowest_cost(weights, from, to) + 0.0001;
		LocalVector<int> path;
		for (const Vector2i cell : grid->get_id_path(Vector2i(from % SIZE, from / SIZE), Vector2i(to % SIZE, to / SIZE))) {
			path.push_back(cell.y * SIZE + cell.x);
		}
		wrong_grid += get_cost(weights, path) > lowest;
		path.clear();
		for (const int64_t id : plane->get_id_path(from, to)) {
			path.push_back(id);
		}
		wrong_2d += get_cost(weights, path) > lowest;
		path.clear();
		for (const int64_t id : space->get_id_path(from, to)) {
			path.push_back(id);
		}
		wrong_3d += get_cost(weights, path) > lowest;
	}
	CHECK(wrong_grid == 0);
	CHECK(wrong_2d == 0);
	CHECK(wrong_3d == 0);
}

TEST_CASE("[Fork][AStar] Partial paths still end at the closest point when some points cost nothing") {
	Ref<AStarGrid2D> grid;
	grid.instantiate();
	grid->set_region(Rect2i(0, 0, 10, 10));
	grid->update();
	grid->set_point_weight_scale(Vector2i(2, 2), 0.0);
	grid->fill_solid_region(Rect2i(6, 0, 1, 10));
	const TypedArray<Vector2i> path = grid->get_id_path(Vector2i(0, 5), Vector2i(9, 5), true);
	REQUIRE(!path.is_empty());
	CHECK((Vector2i)path[path.size() - 1] == Vector2i(5, 5));
	// Once the cheap points are gone, everything is as before.
	grid->set_point_weight_scale(Vector2i(2, 2), 1.0);
	CHECK(grid->get_id_path(Vector2i(0, 5), Vector2i(5, 5)).size() == 6);
}

} // namespace TestForkAStarWeights
