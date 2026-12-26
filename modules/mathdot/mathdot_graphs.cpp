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

#include "core/object/class_db.h"
#include "core/templates/hash_map.h"
#include "core/templates/local_vector.h"
#include "core/templates/sort_array.h"

static constexpr int64_t MAX_CELLS = 1 << 24;

// Hands out the smallest key first. Equal keys come in the order of their values, so that results can be repeated.
struct SmallestFirst {
	struct Entry {
		double key;
		int value;
		bool operator<(const Entry &p_other) const { return key != p_other.key ? key > p_other.key : value > p_other.value; }
	};
	LocalVector<Entry> heap;
	SortArray<Entry> sorter;

	void push(double p_key, int p_value) {
		heap.push_back({ p_key, p_value });
		sorter.push_heap(0, heap.size() - 1, 0, heap[heap.size() - 1], heap.ptr());
	}
	Entry pop() {
		const Entry top = heap[0];
		sorter.pop_heap(0, heap.size(), heap.ptr());
		heap.resize(heap.size() - 1);
		return top;
	}
	bool is_empty() const { return heap.is_empty(); }
};

// Solves A x = b for a symmetric matrix that is mostly zeros, such as that of a network.
// It eliminates the unknown with the fewest neighbors first, which adds the fewest new numbers.
struct SparseSolver {
	struct Part {
		int row;
		double value;
	};
	LocalVector<double> diagonal;
	LocalVector<HashMap<int, double>> rows;
	LocalVector<int> order;
	LocalVector<LocalVector<Part>> factors;

	void setup(int p_count) {
		diagonal.resize(p_count);
		rows.resize(p_count);
		factors.resize(p_count);
		for (double &value : diagonal) {
			value = 0.0;
		}
	}
	void connect(int p_a, int p_b, double p_strength) {
		diagonal[p_a] += p_strength;
		diagonal[p_b] += p_strength;
		rows[p_a][p_b] -= p_strength;
		rows[p_b][p_a] -= p_strength;
	}
	void factor() {
		SmallestFirst next;
		LocalVector<bool> done;
		done.resize(rows.size());
		for (uint32_t i = 0; i < rows.size(); i++) {
			done[i] = false;
			next.push(rows[i].size(), i);
		}
		while (!next.is_empty()) {
			const SmallestFirst::Entry entry = next.pop();
			const int at = entry.value;
			if (done[at] || entry.key != rows[at].size()) {
				continue;
			}
			done[at] = true;
			order.push_back(at);
			LocalVector<Part> &factor = factors[at];
			for (const KeyValue<int, double> &E : rows[at]) {
				factor.push_back({ E.key, E.value / diagonal[at] });
				rows[E.key].erase(at);
			}
			for (uint32_t i = 0; i < factor.size(); i++) {
				const double scaled = factor[i].value * diagonal[at];
				diagonal[factor[i].row] -= scaled * factor[i].value;
				for (uint32_t j = i + 1; j < factor.size(); j++) {
					const double change = scaled * factor[j].value;
					rows[factor[i].row][factor[j].row] -= change;
					rows[factor[j].row][factor[i].row] -= change;
				}
			}
			for (const Part &part : factor) {
				next.push(rows[part.row].size(), part.row);
			}
			rows[at].clear();
		}
	}
	void solve(LocalVector<double> &r_values) const {
		for (const int at : order) {
			for (const Part &part : factors[at]) {
				r_values[part.row] -= part.value * r_values[at];
			}
		}
		for (int i = (int)order.size() - 1; i >= 0; i--) {
			const int at = order[i];
			double value = r_values[at] / diagonal[at];
			for (const Part &part : factors[at]) {
				value -= part.value * r_values[part.row];
			}
			r_values[at] = value;
		}
	}
};

struct Groups {
	LocalVector<int> parent;

	Groups(int p_count) {
		parent.resize(p_count);
		for (int i = 0; i < p_count; i++) {
			parent[i] = i;
		}
	}
	int find(int p_item) {
		while (parent[p_item] != p_item) {
			parent[p_item] = parent[parent[p_item]];
			p_item = parent[p_item];
		}
		return p_item;
	}
	void join(int p_a, int p_b) { parent[find(p_a)] = find(p_b); }
};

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
	Groups groups(p_point_count);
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
	SparseSolver solver;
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
	Groups groups(p_point_count);
	for (int i = 0; i < p_links.size(); i += 2) {
		groups.join(p_links[i], p_links[i + 1]);
	}
	SparseSolver solver;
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
		SmallestFirst next;
		for (const int exit : p_exits) {
			distance[exit] = 0.0;
			next.push(0.0, exit);
		}
		order.clear();
		while (!next.is_empty()) {
			const SmallestFirst::Entry entry = next.pop();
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
	SmallestFirst next;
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
	SmallestFirst next;
	for (uint32_t i = 0; i < seen.size(); i++) {
		next.push(-gain(i), i);
	}
	while (chosen.size() < p_count && !next.is_empty()) {
		const SmallestFirst::Entry entry = next.pop();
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

void MathdotGraphs::_bind_methods() {
	ClassDB::bind_static_method("MathdotGraphs", D_METHOD("solve_circuit", "point_count", "wires", "ohms", "supplies", "loads"), &MathdotGraphs::solve_circuit, DEFVAL(Dictionary()));
	ClassDB::bind_static_method("MathdotGraphs", D_METHOD("link_importance", "point_count", "links", "weights"), &MathdotGraphs::link_importance, DEFVAL(PackedFloat64Array()));
	ClassDB::bind_static_method("MathdotGraphs", D_METHOD("balanced_traffic", "point_count", "roads", "times", "capacities", "travelers", "exits", "rounds"), &MathdotGraphs::balanced_traffic, DEFVAL(100));
	ClassDB::bind_static_method("MathdotGraphs", D_METHOD("smallest_blockade", "size", "costs", "from", "to"), &MathdotGraphs::smallest_blockade);
	ClassDB::bind_static_method("MathdotGraphs", D_METHOD("different_routes", "size", "walls", "from", "to", "count"), &MathdotGraphs::different_routes);
	ClassDB::bind_static_method("MathdotGraphs", D_METHOD("assign_places", "units", "places"), &MathdotGraphs::assign_places);
	ClassDB::bind_static_method("MathdotGraphs", D_METHOD("choose_spots", "seen", "count", "weights"), &MathdotGraphs::choose_spots, DEFVAL(PackedFloat64Array()));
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
	SmallestFirst next;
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
		const SmallestFirst::Entry entry = next.pop();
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
