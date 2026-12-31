/**************************************************************************/
/*  mathdot_nearest_labels.h                                                      */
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

#include <algorithm>
#include <cstdint>
#include <vector>

// Exact top-K distinct labels on a nonnegative integer-weighted directed graph.
// Adapted to multi-source labels from the k-nearest Dijkstra traversal.
// No graph is retained by this helper after a call.
namespace MathdotNearestLabels {

constexpr int32_t MAX_POINTS = 1 << 20;
constexpr int32_t MAX_ARCS = 1 << 22;
constexpr int32_t MAX_SEEDS = 1 << 20;
constexpr int32_t MAX_SLOTS = 1 << 22;
constexpr int32_t MAX_K = 32;
constexpr int64_t MAX_COST = int64_t(1) << 40;
constexpr int32_t NO_LABEL = -1;
constexpr int64_t NO_DISTANCE = -1;

inline bool valid_shape(int64_t p_points, int64_t p_arcs, int64_t p_seeds, int64_t p_k) {
	return p_points > 0 && p_points <= MAX_POINTS && p_arcs >= 0 && p_arcs <= MAX_ARCS &&
			p_seeds >= 0 && p_seeds <= MAX_SEEDS && p_k > 0 && p_k <= MAX_K && p_points * p_k <= MAX_SLOTS;
}

inline bool valid_inputs(int32_t p_points, const int32_t *p_links, const int64_t *p_costs, int32_t p_arcs,
		const int32_t *p_seed_points, const int32_t *p_seed_labels, const int64_t *p_seed_costs, int32_t p_seeds) {
	for (int32_t i = 0; i < p_arcs; ++i) {
		if (p_links[2 * i] < 0 || p_links[2 * i] >= p_points || p_links[2 * i + 1] < 0 || p_links[2 * i + 1] >= p_points ||
				p_costs[i] < 0 || p_costs[i] > MAX_COST) {
			return false;
		}
	}
	for (int32_t i = 0; i < p_seeds; ++i) {
		if (p_seed_points[i] < 0 || p_seed_points[i] >= p_points || p_seed_labels[i] < 0 ||
				(p_seed_costs && (p_seed_costs[i] < 0 || p_seed_costs[i] > MAX_COST))) {
			return false;
		}
	}
	return true;
}

inline bool key_less(int64_t p_distance_a, int32_t p_label_a, int64_t p_distance_b, int32_t p_label_b) {
	return p_distance_a < p_distance_b || (p_distance_a == p_distance_b && p_label_a < p_label_b);
}

// Indexed heap: every unsettled vertex/label slot has exactly one heap entry.
// The slot indices also identify their points; keys live in the result buffers.
class Frontier {
	static constexpr int32_t CHILDREN = 4; // Flatter than a binary heap, so fewer far apart reads.
	int32_t *labels;
	int64_t *distances;
	std::vector<int32_t> heap;
	std::vector<int32_t> positions;

	bool less(int32_t p_a, int32_t p_b) const {
		if (distances[p_a] == distances[p_b] && labels[p_a] == labels[p_b]) {
			return p_a < p_b;
		}
		return key_less(distances[p_a], labels[p_a], distances[p_b], labels[p_b]);
	}

	// The entry that moves is written once at the end, not swapped at each level.
	void bubble_up(int32_t p_index) {
		const int32_t slot = heap[p_index];
		while (p_index > 0) {
			const int32_t parent = (p_index - 1) / CHILDREN;
			if (!less(slot, heap[parent])) {
				break;
			}
			place(p_index, heap[parent]);
			p_index = parent;
		}
		place(p_index, slot);
	}

	void place(int32_t p_index, int32_t p_slot) {
		heap[p_index] = p_slot;
		positions[p_slot] = p_index;
	}

public:
	Frontier(int32_t p_slots, int32_t *r_labels, int64_t *r_distances) :
			labels(r_labels), distances(r_distances), positions(p_slots, -1) {}

	bool empty() const { return heap.empty(); }
	bool pending(int32_t p_slot) const { return positions[p_slot] >= 0; }

	void add_or_decrease(int32_t p_slot) {
		if (!pending(p_slot)) {
			positions[p_slot] = static_cast<int32_t>(heap.size());
			heap.push_back(p_slot);
		}
		bubble_up(positions[p_slot]);
	}

