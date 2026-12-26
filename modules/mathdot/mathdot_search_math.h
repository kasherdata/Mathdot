/**************************************************************************/
/*  mathdot_search_math.h                                                 */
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
#include <limits>

// Numeric helpers for the game's discrete hidden-object clue model.
namespace MathdotSearchMath {

inline bool normalize(const double *p_weights, int p_count, double *r_belief) {
	double largest = 0.0;
	for (int i = 0; i < p_count; ++i) {
		if (!std::isfinite(p_weights[i]) || p_weights[i] < 0.0) {
			return false;
		}
		largest = std::max(largest, p_weights[i]);
	}
	if (largest == 0.0) {
		return false;
	}
	double total = 0.0;
	for (int i = 0; i < p_count; ++i) {
		r_belief[i] = p_weights[i] / largest;
		total += r_belief[i];
	}
	for (int i = 0; i < p_count; ++i) {
		r_belief[i] /= total;
	}
	return true;
}

// Work in log space so rare but possible clues do not turn into all-zero
// products. r_belief must not alias p_belief.
inline bool observe(const double *p_belief, const double *p_likelihood, int p_count, int p_ruled_out, double *r_belief) {
	const double negative_infinity = -std::numeric_limits<double>::infinity();
	double largest = negative_infinity;
	for (int i = 0; i < p_count; ++i) {
		const double likelihood = p_likelihood[i];
		if (!std::isfinite(likelihood) || likelihood < 0.0 || likelihood > 1.0) {
			return false;
		}
		const double value = i != p_ruled_out && p_belief[i] > 0.0 && likelihood > 0.0 ? std::log(p_belief[i]) + std::log(likelihood) : negative_infinity;
		r_belief[i] = value;
		largest = std::max(largest, value);
	}
	if (!std::isfinite(largest)) {
		return false;
	}
	double total = 0.0;
	for (int i = 0; i < p_count; ++i) {
		r_belief[i] = std::exp(r_belief[i] - largest);
		total += r_belief[i];
	}
	for (int i = 0; i < p_count; ++i) {
		r_belief[i] /= total;
	}
	return true;
}

inline double entropy(const double *p_belief, int p_count) {
	double result = 0.0;
	for (int i = 0; i < p_count; ++i) {
		if (p_belief[i] > 0.0) {
			result -= p_belief[i] * std::log2(p_belief[i]);
		}
	}
	return result;
}

// At least one move to any non-inspected candidate. Outcomes are stored
// consecutively (outcome-major); their probabilities sum to one per cell.
inline bool valid_action(const double *p_distances, const double *p_likelihoods, int p_count, int p_outcomes, int p_inspected) {
	for (int i = 0; i < p_count; ++i) {
		if (!std::isfinite(p_distances[i]) || p_distances[i] > 1e12 || p_distances[i] < (i == p_inspected ? 0.0 : 1.0)) {
			return false;
		}
		double sum = 0.0;
		for (int k = 0; k < p_outcomes; ++k) {
			const double l = p_likelihoods[k * p_count + i];
			if (!std::isfinite(l) || l < 0.0 || l > 1.0) {
				return false;
			}
			sum += l;
		}
		if (std::abs(sum - 1.0) > 1e-9) {
			return false;
		}
	}
	return true;
}

inline double score(const double *p_belief, const double *p_distances, const double *p_likelihoods, int p_count, int p_outcomes, int p_inspected, bool p_distance_aware) {
	double score = 0.0;
	for (int k = 0; k < p_outcomes; ++k) {
		double mass = 0.0;
		double log_mass_sum = 0.0;
		double distance_sum = 0.0;
		for (int i = 0; i < p_count; ++i) {
			if (i == p_inspected) {
				continue; // Finding the object is a terminal branch of score zero.
			}
			const double w = p_belief[i] * p_likelihoods[k * p_count + i];
			if (w > 0.0) {
				mass += w;
				log_mass_sum -= w * std::log2(w);
				if (p_distance_aware) {
					distance_sum += w * p_distances[i];
				}
			}
		}
		if (mass == 0.0) {
			continue;
		}
		const double h = std::max(0.0, std::log2(mass) + log_mass_sum / mass);
		// The weighted-distance expression uses D >= 1 for nonterminal states.
		// expm1 avoids cancellation of very small entropy corrections.
		const double d = p_distance_aware ? std::max(1.0, distance_sum / mass) : 0.0;
		const double cost = p_distance_aware ? std::log2(d + 0.5 * std::expm1(h * std::log(2.0))) : h;
		score += mass * cost;
	}
	return score;
}

// Three exhaustive Poisson observation buckets: zero, one, two or more.
inline void poisson_buckets(double p_mean, double &r_zero, double &r_one, double &r_many) {
	r_zero = std::exp(-p_mean);
	r_one = p_mean * r_zero;
	// Stable Taylor series for very small means.
	if (p_mean < 0.001) {
		r_many = p_mean * p_mean * (0.5 + p_mean * (-1.0 / 3.0 + p_mean * (1.0 / 8.0 - p_mean / 30.0)));
	} else {
		r_many = std::max(0.0, -std::expm1(-p_mean) - r_one);
	}
}

} // namespace MathdotSearchMath
