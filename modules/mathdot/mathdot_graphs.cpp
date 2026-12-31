/**************************************************************************/
/*  mathdot_graphs.cpp                                                    */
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


#include "mathdot_graphs.h"

#include "mathdot_sparse.h"
#include "mathdot_nearest_labels.h"

#include "core/math/random_pcg.h"
#include "core/object/class_db.h"
#include "core/templates/hash_map.h"

static constexpr int64_t MAX_CELLS = 1 << 24;

static bool check_links(int p_point_count, const PackedInt32Array &p_links, const PackedFloat64Array &p_values, bool p_optional) {
	ERR_FAIL_COND_V(p_point_count < 0, false);
	ERR_FAIL_COND_V_MSG(p_links.size() % 2 != 0, false, "Every link needs two points.");
	ERR_FAIL_COND_V_MSG(p_values.size() * 2 != p_links.size() && !(p_optional && p_values.is_empty()), false, "There must be one number for each link.");
	for (const int point : p_links) {
		ERR_FAIL_INDEX_V(point, p_point_count, false);
	}
	for (const double value : p_values) {
		ERR_FAIL_COND_V_MSG(!(value > 0.0) || !Math::is_finite(value), false, "The numbers of the links must be above 0.");
	}
	return true;
}

PackedFloat64Array MathdotGraphs::solve_circuit(int p_point_count, const PackedInt32Array &p_wires, const PackedFloat64Array &p_ohms, const Dictionary &p_supplies, const Dictionary &p_loads) {
	PackedFloat64Array volts;
	if (!check_links(p_point_count, p_wires, p_ohms, false)) {
		return volts;
	}
	LocalVector<double> known; // The volts of the supplies.
	known.resize(p_point_count);
	for (double &value : known) {
		value = Math::NaN;
	}
	MathdotGroups groups(p_point_count);
	for (int i = 0; i < p_wires.size(); i += 2) {
		groups.join(p_wires[i], p_wires[i + 1]);
	}
	LocalVector<bool> powered;
	powered.resize(p_point_count);
	for (bool &value : powered) {
		value = false;
	}
	for (const KeyValue<Variant, Variant> &E : p_supplies) {
		ERR_FAIL_INDEX_V((int)E.key, p_point_count, volts);
		known[(int)E.key] = E.value;
		powered[groups.find(E.key)] = true;
	}
	MathdotSparseSolver solver;
	solver.setup(p_point_count);
	LocalVector<double> values;
	values.resize(p_point_count);
	for (int i = 0; i < p_point_count; i++) {
		values[i] = 0.0;
		if (!Math::is_nan(known[i]) || !powered[groups.find(i)]) {
			// Nothing to work out. The number 1 only keeps the solver happy.
			solver.diagonal[i] = 1.0;
			values[i] = Math::is_nan(known[i]) ? 0.0 : known[i];
		}
	}
	for (const KeyValue<Variant, Variant> &E : p_loads) {
		ERR_FAIL_INDEX_V((int)E.key, p_point_count, volts);
		ERR_FAIL_COND_V_MSG(!((double)E.value > 0.0), volts, "The ohms of a load must be above 0.");
		if (Math::is_nan(known[(int)E.key]) && powered[groups.find(E.key)]) {
			solver.diagonal[(int)E.key] += 1.0 / (double)E.value;
		}
	}
	for (int i = 0; i < p_ohms.size(); i++) {
		const int a = p_wires[i * 2];
		const int b = p_wires[i * 2 + 1];
		const double strength = 1.0 / p_ohms[i];
		if (a == b || !powered[groups.find(a)]) {
			continue;
		}
		const bool a_known = !Math::is_nan(known[a]);
		const bool b_known = !Math::is_nan(known[b]);
		if (!a_known && !b_known) {
			solver.connect(a, b, strength);
		} else if (!a_known) {
			solver.diagonal[a] += strength;
			values[a] += strength * known[b];
		} else if (!b_known) {
			solver.diagonal[b] += strength;
			values[b] += strength * known[a];
		}
	}
	solver.factor();
	solver.solve(values);
	volts.resize(p_point_count);
	for (int i = 0; i < p_point_count; i++) {
		volts.set(i, values[i]);
	}
	return volts;
}

PackedFloat64Array MathdotGraphs::link_importance(int p_point_count, const PackedInt32Array &p_links, const PackedFloat64Array &p_weights) {
	PackedFloat64Array importance;
	if (!check_links(p_point_count, p_links, p_weights, true)) {
		return importance;
	}
	// One point of every separate part is held at 0.
	MathdotGroups groups(p_point_count);
	for (int i = 0; i < p_links.size(); i += 2) {
		groups.join(p_links[i], p_links[i + 1]);
	}
	MathdotSparseSolver solver;
	solver.setup(p_point_count);
	for (int i = 0; i < p_point_count; i++) {
		solver.diagonal[i] = groups.find(i) == i ? 1.0 : 0.0;
	}
	const int link_count = p_links.size() / 2;
	for (int i = 0; i < link_count; i++) {
		const int a = p_links[i * 2];
		const int b = p_links[i * 2 + 1];
		const double weight = p_weights.is_empty() ? 1.0 : p_weights[i];
		const bool a_held = groups.find(a) == a;
		const bool b_held = groups.find(b) == b;
		if (a == b) {
			continue;
		} else if (!a_held && !b_held) {
			solver.connect(a, b, weight);
		} else {
			solver.diagonal[a_held ? b : a] += weight;
		}
	}
	solver.factor();
	importance.resize(link_count);
	LocalVector<double> values;
	values.resize(p_point_count);
	for (int i = 0; i < link_count; i++) {
		const int a = p_links[i * 2];
		const int b = p_links[i * 2 + 1];
		if (a == b) {
			importance.set(i, 0.0);
			continue;
		}
		for (double &value : values) {
			value = 0.0;
		}
		values[a] = groups.find(a) == a ? 0.0 : 1.0;
		values[b] = groups.find(b) == b ? 0.0 : -1.0;
		solver.solve(values);
		importance.set(i, CLAMP((values[a] - values[b]) * (p_weights.is_empty() ? 1.0 : p_weights[i]), 0.0, 1.0));
	}
	return importance;
}

