/**************************************************************************/
/*  oracle.cpp                                                            */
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

#include "modules/mathdot/mathdot_periodic_edt.h"

#include <algorithm>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <random>
#include <utility>
#include <vector>

using namespace MathdotPeriodicEDT;

static std::vector<int64_t> brute(const std::vector<uint8_t> &mask, int w, int h, bool wx, bool wy) {
	std::vector<std::pair<int, int>> sites;
	for (int i = 0; i < w * h; ++i) {
		if (mask[i]) {
			sites.push_back({ i % w, i / w });
		}
	}
	std::vector<int64_t> out(w * h);
	for (int y = 0; y < h; ++y) {
		for (int x = 0; x < w; ++x) {
			int64_t d = -1;
			for (auto p : sites) {
				int dx = std::abs(x - p.first), dy = std::abs(y - p.second);
				if (wx) {
					dx = std::min(dx, w - dx);
				}
				if (wy) {
					dy = std::min(dy, h - dy);
				}
				int64_t q = int64_t(dx) * dx + int64_t(dy) * dy;
				d = d == -1 ? q : std::min(d, q);
			}
			out[y * w + x] = d;
		}
	}
	return out;
}

// Keep checks live in optimized builds even when NDEBUG removes assert().
static void require(bool ok, const char *what, int w, int h, int mode, int index = -1) {
	if (!ok) {
		std::fprintf(stderr, "%s failed: %dx%d wrap=%d index=%d\n", what, w, h, mode, index);
		std::exit(EXIT_FAILURE);
	}
}

static void check_values(const char *what, const std::vector<int64_t> &actual, const std::vector<int64_t> &expected, int w, int h, int mode) {
	require(actual.size() == expected.size(), what, w, h, mode);
	for (size_t i = 0; i < actual.size(); ++i) {
		if (actual[i] != expected[i]) {
			std::fprintf(stderr, "expected %lld, got %lld\n", static_cast<long long>(expected[i]), static_cast<long long>(actual[i]));
			require(false, what, w, h, mode, static_cast<int>(i));
		}
	}
}

// With unit curvature, -1 at each site and a finite background above the
// largest possible squared distance, erosion equals binary distance minus 1.
// The all-background field stays constant, while the empty mask returns -1.
static void check_signed(const std::vector<uint8_t> &mask, const std::vector<int64_t> &distance, int w, int h, int mode) {
	const int64_t high = int64_t(w - 1) * (w - 1) + int64_t(h - 1) * (h - 1) + 1;
	std::vector<int64_t> field(mask.size()), expected(mask.size()), out(mask.size());
	for (size_t i = 0; i < mask.size(); ++i) {
		field[i] = mask[i] ? -1 : high;
		expected[i] = distance[i] == -1 ? high : distance[i] - 1;
	}
	transform_values(field.data(), w, h, 1, 1, mode & 1, mode & 2, false, out.data());
	check_values("signed erosion", out, expected, w, h, mode);
	for (size_t i = 0; i < mask.size(); ++i) {
		field[i] = -field[i];
		expected[i] = -expected[i];
	}
	transform_values(field.data(), w, h, 1, 1, mode & 1, mode & 2, true, field.data());
	check_values("in-place dual dilation", field, expected, w, h, mode);
}

// In the middle period the intercepts at 4096 and 4098 exceed 2^53.
// Computing each in binary64 before subtraction can erase the one-unit
// offset and make the second site win one pixel too early.
static void check_crossing(bool vertical) {
	constexpr int n = 4096;
	const int w = vertical ? 1 : n;
	const int h = vertical ? n : 1;
	const int mode = vertical ? 2 : 1;
	const int64_t ax = vertical ? 1 : MAX_CURVATURE;
	const int64_t ay = vertical ? MAX_CURVATURE : 1;
	std::vector<int64_t> field(n, MAX_COST), expected(n), out(n);
	field[0] = 0;
	field[2] = 1;
	for (int i = 0; i < n; ++i) {
		const int64_t d0 = std::min(i, n - i);
		const int64_t d2 = std::min(std::abs(i - 2), n - std::abs(i - 2));
		expected[i] = std::min({ MAX_COST, MAX_CURVATURE * d0 * d0, 1 + MAX_CURVATURE * d2 * d2 });
	}
	transform_values(field.data(), w, h, ax, ay, !vertical, vertical, false, out.data());
	check_values("periodic crossing", out, expected, w, h, mode);
}

