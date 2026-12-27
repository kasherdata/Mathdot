/**************************************************************************/
/*  mathdot_deadline_walk.cpp                                               */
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

#include "mathdot_deadline_walk.h"

#include "mathdot_deadline_walk_math.h"
#include "core/object/class_db.h"

using namespace MathdotDeadlineWalkMath;

bool MathdotDeadlineWalk::configure(const PackedInt32Array &p_offsets, const PackedInt32Array &p_targets, const PackedFloat64Array &p_probabilities, const PackedInt32Array &p_goals, int p_steps) {
	ERR_FAIL_COND_V_MSG(p_offsets.size() < 2 || p_offsets.size() > max_table + 1 || p_targets.size() != p_probabilities.size() || p_targets.size() > max_table || p_goals.size() > max_table, false, "Provide a valid CSR graph and goal states.");
	std::vector<double> next_logs, next_h;
	const int count = p_offsets.size() - 1;
	ERR_FAIL_COND_V_MSG(!build(p_offsets.ptr(), count, p_targets.ptr(), p_probabilities.ptr(), p_targets.size(),
			p_goals.ptr(), p_goals.size(), p_steps, next_logs, next_h), false, "Invalid graph, transition probabilities (row sum must be <= 1), goals or horizon; table/work limit exceeded.");
	offsets = p_offsets;
	targets = p_targets;
	logs = std::move(next_logs);
	h = std::move(next_h);
	n = count;
	steps = p_steps;
	return true;
}

double MathdotDeadlineWalk::get_log_arrival_probability(int p_step, int p_state) const {
	if (p_step < 0 || p_step > steps || p_state < 0 || p_state >= n) {
		return impossible;
	}
	return h[int64_t(p_step) * n + p_state];
}

bool MathdotDeadlineWalk::can_arrive(int p_step, int p_state) const {
	return std::isfinite(get_log_arrival_probability(p_step, p_state));
}

PackedFloat64Array MathdotDeadlineWalk::get_transition_probabilities(int p_step, int p_state) const {
	PackedFloat64Array result;
	if (p_step >= steps || !can_arrive(p_step, p_state)) {
		return result;
	}
	int begin = offsets[p_state], end = offsets[p_state + 1];
	ERR_FAIL_COND_V(result.resize(end - begin) != OK, PackedFloat64Array());
	double *data = result.ptrw();
	const double sum = conditional_weights(targets.ptr(), logs.data(), h.data() + int64_t(p_step + 1) * n, begin, end, data);
	if (!(sum > 0)) {
		return PackedFloat64Array();
	}
	for (int k = 0; k < result.size(); ++k) {
		data[k] /= sum;
	}
	return result;
}

int MathdotDeadlineWalk::sample_next(int p_step, int p_state, double p_uniform) const {
	if (!std::isfinite(p_uniform) || p_uniform < 0 || p_uniform >= 1 || p_step >= steps || !can_arrive(p_step, p_state)) {
		return -1;
	}
	const int begin = offsets[p_state], end = offsets[p_state + 1];
	const double *next = h.data() + int64_t(p_step + 1) * n;
	double max_log = impossible;
	for (int k = begin; k < end; ++k) {
		max_log = std::max(max_log, logs[k] + next[targets[k]]);
	}
	double sum = 0;
	for (int k = begin; k < end; ++k) {
		sum += std::exp(logs[k] + next[targets[k]] - max_log);
	}
	double r = p_uniform * sum;
	int last = -1;
	for (int k = begin; k < end; ++k) {
		const double w = std::exp(logs[k] + next[targets[k]] - max_log);
		if (w <= 0) {
			continue;
		}
		last = targets[k];
		if (r < w) {
			return last;
		}
		r -= w;
	}
	return last;
}

void MathdotDeadlineWalk::_bind_methods() {
	ClassDB::bind_method(D_METHOD("configure", "offsets", "targets", "probabilities", "goals", "steps"), &MathdotDeadlineWalk::configure);
	ClassDB::bind_method(D_METHOD("can_arrive", "step", "state"), &MathdotDeadlineWalk::can_arrive);
	ClassDB::bind_method(D_METHOD("get_log_arrival_probability", "step", "state"), &MathdotDeadlineWalk::get_log_arrival_probability);
	ClassDB::bind_method(D_METHOD("get_transition_probabilities", "step", "state"), &MathdotDeadlineWalk::get_transition_probabilities);
	ClassDB::bind_method(D_METHOD("sample_next", "step", "state", "uniform"), &MathdotDeadlineWalk::sample_next);
}
