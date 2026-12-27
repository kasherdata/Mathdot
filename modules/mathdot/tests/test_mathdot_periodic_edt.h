/**************************************************************************/
/*  test_mathdot_periodic_edt.h                                          */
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

#include "../mathdot_media.h"
#include "tests/test_macros.h"

namespace TestMathdotPeriodicEDT {

static PackedInt64Array oracle(const PackedByteArray &p_mask, int p_width, int p_height, bool p_wrap_x, bool p_wrap_y) {
	PackedInt64Array out;
	out.resize(p_mask.size());
	for (int y = 0; y < p_height; ++y) {
		for (int x = 0; x < p_width; ++x) {
			int64_t best = -1;
			for (int j = 0; j < p_mask.size(); ++j) {
				if (!p_mask[j]) {
					continue;
				}
				int64_t dx = Math::abs(x - j % p_width);
				int64_t dy = Math::abs(y - j / p_width);
				if (p_wrap_x) {
					dx = MIN(dx, p_width - dx);
				}
				if (p_wrap_y) {
					dy = MIN(dy, p_height - dy);
				}
				const int64_t d = dx * dx + dy * dy;
				best = best < 0 ? d : MIN(best, d);
			}
			out.set(y * p_width + x, best);
		}
	}
	return out;
}

TEST_CASE("[Mathdot][Texture][PeriodicEDT] Exhaustive exact planar and periodic squared distances") {
	PackedByteArray mask;
	mask.resize(9);
	for (int bits = 0; bits < 512; ++bits) {
		for (int i = 0; i < 9; ++i) {
			mask.set(i, bits & (1 << i) ? uint8_t(37 + i) : 0);
		}
		for (int mode = 0; mode < 4; ++mode) {
			CHECK(MathdotTexture::distance_squared(mask, 3, 3, mode & 1, mode & 2) == oracle(mask, 3, 3, mode & 1, mode & 2));
		}
	}
}

TEST_CASE("[Mathdot][Texture][PeriodicEDT] Validation, degenerate rasters and bounded seam arithmetic") {
	CHECK(MathdotTexture::distance_squared({ 0 }, 1, 1)[0] == -1);
	CHECK(MathdotTexture::distance_squared({ 255 }, 1, 1, true, true)[0] == 0);
	const PackedByteArray stripe{ 1, 0, 0, 0, 0, 0, 0, 0 };
	CHECK(MathdotTexture::distance_squared(stripe, 8, 1)[7] == 49);
	CHECK(MathdotTexture::distance_squared(stripe, 8, 1, true, false)[7] == 1);
	CHECK(MathdotTexture::distance_squared(stripe, 1, 8, false, true)[7] == 1);
	CHECK(MathdotTexture::distance_squared(stripe, 1, 8, true, false)[7] == 49);
	PackedByteArray wide;
	wide.resize(8192);
	wide.fill(0);
	wide.set(0, 1);
	const PackedInt64Array planar = MathdotTexture::distance_squared(wide, 8192, 1);
	const PackedInt64Array wrap = MathdotTexture::distance_squared(wide, 8192, 1, true, false);
	REQUIRE(planar.size() == 8192);
	REQUIRE(wrap.size() == 8192);
	for (int i = 0; i < 8192; ++i) {
		const int64_t near = MIN(i, 8192 - i);
		CHECK(planar[i] == int64_t(i) * i);
		CHECK(wrap[i] == near * near);
	}
	ERR_PRINT_OFF;
	CHECK(MathdotTexture::distance_squared(stripe, 0, 1).is_empty());
	CHECK(MathdotTexture::distance_squared(stripe, -8, 1).is_empty());
	CHECK(MathdotTexture::distance_squared(stripe, 2, 2).is_empty());
	CHECK(MathdotTexture::distance_squared(stripe, INT64_MAX, INT64_MAX).is_empty());
	CHECK(MathdotTexture::distance_squared(stripe, 8193, 1).is_empty());
	CHECK(MathdotTexture::distance_squared(stripe, 8192, 8192).is_empty());
	ERR_PRINT_ON;
}

} // namespace TestMathdotPeriodicEDT