PackedFloat64Array MathdotGraphs::balanced_traffic(int p_point_count, const PackedInt32Array &p_roads, const PackedFloat64Array &p_times, const PackedFloat64Array &p_capacities, const PackedFloat64Array &p_travelers, const PackedInt32Array &p_exits, int p_rounds) {
	PackedFloat64Array result;
	if (!check_links(p_point_count, p_roads, p_times, false) || !check_links(p_point_count, p_roads, p_capacities, false)) {
		return result;
	}
	ERR_FAIL_COND_V_MSG(p_travelers.size() != p_point_count, result, "There must be a number of travelers for each point.");
	ERR_FAIL_COND_V(p_rounds < 1, result);
	const int road_count = p_times.size();
	// The roads that lead to each point.
	LocalVector<int> first;
	first.resize(p_point_count + 1);
	for (int &value : first) {
		value = 0;
	}
	for (int i = 0; i < road_count; i++) {
		first[p_roads[i * 2 + 1] + 1]++;
	}
	for (int i = 0; i < p_point_count; i++) {
		first[i + 1] += first[i];
	}
	LocalVector<int> incoming;
	incoming.resize(road_count);
	LocalVector<int> place(first);
	for (int i = 0; i < road_count; i++) {
		incoming[place[p_roads[i * 2 + 1]]++] = i;
	}
	for (const int exit : p_exits) {
		ERR_FAIL_INDEX_V(exit, p_point_count, result);
	}

	LocalVector<double> flow;
	LocalVector<double> target;
	LocalVector<double> cost;
	LocalVector<double> distance;
	LocalVector<double> load;
	LocalVector<int> way;
	LocalVector<int> order;
	flow.resize(road_count);
	target.resize(road_count);
	cost.resize(road_count);
	distance.resize(p_point_count);
	load.resize(p_point_count);
	way.resize(p_point_count);
	// The usual formula for roads: at its capacity, a road takes 15% longer than when it is empty.
	auto time_of = [&](int p_road, double p_flow) {
		const double fullness = p_flow / p_capacities[p_road];
		return p_times[p_road] * (1.0 + 0.15 * fullness * fullness * fullness * fullness);
	};
	// Sends everyone the way that is fastest at the current cost.
	auto send = [&]() {
		for (int i = 0; i < p_point_count; i++) {
			distance[i] = Math::INF;
			load[i] = p_travelers[i];
			way[i] = -1;
		}
		MathdotSmallestFirst next;
		for (const int exit : p_exits) {
			distance[exit] = 0.0;
			next.push(0.0, exit);
		}
		order.clear();
		while (!next.is_empty()) {
			const MathdotSmallestFirst::Entry entry = next.pop();
			if (entry.key > distance[entry.value]) {
				continue;
			}
			order.push_back(entry.value);
			for (int i = first[entry.value]; i < first[entry.value + 1]; i++) {
				const int from = p_roads[incoming[i] * 2];
				const double total = entry.key + cost[incoming[i]];
				if (total < distance[from]) {
					distance[from] = total;
					way[from] = incoming[i];
					next.push(total, from);
				}
			}
		}
		for (double &value : target) {
			value = 0.0;
		}
		for (int i = (int)order.size() - 1; i >= 0; i--) {
			const int point = order[i];
			if (way[point] >= 0) {
				target[way[point]] += load[point];
				load[p_roads[way[point] * 2 + 1]] += load[point];
			}
		}
	};
	for (int i = 0; i < road_count; i++) {
		cost[i] = p_times[i];
	}
	send();
	for (int i = 0; i < p_point_count; i++) {
		ERR_FAIL_COND_V_MSG(!(p_travelers[i] >= 0.0), result, "The number of travelers can't be negative.");
		ERR_FAIL_COND_V_MSG(p_travelers[i] > 0.0 && distance[i] == Math::INF, result, "Some travelers can't reach an exit.");
	}
	for (int i = 0; i < road_count; i++) {
		flow[i] = target[i];
	}
	for (int round = 0; round < p_rounds; round++) {
		double now = 0.0;
		for (int i = 0; i < road_count; i++) {
			cost[i] = time_of(i, flow[i]);
			now += cost[i] * flow[i];
		}
		send();
		double best = 0.0;
		for (int i = 0; i < road_count; i++) {
			best += cost[i] * target[i];
		}
		if (now - best <= 1e-9 * now) {
			break;
		}
		// Move the share of the travelers after which switching no longer helps.
		double low = 0.0;
		double high = 1.0;
		for (int step = 0; step < 40; step++) {
			const double middle = (low + high) * 0.5;
			double slope = 0.0;
			for (int i = 0; i < road_count; i++) {
				const double change = target[i] - flow[i];
				if (change != 0.0) {
					slope += change * time_of(i, flow[i] + middle * change);
				}
			}
			(slope < 0.0 ? low : high) = middle;
		}
		for (int i = 0; i < road_count; i++) {
			flow[i] += low * (target[i] - flow[i]);
		}
	}
	result.resize(road_count);
	for (int i = 0; i < road_count; i++) {
		result.set(i, flow[i]);
	}
	return result;
}

PackedInt32Array MathdotGraphs::smallest_blockade(const Vector2i &p_size, const PackedInt32Array &p_costs, const Vector2i &p_from, const Vector2i &p_to) {
	PackedInt32Array blockade;
	ERR_FAIL_COND_V(p_size.x < 1 || p_size.y < 1 || (int64_t)p_size.x * p_size.y > MAX_CELLS, blockade);
	const int count = p_size.x * p_size.y;
	ERR_FAIL_COND_V_MSG(p_costs.size() != count, blockade, "There must be a cost for each cell.");
	const Rect2i area(Vector2i(), p_size);
	ERR_FAIL_COND_V(!area.has_point(p_from) || !area.has_point(p_to), blockade);
	ERR_FAIL_COND_V_MSG(Math::abs(p_from.x - p_to.x) + Math::abs(p_from.y - p_to.y) <= 1, blockade, "Nothing fits between cells that touch.");
	const int from = p_from.y * p_size.x + p_from.x;
	const int to = p_to.y * p_size.x + p_to.x;
	const int *costs = p_costs.ptr();

	// The largest flow equals the smallest cut. Each cell is a way in and a way out, with a link that can carry its cost.
	// Dinic's algorithm: measure the distance of everything, send as much as possible along the shortest ways, and repeat.
	// Node 2i is the way into cell i, and node 2i + 1 the way out.
	LocalVector<int> through; // What flows through each cell.
	LocalVector<int> sideways; // What flows from the way out of a cell to its neighbor on each side.
	LocalVector<int> level;
	LocalVector<uint8_t> tried;
	through.resize(count);
	sideways.resize(count * 4);
	level.resize(count * 2);
	tried.resize(count * 2);
	for (int &value : through) {
		value = 0;
	}
	for (int &value : sideways) {
		value = 0;
	}
	auto neighbor = [&](int p_cell, int p_side) {
		const int x = p_cell % p_size.x;
		switch (p_side) {
			case 0:
				return x + 1 < p_size.x ? p_cell + 1 : -1;
			case 1:
				return p_cell + p_size.x < count ? p_cell + p_size.x : -1;
			case 2:
				return x > 0 ? p_cell - 1 : -1;
			default:
				return p_cell - p_size.x;
		}
	};
	// Way number p_way out of a node: how much it can carry, and where it leads.
	auto look = [&](int p_node, int p_way, int &r_other) {
		const int cell = p_node / 2;
		if (p_way == 4) {
			r_other = p_node ^ 1;
			if (cell == from || cell == to) {
				return p_node % 2 == 0 ? INT_MAX : 0;
			}
			return p_node % 2 == 0 ? costs[cell] - through[cell] : through[cell];
		}
		const int other = neighbor(cell, p_way);
		if (other < 0 || costs[other] <= 0) {
			return 0;
		}
		if (p_node % 2 == 1) {
			r_other = other * 2;
			return INT_MAX - sideways[cell * 4 + p_way];
		}
		// Take back what came in from there.
		r_other = other * 2 + 1;
		return sideways[other * 4 + (p_way + 2) % 4];
	};
	auto send = [&](int p_node, int p_way, int p_amount) {
		const int cell = p_node / 2;
		if (p_way == 4) {
			through[cell] += p_node % 2 == 0 ? p_amount : -p_amount;
		} else if (p_node % 2 == 1) {
			sideways[cell * 4 + p_way] += p_amount;
		} else {
			sideways[neighbor(cell, p_way) * 4 + (p_way + 2) % 4] -= p_amount;
		}
	};
	const int source = from * 2 + 1;
	const int sink = to * 2;
	LocalVector<int> queue;
	LocalVector<int> path;
	while (true) {
		for (int &value : level) {
			value = -1;
		}
		queue.clear();
		queue.push_back(source);
		level[source] = 0;
		for (uint32_t head = 0; head < queue.size(); head++) {
			for (int way = 0; way < 5; way++) {
				int other = -1;
				if (look(queue[head], way, other) > 0 && level[other] < 0) {
					level[other] = level[queue[head]] + 1;
					queue.push_back(other);
				}
			}
		}
		if (level[sink] < 0) {
			break;
		}
		for (uint8_t &value : tried) {
			value = 0;
		}
		path.clear();
		path.push_back(source);
		while (!path.is_empty()) {
			const int node = path[path.size() - 1];
			if (node == sink) {
				int amount = INT_MAX;
				for (uint32_t i = 0; i + 1 < path.size(); i++) {
					int other;
					amount = MIN(amount, look(path[i], tried[path[i]], other));
				}
				for (uint32_t i = 0; i + 1 < path.size(); i++) {
					send(path[i], tried[path[i]], amount);
				}
				path.resize(1);
				continue;
			}
			bool moved = false;
			for (; tried[node] < 5 && !moved; tried[node] += !moved) {
				int other = -1;
				if (look(node, tried[node], other) > 0 && level[other] == level[node] + 1) {
					path.push_back(other);
					moved = true;
				}
			}
			if (!moved) {
				path.resize(path.size() - 1);
				if (!path.is_empty()) {
					tried[path[path.size() - 1]]++;
				}
			}
		}
	}
	for (int i = 0; i < count; i++) {
		if (costs[i] > 0 && level[i * 2] >= 0 && level[i * 2 + 1] < 0) {
			blockade.push_back(i);
		}
	}
	return blockade;
}

