/**************************************************************************/
/*  mathdot_planning.h                                                    */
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

#include "core/math/random_pcg.h"
#include "core/object/ref_counted.h"
#include "core/templates/local_vector.h"

// Spreads jobs that each have to run every few frames, so that no frame gets too many of them.
class MathdotSchedule : public RefCounted {
	GDCLASS(MathdotSchedule, RefCounted);

	struct Job {
		int64_t gap = 0;
		int node = -1;
		bool operator<(const Job &p_other) const { return gap != p_other.gap ? gap < p_other.gap : node < p_other.node; }
	};
	// Either a single job, or two halves that take turns.
	struct Node {
		int halves[2] = { -1, -1 };
		int job = -1;
	};
	// One job per frame, in an order that repeats.
	struct Lane {
		LocalVector<int> nodes;
		LocalVector<int> ranks; // How often the same node came before in the order.
		LocalVector<int> times; // How often it comes in the whole order.
	};

	LocalVector<Node> nodes;
	LocalVector<Lane> lanes;
	int job_count = 0;

	static int64_t _find_base(const LocalVector<Job> &p_jobs);
	static bool _search(const LocalVector<Job> &p_jobs, LocalVector<int> &r_order);
	void _add_doubling_lane(const LocalVector<Job> &p_jobs, int64_t p_base);
	void _add_lane(const LocalVector<Job> &p_jobs);

protected:
	static void _bind_methods();

public:
	void set_gaps(const PackedInt64Array &p_gaps);
	int get_job_count() const { return job_count; }
	int get_lane_count() const { return lanes.size(); }
	PackedInt32Array get_jobs(int64_t p_frame) const;
};

// Draws from a list with odds that are exactly right, at the same speed for any length.
class MathdotLootTable : public RefCounted {
	GDCLASS(MathdotLootTable, RefCounted);

	LocalVector<int> outcomes;
	LocalVector<int> levels; // Where the outcomes of each coin flip begin.
	int item_count = 0;
	RandomPCG random;
	uint64_t seed = RandomPCG::DEFAULT_SEED;
	uint32_t coins = 0;
	int coins_left = 0;

	int _draw();

protected:
	static void _bind_methods();

public:
	void set_weights(const PackedInt64Array &p_weights);
	int get_item_count() const { return item_count; }
	void set_seed(uint64_t p_seed);
	uint64_t get_seed() const { return seed; }
	int draw();
	PackedInt32Array draw_many(int p_count);
};

// Finds words in spite of typing mistakes.
class MathdotText : public RefCounted {
	GDCLASS(MathdotText, RefCounted);

protected:
	static void _bind_methods();

public:
	static int count_typos(const String &p_a, const String &p_b);
	static PackedInt32Array find_closest(const String &p_word, const PackedStringArray &p_words, int p_count);
};
