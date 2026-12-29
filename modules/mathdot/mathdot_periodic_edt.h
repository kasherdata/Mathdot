/**************************************************************************/
/*  mathdot_periodic_edt.h                                                       */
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

#include <algorithm>
#include <cstdint>
#include <limits>
#include <vector>

// Exact integer separable squared Euclidean distance to marked pixel centers.
// Periodic axes consider translated copies of the sites on either side.
namespace MathdotPeriodicEDT {

constexpr int MAX_AXIS = 8192;
constexpr int64_t MAX_PIXELS = 4194304;
constexpr int64_t EMPTY = -1;

// Weighted fields are all finite and may contain -1; the legacy mask sentinel
// is used only in binary EDT mode. These bounds keep all signed operations
// within int64_t: q <= 3*8192-1, A <= 10^9 and |f| <= 10^12.
constexpr int64_t MAX_COST = 1000000000000LL;
constexpr int64_t MAX_CURVATURE = 1000000000LL;

inline bool valid_dimensions(int64_t p_width, int64_t p_height, int64_t p_size) {
	return p_width >= 1 && p_height >= 1 && p_width <= MAX_AXIS && p_height <= MAX_AXIS &&
			p_width * p_height <= MAX_PIXELS && p_width * p_height == p_size;
}

struct Site {
	int64_t position;
	int64_t cost;
	int64_t start;
};

// Denominator always positive. C++ truncation toward zero already equals
// ceiling for negative numerators. All quantities are bounded well below int64.
inline int64_t ceil_div(int64_t p_numerator, int64_t p_denominator) {
	return p_numerator / p_denominator + (p_numerator % p_denominator > 0 ? 1 : 0);
}

// Min-plus convolution with the squared metric. Intersection start is the
// first integer query for which the newer parabola is at least as good as
// the older one. Eliminated sites cannot be optimal at any integer query.
inline void line(const int64_t *p_input, int64_t *r_output, int p_length, bool p_wrap, Site *p_stack, int64_t p_curvature = 1, bool p_skip_empty = true) {
	int count = 0;
	for (int copy = 0; copy < (p_wrap ? 3 : 1); ++copy) {
		for (int i = 0; i < p_length; ++i) {
			const int64_t cost = p_input[i];
			if (p_skip_empty && cost == EMPTY) {
				continue;
			}
			const int64_t q = int64_t(copy) * p_length + i;
			int64_t start = std::numeric_limits<int64_t>::min();
			while (count > 0) {
				const Site &prev = p_stack[count - 1];
				start = ceil_div(cost - prev.cost + p_curvature * (q * q - prev.position * prev.position),
						2 * p_curvature * (q - prev.position));
				if (start > prev.start) {
					break;
				}
				--count;
			}
			if (count == 0) {
				start = std::numeric_limits<int64_t>::min();
			}
			p_stack[count++] = { q, cost, start };
		}
	}
	if (count == 0) {
		std::fill_n(r_output, p_length, EMPTY);
		return;
	}
	int active = 0;
	const int offset = p_wrap ? p_length : 0;
	for (int i = 0; i < p_length; ++i) {
		const int64_t q = int64_t(offset) + i;
		while (active + 1 < count && p_stack[active + 1].start <= q) {
			++active;
		}
		const int64_t delta = q - p_stack[active].position;
		r_output[i] = p_stack[active].cost + p_curvature * delta * delta;
	}
}

// Destination holds exactly width * height entries. Horizontal passes write
// directly to it; each vertical pass gathers a column before overwriting
// that column. Only O(max(width,height)) auxiliary memory is needed.
inline void transform(const uint8_t *p_mask, int p_width, int p_height, bool p_wrap_x, bool p_wrap_y, int64_t *r_output) {
	const int max_length = std::max(p_width, p_height);
	std::vector<int64_t> input(max_length), output(max_length);
	std::vector<Site> stack(std::max((p_wrap_x ? 3 : 1) * p_width, (p_wrap_y ? 3 : 1) * p_height));
	for (int y = 0; y < p_height; ++y) {
		const int offset = y * p_width;
		for (int x = 0; x < p_width; ++x) {
			input[x] = p_mask[offset + x] ? 0 : EMPTY;
		}
		line(input.data(), r_output + offset, p_width, p_wrap_x, stack.data());
	}
	for (int x = 0; x < p_width; ++x) {
		for (int y = 0; y < p_height; ++y) {
			input[y] = r_output[y * p_width + x];
		}
		line(input.data(), output.data(), p_height, p_wrap_y, stack.data());
		for (int y = 0; y < p_height; ++y) {
			r_output[y * p_width + x] = output[y];
		}
	}
}

inline bool valid_weighted_field(const int64_t *p_values, int64_t p_size, int64_t p_curvature_x, int64_t p_curvature_y) {
	if (p_curvature_x < 1 || p_curvature_x > MAX_CURVATURE || p_curvature_y < 1 || p_curvature_y > MAX_CURVATURE) {
		return false;
	}
	for (int64_t i = 0; i < p_size; ++i) {
		if (p_values[i] < -MAX_COST || p_values[i] > MAX_COST) {
			return false;
		}
	}
	return true;
}

// The weighted transform is E(f)(p) = min_q(f(q) + ax*dx^2 + ay*dy^2).
// Dilation is the dual -E(-f). It accepts signed costs without a sentinel.
// Every pass stays between the input minimum and maximum (the site at p is
// feasible with zero penalty). Thus the bounds also hold in-place during
// opening. Callers can pass the same pointer for source and destination.
inline void transform_values(const int64_t *p_values, int p_width, int p_height, int64_t p_curvature_x, int64_t p_curvature_y, bool p_wrap_x, bool p_wrap_y, bool p_dilate, int64_t *r_output) {
	const int max_length = std::max(p_width, p_height);
	const int64_t sign = p_dilate ? -1 : 1;
	std::vector<int64_t> input(max_length), output(max_length);
	std::vector<Site> stack(std::max((p_wrap_x ? 3 : 1) * p_width, (p_wrap_y ? 3 : 1) * p_height));
	for (int y = 0; y < p_height; ++y) {
		const int offset = y * p_width;
		for (int x = 0; x < p_width; ++x) {
			input[x] = sign * p_values[offset + x];
		}
		line(input.data(), r_output + offset, p_width, p_wrap_x, stack.data(), p_curvature_x, false);
	}
	for (int x = 0; x < p_width; ++x) {
		for (int y = 0; y < p_height; ++y) {
			input[y] = r_output[y * p_width + x];
		}
		line(input.data(), output.data(), p_height, p_wrap_y, stack.data(), p_curvature_y, false);
		for (int y = 0; y < p_height; ++y) {
			r_output[y * p_width + x] = sign * output[y];
		}
	}
}

inline bool valid_step_weights(int64_t p_weight_x, int64_t p_weight_y) {
	return p_weight_x >= 1 && p_weight_x <= MAX_CURVATURE && p_weight_y >= 1 && p_weight_y <= MAX_CURVATURE;
}

struct FeatureSite {
	int64_t position;
	int64_t cost;
	int64_t start;
	int32_t site_id;
	int32_t offset_x;
};

struct FeatureColumnEntry {
	int64_t cost;
	int32_t site_id;
	int32_t offset_x;
};

// Exact canonical periodic feature transform (discrete Voronoi diagram and
// shortest torus offsets). Ties in weighted squared distance break by smaller
// row-major site index (sy * width + sx), then by smaller signed offset.
inline void transform_features(const uint8_t *p_mask, int p_width, int p_height, bool p_wrap_x, bool p_wrap_y, int64_t p_weight_x, int64_t p_weight_y, int32_t *r_sites, int32_t *r_offset_x, int32_t *r_offset_y, int64_t *r_distance_squared) {
	std::vector<FeatureSite> stack(std::max((p_wrap_x ? 3 : 1) * p_width, (p_wrap_y ? 3 : 1) * p_height));
	bool any_site = false;
	const int copies_x = p_wrap_x ? 3 : 1;
	const int query_base_x = p_wrap_x ? p_width : 0;
	for (int y = 0; y < p_height; ++y) {
		const int row_offset = y * p_width;
		int count = 0;
		for (int copy = 0; copy < copies_x; ++copy) {
			for (int sx = 0; sx < p_width; ++sx) {
				if (!p_mask[row_offset + sx]) {
					continue;
				}
				const int64_t q = int64_t(copy) * p_width + sx;
				const int32_t site_id = y * p_width + sx;
				int64_t start = std::numeric_limits<int64_t>::min();
				while (count > 0) {
					const FeatureSite &prev = stack[count - 1];
					const int64_t num = p_weight_x * (q * q - prev.position * prev.position);
					const int64_t denom = 2 * p_weight_x * (q - prev.position);
					start = ceil_div(num, denom) + ((num % denom == 0 && site_id > prev.site_id) ? 1 : 0);
					if (start > prev.start) {
						break;
					}
					--count;
				}
				if (count == 0) {
					start = std::numeric_limits<int64_t>::min();
				}
				stack[count++] = { q, 0, start, site_id, 0 };
			}
		}
		if (count == 0) {
			std::fill_n(r_distance_squared + row_offset, p_width, EMPTY);
			continue;
		}
		any_site = true;
		int active = 0;
		for (int x = 0; x < p_width; ++x) {
			const int64_t query_x = int64_t(query_base_x) + x;
			while (active + 1 < count && stack[active + 1].start <= query_x) {
				++active;
			}
			const int64_t dx = query_x - stack[active].position;
			const int idx = row_offset + x;
			r_sites[idx] = stack[active].site_id;
			r_offset_x[idx] = static_cast<int32_t>(dx);
			r_distance_squared[idx] = p_weight_x * dx * dx;
		}
	}
	if (!any_site) {
		const int64_t total = int64_t(p_width) * p_height;
		std::fill_n(r_sites, total, int32_t(-1));
		std::fill_n(r_offset_x, total, int32_t(0));
		std::fill_n(r_offset_y, total, int32_t(0));
		std::fill_n(r_distance_squared, total, EMPTY);
		return;
	}
	std::vector<FeatureColumnEntry> column(p_height);
	const int copies_y = p_wrap_y ? 3 : 1;
	const int query_base_y = p_wrap_y ? p_height : 0;
	for (int x = 0; x < p_width; ++x) {
		for (int y = 0; y < p_height; ++y) {
			const int idx = y * p_width + x;
			column[y] = { r_distance_squared[idx], r_sites[idx], r_offset_x[idx] };
		}
		int count = 0;
		for (int copy = 0; copy < copies_y; ++copy) {
			for (int sy = 0; sy < p_height; ++sy) {
				const FeatureColumnEntry &entry = column[sy];
				if (entry.cost == EMPTY) {
					continue;
				}
				const int64_t q = int64_t(copy) * p_height + sy;
				int64_t start = std::numeric_limits<int64_t>::min();
				while (count > 0) {
					const FeatureSite &prev = stack[count - 1];
					const int64_t num = entry.cost - prev.cost + p_weight_y * (q * q - prev.position * prev.position);
					const int64_t denom = 2 * p_weight_y * (q - prev.position);
					start = ceil_div(num, denom) + ((num % denom == 0 && entry.site_id > prev.site_id) ? 1 : 0);
					if (start > prev.start) {
						break;
					}
					--count;
				}
				if (count == 0) {
					start = std::numeric_limits<int64_t>::min();
				}
				stack[count++] = { q, entry.cost, start, entry.site_id, entry.offset_x };
			}
		}
		int active = 0;
		for (int y = 0; y < p_height; ++y) {
			const int64_t query_y = int64_t(query_base_y) + y;
			while (active + 1 < count && stack[active + 1].start <= query_y) {
				++active;
			}
			const FeatureSite &win = stack[active];
			const int64_t dy = query_y - win.position;
			const int idx = y * p_width + x;
			r_sites[idx] = win.site_id;
			r_offset_x[idx] = win.offset_x;
			r_offset_y[idx] = static_cast<int32_t>(dy);
			r_distance_squared[idx] = win.cost + p_weight_y * dy * dy;
		}
	}
}

} // namespace MathdotPeriodicEDT