TypedArray<PackedVector2Array> MathdotGraphs::different_routes(const Vector2i &p_size, const PackedByteArray &p_walls, const Vector2i &p_from, const Vector2i &p_to, int p_count) {
	TypedArray<PackedVector2Array> routes;
	ERR_FAIL_COND_V(p_size.x < 1 || p_size.y < 1 || (int64_t)p_size.x * p_size.y > MAX_CELLS, routes);
	const int count = p_size.x * p_size.y;
	ERR_FAIL_COND_V_MSG(p_walls.size() != count, routes, "There must be a number for each cell.");
	const Rect2i area(Vector2i(), p_size);
	ERR_FAIL_COND_V(!area.has_point(p_from) || !area.has_point(p_to), routes);
	const uint8_t *walls = p_walls.ptr();
	const int from = p_from.y * p_size.x + p_from.x;
	const int to = p_to.y * p_size.x + p_to.x;
	if (walls[from] || walls[to] || p_count < 1) {
		return routes;
	}

	// Find the obstacles. One that touches the border can't be walked around, so it doesn't count.
	// Each other obstacle gets a ray from its first cell to the top, just right of the middle of that cell.
	struct Ray {
		int row;
		int obstacle;
	};
	LocalVector<LocalVector<Ray>> rays;
	rays.resize(p_size.x);
	LocalVector<bool> seen;
	seen.resize(count);
	for (bool &value : seen) {
		value = false;
	}
	int obstacles = 0;
	LocalVector<int> queue;
	for (int i = 0; i < count; i++) {
		if (!walls[i] || seen[i]) {
			continue;
		}
		queue.clear();
		queue.push_back(i);
		seen[i] = true;
		bool border = false;
		for (uint32_t head = 0; head < queue.size(); head++) {
			const Vector2i cell(queue[head] % p_size.x, queue[head] / p_size.x);
			border = border || cell.x == 0 || cell.y == 0 || cell.x == p_size.x - 1 || cell.y == p_size.y - 1;
			for (int y = MAX(0, cell.y - 1); y <= MIN(p_size.y - 1, cell.y + 1); y++) {
				for (int x = MAX(0, cell.x - 1); x <= MIN(p_size.x - 1, cell.x + 1); x++) {
					if (walls[y * p_size.x + x] && !seen[y * p_size.x + x]) {
						seen[y * p_size.x + x] = true;
						queue.push_back(y * p_size.x + x);
					}
				}
			}
		}
		if (!border) {
			rays[i % p_size.x].push_back({ i / p_size.x, ++obstacles });
		}
	}

	// The rays that a route crosses, with a sign for the direction, tell how it goes around the obstacles.
	// Crossing a ray and coming back over it cancels. Each of these words is a chain that ends in its last letter.
	static constexpr int MAX_LETTERS = 8;
	static constexpr uint32_t MAX_STATES = 20000000;
	struct Word {
		int parent;
		int letter;
		int length;
	};
	LocalVector<Word> words;
	HashMap<int64_t, int> known_words;
	words.push_back({ -1, 0, 0 });
	auto add_letter = [&](int p_word, int p_letter) {
		if (words[p_word].letter == -p_letter) {
			return words[p_word].parent;
		}
		const int64_t key = (int64_t)p_word * (2 * obstacles + 1) + p_letter + obstacles;
		const int *found = known_words.getptr(key);
		if (found) {
			return *found;
		}
		if (words[p_word].length >= MAX_LETTERS) {
			return -1;
		}
		words.push_back({ p_word, p_letter, words[p_word].length + 1 });
		known_words.insert(key, words.size() - 1);
		return (int)words.size() - 1;
	};

	struct State {
		int cell;
		int word;
		int before;
		double length;
		bool done;
	};
	LocalVector<State> states;
	HashMap<Vector2i, int> known;
	MathdotSmallestFirst next;
	auto guess = [&](int p_cell) {
		const int dx = Math::abs(p_cell % p_size.x - p_to.x);
		const int dy = Math::abs(p_cell / p_size.x - p_to.y);
		return MAX(dx, dy) + (Math::SQRT2 - 1.0) * MIN(dx, dy);
	};
	states.push_back({ from, 0, -1, 0.0, false });
	known.insert(Vector2i(from, 0), 0);
	next.push(guess(from), 0);
	while (!next.is_empty() && routes.size() < p_count) {
		const int at = next.pop().value;
		if (states[at].done) {
			continue;
		}
		states[at].done = true;
		const State state = states[at];
		if (state.cell == to) {
			PackedVector2Array route;
			for (int i = at; i >= 0; i = states[i].before) {
				route.push_back(Vector2(states[i].cell % p_size.x, states[i].cell / p_size.x));
			}
			route.reverse();
			routes.push_back(route);
			continue;
		}
		const Vector2i cell(state.cell % p_size.x, state.cell / p_size.x);
		for (int dy = -1; dy <= 1; dy++) {
			for (int dx = -1; dx <= 1; dx++) {
				const Vector2i other(cell.x + dx, cell.y + dy);
				if ((dx == 0 && dy == 0) || !area.has_point(other) || walls[other.y * p_size.x + other.x]) {
					continue;
				}
				if (dx != 0 && dy != 0 && (walls[cell.y * p_size.x + other.x] || walls[other.y * p_size.x + cell.x])) {
					continue; // Don't cut corners.
				}
				int word = state.word;
				if (dx != 0) {
					// Rays in the same column are crossed in the opposite order on the way back.
					const LocalVector<Ray> &column = rays[MIN(cell.x, other.x)];
					for (uint32_t i = 0; i < column.size() && word >= 0; i++) {
						const Ray &ray = column[dx > 0 ? i : column.size() - 1 - i];
						if (cell.y + other.y < 2 * ray.row) {
							word = add_letter(word, dx * ray.obstacle);
						}
					}
				}
				if (word < 0) {
					continue;
				}
				const int target = other.y * p_size.x + other.x;
				const double length = state.length + (dx != 0 && dy != 0 ? Math::SQRT2 : 1.0);
				const int *found = known.getptr(Vector2i(target, word));
				if (!found) {
					ERR_FAIL_COND_V_MSG(states.size() >= MAX_STATES, routes, "This map is too complicated for so many routes.");
					known.insert(Vector2i(target, word), states.size());
					next.push(length + guess(target), states.size());
					states.push_back({ target, word, at, length, false });
				} else if (length < states[*found].length - 1e-9) {
					states[*found].length = length;
					states[*found].before = at;
					next.push(length + guess(target), *found);
				}
			}
		}
	}
	return routes;
}

