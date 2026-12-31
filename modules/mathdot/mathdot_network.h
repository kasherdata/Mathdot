/**************************************************************************/
/*  mathdot_network.h                                                     */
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

#include "core/object/ref_counted.h"
#include "core/templates/hash_map.h"
#include "core/templates/local_vector.h"
#include "core/variant/typed_array.h"

// Sends where things are in very few bytes, by only sending what the other side can't guess.
class MathdotStateCoder : public RefCounted {
	GDCLASS(MathdotStateCoder, RefCounted);

	static constexpr int MAX_TICKS = 256;

	struct State {
		int64_t tick = -1;
		LocalVector<int64_t> values;
	};
	struct Model;

	LocalVector<double> steps;
	LocalVector<int64_t> periods;
	LocalVector<State> sent; // What the sender wrote, or what the receiver read, by the tick modulo MAX_TICKS.
	int64_t confirmed[2] = { -1, -1 };
	int64_t newest = -1;

	const State *_find(int64_t p_tick) const;
	int64_t _guess(const State *p_last, const State *p_before, int64_t p_tick, uint32_t p_index) const;
	int64_t _wrap(int64_t p_difference, int p_channel) const;
	int _get_context(const State *p_last, const State *p_before, int64_t p_tick, uint32_t p_index) const;
	PackedFloat64Array _to_values(const State &p_state) const;

protected:
	static void _bind_methods();

public:
	void setup(const PackedFloat64Array &p_steps, const PackedFloat64Array &p_periods);
	PackedByteArray encode(int64_t p_tick, const PackedFloat64Array &p_values);
	void confirm(int64_t p_tick);
	Dictionary decode(const PackedByteArray &p_packet);
	PackedFloat64Array get_state(int64_t p_tick) const;
};

// Finds out what differs between two long lists on two computers, by only sending about as much as there are differences.
class MathdotStateDiff : public RefCounted {
	GDCLASS(MathdotStateDiff, RefCounted);

	// The sum of many items, in which equal items of both sides cancel out.
	struct Cell {
		uint64_t items = 0;
		uint32_t checks = 0;
		int64_t count = 0;

		void add(uint64_t p_item, uint32_t p_check, int64_t p_count) {
			items ^= p_item;
			checks ^= p_check;
			count += p_count;
		}
	};
	// An item, and the next cell that it is part of.
	struct Walker {
		uint64_t item = 0;
		uint64_t random = 0;
		uint32_t check = 0;
		int64_t count = 1;
		int64_t cell = 0;

		void advance();
		bool operator<(const Walker &p_other) const { return cell > p_other.cell; } // The nearest cell comes first in a heap.
	};

	int64_t key = 0;
	LocalVector<Walker> own;
	LocalVector<Cell> own_cells;
	LocalVector<Walker> found;
	LocalVector<Cell> differences;
	PackedInt64Array missing;
	PackedInt64Array extra;

	Walker _start(uint64_t p_item) const;
	static void _collect(LocalVector<Walker> &r_walkers, int64_t p_cell, Cell &r_cell);
	bool _is_single(const Cell &p_cell) const;
	void _make_cells(int64_t p_count);

protected:
	static void _bind_methods();

public:
	static int64_t make_item(int64_t p_id, const PackedByteArray &p_state);
	static int64_t get_item_id(int64_t p_item) { return (uint64_t)p_item >> 32; }

	void set_items(const PackedInt64Array &p_items, int64_t p_key);
	PackedByteArray get_cells(int64_t p_from, int64_t p_count);
	bool read_cells(const PackedByteArray &p_cells);
	int64_t get_read_count() const { return differences.size(); }
	bool is_done() const;
	PackedInt64Array get_missing() const { return missing; }
	PackedInt64Array get_extra() const { return extra; }
};

// Extra packets that can stand in for any others that get lost.
class MathdotRepair : public RefCounted {
	GDCLASS(MathdotRepair, RefCounted);

protected:
	static void _bind_methods();

public:
	static TypedArray<PackedByteArray> make_repairs(const TypedArray<PackedByteArray> &p_packets, int p_count);
	static TypedArray<PackedByteArray> restore(const Array &p_packets, const Array &p_repairs);
};
