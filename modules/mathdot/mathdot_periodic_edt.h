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

// Transforms every column in place. Neighboring columns are copied out together,
// because reading one column at a time from a wide image misses the cache on every row.
inline void columns(int64_t *r_values, int p_width, int p_height, bool p_wrap, Site *p_stack, int64_t p_curvature = 1, bool p_skip_empty = true, int64_t p_sign = 1) {
	constexpr int BAND = 8;
	std::vector<int64_t> band(size_t(BAND) * p_height), output(p_height);
	for (int left = 0; left < p_width; left += BAND) {
		const int count = std::min(BAND, p_width - left);
		for (int y = 0; y < p_height; ++y) {
			const int64_t *row = r_values + int64_t(y) * p_width + left;
			for (int i = 0; i < count; ++i) {
				band[size_t(i) * p_height + y] = row[i];
			}
		}
		for (int i = 0; i < count; ++i) {
			int64_t *column = band.data() + size_t(i) * p_height;
			line(column, output.data(), p_height, p_wrap, p_stack, p_curvature, p_skip_empty);
			std::copy(output.begin(), output.end(), column);
		}
		for (int y = 0; y < p_height; ++y) {
			int64_t *row = r_values + int64_t(y) * p_width + left;
			for (int i = 0; i < count; ++i) {
				row[i] = p_sign * band[size_t(i) * p_height + y];
			}
		}
	}
}