PackedInt32Array MathdotGraphs::assign_places(const PackedVector3Array &p_units, const PackedVector3Array &p_places) {
	PackedInt32Array places;
	ERR_FAIL_COND_V_MSG(p_units.size() != p_places.size(), places, "There must be as many places as units.");
	const int count = p_units.size();
	places.resize(count);
	int *w = places.ptrw();
	for (int i = 0; i < count; i++) {
		ERR_FAIL_COND_V(!p_units[i].is_finite() || !p_places[i].is_finite(), PackedInt32Array());
		w[i] = i;
	}
	// Swap wherever that makes the total of the squared distances smaller. Afterwards, no two units can meet on the way.
	auto dot = [](const Vector3 &p_a, const Vector3 &p_b, const Vector3 &p_c, const Vector3 &p_d, double &r_size) {
		double sum = 0.0;
		for (int i = 0; i < 3; i++) {
			const double part = ((double)p_a[i] - p_b[i]) * ((double)p_c[i] - p_d[i]);
			sum += part;
			r_size += Math::abs(part);
		}
		return sum;
	};
	bool changed = true;
	while (changed) {
		changed = false;
		for (int i = 0; i < count; i++) {
			for (int j = i + 1; j < count; j++) {
				double size = 0.0;
				if (dot(p_units[i], p_units[j], p_places[w[i]], p_places[w[j]], size) < -1e-12 * size) {
					SWAP(w[i], w[j]);
					changed = true;
				}
			}
		}
	}
	return places;
}

PackedInt32Array MathdotGraphs::choose_spots(const TypedArray<PackedInt32Array> &p_seen, int p_count, const PackedFloat64Array &p_weights) {
	PackedInt32Array chosen;
	LocalVector<PackedInt32Array> seen;
	int cells = 0;
	for (int i = 0; i < p_seen.size(); i++) {
		seen.push_back(p_seen[i]);
		for (const int cell : seen[i]) {
			ERR_FAIL_COND_V_MSG(cell < 0 || cell >= (1 << 28), chosen, "The numbers of the cells can't be negative.");
			cells = MAX(cells, cell + 1);
		}
	}
	ERR_FAIL_COND_V_MSG(!p_weights.is_empty() && p_weights.size() < cells, chosen, "There must be a weight for each cell, or none at all.");
	LocalVector<bool> covered;
	covered.resize(cells);
	for (bool &value : covered) {
		value = false;
	}
	LocalVector<int> counted; // By which spot a cell was counted last, in case it is listed twice.
	counted.resize(cells);
	for (int &value : counted) {
		value = -1;
	}
	int counting = 0;
	auto gain = [&](int p_spot) {
		double sum = 0.0;
		counting++;
		for (const int cell : seen[p_spot]) {
			if (!covered[cell] && counted[cell] != counting) {
				counted[cell] = counting;
				sum += p_weights.is_empty() ? 1.0 : p_weights[cell];
			}
		}
		return sum;
	};
	// A gain can only shrink. If a spot stays first after its gain was counted again, it is the best.
	MathdotSmallestFirst next;
	for (uint32_t i = 0; i < seen.size(); i++) {
		next.push(-gain(i), i);
	}
	while (chosen.size() < p_count && !next.is_empty()) {
		const MathdotSmallestFirst::Entry entry = next.pop();
		const double now = gain(entry.value);
		if (now <= 0.0) {
			continue;
		}
		if (now < -entry.key) {
			next.push(-now, entry.value);
			continue;
		}
		chosen.push_back(entry.value);
		for (const int cell : seen[entry.value]) {
			covered[cell] = true;
		}
	}
	return chosen;
}

// Whether you can get from one room to another.
static bool can_reach(const LocalVector<LocalVector<int>> &p_next, int p_from, int p_to, LocalVector<int> &r_seen, int p_mark, LocalVector<int> &r_open) {
	r_open.clear();
	r_open.push_back(p_from);
	r_seen[p_from] = p_mark;
	for (uint32_t i = 0; i < r_open.size(); i++) {
		for (const int other : p_next[r_open[i]]) {
			if (other == p_to) {
				return true;
			}
			if (r_seen[other] != p_mark) {
				r_seen[other] = p_mark;
				r_open.push_back(other);
			}
		}
	}
	return p_from == p_to;
}

PackedInt32Array MathdotGraphs::connect_rooms(const PackedInt32Array &p_doors, uint64_t p_seed, bool p_one_piece) {
	const int count = p_doors.size();
	PackedInt32Array result;
	int64_t sum = 0;
	for (const int doors : p_doors) {
		ERR_FAIL_COND_V_MSG(doors < 0 || doors >= count, result, "A room can have between 0 doors and one for each other room.");
		ERR_FAIL_COND_V_MSG(p_one_piece && doors == 0 && count > 1, result, "A room without doors can't be reached.");
		sum += doors;
	}
	ERR_FAIL_COND_V_MSG(sum % 2 != 0, result, "The number of doors must be even, because every corridor has two ends.");
	ERR_FAIL_COND_V_MSG(p_one_piece && sum < 2 * ((int64_t)count - 1), result, "There aren't enough doors to connect all rooms.");
	ERR_FAIL_COND_V(sum > 1 << 24, result);
	// Join the room with the most open doors to those with the next most. If this doesn't work, nothing does.
	LocalVector<LocalVector<int>> next;
	next.resize(count);
	LocalVector<Vector2i> corridors;
	{
		MathdotSmallestFirst most;
		for (int i = 0; i < count; i++) {
			if (p_doors[i] > 0) {
				most.push(-p_doors[i], i);
			}
		}
		LocalVector<MathdotSmallestFirst::Entry> used;
		while (!most.is_empty()) {
			const MathdotSmallestFirst::Entry room = most.pop();
			used.clear();
			for (int i = 0; i < (int)-room.key; i++) {
				ERR_FAIL_COND_V_MSG(most.is_empty(), result, "There is no map with these doors.");
				used.push_back(most.pop());
			}
			for (const MathdotSmallestFirst::Entry &other : used) {
				corridors.push_back(Vector2i(room.value, other.value));
				next[room.value].push_back(other.value);
				next[other.value].push_back(room.value);
				if (other.key < -1.0) {
					most.push(other.key + 1.0, other.value);
				}
			}
		}
	}
	auto swap_ends = [&](int p_first, int p_second) {
		// A-B and C-D turn into A-D and C-B.
		const Vector2i ab = corridors[p_first];
		const Vector2i cd = corridors[p_second];
		next[ab.x][next[ab.x].find(ab.y)] = cd.y;
		next[ab.y][next[ab.y].find(ab.x)] = cd.x;
		next[cd.x][next[cd.x].find(cd.y)] = ab.y;
		next[cd.y][next[cd.y].find(cd.x)] = ab.x;
		corridors[p_first].y = cd.y;
		corridors[p_second].y = ab.y;
	};
	if (p_one_piece && count > 1) {
		// A corridor that closes a circle isn't needed to hold its part together, so use it to join another part.
		while (true) {
			MathdotGroups groups(count);
			LocalVector<int> spare;
			for (uint32_t i = 0; i < corridors.size(); i++) {
				if (groups.find(corridors[i].x) == groups.find(corridors[i].y)) {
					spare.push_back(i);
				} else {
					groups.join(corridors[i].x, corridors[i].y);
				}
			}
			bool changed = false;
			uint32_t used = 0;
			for (uint32_t i = 0; i < corridors.size() && used < spare.size(); i++) {
				if (groups.find(corridors[i].x) != groups.find(corridors[spare[used]].x)) {
					groups.join(corridors[i].x, corridors[spare[used]].x);
					swap_ends(spare[used], i);
					changed = true;
					break; // Which corridors are spare may be different now.
				}
			}
			if (!changed) {
				break;
			}
		}
	}
	// Swapping the ends of random corridors makes every possible map equally likely in the long run.
	RandomPCG random(p_seed);
	LocalVector<int> seen;
	LocalVector<int> open;
	seen.resize(count);
	for (int &value : seen) {
		value = 0;
	}
	const int swaps = corridors.size() < 2 ? 0 : MAX(200, (int)corridors.size() * 20);
	for (int i = 0; i < swaps; i++) {
		const int first = random.rand(corridors.size());
		const int second = random.rand(corridors.size());
		if (random.rand() & 1) {
			SWAP(corridors[first].x, corridors[first].y);
		}
		const int a = corridors[first].x;
		const int b = corridors[first].y;
		const int c = corridors[second].x;
		const int d = corridors[second].y;
		if (a == c || a == d || b == c || b == d || next[a].has(d) || next[c].has(b)) {
			continue; // This counts as a turn, or some maps would come up more often.
		}
		swap_ends(first, second);
		if (p_one_piece && !can_reach(next, a, c, seen, i + 1, open)) {
			swap_ends(first, second);
		}
	}
	for (const Vector2i &corridor : corridors) {
		result.push_back(corridor.x);
		result.push_back(corridor.y);
	}
	return result;
}

