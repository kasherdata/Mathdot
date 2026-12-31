/**************************************************************************/
/*  mathdot_skin_weight_quantization.h                                                       */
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

#include <cfenv>
#include <cmath>
#include <cstdint>
#include <limits>

namespace MathdotGLTFSkinQuantization {

constexpr uint64_t GRID = uint64_t(1) << 47;
constexpr uint64_t MASS_BAND = uint64_t(1) << 27; // 2^-20 around 1.
constexpr uint32_t DENOMINATOR = 65535;

inline bool supported_arithmetic() {
#if defined(__FAST_MATH__) || defined(_M_FP_FAST) || (defined(__FINITE_MATH_ONLY__) && __FINITE_MATH_ONLY__ > 0)
	return false;
#else
	if (!std::numeric_limits<float>::is_iec559 || std::numeric_limits<float>::digits != 24 ||
			!std::numeric_limits<double>::is_iec559 || std::numeric_limits<double>::digits != 53 ||
			std::fegetround() != FE_TONEAREST) {
		return false;
	}
	volatile float tiny = std::numeric_limits<float>::denorm_min();
	volatile float normal = std::numeric_limits<float>::min();
	volatile float half = 0.5f;
	volatile float doubled = tiny + tiny;
	volatile float subnormal = normal * half;
	return tiny > 0.0f && doubled == 2.0f * std::numeric_limits<float>::denorm_min() && subnormal == std::ldexp(1.0f, -127);
#endif
}

// The input is the represented float32 vector, not intended prior weights.
// With this grid every count <= 2^47; numerator 65535 * count < 2^63.
inline bool exact_grid_codes(const float *p_weights, const int *p_joints, int p_count, uint16_t *r_codes) {
	if (!supported_arithmetic() || (p_count != 4 && p_count != 8)) {
		return false;
	}
	uint64_t counts[8] = {};
	uint64_t total = 0;
	for (int i = 0; i < p_count; ++i) {
		const float weight = p_weights[i];
		if (!std::isfinite(weight) || weight < 0.0f || weight > 1.0f || p_joints[i] < 0 || p_joints[i] > 65535) {
			return false;
		}
		if (weight > 0.0f) {
			for (int j = 0; j < i; ++j) {
				if (p_weights[j] > 0.0f && p_joints[j] == p_joints[i]) {
					return false;
				}
			}
		}
		const double scaled = double(weight) * double(GRID);
		const uint64_t count = uint64_t(scaled);
		if (double(count) != scaled) {
			return false; // Off-grid positive values are not silently dropped.
		}
		counts[i] = count;
		total += count;
	}
	if (total < GRID - MASS_BAND || total > GRID + MASS_BAND) {
		return false;
	}
	uint64_t remainders[8] = {};
	uint32_t sum = 0;
	uint16_t codes[8] = {};
	for (int i = 0; i < p_count; ++i) {
		const uint64_t numerator = DENOMINATOR * counts[i];
		codes[i] = uint16_t(numerator / total);
		remainders[i] = numerator % total;
		sum += codes[i];
	}
	if (sum > DENOMINATOR || DENOMINATOR - sum >= uint32_t(p_count)) {
		return false;
	}
	for (uint32_t k = sum; k < DENOMINATOR; ++k) {
		int best = -1;
		for (int i = 0; i < p_count; ++i) {
			if (remainders[i] && (best < 0 || remainders[i] > remainders[best] ||
					(remainders[i] == remainders[best] && p_joints[i] < p_joints[best]))) {
				best = i;
			}
		}
		if (best < 0 || codes[best] == DENOMINATOR) {
			return false;
		}
		++codes[best];
		remainders[best] = 0;
	}
	for (int i = 0; i < p_count; ++i) {
		r_codes[i] = codes[i];
	}
	return true;
}

// GLTF normalized integer decoders produce float(code / D). Reconstruct
// each code uniquely by nearest integer, verify the exact decoded float and
// exact original integer sum, then expand U8 to U16 if needed.
inline bool original_integer_codes(const float *p_weights, int p_count, uint32_t p_source_denominator, uint16_t *r_codes) {
	if (!supported_arithmetic() || (p_count != 4 && p_count != 8) || (p_source_denominator != 255 && p_source_denominator != DENOMINATOR)) {
		return false;
	}
	uint32_t sum = 0;
	uint16_t codes[8] = {};
	for (int i = 0; i < p_count; ++i) {
		const float weight = p_weights[i];
		if (!std::isfinite(weight) || weight < 0.0f || weight > 1.0f) {
			return false;
		}
		const uint32_t code = uint32_t(double(weight) * p_source_denominator + 0.5);
		if (code > p_source_denominator || float(double(code) / p_source_denominator) != weight) {
			return false;
		}
		sum += code;
		codes[i] = uint16_t(code * (DENOMINATOR / p_source_denominator));
	}
	if (sum != p_source_denominator) {
		return false;
	}
	for (int i = 0; i < p_count; ++i) {
		r_codes[i] = codes[i];
	}
	return true;
}

// The existing direct FLOAT32 surface packing multiplies by 65535 then
// truncates (for valid nonnegative values). Check this exact representation
// locally; do not pass these floats through normalization again.
inline bool encode_for_direct_pack(const uint16_t *p_codes, int p_count, float *r_weights) {
	if (!supported_arithmetic() || (p_count != 4 && p_count != 8)) {
		return false;
	}
	float weights[8] = {};
	uint32_t sum = 0;
	for (int i = 0; i < p_count; ++i) {
		sum += p_codes[i];
		const float weight = float(double(p_codes[i]) / DENOMINATOR);
		volatile float scaled = weight * float(DENOMINATOR);
		if (uint32_t(scaled) != p_codes[i]) {
			return false;
		}
		weights[i] = weight;
	}
	if (sum != DENOMINATOR) {
		return false;
	}
	for (int i = 0; i < p_count; ++i) {
		r_weights[i] = weights[i];
	}
	return true;
}

} // namespace MathdotGLTFSkinQuantization
