/**************************************************************************/
/*  mathdot_statistics.h                                                  */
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
#include "core/templates/local_vector.h"
#include "core/variant/dictionary.h"
#include "core/variant/typed_array.h"

// Waiting lines, balance tests that stop early, and few tests for many settings.
class MathdotStatistics : public RefCounted {
	GDCLASS(MathdotStatistics, RefCounted);

protected:
	static void _bind_methods();

public:
	static Dictionary split_matchups(const PackedInt64Array &p_wins, int p_characters);
	static double get_queue_wait(double p_arrivals, double p_service_time, int p_servers);
	static double get_queue_length(double p_arrivals, double p_service_time, int p_servers);
	static double unload_wait(double p_break_even, double p_roll);
	static int judge_early(int64_t p_wins, int64_t p_losses, double p_fine_rate, double p_bad_rate, double p_error);
	static Dictionary audit_early_judge(double p_fine_rate, double p_bad_rate, double p_alpha, double p_beta, int p_max_trials, double p_true_rate);
	static PackedInt32Array rank_votes(const TypedArray<PackedInt32Array> &p_ballots, int p_options, uint64_t p_seed);
	static TypedArray<PackedInt32Array> cover_pairs(const PackedInt32Array &p_choices, const PackedInt32Array &p_impossible, uint64_t p_seed);
	static TypedArray<PackedInt32Array> cover_pairs_deterministic(const PackedInt32Array &p_choices, const PackedInt32Array &p_impossible = PackedInt32Array());
	static Dictionary audit_pair_coverage(const TypedArray<PackedInt32Array> &p_runs, const PackedInt32Array &p_choices, const PackedInt32Array &p_impossible = PackedInt32Array(), bool p_check_triples = false);
};

// Finds out in a few games how good someone is.
class MathdotSkill : public RefCounted {
	GDCLASS(MathdotSkill, RefCounted);

	double lowest = 0.0;
	double step = 0.0;
	double drift = 10.0;
	LocalVector<double> chances;

protected:
	static void _bind_methods();

public:
	MathdotSkill() { setup(1500.0, 350.0); }

	void setup(double p_average, double p_spread);
	void set_drift(double p_drift);
	double get_drift() const { return drift; }
	void add_result(double p_opponent, double p_score, double p_opponent_uncertainty);
	double get_level() const;
	double get_uncertainty() const;
	double get_win_chance(double p_opponent) const;
	PackedFloat64Array save_state() const;
	void load_state(const PackedFloat64Array &p_state);
};