// Gives every cell two links to neighbors, and then joins the loops that come out of that.
struct TourFinder {
	Vector2i size;
	int stride = 0;
	LocalVector<uint8_t> links; // One bit for each direction: right, down, left, up.
	LocalVector<uint8_t> open;
	LocalVector<int> loop;
	LocalVector<int> cells;
	int loops = 0;

	int offset(int p_direction) const { return p_direction == 0 ? 1 : (p_direction == 1 ? stride : (p_direction == 2 ? -1 : -stride)); }

	void toggle(int p_cell, int p_direction) {
		links[p_cell] ^= 1 << p_direction;
		links[p_cell + offset(p_direction)] ^= 1 << (p_direction ^ 2);
	}

	// Looks for a way to give p_cell another link, by taking links away and adding them in turns.
	bool link_more(int p_cell, int p_side, LocalVector<int> &r_from, LocalVector<int> &r_queue) {
		for (int &value : r_from) {
			value = -1;
		}
		r_queue.clear();
		r_queue.push_back(p_cell);
		r_from[p_cell] = 4;
		for (uint32_t i = 0; i < r_queue.size(); i++) {
			const int cell = r_queue[i];
			const bool adding = is_black(cell) == (p_side == 1);
			for (int direction = 0; direction < 4; direction++) {
				const int other = cell + offset(direction);
				const bool linked = links[cell] & (1 << direction);
				if (!open[other] || linked == adding || r_from[other] >= 0) {
					continue;
				}
				r_from[other] = direction ^ 2;
				if (adding && count_links(other) < 2) {
					for (int at = other; at != p_cell;) {
						const int back = r_from[at];
						toggle(at, back);
						at += offset(back);
					}
					return true;
				}
				r_queue.push_back(other);
			}
		}
		return false;
	}

	bool is_black(int p_cell) const { return (p_cell % stride + p_cell / stride) & 1; }
	int count_links(int p_cell) const {
		const int value = links[p_cell];
		return (value & 1) + ((value >> 1) & 1) + ((value >> 2) & 1) + (value >> 3);
	}

	void name_loops() {
		loops = 0;
		for (const int cell : cells) {
			loop[cell] = -1;
		}
		for (const int cell : cells) {
			if (loop[cell] >= 0) {
				continue;
			}
			int at = cell;
			int came = -1;
			do {
				loop[at] = loops;
				int direction = 0;
				while (!(links[at] & (1 << direction)) || direction == came) {
					direction++;
				}
				at += offset(direction);
				came = direction ^ 2;
			} while (at != cell);
			loops++;
		}
	}

	// Whether two sides of the square with p_cell at its top left are linked, and the other two aren't.
	bool can_flip(int p_cell) const {
		const int right = p_cell + 1;
		const int down = p_cell + stride;
		if (!open[p_cell] || !open[right] || !open[down] || !open[down + 1]) {
			return false;
		}
		const bool top = links[p_cell] & 1;
		const bool left = links[p_cell] & 2;
		return top != left && top == bool(links[down] & 1) && left == bool(links[right] & 2);
	}
	void flip(int p_cell) {
		toggle(p_cell, 0);
		toggle(p_cell, 1);
		toggle(p_cell + 1, 1);
		toggle(p_cell + stride, 0);
	}
	// The two linked sides of the square.
	void get_sides(int p_cell, int &r_a, int &r_b) const {
		r_a = p_cell;
		r_b = links[p_cell] & 1 ? p_cell + stride : p_cell + 1;
	}

	void join_loops() {
		name_loops();
		MathdotGroups groups(loops);
		for (const int cell : cells) {
			if (can_flip(cell)) {
				int a;
				int b;
				get_sides(cell, a, b);
				if (groups.find(loop[a]) != groups.find(loop[b])) {
					groups.join(loop[a], loop[b]);
					flip(cell);
				}
			}
		}
		name_loops();
	}
};

