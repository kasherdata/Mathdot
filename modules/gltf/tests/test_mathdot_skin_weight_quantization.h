/**************************************************************************/
/*  test_mathdot_skin_weight_quantization.h                                                       */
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

#include "../mathdot_skin_weight_quantization.h"
#include "tests/test_macros.h"

namespace TestMathdotGLTFSkinQuantization {

using namespace MathdotGLTFSkinQuantization;

static void decode_normalize(const uint16_t *p_codes, int p_count, uint32_t p_d, float *r_raw, float *r_normalized) {
	volatile float sum = 0.0f;
	for (int i = 0; i < p_count; ++i) {
		r_raw[i] = float(double(p_codes[i]) / p_d);
		sum = sum + r_raw[i];
	}
	for (int i = 0; i < p_count; ++i) {
		r_normalized[i] = r_raw[i] / sum;
	}
}

TEST_CASE("[GLTF][MathdotSkinWeights] Exhaustive direct code round trip") {
	REQUIRE(supported_arithmetic());
	uint32_t failures = 0;
	for (uint32_t i = 0; i <= DENOMINATOR; ++i) {
		uint16_t codes[4] = { uint16_t(i), uint16_t(DENOMINATOR - i), 0, 0 };
		float weights[4];
		if (!encode_for_direct_pack(codes, 4, weights)) {
			++failures;
			continue;
		}
		volatile float scaled = weights[0] * float(DENOMINATOR);
		failures += uint32_t(scaled) != i;
	}
	CHECK(failures == 0);
}

TEST_CASE("[GLTF][MathdotSkinWeights] Integer source parity and permutation after float normalization") {
	REQUIRE(supported_arithmetic());
	const uint16_t u16[8] = { 2159, 10113, 9438, 6123, 11375, 13519, 10910, 1898 };
	const uint16_t u8[8] = { 0, 64, 0, 33, 0, 67, 0, 91 };
	const int perm[8] = { 4, 3, 7, 1, 0, 5, 6, 2 };
	for (uint32_t denominator : { 255U, 65535U }) {
		const uint16_t *source = denominator == 255 ? u8 : u16;
		for (int order = 0; order < 2; ++order) {
			uint16_t original[8], expected[8], repaired[8];
			float raw[8], normalized[8], packed_floats[8];
			int joints[8];
			for (int i = 0; i < 8; ++i) {
				const int j = order ? perm[i] : i;
				original[i] = source[j];
				joints[i] = j;
			}
			decode_normalize(original, 8, denominator, raw, normalized);
			REQUIRE(original_integer_codes(raw, 8, denominator, expected));
			REQUIRE(exact_grid_codes(normalized, joints, 8, repaired));
			REQUIRE(encode_for_direct_pack(repaired, 8, packed_floats));
			uint32_t sum = 0;
			for (int i = 0; i < 8; ++i) {
				CHECK(repaired[i] == expected[i]);
				sum += repaired[i];
			}
			CHECK(sum == DENOMINATOR);
		}
	}
	float equal[4] = { .25f, .25f, .25f, .25f };
	int joints[4] = { 7, 2, 5, 9 };
	uint16_t code[4];
	REQUIRE(exact_grid_codes(equal, joints, 4, code));
	CHECK(code[0] == 16384);
	CHECK(code[1] == 16384);
	CHECK(code[2] == 16384);
	CHECK(code[3] == 16383);
}

TEST_CASE("[GLTF][MathdotSkinWeights] Refuse malformed or unsupported input without output writes") {
	REQUIRE(supported_arithmetic());
	const int joints[4] = { 0, 1, 2, 3 };
	const float off_grid[4] = { 1.0f, std::ldexp(1.0f, -100), 0, 0 };
	const float malformed[4] = { 0.5f, 0.25f, 0, 0 };
	const float negative[4] = { 1.0f, -0.25f, 0.25f, 0 };
	const float nonfinite[4] = { 1.0f, std::numeric_limits<float>::infinity(), 0, 0 };
	const float duplicate_weights[4] = { 0.5f, 0.5f, 0, 0 };
	const int duplicates[4] = { 0, 0, 0, 0 };
	const int zero_slots[4] = { 0, 1, 0, 0 };
	uint16_t codes[4] = { 7, 7, 7, 7 };
	CHECK_FALSE(exact_grid_codes(off_grid, joints, 4, codes));
	CHECK_FALSE(exact_grid_codes(malformed, joints, 4, codes));
	CHECK_FALSE(exact_grid_codes(negative, joints, 4, codes));
	CHECK_FALSE(exact_grid_codes(nonfinite, joints, 4, codes));
	CHECK_FALSE(exact_grid_codes(duplicate_weights, duplicates, 4, codes));
	CHECK_FALSE(original_integer_codes(malformed, 4, 255, codes));
	for (int i = 0; i < 4; ++i) {
		CHECK(codes[i] == 7);
	}
	REQUIRE(exact_grid_codes(duplicate_weights, zero_slots, 4, codes));
	CHECK(codes[0] == 32768);
	CHECK(codes[1] == 32767);
	CHECK(codes[2] == 0);
	CHECK(codes[3] == 0);
}

} // namespace TestMathdotGLTFSkinQuantization
