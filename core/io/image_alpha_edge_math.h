/**************************************************************************/
/*  image_alpha_edge_math.h                                               */
/**************************************************************************/
/*                         This file is part of:                          */
/*                             GODOT ENGINE                               */
/*                        https://godotengine.org                         */
/**************************************************************************/
/* Copyright (c) 2014-present Godot Engine contributors (see AUTHORS.md). */
/* Copyright (c) 2007-2014 Juan Linietsky, Ariel Manzur.                    */
/*                                                                        */
/* Permission is hereby granted, free of charge, to any person obtaining  */
/* a copy of this software and associated documentation files (the        */
/* "Software"), to deal in the Software without restriction, including    */
/* without limitation the rights to use, copy, modify, merge, publish,     */
/* distribute, sublicense, and/or sell copies of the Software, and to      */
/* permit persons to whom the Software is furnished to do so, subject to   */
/* the following conditions:                                              */
/*                                                                        */
/* The above copyright notice and this permission notice shall be         */
/* included in all copies or substantial portions of the Software.        */
/*                                                                        */
/* THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,         */
/* EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF      */
/* MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT.  */
/* IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY    */
/* CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT,    */
/* TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE       */
/* SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.                  */
/**************************************************************************/
#pragma once

#include <algorithm>
#include <array>
#include <cstddef>
#include <cstdint>
#include <cstring>

namespace ImageAlphaEdgeMath {

constexpr int RADIUS = 4;
constexpr int ALPHA_THRESHOLD = 20;
constexpr int UNREACHABLE = 127;
constexpr int MAX_R2 = 2 * RADIUS * RADIUS;
constexpr int DIAMETER = 2 * RADIUS + 1;
enum class Search { NO_HOLES, DIRECT, ROW_CACHE };

// Choose the allocation-free direct path for tiny and thin images. The
// threshold affects cost only; either algorithm returns the identical bytes.
inline Search choose_search(const uint8_t *p_pixels, int p_width, int p_height) {
	const size_t count = size_t(p_width) * p_height;
	if (count < 4096 || std::min(p_width, p_height) <= DIAMETER) {
		return Search::DIRECT;
	}
	size_t transparent = 0;
	for (size_t i = 0; i < count; i++) {
		if (p_pixels[i * 4 + 3] < ALPHA_THRESHOLD && ++transparent > count / 32) {
			return Search::ROW_CACHE;
		}
	}
	return transparent == 0 ? Search::NO_HOLES : Search::DIRECT;
}

inline size_t cache_size(int p_width, int p_height) {
	return size_t(p_width) * std::min(p_height, DIAMETER);
}

// Alpha never changes, and donors (alpha >= 20) are never written. Thus
// reading donor RGB from the in-place result is equivalent to a snapshot.
inline void direct(uint8_t *p_pixels, int p_width, int p_height) {
	for (int y = 0; y < p_height; y++) {
		for (int x = 0; x < p_width; x++) {
			const size_t dst = (size_t(y) * p_width + x) * 4;
			if (p_pixels[dst + 3] >= ALPHA_THRESHOLD) {
				continue;
			}
			int best = MAX_R2 + 1;
			size_t donor = 0;
			for (int sy = std::max(0, y - RADIUS); sy <= std::min(p_height - 1, y + RADIUS); sy++) {
				for (int sx = std::max(0, x - RADIUS); sx <= std::min(p_width - 1, x + RADIUS); sx++) {
					const int dy = sy - y;
					const int dx = sx - x;
					const int d = dy * dy + dx * dx;
					if (d >= best) {
						continue;
					}
					const size_t src = (size_t(sy) * p_width + sx) * 4;
					if (p_pixels[src + 3] >= ALPHA_THRESHOLD) {
						best = d;
						donor = src;
					}
				}
			}
			if (best <= MAX_R2) {
				std::memcpy(p_pixels + dst, p_pixels + donor, 3);
			}
		}
	}
}

// A donor in a given source row is optimal iff its horizontal distance is
// minimal; equal horizontal distances choose the leftmost donor. Limit the
// offset to the legacy radius, not an unbounded Euclidean transform.
inline void row_donors(const uint8_t *p_row, int p_width, int8_t *r_offsets) {
	int last = -RADIUS - 1;
	for (int x = 0; x < p_width; x++) {
		if (p_row[size_t(x) * 4 + 3] >= ALPHA_THRESHOLD) {
			last = x;
		}
		r_offsets[x] = x - last <= RADIUS ? int8_t(last - x) : UNREACHABLE;
	}
	last = p_width + RADIUS;
	for (int x = p_width - 1; x >= 0; x--) {
		if (p_row[size_t(x) * 4 + 3] >= ALPHA_THRESHOLD) {
			last = x;
		}
		const int right = last - x;
		const int left = r_offsets[x] < 0 ? -int(r_offsets[x]) : int(r_offsets[x]);
		if (right <= RADIUS && right < left) {
			r_offsets[x] = int8_t(right);
		}
	}
}

// Ring contains at most nine source rows. The second pass examines only
// one candidate per row, ascending y, with strict improvement to preserve
// the exact row-major tie order of the original square search.
inline void row_cache(uint8_t *p_pixels, int p_width, int p_height, int8_t *p_ring) {
	const int ring_rows = std::min(DIAMETER, p_height);
	int filled = -1;
	for (int y = 0; y < p_height; y++) {
		const int first = std::max(0, y - RADIUS);
		const int last = std::min(p_height - 1, y + RADIUS);
		while (filled < last) {
			++filled;
			row_donors(p_pixels + size_t(filled) * p_width * 4, p_width, p_ring + size_t(filled % ring_rows) * p_width);
		}
		std::array<const int8_t *, DIAMETER> rows{};
		std::array<int, DIAMETER> dy2{};
		for (int sy = first; sy <= last; sy++) {
			rows[sy - first] = p_ring + size_t(sy % ring_rows) * p_width;
			dy2[sy - first] = (sy - y) * (sy - y);
		}
		for (int x = 0; x < p_width; x++) {
			const size_t dst = (size_t(y) * p_width + x) * 4;
			if (p_pixels[dst + 3] >= ALPHA_THRESHOLD) {
				continue;
			}
			int best = MAX_R2 + 1;
			int bx = 0;
			int by = 0;
			for (int k = 0; k <= last - first; k++) {
				const int dx = rows[k][x];
				if (dx == UNREACHABLE) {
					continue;
				}
				const int d = dx * dx + dy2[k];
				if (d < best) {
					best = d;
					bx = x + dx;
					by = first + k;
				}
			}
			if (best <= MAX_R2) {
				std::memcpy(p_pixels + dst, p_pixels + (size_t(by) * p_width + bx) * 4, 3);
			}
		}
	}
}

} // namespace ImageAlphaEdgeMath
