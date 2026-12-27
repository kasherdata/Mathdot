// SPDX-License-Identifier: MIT
#pragma once

#include <cstdint>

namespace MathdotEDT {

constexpr int MAX_SIDE = 8192;
constexpr int64_t MAX_PIXELS = 4194304;
constexpr int64_t UNMARKED = -1;

// All coordinate arithmetic is bounded by the public 8192-pixel side cap.
inline bool valid_dimensions(int64_t p_size, int64_t p_width, int64_t p_height) {
	return p_width > 0 && p_height > 0 && p_width <= MAX_SIDE && p_height <= MAX_SIDE &&
			int64_t(p_width) * p_height <= MAX_PIXELS && p_size == int64_t(p_width) * p_height;
}

// Denominator is positive. C++ integer division truncates toward zero.
inline int64_t ceil_div(int64_t p_numerator, int64_t p_denominator) {
	return p_numerator >= 0 ? (p_numerator + p_denominator - 1) / p_denominator : p_numerator / p_denominator;
}

// Lower envelope of parabolas (Felzenszwalb/Huttenlocher, 2012). For a periodic
// line, the nearest copy to a middle-period sample lies in three periods.
// Caller supplies distinct n-element in/out and 3*n-element work arrays.
// Costs are nonnegative or UNMARKED; finite costs entering this internal pass
// are bounded by MAX_SIDE squared. All coordinates and costs stay int64.
inline void transform_line(const int64_t *p_in, int64_t *r_out, int p_n, bool p_wrap,
		int32_t *r_sites, int64_t *r_starts) {
	const int limit = p_wrap ? 3 * p_n : p_n;
	int count = 0;
	for (int q = 0; q < limit; ++q) {
		const int64_t cost = p_in[q % p_n];
		if (cost == UNMARKED) {
			continue;
		}
		int64_t first = 0;
		while (count > 0) {
			const int64_t p = r_sites[count - 1];
			first = ceil_div(cost + int64_t(q) * q - p_in[p % p_n] - p * p, 2 * (q - p));
			if (first > r_starts[count - 1]) {
				break;
			}
			--count;
		}
		if (count == 0) {
			first = -int64_t(limit) * limit - 1;
		}
		r_sites[count] = q;
		r_starts[count++] = first;
	}
	if (count == 0) {
		for (int i = 0; i < p_n; ++i) {
			r_out[i] = UNMARKED;
		}
		return;
	}
	const int offset = p_wrap ? p_n : 0;
	int k = 0;
	for (int i = 0; i < p_n; ++i) {
		const int q = offset + i;
		while (k + 1 < count && r_starts[k + 1] <= q) {
			++k;
		}
		const int64_t p = r_sites[k];
		const int64_t delta = q - p;
		r_out[i] = delta * delta + p_in[p % p_n];
	}
}

// Width and height validated by caller. Output is the only image-sized
// allocation; rows and columns reuse separate 1-D scratch blocks.
inline void distance_squared(const uint8_t *p_mask, int p_width, int p_height,
		bool p_wrap_x, bool p_wrap_y, int64_t *r_out, int64_t *r_in_line,
		int64_t *r_out_line, int32_t *r_sites, int64_t *r_starts) {
	for (int y = 0; y < p_height; ++y) {
		const int offset = y * p_width;
		for (int x = 0; x < p_width; ++x) {
			r_in_line[x] = p_mask[offset + x] ? 0 : UNMARKED;
		}
		transform_line(r_in_line, r_out + offset, p_width, p_wrap_x, r_sites, r_starts);
	}
	for (int x = 0; x < p_width; ++x) {
		for (int y = 0; y < p_height; ++y) {
			r_in_line[y] = r_out[y * p_width + x];
		}
		transform_line(r_in_line, r_out_line, p_height, p_wrap_y, r_sites, r_starts);
		for (int y = 0; y < p_height; ++y) {
			r_out[y * p_width + x] = r_out_line[y];
		}
	}
}

} // namespace MathdotEDT