TypedArray<Vector2i> MathdotGraphs::find_tour(const Vector2i &p_size, const PackedByteArray &p_walls, uint64_t p_seed) {
	TypedArray<Vector2i> route;
	ERR_FAIL_COND_V(p_size.x < 1 || p_size.y < 1 || (int64_t)p_size.x * p_size.y > MAX_CELLS, route);
	ERR_FAIL_COND_V_MSG(!p_walls.is_empty() && p_walls.size() != p_size.x * p_size.y, route, "There must be a number for each cell.");
	TourFinder finder;
	finder.size = p_size;
	finder.stride = p_size.x + 2;
	const int count = finder.stride * (p_size.y + 2);
	finder.links.resize_initialized(count);
	finder.open.resize_initialized(count);
	finder.loop.resize(count);
	int black = 0;
	for (int i = 0; i < p_size.x * p_size.y; i++) {
		if (p_walls.is_empty() || !p_walls[i]) {
			const int cell = (i / p_size.x + 1) * finder.stride + i % p_size.x + 1;
			finder.open[cell] = 1;
			finder.cells.push_back(cell);
			black += finder.is_black(cell);
		}
	}
	if (finder.cells.is_empty() || black * 2 != (int)finder.cells.size()) {
		return route; // Every step goes from black to white or back, so there must be as many of each.
	}
	// Start with what is easy, and repair the rest.
	for (const int cell : finder.cells) {
		for (int direction = 0; direction < 2; direction++) {
			const int other = cell + finder.offset(direction);
			if (finder.open[other] && finder.count_links(cell) < 2 && finder.count_links(other) < 2) {
				finder.toggle(cell, direction);
			}
		}
	}
	LocalVector<int> from;
	LocalVector<int> queue;
	from.resize(count);
	for (const int cell : finder.cells) {
		while (finder.is_black(cell) && finder.count_links(cell) < 2) {
			if (!finder.link_more(cell, 1, from, queue)) {
				return route;
			}
		}
	}
	finder.join_loops();
	// If loops are left, change some squares at random and try again from there.
	RandomPCG random(p_seed);
	const int tries = (int)MIN((int64_t)20000, (int64_t)100000000 / (int64_t)finder.cells.size() / 4);
	LocalVector<uint8_t> best(finder.links);
	int best_loops = finder.loops;
	for (int i = 0; i < tries && best_loops > 1; i++) {
		const int changes = 1 + random.rand(4);
		for (int j = 0; j < changes; j++) {
			for (int k = 0; k < 100; k++) {
				const int cell = finder.cells[random.rand(finder.cells.size())];
				if (finder.can_flip(cell)) {
					finder.flip(cell);
					break;
				}
			}
		}
		finder.join_loops();
		if (finder.loops <= best_loops) {
			best_loops = finder.loops;
			best = finder.links;
		} else {
			finder.links = best;
		}
	}
	if (best_loops > 1) {
		return route;
	}
	const int first = finder.cells[0];
	int at = first;
	int came = -1;
	do {
		route.push_back(Vector2i(at % finder.stride - 1, at / finder.stride - 1));
		int direction = 0;
		while (!(finder.links[at] & (1 << direction)) || direction == came) {
			direction++;
		}
		at += finder.offset(direction);
		came = direction ^ 2;
	} while (at != first);
	return route;
}

Dictionary MathdotGraphs::topple(const Vector2i &p_size, const PackedInt32Array &p_amounts) {
	Dictionary result;
	ERR_FAIL_COND_V(p_size.x < 1 || p_size.y < 1 || (int64_t)p_size.x * p_size.y > MAX_CELLS, result);
	const int count = p_size.x * p_size.y;
	ERR_FAIL_COND_V_MSG(p_amounts.size() != count, result, "There must be an amount for each cell.");
	LocalVector<int64_t> amounts;
	amounts.resize(count);
	LocalVector<int> queue;
	LocalVector<bool> queued;
	queued.resize(count);
	for (int i = 0; i < count; i++) {
		ERR_FAIL_COND_V_MSG(p_amounts[i] < 0, result, "The amounts can't be negative.");
		amounts[i] = p_amounts[i];
		queued[i] = amounts[i] >= 4;
		if (queued[i]) {
			queue.push_back(i);
		}
	}
	PackedInt64Array spills;
	spills.resize_initialized(count);
	int64_t *spilled = spills.ptrw();
	// The order doesn't matter for the result, so take whatever is quickest.
	while (!queue.is_empty()) {
		const int cell = queue[queue.size() - 1];
		queue.resize(queue.size() - 1);
		queued[cell] = false;
		const int64_t times = amounts[cell] / 4;
		amounts[cell] -= times * 4;
		spilled[cell] += times;
		const int x = cell % p_size.x;
		const int neighbors[4] = { x + 1 < p_size.x ? cell + 1 : -1, x > 0 ? cell - 1 : -1, cell + p_size.x < count ? cell + p_size.x : -1, cell - p_size.x };
		for (const int neighbor : neighbors) {
			if (neighbor >= 0) {
				amounts[neighbor] += times;
				if (amounts[neighbor] >= 4 && !queued[neighbor]) {
					queued[neighbor] = true;
					queue.push_back(neighbor);
				}
			}
		}
	}
	PackedInt32Array rest;
	rest.resize(count);
	int32_t *w = rest.ptrw();
	for (int i = 0; i < count; i++) {
		w[i] = amounts[i];
	}
	result["amounts"] = rest;
	result["spills"] = spills;
	return result;
}

// If a chaser on one point can go everywhere that a runner on another one can go, the runner's point is of no use to them.
// What is left after taking out all such points is where a runner is safe.
PackedInt32Array MathdotGraphs::find_dodge_spots(int p_point_count, const PackedInt32Array &p_links) {
	PackedInt32Array spots;
	ERR_FAIL_COND_V(!check_links(p_point_count, p_links, PackedFloat64Array(), true), spots);
	LocalVector<HashSet<int>> next;
	next.resize(p_point_count);
	for (int i = 0; i + 1 < p_links.size(); i += 2) {
		if (p_links[i] != p_links[i + 1]) {
			next[p_links[i]].insert(p_links[i + 1]);
			next[p_links[i + 1]].insert(p_links[i]);
		}
	}
	LocalVector<int> open;
	LocalVector<bool> waiting;
	LocalVector<bool> gone;
	for (int i = 0; i < p_point_count; i++) {
		open.push_back(i);
		waiting.push_back(true);
		gone.push_back(false);
	}
	while (!open.is_empty()) {
		const int point = open[open.size() - 1];
		open.remove_at(open.size() - 1);
		waiting[point] = false;
		if (gone[point]) {
			continue;
		}
		for (const int chaser : next[point]) {
			bool covered = true;
			for (const int other : next[point]) {
				if (other != chaser && !next[chaser].has(other)) {
					covered = false;
					break;
				}
			}
			if (covered) {
				gone[point] = true;
				break;
			}
		}
		if (gone[point]) {
			// Only its neighbors can have become useless because of this.
			for (const int other : next[point]) {
				next[other].erase(point);
				if (!waiting[other]) {
					waiting[other] = true;
					open.push_back(other);
				}
			}
		}
	}
	for (int i = 0; i < p_point_count; i++) {
		if (!gone[i] && !next[i].is_empty()) {
			spots.push_back(i);
		}
	}
	return spots;
}

// The pebble game. Every corner can move in two ways, which are its pebbles. A beam that isn't a spare takes one of them,
// and three have to be left for moving and turning the whole frame.
Dictionary MathdotGraphs::test_frame(int p_corner_count, const PackedInt32Array &p_beams) {
	Dictionary result;
	ERR_FAIL_COND_V(!check_links(p_corner_count, p_beams, PackedFloat64Array(), true), result);
	// The beams that a corner has paid for lead to these other corners.
	LocalVector<int> paid;
	LocalVector<int> seen;
	LocalVector<int> from;
	paid.resize(p_corner_count * 2);
	seen.resize(p_corner_count);
	from.resize(p_corner_count);
	for (int i = 0; i < p_corner_count; i++) {
		paid[i * 2] = -1;
		paid[i * 2 + 1] = -1;
		seen[i] = -1;
	}
	auto has_pebble = [&](int p_corner) { return paid[p_corner * 2] < 0 || paid[p_corner * 2 + 1] < 0; };
	int mark = 0;
	LocalVector<int> open;
	// Looks for a corner with a pebble, and moves it here by letting the other end of each beam on the way pay.
	auto fetch = [&](int p_corner, int p_keep) {
		mark++;
		open.clear();
		open.push_back(p_corner);
		seen[p_corner] = mark;
		while (!open.is_empty()) {
			const int corner = open[open.size() - 1];
			open.remove_at(open.size() - 1);
			if (corner != p_corner && corner != p_keep && has_pebble(corner)) {
				int payer = corner;
				while (payer != p_corner) {
					const int before = from[payer];
					paid[paid[payer * 2] < 0 ? payer * 2 : payer * 2 + 1] = before;
					paid[paid[before * 2] == payer ? before * 2 : before * 2 + 1] = -1;
					payer = before;
				}
				return true;
			}
			for (int i = 0; i < 2; i++) {
				const int other = paid[corner * 2 + i];
				if (other >= 0 && seen[other] != mark) {
					seen[other] = mark;
					from[other] = corner;
					open.push_back(other);
				}
			}
		}
		return false;
	};
	auto is_free = [&](int p_corner) { return paid[p_corner * 2] < 0 && paid[p_corner * 2 + 1] < 0; };
	PackedInt32Array spares;
	int useful = 0;
	for (int i = 0; i + 1 < p_beams.size(); i += 2) {
		const int a = p_beams[i];
		const int b = p_beams[i + 1];
		bool found = a != b;
		while (found && !is_free(a)) {
			found = fetch(a, b);
		}
		while (found && !is_free(b)) {
			found = fetch(b, a);
		}
		if (found) {
			paid[a * 2] = b;
			useful++;
		} else {
			spares.push_back(i / 2);
		}
	}
	result["wobbles"] = p_corner_count < 2 ? 0 : p_corner_count * 2 - 3 - useful;
	result["spares"] = spares;
	return result;
}