	int32_t pop() {
		const int32_t result = heap.front();
		const int32_t tail = heap.back();
		heap.pop_back();
		positions[result] = -1;
		if (heap.empty()) {
			return result;
		}
		int32_t index = 0;
		const int32_t size = static_cast<int32_t>(heap.size());
		for (;;) {
			const int32_t first = CHILDREN * index + 1;
			if (first >= size) {
				break;
			}
			const int32_t end = std::min(first + CHILDREN, size);
			int32_t child = first;
			for (int32_t i = first + 1; i < end; ++i) {
				if (less(heap[i], heap[child])) {
					child = i;
				}
			}
			if (!less(heap[child], tail)) {
				break;
			}
			place(index, heap[child]);
			index = child;
		}
		place(index, tail);
		return result;
	}
};

// Inputs have already passed valid_shape and valid_inputs. Each label may
// seed many points, repeatedly and with different initial costs. Keep only
// K best feasible paths to distinct labels at each point. An evicted path
// cannot win downstream by following a common suffix: the K better known
// label-paths can follow it too, retaining their order under integer addition.
// A shorter path to the same label can still enter later.
inline void run(int32_t p_points, const int32_t *p_links, const int64_t *p_costs, int32_t p_arcs,
		const int32_t *p_seed_points, const int32_t *p_seed_labels, const int64_t *p_seed_costs, int32_t p_seeds,
		int32_t p_k, int32_t *r_labels, int64_t *r_distances) {
	const int32_t slots = p_points * p_k;
	std::fill_n(r_labels, slots, NO_LABEL);
	std::fill_n(r_distances, slots, NO_DISTANCE);
	if (p_seeds == 0) {
		return;
	}
	std::vector<int32_t> offsets(p_points + 1, 0);
	for (int32_t i = 0; i < p_arcs; ++i) {
		++offsets[p_links[2 * i] + 1];
	}
	for (int32_t i = 1; i <= p_points; ++i) {
		offsets[i] += offsets[i - 1];
	}
	std::vector<int32_t> cursor = offsets;
	std::vector<int32_t> destinations(p_arcs);
	std::vector<int64_t> costs(p_arcs);
	for (int32_t i = 0; i < p_arcs; ++i) {
		const int32_t slot = cursor[p_links[2 * i]]++;
		destinations[slot] = p_links[2 * i + 1];
		costs[slot] = p_costs[i];
	}
	Frontier frontier(slots, r_labels, r_distances);
	// Each block fills from its start. A full one remembers its worst slot.
	std::vector<uint8_t> filled(p_points, 0);
	std::vector<uint8_t> worst(p_points, 0);
	auto offer = [&](int32_t p_point, int32_t p_label, int64_t p_distance) {
		const int32_t base = p_point * p_k;
		const int32_t count = filled[p_point];
		int32_t chosen = base + count;
		if (count == p_k) {
			// Nothing in a full block is worse than this slot, so an offer that
			// doesn't beat it can't improve a label or push one out.
			chosen = base + worst[p_point];
			if (!key_less(p_distance, p_label, r_distances[chosen], r_labels[chosen])) {
				return;
			}
		}
		for (int32_t slot = base; slot < base + count; ++slot) {
			if (r_labels[slot] == p_label) {
				if (!frontier.pending(slot) || p_distance >= r_distances[slot]) {
					return;
				}
				chosen = slot;
				break;
			}
		}
		// Slots settle in order of their keys, and an offer is never better than
		// the slot it came from. So a slot that is worse than an offer is pending.
		if (chosen == base + count) {
			++filled[p_point];
		}
		r_labels[chosen] = p_label;
		r_distances[chosen] = p_distance;
		frontier.add_or_decrease(chosen);
		if (filled[p_point] == p_k) {
			int32_t last = base;
			for (int32_t slot = base + 1; slot < base + p_k; ++slot) {
				if (key_less(r_distances[last], r_labels[last], r_distances[slot], r_labels[slot])) {
					last = slot;
				}
			}
			worst[p_point] = static_cast<uint8_t>(last - base);
		}
	};
	for (int32_t i = 0; i < p_seeds; ++i) {
		offer(p_seed_points[i], p_seed_labels[i], p_seed_costs ? p_seed_costs[i] : 0);
	}
	while (!frontier.empty()) {
		const int32_t slot = frontier.pop();
		const int32_t point = slot / p_k;
		const int32_t label = r_labels[slot];
		const int64_t distance = r_distances[slot];
		for (int32_t i = offsets[point]; i < offsets[point + 1]; ++i) {
			// A simple shortest path and one extra edge times MAX_COST
			// are below 2^61 under the validated point bound.
			offer(destinations[i], label, distance + costs[i]);
		}
	}
	// Sort each small fixed-size result block by (distance, label); empty slots last.
	for (int32_t point = 0; point < p_points; ++point) {
		const int32_t base = point * p_k;
		for (int32_t j = 1; j < p_k; ++j) {
			const int32_t label = r_labels[base + j];
			const int64_t distance = r_distances[base + j];
			if (label == NO_LABEL) {
				continue;
			}
			int32_t i = j;
			while (i > 0 && (r_labels[base + i - 1] == NO_LABEL ||
					key_less(distance, label, r_distances[base + i - 1], r_labels[base + i - 1]))) {
				r_labels[base + i] = r_labels[base + i - 1];
				r_distances[base + i] = r_distances[base + i - 1];
				--i;
			}
			r_labels[base + i] = label;
			r_distances[base + i] = distance;
		}
	}
}

} // namespace MathdotNearestLabels


