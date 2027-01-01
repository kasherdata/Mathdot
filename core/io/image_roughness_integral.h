/**************************************************************************/
/*  image_roughness_integral.h                                             */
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

#include <cstddef>
#include <cstdint>

// Internal, constant-cell area integration for the roughness importer.
// An axis footprint is represented in units of 1 / destination_size of a
// source texel. Splitting it into at most three uniform spans avoids the
// cancellation of subtracting interpolated global prefixes for tiny areas.
namespace ImageRoughnessIntegral {

struct Span {
	int begin;
	int end;
	uint64_t weight;
};

struct Footprint {
	Span spans[3] = {};
	int count = 0;
};

inline Footprint split_footprint(int p_index, int p_source_size, int p_destination_size) {
	const uint64_t left = uint64_t(p_index) * uint64_t(p_source_size);
	const uint64_t right = (uint64_t(p_index) + 1) * uint64_t(p_source_size);
	const int first = int(left / p_destination_size);
	const int last = int((right - 1) / p_destination_size);
	Footprint fp;

	if (first == last) {
		fp.spans[fp.count++] = { first, first + 1, right - left };
		return fp;
	}

	int full_begin = first;
	if (left % p_destination_size != 0) {
		fp.spans[fp.count++] = { first, first + 1, uint64_t(first + 1) * p_destination_size - left };
		full_begin++;
	}
	const int full_end = int(right / p_destination_size);
	if (full_begin < full_end) {
		fp.spans[fp.count++] = { full_begin, full_end, uint64_t(p_destination_size) };
	}
	if (right % p_destination_size != 0) {
		fp.spans[fp.count++] = { full_end, full_end + 1, right % p_destination_size };
	}
	return fp;
}

// The table has the original inclusive W*H layout. Its zero row and column
// are implicit: prefix(x,y) integrates [0,x) x [0,y), so either coordinate
// equal to 0 gives zero without needing extra memory.
inline const double *prefix(const double *p_sat, int p_width, int p_x, int p_y) {
	if (p_x == 0 || p_y == 0) {
		return nullptr;
	}
	return p_sat + (size_t(p_y - 1) * size_t(p_width) + size_t(p_x - 1)) * 3;
}

inline void sum_rectangle(const double *p_sat, int p_width, int p_x0, int p_y0, int p_x1, int p_y1, double *r_sum) {
	const double *top_left = prefix(p_sat, p_width, p_x0, p_y0);
	const double *top_right = prefix(p_sat, p_width, p_x1, p_y0);
	const double *bottom_left = prefix(p_sat, p_width, p_x0, p_y1);
	const double *bottom_right = prefix(p_sat, p_width, p_x1, p_y1);
	for (int c = 0; c < 3; c++) {
		// Keep double precision and the original accumulation order.
		double sum = top_left ? top_left[c] : 0.0;
		sum -= top_right ? top_right[c] : 0.0;
		sum -= bottom_left ? bottom_left[c] : 0.0;
		sum += bottom_right ? bottom_right[c] : 0.0;
		r_sum[c] = sum;
	}
}

inline void sum_footprint(const double *p_sat, int p_width, const Footprint &p_x, const Footprint &p_y, double *r_sum) {
	r_sum[0] = r_sum[1] = r_sum[2] = 0.0;
	for (int j = 0; j < p_y.count; j++) {
		const Span &y = p_y.spans[j];
		for (int i = 0; i < p_x.count; i++) {
			const Span &x = p_x.spans[i];
			double rect[3];
			sum_rectangle(p_sat, p_width, x.begin, y.begin, x.end, y.end, rect);
			const double weight = double(x.weight) * double(y.weight);
			for (int c = 0; c < 3; c++) {
				r_sum[c] += rect[c] * weight;
			}
		}
	}
}

} // namespace ImageRoughnessIntegral