Dictionary MathdotGraphs::nearest_labels(int p_point_count, const PackedInt32Array &p_links, const PackedInt64Array &p_costs, const PackedInt32Array &p_seed_points, const PackedInt32Array &p_seed_labels, int p_count, const PackedInt64Array &p_seed_costs) {
	using namespace MathdotNearestLabels;
	ERR_FAIL_COND_V_MSG(p_links.size() % 2 != 0 || p_links.size() / 2 != p_costs.size(), Dictionary(), "Every directed link needs two points and one cost.");
	ERR_FAIL_COND_V_MSG(p_seed_points.size() != p_seed_labels.size() || (!p_seed_costs.is_empty() && p_seed_costs.size() != p_seed_points.size()), Dictionary(), "Every seed needs a point, a label and optionally a cost.");
	ERR_FAIL_COND_V_MSG(!valid_shape(p_point_count, p_costs.size(), p_seed_points.size(), p_count), Dictionary(), "Graph or result size exceeds the allowed limits.");
	const int arcs = p_costs.size();
	const int seeds = p_seed_points.size();
	const int64_t *seed_costs = p_seed_costs.is_empty() ? nullptr : p_seed_costs.ptr();
	ERR_FAIL_COND_V_MSG(!valid_inputs(p_point_count, p_links.ptr(), p_costs.ptr(), arcs, p_seed_points.ptr(), p_seed_labels.ptr(), seed_costs, seeds), Dictionary(), "Invalid point, label or nonnegative integer cost.");
	PackedInt32Array labels;
	PackedInt64Array distances;
	ERR_FAIL_COND_V(labels.resize(p_point_count * p_count) != OK, Dictionary());
	ERR_FAIL_COND_V(distances.resize(p_point_count * p_count) != OK, Dictionary());
	run(p_point_count, p_links.ptr(), p_costs.ptr(), arcs, p_seed_points.ptr(), p_seed_labels.ptr(), seed_costs, seeds, p_count, labels.ptrw(), distances.ptrw());
	Dictionary result;
	result["labels"] = labels;
	result["distances"] = distances;
	return result;
}

void MathdotGraphs::_bind_methods() {
	ClassDB::bind_static_method("MathdotGraphs", D_METHOD("nearest_labels", "point_count", "links", "costs", "seed_points", "seed_labels", "count", "seed_costs"), &MathdotGraphs::nearest_labels, DEFVAL(PackedInt64Array()));
	ClassDB::bind_static_method("MathdotGraphs", D_METHOD("find_dodge_spots", "point_count", "links"), &MathdotGraphs::find_dodge_spots);
	ClassDB::bind_static_method("MathdotGraphs", D_METHOD("test_frame", "corner_count", "beams"), &MathdotGraphs::test_frame);
	ClassDB::bind_static_method("MathdotGraphs", D_METHOD("solve_circuit", "point_count", "wires", "ohms", "supplies", "loads"), &MathdotGraphs::solve_circuit, DEFVAL(Dictionary()));
	ClassDB::bind_static_method("MathdotGraphs", D_METHOD("link_importance", "point_count", "links", "weights"), &MathdotGraphs::link_importance, DEFVAL(PackedFloat64Array()));
	ClassDB::bind_static_method("MathdotGraphs", D_METHOD("balanced_traffic", "point_count", "roads", "times", "capacities", "travelers", "exits", "rounds"), &MathdotGraphs::balanced_traffic, DEFVAL(100));
	ClassDB::bind_static_method("MathdotGraphs", D_METHOD("smallest_blockade", "size", "costs", "from", "to"), &MathdotGraphs::smallest_blockade);
	ClassDB::bind_static_method("MathdotGraphs", D_METHOD("different_routes", "size", "walls", "from", "to", "count"), &MathdotGraphs::different_routes);
	ClassDB::bind_static_method("MathdotGraphs", D_METHOD("assign_places", "units", "places"), &MathdotGraphs::assign_places);
	ClassDB::bind_static_method("MathdotGraphs", D_METHOD("choose_spots", "seen", "count", "weights"), &MathdotGraphs::choose_spots, DEFVAL(PackedFloat64Array()));
	ClassDB::bind_static_method("MathdotGraphs", D_METHOD("connect_rooms", "doors", "seed", "one_piece"), &MathdotGraphs::connect_rooms, DEFVAL(0), DEFVAL(true));
	ClassDB::bind_static_method("MathdotGraphs", D_METHOD("find_tour", "size", "walls", "seed"), &MathdotGraphs::find_tour, DEFVAL(PackedByteArray()), DEFVAL(0));
	ClassDB::bind_static_method("MathdotGraphs", D_METHOD("topple", "size", "amounts"), &MathdotGraphs::topple);
}

// MathdotCrowdFlow

void MathdotCrowdFlow::setup(const Vector2i &p_size, double p_cell_size, const PackedByteArray &p_walls, const PackedInt32Array &p_exits) {
	ERR_FAIL_COND(p_size.x < 1 || p_size.y < 1 || (int64_t)p_size.x * p_size.y > MAX_CELLS);
	const int count = p_size.x * p_size.y;
	ERR_FAIL_COND_MSG(!(p_cell_size > 0.0), "The size of the cells must be above 0.");
	ERR_FAIL_COND_MSG(!p_walls.is_empty() && p_walls.size() != count, "There must be a number for each cell, or none at all.");
	for (const int exit : p_exits) {
		ERR_FAIL_INDEX(exit, count);
	}
	size = p_size;
	cell_size = p_cell_size;
	walls = p_walls;
	if (walls.is_empty()) {
		walls.resize_initialized(count);
	}
	exits = p_exits;
	if (density.size() != count) {
		density.clear();
		density.resize_initialized(count);
		left = 0.0;
	}
	distance_dirty = true;
}

void MathdotCrowdFlow::set_speed(double p_speed) {
	ERR_FAIL_COND_MSG(!(p_speed >= 0.0), "The speed can't be negative.");
	speed = p_speed;
}

void MathdotCrowdFlow::set_jam_density(double p_density) {
	ERR_FAIL_COND_MSG(!(p_density > 0.0), "The jam density must be above 0.");
	jam_density = p_density;
}

