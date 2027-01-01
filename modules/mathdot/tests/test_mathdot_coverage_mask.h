/**************************************************************************/
/*  test_mathdot_coverage_mask.h                                               */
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

#include "../mathdot_coverage_mask.h"
#include "../mathdot_coverage_mask_math.h"
#include "tests/test_macros.h"

#include <cstring>

namespace TestMathdotCoverageMask {

// Independent nearest-even oracle: every nonnegative half <= 1 is exactly
// representable in units of 2^-24. Search the ordered half codes, independently
// of the exponent/bit-shifting implementation under test.
static uint32_t scaled_half(uint16_t p_bits) {
	const uint32_t exp = p_bits >> 10;
	const uint32_t mantissa = p_bits & 1023;
	return exp == 0 ? mantissa : ((1024U + mantissa) << (exp - 1));
}

static uint16_t reference_half(uint32_t p_count, uint32_t p_shift) {
	const uint32_t target = p_count << (24 - p_shift);
	uint16_t low = 0, high = 0x3c00;
	if (target == (1U << 24)) {
		return high;
	}
	while (high - low > 1) {
		const uint16_t mid = (low + high) / 2;
		if (scaled_half(mid) <= target) {
			low = mid;
		} else {
			high = mid;
		}
	}
	const uint32_t left = target - scaled_half(low);
	const uint32_t right = scaled_half(high) - target;
	return (left < right || (left == right && !(low & 1))) ? low : high;
}

TEST_CASE("[Mathdot][CoverageMask] Exact dyadic RNE including ties and subnormals") {
	using MathdotCoverageMaskMath::coverage_half_rne;
	for (uint32_t shift = 0; shift <= 15; ++shift) {
		for (uint32_t n = 0; n <= (1U << shift); ++n) {
			CHECK(coverage_half_rne(n, shift) == reference_half(n, shift));
		}
	}
	uint32_t seed = 0x52718a41;
	for (uint32_t shift = 16; shift <= 24; ++shift) {
		for (uint32_t i = 0; i < 2048; ++i) {
			seed = seed * 1664525U + 1013904223U;
			const uint32_t n = seed % ((1U << shift) + 1);
			CHECK(coverage_half_rne(n, shift) == reference_half(n, shift));
		}
		CHECK(coverage_half_rne(1, shift) == reference_half(1, shift));
		CHECK(coverage_half_rne((1U << shift) - 1, shift) == reference_half((1U << shift) - 1, shift));
	}
}

static void verify_image(const PackedByteArray &p_binary, int p_width, int p_height) {
	Ref<Image> image = MathdotCoverageMask::prepare(p_binary, p_width, p_height);
	REQUIRE(image.is_valid());
	CHECK(image->get_format() == Image::FORMAT_RH);
	CHECK(image->get_width() == p_width);
	CHECK(image->get_height() == p_height);
	const PackedByteArray bytes = image->get_data();
	int64_t offset = 0;
	int w = p_width, h = p_height, bx = 1, by = 1;
	uint32_t shift = 0;
	for (;;) {
		for (int y = 0; y < h; ++y) {
			for (int x = 0; x < w; ++x) {
				uint32_t n = 0;
				for (int dy = 0; dy < by; ++dy) {
					for (int dx = 0; dx < bx; ++dx) {
						n += p_binary[(y * by + dy) * p_width + x * bx + dx] == 255;
					}
				}
				REQUIRE(offset + 2 <= bytes.size());
				uint16_t bits;
				std::memcpy(&bits, bytes.ptr() + offset, sizeof(bits));
				CHECK(bits == reference_half(n, shift));
				offset += 2;
			}
		}
		if (w == 1 && h == 1) {
			break;
		}
		if (w > 1) {
			w >>= 1;
			bx <<= 1;
			++shift;
		}
		if (h > 1) {
			h >>= 1;
			by <<= 1;
			++shift;
		}
	}
	CHECK(offset == bytes.size());
}

TEST_CASE("[Mathdot][CoverageMask] Rectangular binary masks and exact base counts") {
	const Vector2i sizes[] = { Vector2i(1, 1), Vector2i(1, 32), Vector2i(64, 1), Vector2i(8, 32), Vector2i(32, 8), Vector2i(64, 64), Vector2i(256, 64) };
	uint32_t seed = 0x6a413f21;
	for (const Vector2i &size : sizes) {
		PackedByteArray mask;
		mask.resize(size.x * size.y);
		for (int pattern = 0; pattern < 4; ++pattern) {
			for (int64_t i = 0; i < mask.size(); ++i) {
				seed = seed * 1664525U + 1013904223U;
				const bool on = pattern == 0 ? false : pattern == 1 ? true : pattern == 2 ? (((i % size.x) + (i / size.x)) & 1) != 0 : (seed >> 24) < 73;
				mask.set(i, on ? 255 : 0);
			}
			verify_image(mask, size.x, size.y);
		}
	}
}

TEST_CASE("[Mathdot][CoverageMask] Reject unsupported dimensions and values") {
	ERR_PRINT_OFF;
	CHECK(MathdotCoverageMask::prepare(PackedByteArray(), 0, 1).is_null());
	CHECK(MathdotCoverageMask::prepare(PackedByteArray(), -1, 4).is_null());
	CHECK(MathdotCoverageMask::prepare(PackedByteArray(), INT64_MAX, INT64_MAX).is_null());
	CHECK(MathdotCoverageMask::prepare(PackedByteArray(), 8192, 1).is_null());
	CHECK(MathdotCoverageMask::prepare(PackedByteArray{ 0, 0, 0 }, 3, 1).is_null());
	CHECK(MathdotCoverageMask::prepare(PackedByteArray{ 0 }, 2, 1).is_null());
	CHECK(MathdotCoverageMask::prepare(PackedByteArray{ 0, 128 }, 2, 1).is_null());
	ERR_PRINT_ON;
	CHECK(MathdotCoverageMask::get_shader_code().contains("texelFetch"));
}

} // namespace TestMathdotCoverageMask
