/**************************************************************************/
/*  mathdot_deadline_walk_math.h                                               */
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
#include <cmath>
#include <cstdint>
#include <limits>
#include <vector>

// Backward log-domain Doob h-transform on a finite weighted directed graph.
namespace MathdotDeadlineWalkMath {
constexpr double impossible = -std::numeric_limits<double>::infinity();
constexpr int64_t max_table = 16000000;
constexpr int64_t max_work = 200000000;
inline bool build(const int32_t *offsets, int n, const int32_t *targets, const double *prob, int edges,
		const int32_t *goals, int goal_count, int steps, std::vector<double> &logs, std::vector<double> &h) {
	if (n <= 0 || n > max_table || steps < 0 || int64_t(n) * (int64_t(steps) + 1) > max_table ||
			edges < 0 || edges > max_work || int64_t(edges) * steps > max_work || goal_count <= 0 ||
			offsets[0] != 0 || offsets[n] != edges) {
		return false;
	}
	for (int i = 0; i < n; ++i) {
		if (offsets[i] < 0 || offsets[i + 1] < offsets[i] || offsets[i + 1] > edges) {
			return false;
		}
		double sum = 0;
		for (int k = offsets[i]; k < offsets[i + 1]; ++k) {
			if (targets[k] < 0 || targets[k] >= n || !std::isfinite(prob[k]) || prob[k] < 0 || prob[k] > 1) {
				return false;
			}
			sum += prob[k];
		}
		if (sum > 1.0 + 1e-12) {
			return false;
		}
	}
	for (int k = 0; k < goal_count; ++k) {
		if (goals[k] < 0 || goals[k] >= n) {
			return false;
		}
	}
	logs.resize(edges);
	for (int k = 0; k < edges; ++k) {
		logs[k] = prob[k] > 0 ? std::log(prob[k]) : impossible;
	}
	h.assign(int64_t(n) * (int64_t(steps) + 1), impossible);
	for (int k = 0; k < goal_count; ++k) {
		h[int64_t(steps) * n + goals[k]] = 0;
	}
	for (int t = steps - 1; t >= 0; --t) {
		const double *next = h.data() + int64_t(t + 1) * n;
		double *row = h.data() + int64_t(t) * n;
		for (int i = 0; i < n; ++i) {
			double max_log = impossible;
			for (int k = offsets[i]; k < offsets[i + 1]; ++k) {
				max_log = std::max(max_log, logs[k] + next[targets[k]]);
			}
			if (!std::isfinite(max_log)) {
				continue;
			}
			double sum = 0.0;
			for (int k = offsets[i]; k < offsets[i + 1]; ++k) {
				sum += std::exp(logs[k] + next[targets[k]] - max_log);
			}
			row[i] = max_log + std::log(sum);
		}
	}
	return true;
}

inline double conditional_weights(const int32_t *targets, const double *logs, const double *next, int begin, int end, double *weights) {
	double max_log = impossible;
	for (int k = begin; k < end; ++k) {
		max_log = std::max(max_log, logs[k] + next[targets[k]]);
	}
	if (!std::isfinite(max_log)) {
		return 0;
	}
	double sum = 0;
	for (int k = begin; k < end; ++k) {
		weights[k - begin] = std::exp(logs[k] + next[targets[k]] - max_log);
		sum += weights[k - begin];
	}
	return sum;
}
inline int sample(const int32_t *targets, const double *logs, const double *next, int begin, int end, double uniform) {
	if (!std::isfinite(uniform) || uniform < 0 || uniform >= 1) {
		return -1;
	}
	double max_log = impossible;
	for (int k = begin; k < end; ++k) {
		max_log = std::max(max_log, logs[k] + next[targets[k]]);
	}
	if (!std::isfinite(max_log)) {
		return -1;
	}
	double sum = 0;
	for (int k = begin; k < end; ++k) {
		sum += std::exp(logs[k] + next[targets[k]] - max_log);
	}
	double r = uniform * sum;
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
} // namespace MathdotDeadlineWalkMath