void MathdotCrowdFlow::set_density(const PackedFloat64Array &p_density) {
	ERR_FAIL_COND_MSG(p_density.size() != size.x * size.y, "There must be a density for each cell. Call setup() first.");
	density = p_density;
	double *w = density.ptrw();
	for (int i = 0; i < density.size(); i++) {
		w[i] = walls[i] ? 0.0 : CLAMP(w[i], 0.0, jam_density);
	}
	left = 0.0;
}

double MathdotCrowdFlow::get_people() const {
	double sum = 0.0;
	for (const double value : density) {
		sum += value;
	}
	return sum * cell_size * cell_size;
}

void MathdotCrowdFlow::_update_distance() {
	distance_dirty = false;
	const int count = size.x * size.y;
	distance.resize(count);
	is_exit.resize(count);
	for (int i = 0; i < count; i++) {
		distance[i] = Math::INF;
		is_exit[i] = false;
	}
	// Solves |grad d| = 1, so that distances are right in every direction (the fast marching method).
	MathdotSmallestFirst next;
	LocalVector<bool> done;
	done.resize(count);
	for (bool &value : done) {
		value = false;
	}
	for (const int exit : exits) {
		if (!walls[exit]) {
			distance[exit] = 0.0;
			is_exit[exit] = true;
			next.push(0.0, exit);
		}
	}
	auto at = [&](int p_x, int p_y) {
		return p_x < 0 || p_y < 0 || p_x >= size.x || p_y >= size.y || !done[p_y * size.x + p_x] ? Math::INF : distance[p_y * size.x + p_x];
	};
	while (!next.is_empty()) {
		const MathdotSmallestFirst::Entry entry = next.pop();
		if (done[entry.value]) {
			continue;
		}
		done[entry.value] = true;
		const int x = entry.value % size.x;
		const int y = entry.value / size.x;
		const Vector2i neighbors[4] = { Vector2i(x + 1, y), Vector2i(x - 1, y), Vector2i(x, y + 1), Vector2i(x, y - 1) };
		for (const Vector2i &cell : neighbors) {
			if (cell.x < 0 || cell.y < 0 || cell.x >= size.x || cell.y >= size.y) {
				continue;
			}
			const int other = cell.y * size.x + cell.x;
			if (walls[other] || done[other]) {
				continue;
			}
			const double a = MIN(at(cell.x - 1, cell.y), at(cell.x + 1, cell.y));
			const double b = MIN(at(cell.x, cell.y - 1), at(cell.x, cell.y + 1));
			const double found = Math::abs(a - b) >= 1.0 || a == Math::INF || b == Math::INF ? MIN(a, b) + 1.0 : (a + b + Math::sqrt(2.0 - (a - b) * (a - b))) * 0.5;
			if (found < distance[other]) {
				distance[other] = found;
				next.push(found, other);
			}
		}
	}
}

void MathdotCrowdFlow::_step(double p_delta) {
	const int count = size.x * size.y;
	const double critical = jam_density * 0.5;
	const double most = critical * speed * 0.5;
	auto flow = [&](double p_density) {
		return p_density * speed * (1.0 - p_density / jam_density);
	};
	const double *now = density.ptr();
	// What every cell wants to send to its neighbors, and what it can accept in total.
	LocalVector<double> sending;
	LocalVector<double> arriving;
	sending.resize(count * 4);
	arriving.resize(count);
	for (double &value : arriving) {
		value = 0.0;
	}
	auto neighbor = [&](int p_cell, int p_side) {
		const int x = p_cell % size.x;
		switch (p_side) {
			case 0:
				return x + 1 < size.x ? p_cell + 1 : -1;
			case 1:
				return p_cell + size.x < count ? p_cell + size.x : -1;
			case 2:
				return x > 0 ? p_cell - 1 : -1;
			default:
				return p_cell - size.x;
		}
	};
	for (int i = 0; i < count; i++) {
		double drops[4] = {};
		double total = 0.0;
		if (now[i] > 0.0 && !is_exit[i] && distance[i] < Math::INF) {
			for (int side = 0; side < 4; side++) {
				const int other = neighbor(i, side);
				drops[side] = other >= 0 && !walls[other] ? MAX(0.0, distance[i] - distance[other]) : 0.0;
				total += drops[side];
			}
		}
		const double can_send = now[i] < critical ? flow(now[i]) : most;
		for (int side = 0; side < 4; side++) {
			sending[i * 4 + side] = total > 0.0 ? can_send * drops[side] / total : 0.0;
			if (sending[i * 4 + side] > 0.0) {
				arriving[neighbor(i, side)] += sending[i * 4 + side];
			}
		}
	}
	const double scale = p_delta / cell_size;
	LocalVector<double> change;
	change.resize(count);
	for (double &value : change) {
		value = 0.0;
	}
	for (int i = 0; i < count; i++) {
		for (int side = 0; side < 4; side++) {
			const double wanted = sending[i * 4 + side];
			if (wanted <= 0.0) {
				continue;
			}
			const int other = neighbor(i, side);
			const double can_accept = now[other] < critical ? most : flow(now[other]);
			const double moved = scale * wanted * MIN(1.0, can_accept / arriving[other]);
			change[i] -= moved;
			change[other] += moved;
		}
		if (is_exit[i]) {
			const double moved = scale * (now[i] < critical ? flow(now[i]) : most);
			change[i] -= moved;
			left += moved * cell_size * cell_size;
		}
	}
	double *w = density.ptrw();
	for (int i = 0; i < count; i++) {
		w[i] += change[i];
	}
}

void MathdotCrowdFlow::advance(double p_delta) {
	ERR_FAIL_COND(!(p_delta >= 0.0));
	ERR_FAIL_COND_MSG(density.is_empty(), "Call setup() first.");
	if (distance_dirty) {
		_update_distance();
	}
	// Nobody may cross more than one cell per step.
	const double steps = Math::ceil(p_delta * speed / (cell_size * 0.9));
	ERR_FAIL_COND_MSG(!(steps < 100000.0), "The time is too long for cells of this size.");
	for (int i = 0; i < (int)steps; i++) {
		_step(p_delta / steps);
	}
}

void MathdotCrowdFlow::_bind_methods() {
	ClassDB::bind_method(D_METHOD("setup", "size", "cell_size", "walls", "exits"), &MathdotCrowdFlow::setup);
	ClassDB::bind_method(D_METHOD("set_speed", "speed"), &MathdotCrowdFlow::set_speed);
	ClassDB::bind_method(D_METHOD("get_speed"), &MathdotCrowdFlow::get_speed);
	ClassDB::bind_method(D_METHOD("set_jam_density", "density"), &MathdotCrowdFlow::set_jam_density);
	ClassDB::bind_method(D_METHOD("get_jam_density"), &MathdotCrowdFlow::get_jam_density);
	ClassDB::bind_method(D_METHOD("set_density", "density"), &MathdotCrowdFlow::set_density);
	ClassDB::bind_method(D_METHOD("get_density"), &MathdotCrowdFlow::get_density);
	ClassDB::bind_method(D_METHOD("get_people"), &MathdotCrowdFlow::get_people);
	ClassDB::bind_method(D_METHOD("get_people_left"), &MathdotCrowdFlow::get_people_left);
	ClassDB::bind_method(D_METHOD("advance", "delta"), &MathdotCrowdFlow::advance);

	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "speed"), "set_speed", "get_speed");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "jam_density"), "set_jam_density", "get_jam_density");
}
