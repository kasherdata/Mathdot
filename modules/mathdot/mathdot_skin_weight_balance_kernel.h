// SPDX-License-Identifier: MIT
#pragma once
#include <array>
#include <cmath>
#include <cstdint>

namespace MathdotSkinWeightBalanceKernel {
constexpr int SCALE = 65535;
constexpr double SUM_TOLERANCE = 1e-5;
using Weights = std::array<float, 8>;
using Codes = std::array<int32_t, 8>;

// Explicit nearest floor/ceil simplex rounding, not a pose optimizer.
// Invalid inputs are refused; no weights are added to zero influences.
inline bool balance(const Weights &p_weights, int p_count, Codes &r_codes) {
	r_codes = {};
	if (p_count != 4 && p_count != 8) {
		return false;
	}
	double sum = 0.0;
	for (int i = 0; i < p_count; ++i) {
		const float w = p_weights[i];
		if (!std::isfinite(w) || w < 0.0f || w > 1.0f) {
			return false;
		}
		sum += double(w);
	}
	if (!(sum > 0.0) || std::abs(sum - 1.0) > SUM_TOLERANCE) {
		return false;
	}
	std::array<double, 8> remainder{};
	std::array<int, 8> index{};
	int count = 0;
	int used = 0;
	for (int i = 0; i < p_count; ++i) {
		if (p_weights[i] > 0.0f) {
			const double x = double(p_weights[i]) / sum * SCALE;
			r_codes[i] = int32_t(std::floor(x));
			remainder[i] = x - r_codes[i];
			used += r_codes[i];
			index[count++] = i;
		}
	}
	const int left = SCALE - used;
	if (left < 0 || left > count) {
		r_codes = {};
		return false;
	}
	// Stable descending remainders; exact ties preserve original index.
	for (int i = 1; i < count; ++i) {
		const int key = index[i];
		int j = i;
		while (j > 0 && remainder[index[j - 1]] < remainder[key]) {
			index[j] = index[j - 1];
			--j;
		}
		index[j] = key;
	}
	for (int i = 0; i < left; ++i) {
		++r_codes[index[i]];
	}
	int checked_sum = 0;
	for (int i = 0; i < p_count; ++i) {
		const int c = r_codes[i];
		if (c < 0 || c > SCALE || (p_weights[i] == 0.0f && c != 0)) {
			r_codes = {};
			return false;
		}
		checked_sum += c;
	}
	if (checked_sum != SCALE) {
		r_codes = {};
		return false;
	}
	return true;
}
inline float reencode(int32_t p_code) {
	return float(p_code) / float(SCALE);
}
} // namespace MathdotSkinWeightBalanceKernel

