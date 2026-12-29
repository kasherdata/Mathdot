/**************************************************************************/
/*  mathdot_tile_symmetry.h                                               */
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
#include <array>
#include <cstdint>
#include <vector>

// Exact C4 and D4 square-grid and 4-edge / 4-corner Wang tile symmetry algebra
// with lexicographic orbit canonicalization and 64-bit Burnside orbit counting.
namespace MathdotTileSymmetry {

constexpr int MAX_SIDE = 256;
constexpr int64_t MAX_WANG_COLORS_C4 = 77935;
constexpr int64_t MAX_WANG_COLORS_D4 = 92681;

enum Op : int {
	R0 = 0,
	R90 = 1,
	R180 = 2,
	R270 = 3,
	FLIP_H = 4,
	FLIP_V = 5,
	FLIP_MAIN_DIAG = 6,
	FLIP_ANTI_DIAG = 7,
};

// Left-action Cayley composition table: CAYLEY[g][h] == g o h, so applying h
// first and g second equals applying CAYLEY[g][h] directly.
constexpr int CAYLEY[8][8] = {
	{ 0, 1, 2, 3, 4, 5, 6, 7 },
	{ 1, 2, 3, 0, 7, 6, 4, 5 },
	{ 2, 3, 0, 1, 5, 4, 7, 6 },
	{ 3, 0, 1, 2, 6, 7, 5, 4 },
	{ 4, 6, 5, 7, 0, 2, 1, 3 },
	{ 5, 7, 4, 6, 2, 0, 3, 1 },
	{ 6, 5, 7, 4, 3, 1, 0, 2 },
	{ 7, 4, 6, 5, 1, 3, 2, 0 },
};

constexpr int INVERSE[8] = { 0, 3, 2, 1, 4, 5, 6, 7 };

// Source-index lookup for 4-edge Wang tiles [N, E, S, W]:
// r_out[i] = p_in[EDGE_SOURCE[op][i]]. Agrees identically with border
// midpoints (0, 1), (1, 2), (2, 1), (1, 0) of a 3x3 row-major grid.
constexpr int EDGE_SOURCE[8][4] = {
	{ 0, 1, 2, 3 }, // R0
	{ 3, 0, 1, 2 }, // R90 (clockwise)
	{ 2, 3, 0, 1 }, // R180
	{ 1, 2, 3, 0 }, // R270
	{ 0, 3, 2, 1 }, // FLIP_H (left <-> right)
	{ 2, 1, 0, 3 }, // FLIP_V (top <-> bottom)
	{ 3, 2, 1, 0 }, // FLIP_MAIN_DIAG (NW-SE transpose)
	{ 1, 0, 3, 2 }, // FLIP_ANTI_DIAG (NE-SW reflection)
};

// Source-index lookup for 4-corner Wang tiles [NW, NE, SE, SW]:
// r_out[i] = p_in[CORNER_SOURCE[op][i]]. Agrees identically with corners
// (0, 0), (0, 2), (2, 2), (2, 0) of a 3x3 row-major grid.
constexpr int CORNER_SOURCE[8][4] = {
	{ 0, 1, 2, 3 }, // R0
	{ 3, 0, 1, 2 }, // R90 (clockwise)
	{ 2, 3, 0, 1 }, // R180
	{ 1, 2, 3, 0 }, // R270
	{ 1, 0, 3, 2 }, // FLIP_H (left <-> right)
	{ 3, 2, 1, 0 }, // FLIP_V (top <-> bottom)
	{ 0, 3, 2, 1 }, // FLIP_MAIN_DIAG (NW-SE transpose)
	{ 2, 1, 0, 3 }, // FLIP_ANTI_DIAG (NE-SW reflection)
};

inline int compose(int p_outer, int p_inner) {
	return CAYLEY[p_outer][p_inner];
}

inline int inverse(int p_op) {
	return INVERSE[p_op];
}

inline int popcount8(uint8_t p_mask) {
	int count = 0;
	for (int bit = 0; bit < 8; ++bit) {
		count += (p_mask >> bit) & 1;
	}
	return count;
}

inline void map_cell(int p_row, int p_col, int p_side, int p_op, int &r_row, int &r_col) {
	const int inv_row = p_side - 1 - p_row;
	const int inv_col = p_side - 1 - p_col;
	switch (p_op) {
		case R0:
			r_row = p_row;
			r_col = p_col;
			break;
		case R90:
			r_row = p_col;
			r_col = inv_row;
			break;
		case R180:
			r_row = inv_row;
			r_col = inv_col;
			break;
		case R270:
			r_row = inv_col;
			r_col = p_row;
			break;
		case FLIP_H:
			r_row = p_row;
			r_col = inv_col;
			break;
		case FLIP_V:
			r_row = inv_row;
			r_col = p_col;
			break;
		case FLIP_MAIN_DIAG:
			r_row = p_col;
			r_col = p_row;
			break;
		case FLIP_ANTI_DIAG:
		default:
			r_row = inv_col;
			r_col = inv_row;
			break;
	}
}

inline void apply_grid(const int32_t *p_in, int p_side, int p_op, int32_t *r_out) {
	for (int row = 0; row < p_side; ++row) {
		for (int col = 0; col < p_side; ++col) {
			int dst_row = 0;
			int dst_col = 0;
			map_cell(row, col, p_side, p_op, dst_row, dst_col);
			r_out[dst_row * p_side + dst_col] = p_in[row * p_side + col];
		}
	}
}

inline void apply_wang_edges(const int32_t *p_in, int p_op, int32_t *r_out) {
	int32_t tmp[4];
	for (int i = 0; i < 4; ++i) {
		tmp[i] = p_in[EDGE_SOURCE[p_op][i]];
	}
	for (int i = 0; i < 4; ++i) {
		r_out[i] = tmp[i];
	}
}

inline void apply_wang_corners(const int32_t *p_in, int p_op, int32_t *r_out) {
	int32_t tmp[4];
	for (int i = 0; i < 4; ++i) {
		tmp[i] = p_in[CORNER_SOURCE[p_op][i]];
	}
	for (int i = 0; i < 4; ++i) {
		r_out[i] = tmp[i];
	}
}

struct CanonicalGridResult {
	std::vector<int32_t> cells;
	int op = 0;
	int stabilizer_mask = 0;
	int orbit_size = 0;
};

struct CanonicalWangResult {
	std::array<int32_t, 4> labels = { { 0, 0, 0, 0 } };
	int op = 0;
	int stabilizer_mask = 0;
	int orbit_size = 0;
};

inline bool canonical_tile_grid(const int32_t *p_cells, int64_t p_cell_count, int p_side, bool p_mirror, CanonicalGridResult &r_result) {
	if (p_side < 1 || p_side > MAX_SIDE || int64_t(p_side) * int64_t(p_side) != p_cell_count || p_cells == nullptr) {
		return false;
	}
	const int group_order = p_mirror ? 8 : 4;
	const size_t total = static_cast<size_t>(p_cell_count);
	r_result.cells.assign(p_cells, p_cells + total);
	r_result.op = 0;
	uint8_t mask = 1u;
	std::vector<int32_t> candidate(total);
	for (int op = 1; op < group_order; ++op) {
		apply_grid(p_cells, p_side, op, candidate.data());
		if (std::equal(candidate.begin(), candidate.end(), p_cells)) {
			mask |= static_cast<uint8_t>(1u << op);
		}
		if (std::lexicographical_compare(candidate.begin(), candidate.end(), r_result.cells.begin(), r_result.cells.end())) {
			r_result.cells = candidate;
			r_result.op = op;
		}
	}
	r_result.stabilizer_mask = static_cast<int>(mask);
	r_result.orbit_size = group_order / popcount8(mask);
	return true;
}

inline bool canonical_wang_4(const int32_t *p_labels, int64_t p_count, bool p_mirror, const int p_table[8][4], CanonicalWangResult &r_result) {
	if (p_count != 4 || p_labels == nullptr) {
		return false;
	}
	const int group_order = p_mirror ? 8 : 4;
	for (int i = 0; i < 4; ++i) {
		r_result.labels[i] = p_labels[i];
	}
	r_result.op = 0;
	uint8_t mask = 1u;
	for (int op = 1; op < group_order; ++op) {
		std::array<int32_t, 4> candidate = { {
				p_labels[p_table[op][0]],
				p_labels[p_table[op][1]],
				p_labels[p_table[op][2]],
				p_labels[p_table[op][3]],
		} };
		if (candidate[0] == p_labels[0] && candidate[1] == p_labels[1] && candidate[2] == p_labels[2] && candidate[3] == p_labels[3]) {
			mask |= static_cast<uint8_t>(1u << op);
		}
		if (candidate < r_result.labels) {
			r_result.labels = candidate;
			r_result.op = op;
		}
	}
	r_result.stabilizer_mask = static_cast<int>(mask);
	r_result.orbit_size = group_order / popcount8(mask);
	return true;
}

inline bool canonical_wang_edges(const int32_t *p_edges, int64_t p_count, bool p_mirror, CanonicalWangResult &r_result) {
	return canonical_wang_4(p_edges, p_count, p_mirror, EDGE_SOURCE, r_result);
}

inline bool canonical_wang_corners(const int32_t *p_corners, int64_t p_count, bool p_mirror, CanonicalWangResult &r_result) {
	return canonical_wang_4(p_corners, p_count, p_mirror, CORNER_SOURCE, r_result);
}

// Burnside's lemma orbit counts for 4-edge or 4-corner k-color Wang tiles:
// C4 (p_mirror == false): (k^4 + k^2 + 2k) / 4 = (k(k + 1) / 2) * (k(k - 1) / 2 + 1)
// D4 (p_mirror == true):  (k^4 + 2k^3 + 3k^2 + 2k) / 8 = T(T + 1) / 2, T = k(k + 1) / 2
// Evaluated via exact factored int64 arithmetic so intermediates never overflow.
inline int64_t count_wang_orbits(int64_t p_colors, bool p_mirror) {
	if (p_colors < 0) {
		return -1;
	}
	if (p_mirror) {
		if (p_colors > MAX_WANG_COLORS_D4) {
			return -1;
		}
		const int64_t tri = (p_colors % 2 == 0) ? (p_colors / 2) * (p_colors + 1) : p_colors * ((p_colors + 1) / 2);
		return (tri % 2 == 0) ? (tri / 2) * (tri + 1) : tri * ((tri + 1) / 2);
	}
	if (p_colors > MAX_WANG_COLORS_C4) {
		return -1;
	}
	const int64_t upper_tri = (p_colors % 2 == 0) ? (p_colors / 2) * (p_colors + 1) : p_colors * ((p_colors + 1) / 2);
	const int64_t lower_tri_plus_one = ((p_colors % 2 == 0) ? (p_colors / 2) * (p_colors - 1) : p_colors * ((p_colors - 1) / 2)) + 1;
	return upper_tri * lower_tri_plus_one;
}

} // namespace MathdotTileSymmetry
