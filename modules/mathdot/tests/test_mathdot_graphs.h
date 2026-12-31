/**************************************************************************/
/*  test_mathdot_graphs.h                                                 */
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


#pragma once

#include "../mathdot_graphs.h"

#include "core/math/random_pcg.h"
#include "tests/test_macros.h"

namespace TestMathdotGraphs {

// A grid of points with links to the right and down. Some links are left out.
static PackedInt32Array make_links(int p_width, int p_height, RandomPCG &r_random, double p_kept) {
	PackedInt32Array links;
	for (int i = 0; i < p_width * p_height; i++) {
		if (i % p_width + 1 < p_width && r_random.randd() < p_kept) {
			links.push_back(i);
			links.push_back(i + 1);
		}
		if (i + p_width < p_width * p_height && r_random.randd() < p_kept) {
			links.push_back(i);
			links.push_back(i + p_width);
		}
	}
	return links;
}

// How many separate parts there are, without link p_without.
static int count_parts(int p_points, const PackedInt32Array &p_links, int p_without) {
	LocalVector<int> group;
	for (int i = 0; i < p_points; i++) {
		group.push_back(i);
	}
	int parts = p_points;
	for (int i = 0; i < p_links.size() / 2; i++) {
		const int a = group[p_links[i * 2]];
		const int b = group[p_links[i * 2 + 1]];
		if (i != p_without && a != b) {
			parts--;
			for (int &value : group) {
				value = value == a ? b : value;
			}
		}
	}
	return parts;
}

TEST_CASE("[Mathdot][Graphs] Currents add up at every point of a circuit") {
	// Two resistors in a row share the volts in proportion.
	Dictionary supplies;
	supplies[0] = 12.0;
	supplies[2] = 0.0;
	const PackedFloat64Array simple = MathdotGraphs::solve_circuit(4, { 0, 1, 1, 2 }, { 1.0, 2.0 }, supplies, Dictionary());
	REQUIRE(simple.size() == 4);
	CHECK(simple[0] == 12.0);
	CHECK(simple[1] == doctest::Approx(8.0));
	CHECK(simple[3] == 0.0); // Not connected.

	RandomPCG random(2);
	for (int test = 0; test < 50; test++) {
		CAPTURE(test);
		const int width = test == 0 ? 60 : 8;
		const int points = width * width;
		const PackedInt32Array wires = make_links(width, width, random, 0.7);
		PackedFloat64Array ohms;
		for (int i = 0; i < wires.size() / 2; i++) {
			ohms.push_back(random.random(0.1, 10.0));
		}
		Dictionary sources;
		Dictionary loads;
		for (int i = 0; i < 3; i++) {
			sources[(int)random.rand(points)] = random.random(1.0, 20.0);
			loads[(int)random.rand(points)] = random.random(1.0, 50.0);
		}
		const PackedFloat64Array volts = MathdotGraphs::solve_circuit(points, wires, ohms, sources, loads);
		REQUIRE(volts.size() == points);
		LocalVector<double> current;
		for (int i = 0; i < points; i++) {
			current.push_back(loads.has(i) ? -volts[i] / (double)loads[i] : 0.0);
		}
		for (int i = 0; i < ohms.size(); i++) {
			const double flow = (volts[wires[i * 2]] - volts[wires[i * 2 + 1]]) / ohms[i];
			current[wires[i * 2]] -= flow;
			current[wires[i * 2 + 1]] += flow;
		}
		double worst = 0.0;
		for (int i = 0; i < points; i++) {
			worst = MAX(worst, sources.has(i) ? Math::abs(volts[i] - (double)sources[i]) : Math::abs(current[i]));
		}
		CHECK(worst < 1e-9);
	}
}

TEST_CASE("[Mathdot][Graphs] The importance of a link is 1 only if there is no way around it") {
	RandomPCG random(3);
	int bridges = 0;
	for (int test = 0; test < 40; test++) {
		CAPTURE(test);
		const PackedInt32Array links = make_links(7, 6, random, 0.75);
		const PackedFloat64Array importance = MathdotGraphs::link_importance(42, links, PackedFloat64Array());
		REQUIRE(importance.size() * 2 == links.size());
		const int parts = count_parts(42, links, -1);
		double sum = 0.0;
		bool right = true;
		for (int i = 0; i < importance.size(); i++) {
			const bool bridge = count_parts(42, links, i) > parts;
			bridges += bridge;
			right = right && bridge == (importance[i] > 1.0 - 1e-9);
			sum += importance[i];
		}
		CHECK(right);
		// Every tree that connects everything has this many links.
		CHECK(sum == doctest::Approx(42 - parts));
	}
	CHECK(bridges > 50);
	// Of two links side by side, the one with weight 3 is used three times as often.
	const PackedFloat64Array pair = MathdotGraphs::link_importance(2, { 0, 1, 0, 1 }, { 1.0, 3.0 });
	CHECK(pair[0] == doctest::Approx(0.25));
	CHECK(pair[1] == doctest::Approx(0.75));
}

TEST_CASE("[Mathdot][Graphs] Nobody in balanced traffic would be faster another way") {
	// Two equal roads share the travelers.
	const PackedFloat64Array halves = MathdotGraphs::balanced_traffic(2, { 0, 1, 0, 1 }, { 1.0, 1.0 }, { 10.0, 10.0 }, { 40.0, 0.0 }, { 1 }, 100);
	REQUIRE(halves.size() == 2);
	CHECK(halves[0] == doctest::Approx(20.0));

	RandomPCG random(5);
	for (int test = 0; test < 20; test++) {
		CAPTURE(test);
		const int points = 36;
		const PackedInt32Array one_way = make_links(6, 6, random, 1.0);
		PackedInt32Array roads;
		PackedFloat64Array times;
		PackedFloat64Array capacities;
		PackedFloat64Array travelers;
		for (int i = 0; i < one_way.size(); i += 2) {
			roads.append_array({ one_way[i], one_way[i + 1], one_way[i + 1], one_way[i] });
			for (int j = 0; j < 2; j++) {
				times.push_back(random.random(1.0, 3.0));
				capacities.push_back(random.random(5.0, 20.0));
			}
		}
		double people = 0.0;
		for (int i = 0; i < points; i++) {
			travelers.push_back(i == 35 || i == 5 ? 0.0 : random.random(0.0, 3.0));
			people += travelers[i];
		}
		const PackedFloat64Array flow = MathdotGraphs::balanced_traffic(points, roads, times, capacities, travelers, { 35, 5 }, 300);
		REQUIRE(flow.size() == times.size());
		LocalVector<double> balance;
		LocalVector<double> fastest;
		for (int i = 0; i < points; i++) {
			balance.push_back(travelers[i]);
			fastest.push_back(i == 35 || i == 5 ? 0.0 : 1e9);
		}
		LocalVector<double> cost;
		double total = 0.0;
		for (int i = 0; i < flow.size(); i++) {
			balance[roads[i * 2]] -= flow[i];
			balance[roads[i * 2 + 1]] += flow[i];
			cost.push_back(times[i] * (1.0 + 0.15 * Math::pow(flow[i] / capacities[i], 4.0)));
			total += cost[i] * flow[i];
		}
		for (int repeat = 0; repeat < points; repeat++) {
			for (int i = 0; i < flow.size(); i++) {
				fastest[roads[i * 2]] = MIN(fastest[roads[i * 2]], fastest[roads[i * 2 + 1]] + cost[i]);
			}
		}
		double best = 0.0;
		bool right = true;
		for (int i = 0; i < points; i++) {
			best += travelers[i] * fastest[i];
			right = right && (i == 35 || i == 5 || Math::abs(balance[i]) < 1e-6);
		}
		CHECK(right);
		CHECK(balance[35] + balance[5] == doctest::Approx(people));
		CHECK(total < best * 1.005);
	}
}

static bool can_reach(const Vector2i &p_size, const PackedInt32Array &p_costs, int p_from, int p_to) {
	LocalVector<bool> seen;
	for (int i = 0; i < p_costs.size(); i++) {
		seen.push_back(p_costs[i] <= 0);
	}
	LocalVector<int> queue = { p_from };
	seen[p_from] = true;
	for (uint32_t i = 0; i < queue.size(); i++) {
		const Vector2i cell(queue[i] % p_size.x, queue[i] / p_size.x);
		for (const Vector2i &side : { Vector2i(1, 0), Vector2i(0, 1), Vector2i(-1, 0), Vector2i(0, -1) }) {
			const Vector2i other = cell + side;
			if (Rect2i(Vector2i(), p_size).has_point(other) && !seen[other.y * p_size.x + other.x]) {
				seen[other.y * p_size.x + other.x] = true;
				queue.push_back(other.y * p_size.x + other.x);
			}
		}
	}
	return seen[p_to];
}

TEST_CASE("[Mathdot][Graphs] No smaller blockade exists") {
	RandomPCG random(6);
	const Vector2i size(5, 4);
	for (int test = 0; test < 150; test++) {
		CAPTURE(test);
		PackedInt32Array costs;
		for (int i = 0; i < 20; i++) {
			costs.push_back(random.rand(4) == 0 ? 0 : 1 + random.rand(test % 2 ? 3 : 1));
		}
		costs.set(0, 1);
		costs.set(19, 1);
		const PackedInt32Array blockade = MathdotGraphs::smallest_blockade(size, costs, Vector2i(0, 0), Vector2i(4, 3));
		int cost = 0;
		PackedInt32Array blocked = costs;
		for (const int cell : blockade) {
			cost += costs[cell];
			blocked.set(cell, 0);
		}
		CHECK_FALSE(can_reach(size, blocked, 0, 19));
		// Try every set of cells that is cheaper.
		int cheapest = 1000;
		for (int set = 0; set < 1 << 18; set++) {
			int sum = 0;
			for (int i = 0; i < 18 && sum < cost; i++) {
				sum += set >> i & 1 ? MAX(costs[i + 1], 1) : 0;
			}
			if (sum >= cost || sum >= cheapest) {
				continue;
			}
			PackedInt32Array tried = costs;
			for (int i = 0; i < 18; i++) {
				if (set >> i & 1) {
					tried.set(i + 1, 0);
				}
			}
			if (!can_reach(size, tried, 0, 19)) {
				cheapest = sum;
			}
		}
		CHECK(cheapest == 1000);
	}
	// A large cave, for the speed and for blockades with many cells.
	PackedInt32Array open;
	open.resize(200 * 200);
	open.fill(1);
	CHECK(MathdotGraphs::smallest_blockade(Vector2i(200, 200), open, Vector2i(100, 100), Vector2i(150, 150)).size() == 4);
}

// How often a closed loop goes around a point.
static int count_turns(const PackedVector2Array &p_there, const PackedVector2Array &p_back, const Vector2 &p_point) {
	PackedVector2Array loop = p_there;
	for (int i = p_back.size() - 1; i >= 0; i--) {
		loop.push_back(p_back[i]);
	}
	double angle = 0.0;
	for (int i = 0; i < loop.size(); i++) {
		angle += (loop[i] - p_point).angle_to(loop[(i + 1) % loop.size()] - p_point);
	}
	return (int)Math::round(angle / Math::TAU);
}

TEST_CASE("[Mathdot][Graphs] Different routes really go around something") {
	RandomPCG random(8);
	const Vector2i size(24, 24);
	int compared = 0;
	for (int test = 0; test < 60; test++) {
		CAPTURE(test);
		PackedByteArray walls;
		walls.resize_initialized(size.x * size.y);
		for (int i = 0; i < 12; i++) {
			const Vector2i corner(1 + random.rand(18), 1 + random.rand(18));
			const Vector2i block(1 + random.rand(4), 1 + random.rand(4));
			for (int y = corner.y; y < corner.y + block.y; y++) {
				for (int x = corner.x; x < corner.x + block.x; x++) {
					walls.set(y * size.x + x, 1);
				}
			}
		}
		const TypedArray<PackedVector2Array> routes = MathdotGraphs::different_routes(size, walls, Vector2i(0, 0), Vector2i(23, 23), 4);
		REQUIRE(routes.size() == 4);
		double last = 0.0;
		for (int i = 0; i < 4; i++) {
			const PackedVector2Array route = routes[i];
			CHECK(route[0] == Vector2(0, 0));
			CHECK(route[route.size() - 1] == Vector2(23, 23));
			double length = 0.0;
			bool valid = true;
			for (int j = 0; j < route.size(); j++) {
				valid = valid && !walls[(int)route[j].y * size.x + (int)route[j].x];
				if (j > 0) {
					length += route[j].distance_to(route[j - 1]);
					valid = valid && route[j].distance_to(route[j - 1]) < 1.5;
				}
			}
			CHECK(valid);
			CHECK(length >= last - 0.001);
			last = length;
			for (int j = 0; j < i; j++) {
				bool around = false;
				for (int k = 0; k < walls.size() && !around; k++) {
					around = walls[k] && count_turns(route, routes[j], Vector2(k % size.x, k / size.x)) != 0;
				}
				CHECK(around);
				compared++;
			}
		}
	}
	CHECK(compared == 360);
	// On an empty map, there is only one.
	PackedByteArray empty;
	empty.resize_initialized(100);
	CHECK(MathdotGraphs::different_routes(Vector2i(10, 10), empty, Vector2i(0, 0), Vector2i(9, 9), 3).size() == 1);
}

TEST_CASE("[Mathdot][Graphs] Units that change places never come close") {
	RandomPCG random(11);
	for (int test = 0; test < 300; test++) {
		CAPTURE(test);
		PackedVector3Array sides[2];
		for (PackedVector3Array &side : sides) {
			while (side.size() < 30) {
				const Vector3 point(random.random(0.0, 9.0), 0.0, random.random(0.0, 9.0));
				bool free = true;
				for (const Vector3 &other : side) {
					free = free && other.distance_to(point) >= 1.0;
				}
				if (free) {
					side.push_back(point);
				}
			}
		}
		const PackedInt32Array places = MathdotGraphs::assign_places(sides[0], sides[1]);
		LocalVector<bool> taken;
		taken.resize(30);
		for (bool &value : taken) {
			value = false;
		}
		bool right = true;
		double closest = 100.0;
		for (int i = 0; i < 30; i++) {
			right = right && !taken[places[i]];
			taken[places[i]] = true;
			for (int j = 0; j < i; j++) {
				const Vector3 a = sides[0][i] - sides[0][j];
				const Vector3 b = sides[1][places[i]] - sides[1][places[j]];
				for (int step = 0; step <= 50; step++) {
					closest = MIN(closest, a.lerp(b, step / 50.0).length());
				}
			}
		}
		CHECK(right);
		CHECK(closest > Math::SQRT12 - 0.0001);
	}
}

TEST_CASE("[Mathdot][Graphs] The chosen spots see nearly as much as possible") {
	RandomPCG random(12);
	for (int test = 0; test < 40; test++) {
		CAPTURE(test);
		TypedArray<PackedInt32Array> seen;
		LocalVector<uint64_t> masks;
		for (int i = 0; i < 16; i++) {
			PackedInt32Array cells;
			uint64_t mask = 0;
			const int begin = random.rand(50);
			for (int j = 0; j < 14; j++) {
				const int cell = (begin + random.rand(20)) % 64;
				cells.push_back(cell); // Some are listed twice on purpose.
				mask |= 1ull << cell;
			}
			seen.push_back(cells);
			masks.push_back(mask);
		}
		auto count = [](uint64_t p_mask) {
			int sum = 0;
			for (; p_mask; p_mask &= p_mask - 1) {
				sum++;
			}
			return sum;
		};
		int best = 0;
		for (int a = 0; a < 16; a++) {
			for (int b = 0; b < a; b++) {
				for (int c = 0; c < b; c++) {
					best = MAX(best, count(masks[a] | masks[b] | masks[c]));
				}
			}
		}
		const PackedInt32Array chosen = MathdotGraphs::choose_spots(seen, 3, PackedFloat64Array());
		REQUIRE(chosen.size() == 3);
		CHECK(count(masks[chosen[0]] | masks[chosen[1]] | masks[chosen[2]]) >= best * 0.8);
		for (const uint64_t mask : masks) {
			CHECK(count(masks[chosen[0]]) >= count(mask));
		}
	}
}

TEST_CASE("[Mathdot][Graphs] A chain reaction ends the same in any order") {
	RandomPCG random(13);
	const Vector2i size(12, 9);
	for (int test = 0; test < 60; test++) {
		CAPTURE(test);
		PackedInt32Array amounts;
		for (int i = 0; i < 108; i++) {
			amounts.push_back(random.rand(8));
		}
		const Dictionary result = MathdotGraphs::topple(size, amounts);
		// Spill one cell at a time, in a random order.
		PackedInt32Array slow = amounts;
		PackedInt64Array spills;
		spills.resize_initialized(108);
		while (true) {
			LocalVector<int> full;
			for (int i = 0; i < 108; i++) {
				if (slow[i] >= 4) {
					full.push_back(i);
				}
			}
			if (full.is_empty()) {
				break;
			}
			const int cell = full[random.rand(full.size())];
			slow.set(cell, slow[cell] - 4);
			spills.set(cell, spills[cell] + 1);
			for (const Vector2i &side : { Vector2i(1, 0), Vector2i(0, 1), Vector2i(-1, 0), Vector2i(0, -1) }) {
				const Vector2i other = Vector2i(cell % size.x, cell / size.x) + side;
				if (Rect2i(Vector2i(), size).has_point(other)) {
					slow.set(other.y * size.x + other.x, slow[other.y * size.x + other.x] + 1);
				}
			}
		}
		CHECK((PackedInt32Array)result["amounts"] == slow);
		CHECK((PackedInt64Array)result["spills"] == spills);
	}
}

TEST_CASE("[Mathdot][CrowdFlow] A crowd jams at a door, and nobody gets lost") {
	// A room of 20 by 10 m, with a door of 1 m in the middle.
	const Vector2i size(40, 20);
	PackedByteArray walls;
	walls.resize_initialized(800);
	PackedFloat64Array density;
	density.resize_initialized(800);
	for (int y = 0; y < 20; y++) {
		if (y != 9 && y != 10) {
			walls.set(y * 40 + 20, 1);
		}
		for (int x = 0; x < 16; x++) {
			density.set(y * 40 + x, 3.0);
		}
	}
	PackedInt32Array exits;
	for (int y = 0; y < 20; y++) {
		exits.push_back(y * 40 + 39);
	}
	Ref<MathdotCrowdFlow> crowd;
	crowd.instantiate();
	crowd->set_speed(1.4);
	crowd->set_jam_density(5.0);
	crowd->setup(size, 0.5, walls, exits);
	crowd->set_density(density);
	const double people = crowd->get_people();
	CHECK(people == doctest::Approx(240.0));
	auto count_behind = [&]() {
		double sum = 0.0;
		const PackedFloat64Array now = crowd->get_density();
		for (int i = 0; i < 800; i++) {
			sum += i % 40 >= 20 ? now[i] * 0.25 : 0.0;
		}
		return sum + crowd->get_people_left();
	};
	bool valid = true;
	double before = 0.0;
	double after = 0.0;
	for (int i = 0; i < 60 * 60; i++) {
		crowd->advance(1.0 / 60.0);
		for (const double value : crowd->get_density()) {
			valid = valid && value >= -1e-9 && value <= 5.0 + 1e-9;
		}
		before = i == 60 * 20 ? count_behind() : before;
		after = i == 60 * 50 ? count_behind() : after;
	}
	CHECK(valid);
	CHECK(crowd->get_people() + crowd->get_people_left() == doctest::Approx(people));
	// The most that fits through a door is a quarter of the jam density, times the speed, times the width.
	CHECK((after - before) / (60 * 30 - 1) * 60 == doctest::Approx(5.0 * 1.4 / 4.0).epsilon(0.03));
	crowd->advance(200.0);
	CHECK(crowd->get_people_left() > people * 0.99);

	// A closed door: the crowd stays where it is, and nothing breaks.
	walls.set(9 * 40 + 20, 1);
	walls.set(10 * 40 + 20, 1);
	crowd->setup(size, 0.5, walls, exits);
	crowd->set_density(density);
	crowd->advance(10.0);
	CHECK(crowd->get_people() == doctest::Approx(people));
}

TEST_CASE("[Mathdot][Graphs] Exact distinct nearest labels handle direction, duplicates and ties") {
	const Dictionary result = MathdotGraphs::nearest_labels(5, { 0, 1, 1, 2, 3, 2, 1, 3 }, { 0, 5, 0, 5 }, { 0, 0, 1, 3 }, { 7, 4, 7, 7 }, 3, {});
	const PackedInt32Array labels = result["labels"];
	const PackedInt64Array distances = result["distances"];
	CHECK(labels == PackedInt32Array({ 4, 7, -1, 4, 7, -1, 7, 4, -1, 7, 4, -1, -1, -1, -1 }));
	CHECK(distances == PackedInt64Array({ 0, 0, -1, 0, 0, -1, 0, 5, -1, 0, 5, -1, -1, -1, -1 }));
	const Dictionary empty = MathdotGraphs::nearest_labels(2, {}, {}, {}, {}, 1, {});
	const PackedInt32Array empty_labels = empty["labels"];
	const PackedInt64Array empty_distances = empty["distances"];
	CHECK(empty_labels == PackedInt32Array({ -1, -1 }));
	CHECK(empty_distances == PackedInt64Array({ -1, -1 }));
}

TEST_CASE("[Mathdot][Graphs] Nearest label results agree with independent exhaustive relaxation") {
	RandomPCG random(883);
	constexpr int64_t inf = INT64_MAX / 2;
	for (int attempt = 0; attempt < 160; ++attempt) {
		const int n = 2 + random.rand(13), k = 1 + random.rand(7), label_count = 9;
		PackedInt32Array links, seeds, labels;
		PackedInt64Array costs, initial;
		for (int a = 0; a < n; ++a) {
			for (int b = 0; b < n; ++b) {
				if (random.rand(5) == 0) {
					links.append_array({ a, b });
					costs.push_back(random.rand(9));
				}
			}
		}
		for (int j = 0; j < 15; ++j) {
			seeds.push_back(random.rand(n));
			labels.push_back(random.rand(label_count));
			initial.push_back(random.rand(5));
		}
		const Dictionary result = MathdotGraphs::nearest_labels(n, links, costs, seeds, labels, k, initial);
		const PackedInt32Array found_labels = result["labels"];
		const PackedInt64Array found_distances = result["distances"];
		REQUIRE(found_labels.size() == n * k);
		REQUIRE(found_distances.size() == n * k);
		LocalVector<int64_t> all;
		all.resize(n * label_count);
		for (int64_t &d : all) {
			d = inf;
		}
		for (int i = 0; i < seeds.size(); ++i) {
			const int slot = labels[i] * n + seeds[i];
			all[slot] = MIN(all[slot], initial[i]);
		}
		// Bellman-Ford, no heap or pruning, for every label independently.
		for (int label = 0; label < label_count; ++label) {
			for (int step = 0; step < n; ++step) {
				for (int i = 0; i < costs.size(); ++i) {
					const int a = label * n + links[2 * i], b = label * n + links[2 * i + 1];
					if (all[a] != inf) {
						all[b] = MIN(all[b], all[a] + costs[i]);
					}
				}
			}
		}
		for (int point = 0; point < n; ++point) {
			int previous_label = -1;
			int64_t previous_distance = -1;
			for (int rank = 0; rank < k; ++rank) {
				int best_label = -1;
				int64_t best_distance = inf;
				for (int label = 0; label < label_count; ++label) {
					const int64_t d = all[label * n + point];
					if (d == inf || d < previous_distance || (d == previous_distance && label <= previous_label)) {
						continue;
					}
					if (d < best_distance) {
						best_distance = d;
						best_label = label;
					}
				}
				CHECK(found_labels[point * k + rank] == best_label);
				CHECK(found_distances[point * k + rank] == (best_label == -1 ? -1 : best_distance));
				previous_distance = best_distance;
				previous_label = best_label;
			}
		}
	}
}

} // namespace TestMathdotGraphs
