/**************************************************************************/
/*  mathdot_sparse.h                                                      */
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

#include "core/templates/hash_map.h"
#include "core/templates/local_vector.h"
#include "core/templates/sort_array.h"

// Parts that several of the tools use.

// Hands out the smallest key first. Equal keys come in the order of their values, so that results can be repeated.
struct MathdotSmallestFirst {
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
struct MathdotSparseSolver {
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
		MathdotSmallestFirst next;
		LocalVector<bool> done;
		done.resize(rows.size());
		for (uint32_t i = 0; i < rows.size(); i++) {
			done[i] = false;
			next.push(rows[i].size(), i);
		}
		while (!next.is_empty()) {
			const MathdotSmallestFirst::Entry entry = next.pop();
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

struct MathdotGroups {
	LocalVector<int> parent;

	MathdotGroups(int p_count) {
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