int main() {
	std::mt19937 rng(0x91753);
	int64_t cases = 0, values = 0;
	auto test = [&](const std::vector<uint8_t> &mask, int w, int h) {
		for (int mode = 0; mode < 4; ++mode) {
			std::vector<int64_t> out(w * h);
			transform(mask.data(), w, h, mode & 1, mode & 2, out.data());
			const auto reference = brute(mask, w, h, mode & 1, mode & 2);
			check_values("binary distance", out, reference, w, h, mode);
			check_signed(mask, reference, w, h, mode);
			++cases;
			values += w * h;
		}
	};
	for (int bits = 0; bits < 512; ++bits) {
		std::vector<uint8_t> mask(9);
		for (int i = 0; i < 9; ++i) {
			if (bits & (1 << i)) {
				mask[i] = 1 + rng() % 255;
			}
		}
		test(mask, 3, 3);
	}
	for (int t = 0; t < 350; ++t) {
		int w = 1 + rng() % 41, h = 1 + rng() % 39;
		if (t % 11 == 0) {
			w = 1;
		}
		if (t % 13 == 0) {
			h = 1;
		}
		std::vector<uint8_t> mask(w * h);
		const unsigned int density = rng() % 101;
		for (auto &v : mask) {
			v = (rng() % 100 < density) ? 1 + rng() % 255 : 0;
		}
		test(mask, w, h);
	}
	// Very long thin dimensions and sparse points; all outputs compared with the direct reference.
	for (auto shape : { std::pair<int, int>{ 8192, 1 }, { 1, 8192 }, { 8192, 17 }, { 19, 8192 } }) {
		int w = shape.first, h = shape.second;
		std::vector<uint8_t> mask(w * h);
		for (int i = 0; i < 13; ++i) {
			mask[rng() % mask.size()] = 255;
		}
		test(mask, w, h);
	}
	check_crossing(false);
	check_crossing(true);
	require(valid_dimensions(8192, 512, 4194304), "max area", 8192, 512, 0);
	require(!valid_dimensions(INT64_MAX, INT64_MAX, 1), "oversized dimensions", 0, 0, 0);
	require(!valid_dimensions(8192, 513, 4202496), "oversized area", 8192, 513, 0);
	require(!valid_dimensions(4, 4, 15), "size mismatch", 4, 4, 0);
	require(!valid_dimensions(4294967304LL, 1, 8), "width truncation", 8, 1, 0);

	const int w = 128, h = 128;
	std::vector<uint8_t> mask(w * h);
	for (auto &v : mask) {
		v = rng() % 100 < 15;
	}
	std::vector<int64_t> out(w * h);
	auto t = std::chrono::steady_clock::now();
	for (int i = 0; i < 10; ++i) {
		transform(mask.data(), w, h, true, true, out.data());
	}
	auto mid = std::chrono::steady_clock::now();
	auto expected = brute(mask, w, h, true, true);
	auto end = std::chrono::steady_clock::now();
	check_values("benchmark sample", out, expected, w, h, 3);
	printf("128x128 periodic native mean %.3f ms; brute direct %.3f ms\n", std::chrono::duration<double, std::milli>(mid - t).count() / 10, std::chrono::duration<double, std::milli>(end - mid).count());
	for (auto shape : { std::pair<int, int>{ 256, 256 }, { 512, 512 }, { 1024, 1024 }, { 2048, 2048 }, { 8192, 512 } }) {
		int x = shape.first, y = shape.second;
		std::vector<uint8_t> m(x * y);
		std::vector<int64_t> o(x * y);
		for (auto &v : m) {
			v = rng() % 100 < 15;
		}
		t = std::chrono::steady_clock::now();
		transform(m.data(), x, y, true, true, o.data());
		end = std::chrono::steady_clock::now();
		for (size_t i = 0; i < o.size(); ++i) {
			if (m[i]) {
				require(o[i] == 0, "marked pixel", x, y, 3, static_cast<int>(i));
			}
		}
		printf("%dx%d periodic %.3f ms\n", x, y, std::chrono::duration<double, std::milli>(end - t).count());
	}

	std::printf("Verified %lld masks/wraps, %lld binary distances, %lld signed values and 8192 crossing values.\n", static_cast<long long>(cases), static_cast<long long>(values), static_cast<long long>(2 * values));
}
