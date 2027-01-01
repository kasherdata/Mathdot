/**************************************************************************/
/*  mathdot_matchups.h                                                    */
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

#include <cmath>
#include <cstdint>

// Complete, equally weighted matchup graph. A win matrix contains the
// number of wins by character i against character j at index i * n + j.
// The caller supplies zeroed output arrays. No allocations in this helper.
namespace MathdotMatchups {

inline bool is_valid(const int64_t *p_wins, int p_count) {
	for (int i = 0; i < p_count; ++i) {
		if (p_wins[i * p_count + i] != 0) {
			return false;
		}
		for (int j = i + 1; j < p_count; ++j) {
			const int64_t a = p_wins[i * p_count + j];
			const int64_t b = p_wins[j * p_count + i];
			if (a < 0 || b < 0 || (a == 0 && b == 0)) {
				return false;
			}
		}
	}
	return true;
}

inline double split(const int64_t *p_wins, int p_count, double *r_strengths, double *r_counters) {
	double total = 0.0;
	for (int i = 0; i < p_count; ++i) {
		for (int j = i + 1; j < p_count; ++j) {
			const int64_t a = p_wins[i * p_count + j];
			const int64_t b = p_wins[j * p_count + i];
			// Equivalent to log((a + 0.5) / (b + 0.5)), but stable
			// when a and b are very large and nearly equal.
			const double flow = a >= b ? std::log1p(double(a - b) / (double(b) + 0.5)) : -std::log1p(double(b - a) / (double(a) + 0.5));
			r_strengths[i] += flow;
			r_strengths[j] -= flow;
			r_counters[i * p_count + j] = flow;
			r_counters[j * p_count + i] = -flow;
			total += flow * flow;
		}
	}
	for (int i = 0; i < p_count; ++i) {
		r_strengths[i] /= p_count;
	}
	double cyclic = 0.0;
	for (int i = 0; i < p_count; ++i) {
		for (int j = i + 1; j < p_count; ++j) {
			const double residual = r_counters[i * p_count + j] - (r_strengths[i] - r_strengths[j]);
			r_counters[i * p_count + j] = residual;
			r_counters[j * p_count + i] = -residual;
			cyclic += residual * residual;
		}
	}
	if (total == 0.0) {
		return 0.0;
	}
	const double share = cyclic / total;
	return share > 1.0 ? 1.0 : share;
}

} // namespace MathdotMatchups