// Destination holds exactly width * height entries. Horizontal passes write
// directly to it; vertical passes copy a few columns
// at a time before overwriting them. Only O(width + height) auxiliary memory is needed.
inline void transform(const uint8_t *p_mask, int p_width, int p_height, bool p_wrap_x, bool p_wrap_y, int64_t *r_output) {
	std::vector<int64_t> input(p_width);
	std::vector<Site> stack(std::max((p_wrap_x ? 3 : 1) * p_width, (p_wrap_y ? 3 : 1) * p_height));
	for (int y = 0; y < p_height; ++y) {
		const int offset = y * p_width;
		for (int x = 0; x < p_width; ++x) {
			input[x] = p_mask[offset + x] ? 0 : EMPTY;
		}
		line(input.data(), r_output + offset, p_width, p_wrap_x, stack.data());
	}
	columns(r_output, p_width, p_height, p_wrap_y, stack.data());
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
	const int64_t sign = p_dilate ? -1 : 1;
	std::vector<int64_t> input(p_width);
	std::vector<Site> stack(std::max((p_wrap_x ? 3 : 1) * p_width, (p_wrap_y ? 3 : 1) * p_height));
	for (int y = 0; y < p_height; ++y) {
		const int offset = y * p_width;
		for (int x = 0; x < p_width; ++x) {
			input[x] = sign * p_values[offset + x];
		}
		line(input.data(), r_output + offset, p_width, p_wrap_x, stack.data(), p_curvature_x, false);
	}
	columns(r_output, p_width, p_height, p_wrap_y, stack.data(), p_curvature_y, false, sign);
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
// Pass 1 is a binary seed pass (zero base cost, common positive horizontal
// weight), so along each row only the immediate predecessor and immediate
// successor marked sites can win; scanning them directly in O(width) avoids
// integer divisions and Pass-1 envelope scratch.
inline void transform_features(const uint8_t *p_mask, int p_width, int p_height, bool p_wrap_x, bool p_wrap_y, int64_t p_weight_x, int64_t p_weight_y, int32_t *r_sites, int32_t *r_offset_x, int32_t *r_offset_y, int64_t *r_distance_squared) {
	auto write_best_horizontal = [&](int p_idx, int p_x, int p_pred_pos, int32_t p_pred_id, int p_succ_pos, int32_t p_succ_id) {
		const int32_t dx_pred = static_cast<int32_t>(p_x - p_pred_pos);
		const int32_t dx_succ = static_cast<int32_t>(p_x - p_succ_pos);
		const int64_t d2_pred = int64_t(dx_pred) * dx_pred;
		const int64_t d2_succ = int64_t(dx_succ) * dx_succ;
		const bool succ_wins = d2_succ < d2_pred ||
				(d2_succ == d2_pred && (p_succ_id < p_pred_id || (p_succ_id == p_pred_id && dx_succ < dx_pred)));
		const int32_t win_dx = succ_wins ? dx_succ : dx_pred;
		r_sites[p_idx] = succ_wins ? p_succ_id : p_pred_id;
		r_offset_x[p_idx] = win_dx;
		r_distance_squared[p_idx] = p_weight_x * int64_t(win_dx) * win_dx;
	};
	bool any_site = false;
	for (int y = 0; y < p_height; ++y) {
		const int row_offset = y * p_width;
		int first_sx = 0;
		while (first_sx < p_width && !p_mask[row_offset + first_sx]) {
			++first_sx;
		}
		if (first_sx == p_width) {
			std::fill_n(r_distance_squared + row_offset, p_width, EMPTY);
			continue;
		}
		any_site = true;
		int last_sx = p_width - 1;
		while (last_sx > first_sx && !p_mask[row_offset + last_sx]) {
			--last_sx;
		}
		const int32_t first_id = row_offset + first_sx;
		const int32_t last_id = row_offset + last_sx;
		if (p_wrap_x) {
			for (int x = 0; x < first_sx; ++x) {
				write_best_horizontal(row_offset + x, x, last_sx - p_width, last_id, first_sx, first_id);
			}
		} else {
			for (int x = 0; x < first_sx; ++x) {
				const int32_t dx = static_cast<int32_t>(x - first_sx);
				const int idx = row_offset + x;
				r_sites[idx] = first_id;
				r_offset_x[idx] = dx;
				r_distance_squared[idx] = p_weight_x * int64_t(dx) * dx;
			}
		}
		int pred_sx = first_sx;
		int32_t pred_id = first_id;
		int succ_sx = first_sx;
		int32_t succ_id = first_id;
		for (int x = first_sx; x <= last_sx; ++x) {
			const int idx = row_offset + x;
			if (p_mask[idx]) {
				pred_sx = x;
				pred_id = idx;
				r_sites[idx] = idx;
				r_offset_x[idx] = 0;
				r_distance_squared[idx] = 0;
				if (x < last_sx) {
					succ_sx = x + 1;
					while (!p_mask[row_offset + succ_sx]) {
						++succ_sx;
					}
					succ_id = row_offset + succ_sx;
				}
			} else {
				write_best_horizontal(idx, x, pred_sx, pred_id, succ_sx, succ_id);
			}
		}
		if (p_wrap_x) {
			for (int x = last_sx + 1; x < p_width; ++x) {
				write_best_horizontal(row_offset + x, x, last_sx, last_id, first_sx + p_width, first_id);
			}
		} else {
			for (int x = last_sx + 1; x < p_width; ++x) {
				const int32_t dx = static_cast<int32_t>(x - last_sx);
				const int idx = row_offset + x;
				r_sites[idx] = last_id;
				r_offset_x[idx] = dx;
				r_distance_squared[idx] = p_weight_x * int64_t(dx) * dx;
			}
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
	const int copies_y = p_wrap_y ? 3 : 1;
	const int query_base_y = p_wrap_y ? p_height : 0;
	std::vector<FeatureSite> stack(copies_y * p_height);
	std::vector<FeatureColumnEntry> column(p_height);
	for (int x = 0; x < p_width; ++x) {
		for (int y = 0; y < p_height; ++y) {
			const int idx = y * p_width + x;
			const int64_t cost = r_distance_squared[idx];
			if (cost == EMPTY) {
				column[y] = { EMPTY, -1, 0 };
			} else {
				column[y] = { cost, r_sites[idx], r_offset_x[idx] };
			}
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
