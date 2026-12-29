/**************************************************************************/
/*  mathdot_coverage_mask_math.h                                               */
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

#include <cstdint>

namespace MathdotCoverageMaskMath {

// Preconditions: 0 <= count <= 2^shift, 0 <= shift <= 24.
// Converts the exact dyadic coverage to positive binary16 with nearest-even rounding.
constexpr uint16_t coverage_half_rne(uint32_t p_count, uint32_t p_shift) {
	if (p_count == 0) {
		return 0;
	}
	uint32_t highest = 0;
	for (uint32_t n = p_count; n > 1; n >>= 1) {
		++highest;
	}
	int exponent = int(highest) - int(p_shift);
	if (exponent < -14) {
		// A binary16 subnormal is an integer multiple of 2^-24.
		// The input denominator is no larger than 2^24, so this is exact.
		return uint16_t(p_count << (24 - p_shift));
	}
	uint32_t significand = 0;
	if (highest <= 10) {
		significand = p_count << (10 - highest);
	} else {
		const uint32_t discard = highest - 10;
		significand = p_count >> discard;
		const uint32_t remainder = p_count & ((1U << discard) - 1);
		const uint32_t halfway = 1U << (discard - 1);
		if (remainder > halfway || (remainder == halfway && (significand & 1))) {
			++significand;
		}
		if (significand == 2048) {
			significand = 1024;
			++exponent;
		}
	}
	return uint16_t(((exponent + 15) << 10) | (significand - 1024));
}

static_assert(coverage_half_rne(0, 24) == 0);
static_assert(coverage_half_rne(1, 24) == 1);
static_assert(coverage_half_rne(1024, 24) == 0x0400);
static_assert(coverage_half_rne(2049, 12) == 0x3800);
static_assert(coverage_half_rne(2051, 12) == 0x3802);
static_assert(coverage_half_rne(4095, 12) == 0x3c00);
static_assert(coverage_half_rne(1U << 24, 24) == 0x3c00);

// Preconditions: 0 <= shift <= 24, 0 <= sum <= 255 * 2^shift.
// Exact average of authored linear UNORM8 scalar values, rounded directly
// to nearest-even binary16. Both the sum and denominator fit uint32_t.
// The normal scaled numerator is < 2048 * denominator < 2^43, and
// the subnormal scaled numerator is < 1024 * denominator < 2^42.
constexpr uint64_t fractional_round_even(uint64_t p_numerator, uint64_t p_denominator) {
	const uint64_t quotient = p_numerator / p_denominator;
	const uint64_t remainder = p_numerator % p_denominator;
	return quotient + uint64_t(remainder > p_denominator - remainder || (remainder == p_denominator - remainder && (quotient & 1U)));
}

constexpr uint16_t fractional_coverage_half_rne(uint32_t p_sum, uint32_t p_shift) {
	const uint64_t denominator = uint64_t(255) << p_shift;
	if (p_sum == 0) {
		return 0;
	}
	uint64_t scaled = p_sum;
	int exponent = 0;
	while (scaled < denominator && exponent > -14) {
		scaled <<= 1;
		--exponent;
	}
	if (scaled < denominator) {
		return uint16_t(fractional_round_even(uint64_t(p_sum) << 24, denominator));
	}
	uint64_t significand = fractional_round_even(scaled << 10, denominator);
	if (significand == 2048) {
		significand = 1024;
		++exponent;
	}
	return uint16_t((exponent + 15) * 1024 + significand - 1024);
}

static_assert((uint64_t(255) << 24) == 0xff000000ULL);
static_assert(fractional_coverage_half_rne(0, 24) == 0);
static_assert(fractional_coverage_half_rne(1, 24) == 0);
static_assert(fractional_coverage_half_rne(255, 24) == 1);
static_assert(fractional_coverage_half_rne(255U * 2049U, 12) == 0x3800);
static_assert(fractional_coverage_half_rne(255U * 2051U, 12) == 0x3802);
static_assert(fractional_coverage_half_rne(0xff000000U, 24) == 0x3c00);

} // namespace MathdotCoverageMaskMath
