/**************************************************************************/
/*  test_mathdot_parabolic.h                                             */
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

#include <algorithm>
#include <limits>

namespace TestMathdotParabolic {

static PackedInt64Array direct(const PackedInt64Array &p_values, int p_width, int p_height, int64_t p_ax, int64_t p_ay, bool p_wrap_x, bool p_wrap_y, bool p_dilate) {
	PackedInt64Array out;
	out.resize(p_values.size());
	for (int y = 0; y < p_height; ++y) {
		for (int x = 0; x < p_width; ++x) {
			int64_t best = p_dilate ? std::numeric_limits<int64_t>::min() : std::numeric_limits<int64_t>::max();
			for (int j = 0; j < p_height; ++j) {
				for (int i = 0; i < p_width; ++i) {
					int64_t dx = Math::abs(x - i);
					int64_t dy = Math::abs(y - j);
					if (p_wrap_x) {
						dx = std::min(dx, int64_t(p_width) - dx);
					}
					if (p_wrap_y) {
						dy = std::min(dy, int64_t(p_height) - dy);
					}
					const int64_t penalty = p_ax * dx * dx + p_ay * dy * dy;
					const int64_t value = p_values[j * p_width + i];
					best = p_dilate ? std::max(best, value - penalty) : std::min(best, value + penalty);
				}
			}
			out.set(y * p_width + x, best);
		}
	}
	return out;
}

static void compare(const PackedInt64Array &p_values, int p_width, int p_height, int64_t p_ax, int64_t p_ay, bool p_wrap_x, bool p_wrap_y) {
	const PackedInt64Array e = MathdotTexture::parabolic_erode(p_values, p_width, p_height, p_ax, p_ay, p_wrap_x, p_wrap_y);
	const PackedInt64Array d = MathdotTexture::parabolic_dilate(p_values, p_width, p_height, p_ax, p_ay, p_wrap_x, p_wrap_y);
	const PackedInt64Array o = MathdotTexture::parabolic_open(p_values, p_width, p_height, p_ax, p_ay, p_wrap_x, p_wrap_y);
	const PackedInt64Array c = MathdotTexture::parabolic_close(p_values, p_width, p_height, p_ax, p_ay, p_wrap_x, p_wrap_y);
	PackedInt64Array neg;
	neg.resize(p_values.size());
	for (int i = 0; i < p_values.size(); ++i) {
		neg.set(i, -p_values[i]);
	}
	const PackedInt64Array open_neg = MathdotTexture::parabolic_open(neg, p_width, p_height, p_ax, p_ay, p_wrap_x, p_wrap_y);
	CHECK(e == direct(p_values, p_width, p_height, p_ax, p_ay, p_wrap_x, p_wrap_y, false));
	CHECK(d == direct(p_values, p_width, p_height, p_ax, p_ay, p_wrap_x, p_wrap_y, true));
	CHECK(o == direct(e, p_width, p_height, p_ax, p_ay, p_wrap_x, p_wrap_y, true));
	CHECK(c == direct(d, p_width, p_height, p_ax, p_ay, p_wrap_x, p_wrap_y, false));
	CHECK(o == MathdotTexture::parabolic_open(o, p_width, p_height, p_ax, p_ay, p_wrap_x, p_wrap_y));
	CHECK(c == MathdotTexture::parabolic_close(c, p_width, p_height, p_ax, p_ay, p_wrap_x, p_wrap_y));
	REQUIRE(o.size() == p_values.size());
	REQUIRE(c.size() == p_values.size());
	REQUIRE(open_neg.size() == p_values.size());
	for (int i = 0; i < p_values.size(); ++i) {
		CHECK(e[i] <= p_values[i]);
		CHECK(d[i] >= p_values[i]);
		CHECK(o[i] <= p_values[i]);
		CHECK(c[i] >= p_values[i]);
		CHECK(c[i] == -open_neg[i]);
	}
}

TEST_CASE("[Mathdot][Texture][Parabolic] Signed exact weighted transforms, opening and periodic seams") {
	// Exhaustive 2x2 fields including the old binary sentinel, all wraps and anisotropic weights.
	const int64_t samples[] = { -1, 0, 13 };
	PackedInt64Array a;
	a.resize(4);
	for (int code = 0; code < 81; ++code) {
		int digits = code;
		for (int i = 0; i < 4; ++i) {
			a.set(i, samples[digits % 3]);
			digits /= 3;
		}
		for (int mode = 0; mode < 4; ++mode) {
			compare(a, 2, 2, 1, 3, mode & 1, mode & 2);
			compare(a, 2, 2, 1000000000LL, 1, mode & 1, mode & 2);
		}
	}
	// Deterministic random non-square fields, mixed extreme range and normal image values.
	uint32_t seed = 123782;
	auto step = [&]() {
		seed = seed * 1664525U + 1013904223U;
		return seed;
	};
	for (int k = 0; k < 320; ++k) {
		const int w = 1 + int(step() % 11);
		const int h = 1 + int(step() % 9);
		const int64_t ax = k & 1 ? 1 + step() % 1000000000 : 1 + step() % 16;
		const int64_t ay = k & 1 ? 1 + step() % 1000000000 : 1 + step() % 16;
		a.resize(w * h);
		for (int i = 0; i < a.size(); ++i) {
			a.set(i, k & 1 ? (int64_t(step()) - 2147483648LL) * 128 : int64_t(step() % 401) - 200);
		}
		compare(a, w, h, ax, ay, k & 1, k & 2);
	}
}

TEST_CASE("[Mathdot][Texture][Parabolic] Full-axis and signed-range guards") {
	constexpr int64_t top = 1000000000000LL;
	constexpr int64_t bottom = -top;
	PackedInt64Array a;
	a.resize(8192);
	a.fill(top);
	a.set(0, bottom);
	const int64_t ax = 1000000000LL;
	const PackedInt64Array e = MathdotTexture::parabolic_erode(a, 8192, 1, ax, 1, true, false);
	REQUIRE(e.size() == a.size());
	for (int i = 0; i < e.size(); ++i) {
		const int64_t near_value = std::min(int64_t(i), int64_t(a.size() - i));
		CHECK(e[i] == std::min(top, bottom + ax * near_value * near_value));
	}
	CHECK(MathdotTexture::parabolic_dilate(PackedInt64Array{ -1 }, 1, 1, 1, 1, true, true)[0] == -1);
	CHECK(MathdotTexture::parabolic_open(PackedInt64Array{ bottom }, 1, 1, 1, 1)[0] == bottom);
	CHECK(MathdotTexture::parabolic_close(PackedInt64Array{ top }, 1, 1, 1, 1)[0] == top);
	CHECK(MathdotTexture::parabolic_close(PackedInt64Array{ -1 }, 1, 1, 1, 1, true, true)[0] == -1);
	const PackedInt64Array c = MathdotTexture::parabolic_close(a, 8192, 1, ax, 1, true, false);
	PackedInt64Array neg_a;
	neg_a.resize(a.size());
	for (int i = 0; i < a.size(); ++i) {
		neg_a.set(i, -a[i]);
	}
	const PackedInt64Array open_neg_a = MathdotTexture::parabolic_open(neg_a, 8192, 1, ax, 1, true, false);
	REQUIRE(c.size() == a.size());
	for (int i = 0; i < c.size(); ++i) {
		CHECK(c[i] >= a[i]);
		CHECK(c[i] == -open_neg_a[i]);
	}
	ERR_PRINT_OFF;
	CHECK(MathdotTexture::parabolic_open(PackedInt64Array{ 0 }, 1, 1, 0, 1).is_empty());
	CHECK(MathdotTexture::parabolic_close(PackedInt64Array{ 0 }, 1, 1, 0, 1).is_empty());
	CHECK(MathdotTexture::parabolic_dilate(PackedInt64Array{ 0 }, 1, 1, 1, 1000000001LL).is_empty());
	CHECK(MathdotTexture::parabolic_close(PackedInt64Array{ 0 }, 1, 1, 1, 1000000001LL).is_empty());
	CHECK(MathdotTexture::parabolic_erode(PackedInt64Array{ INT64_MIN }, 1, 1, 1, 1).is_empty());
	CHECK(MathdotTexture::parabolic_open(PackedInt64Array{ top + 1 }, 1, 1, 1, 1).is_empty());
	CHECK(MathdotTexture::parabolic_close(PackedInt64Array{ bottom - 1 }, 1, 1, 1, 1).is_empty());
	CHECK(MathdotTexture::parabolic_erode(PackedInt64Array{ 0 }, 2, 1, 1, 1).is_empty());
	CHECK(MathdotTexture::parabolic_open(PackedInt64Array{ 0 }, INT64_MAX, INT64_MAX, 1, 1).is_empty());
	CHECK(MathdotTexture::parabolic_close(PackedInt64Array{ 0 }, INT64_MAX, INT64_MAX, 1, 1).is_empty());
	ERR_PRINT_ON;
}

} // namespace TestMathdotParabolic
