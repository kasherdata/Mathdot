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

#include "modules/mathdot/mathdot_sprt_audit.h"
#include "modules/mathdot/mathdot_tile_symmetry.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <limits>
#include <random>
#include <set>
#include <vector>

// Never rely on assert() so checks stay live under -O2 -DNDEBUG.
static void require(bool p_ok, const char *p_what, int64_t p_detail = -1) {
	if (!p_ok) {
		std::fprintf(stderr, "FAIL: %s (detail=%lld)\n", p_what, static_cast<long long>(p_detail));
		std::exit(EXIT_FAILURE);
	}
}

static bool verify_cayley_axioms(const int p_table[8][8], const int p_inv[8]) {
	for (int a = 0; a < 8; ++a) {
		if (p_inv[a] < 0 || p_inv[a] >= 8) {
			return false;
		}
		if (p_table[0][a] != a || p_table[a][0] != a) {
			return false;
		}
		if (p_table[a][p_inv[a]] != 0 || p_table[p_inv[a]][a] != 0) {
			return false;
		}
		if (a >= 4 && p_table[a][a] != 0) {
			return false;
		}
		int row_mask = 0;
		int col_mask = 0;
		for (int b = 0; b < 8; ++b) {
			const int rab = p_table[a][b];
			const int cab = p_table[b][a];
			if (rab < 0 || rab >= 8 || cab < 0 || cab >= 8) {
				return false;
			}
			row_mask |= (1 << rab);
			col_mask |= (1 << cab);
			if (a < 4 && b < 4 && rab >= 4) {
				return false;
			}
			for (int c = 0; c < 8; ++c) {
				if (p_table[p_table[a][b]][c] != p_table[a][p_table[b][c]]) {
					return false;
				}
			}
		}
		if (row_mask != 0xFF || col_mask != 0xFF) {
			return false;
		}
	}
	return true;
}

static bool verify_canonical_grid_invariants(const std::vector<int32_t> &p_input, int p_side, bool p_mirror, const MathdotTileSymmetry::CanonicalGridResult &p_res) {
	using namespace MathdotTileSymmetry;
	const int group_order = p_mirror ? 8 : 4;
	if (static_cast<int>(p_res.cells.size()) != p_side * p_side) {
		return false;
	}
	if (p_res.op < 0 || p_res.op >= group_order) {
		return false;
	}
	std::vector<int32_t> best;
	int expected_op = -1;
	int expected_mask = 0;
	std::set<std::vector<int32_t>> distinct;
	std::vector<int32_t> img(p_input.size());
	for (int op = 0; op < group_order; ++op) {
		apply_grid(p_input.data(), p_side, op, img.data());
		distinct.insert(img);
		if (img == p_input) {
			expected_mask |= (1 << op);
		}
		if (op == 0 || img < best) {
			best = img;
			expected_op = op;
		}
	}
	if (p_res.cells != best || p_res.op != expected_op || p_res.stabilizer_mask != expected_mask) {
		return false;
	}
	if (p_res.orbit_size != static_cast<int>(distinct.size())) {
		return false;
	}
	if (p_res.orbit_size * popcount8(static_cast<uint8_t>(p_res.stabilizer_mask)) != group_order) {
		return false;
	}
	// Stabilizer must be closed under composition and inverses.
	for (int a = 0; a < group_order; ++a) {
		if ((p_res.stabilizer_mask & (1 << a)) == 0) {
			continue;
		}
		if ((p_res.stabilizer_mask & (1 << inverse(a))) == 0) {
			return false;
		}
		for (int b = 0; b < group_order; ++b) {
			if ((p_res.stabilizer_mask & (1 << b)) != 0) {
				if ((p_res.stabilizer_mask & (1 << compose(a, b))) == 0) {
					return false;
				}
			}
		}
	}
	// Inverse of canonical op must reconstruct original input grid.
	std::vector<int32_t> rebuilt(p_input.size());
	apply_grid(p_res.cells.data(), p_side, inverse(p_res.op), rebuilt.data());
	return rebuilt == p_input;
}

static bool verify_3x3_wang_consistency(const int32_t p_grid3x3[9], int p_op, const int32_t p_edge_out[4], const int32_t p_corner_out[4]) {
	int32_t grid_out[9] = {};
	MathdotTileSymmetry::apply_grid(p_grid3x3, 3, p_op, grid_out);
	const bool edges_match = (grid_out[1] == p_edge_out[0]) && (grid_out[5] == p_edge_out[1]) && (grid_out[7] == p_edge_out[2]) && (grid_out[3] == p_edge_out[3]);
	const bool corners_match = (grid_out[0] == p_corner_out[0]) && (grid_out[2] == p_corner_out[1]) && (grid_out[8] == p_corner_out[2]) && (grid_out[6] == p_corner_out[3]);
	return edges_match && corners_match;
}

static bool verify_sprt_audit_invariants(const MathdotSprtAudit::EarlyJudgeAudit &p_audit, int p_max_trials) {
	if (!(p_audit.accept_fine >= 0.0 && p_audit.accept_bad >= 0.0 && p_audit.undecided >= 0.0)) {
		return false;
	}
	const double total_mass = p_audit.accept_fine + p_audit.accept_bad + p_audit.undecided;
	if (std::abs(total_mass - 1.0) > 1e-11) {
		return false;
	}
	if (!(p_audit.lower_bound < 0.0 && p_audit.upper_bound > 0.0)) {
		return false;
	}
	if (!(p_audit.expected_trials >= 1.0 && p_audit.expected_trials <= static_cast<double>(p_max_trials) + 1e-11)) {
		return false;
	}
	return true;
}

// Independent single-stage Binomial threshold verifier using exact Pascal row DP.
static bool has_valid_single_stage_test(int p_n, double p_fine_rate, double p_bad_rate, double p_alpha, double p_beta) {
	if (p_n < 1) {
		return false;
	}
	const double p0 = (p_bad_rate > p_fine_rate) ? p_fine_rate : (1.0 - p_fine_rate);
	const double p1 = (p_bad_rate > p_fine_rate) ? p_bad_rate : (1.0 - p_bad_rate);
	std::vector<double> pmf0(static_cast<size_t>(p_n + 1), 0.0);
	std::vector<double> pmf1(static_cast<size_t>(p_n + 1), 0.0);
	pmf0[0] = 1.0;
	pmf1[0] = 1.0;
	for (int t = 1; t <= p_n; ++t) {
		for (int w = t; w >= 1; --w) {
			pmf0[static_cast<size_t>(w)] = pmf0[static_cast<size_t>(w)] * (1.0 - p0) + pmf0[static_cast<size_t>(w - 1)] * p0;
			pmf1[static_cast<size_t>(w)] = pmf1[static_cast<size_t>(w)] * (1.0 - p1) + pmf1[static_cast<size_t>(w - 1)] * p1;
		}
		pmf0[0] *= (1.0 - p0);
		pmf1[0] *= (1.0 - p1);
	}
	double upper0 = 0.0;
	for (int k = p_n; k >= 1; --k) {
		upper0 += pmf0[static_cast<size_t>(k)];
		if (upper0 <= p_alpha) {
			double lower1 = 0.0;
			for (int j = 0; j < k; ++j) {
				lower1 += pmf1[static_cast<size_t>(j)];
			}
			if (lower1 <= p_beta) {
				return true;
			}
		}
	}
	return false;
}

// Naive 1-pass greedy completion without CSP pre-filtering or backtracking,
// used solely to prove our constructed 3-way CSP dead-end trap drops feasible pairs
// when backtracking is absent.
static std::vector<std::vector<int32_t>> naive_greedy_without_backtracking(const std::vector<int32_t> &p_choices, const std::vector<int32_t> &p_impossible) {
	const int settings = static_cast<int>(p_choices.size());
	std::vector<int> offsets(static_cast<size_t>(settings), 0);
	int total = 0;
	for (int s = 0; s < settings; ++s) {
		offsets[static_cast<size_t>(s)] = total;
		total += p_choices[static_cast<size_t>(s)];
	}
	enum : uint8_t { OPEN = 0, COVERED = 1, IMPOSSIBLE = 2 };
	std::vector<uint8_t> pairs(static_cast<size_t>(total * total), OPEN);
	for (size_t i = 0; i < p_impossible.size(); i += 4) {
		const int u = offsets[static_cast<size_t>(p_impossible[i])] + p_impossible[i + 1];
		const int v = offsets[static_cast<size_t>(p_impossible[i + 2])] + p_impossible[i + 3];
		pairs[static_cast<size_t>(u * total + v)] = IMPOSSIBLE;
		pairs[static_cast<size_t>(v * total + u)] = IMPOSSIBLE;
	}
	std::vector<std::vector<int32_t>> runs;
	std::vector<int> run(static_cast<size_t>(settings), -1);
	for (int a = 0; a < settings; ++a) {
		for (int b = a + 1; b < settings; ++b) {
			for (int ca = 0; ca < p_choices[static_cast<size_t>(a)]; ++ca) {
				for (int cb = 0; cb < p_choices[static_cast<size_t>(b)]; ++cb) {
					const int first = offsets[static_cast<size_t>(a)] + ca;
					const int second = offsets[static_cast<size_t>(b)] + cb;
					if (pairs[static_cast<size_t>(first * total + second)] != OPEN) {
						continue;
					}
					std::fill(run.begin(), run.end(), -1);
					run[static_cast<size_t>(a)] = first;
					run[static_cast<size_t>(b)] = second;
					bool possible = true;
					for (int s = 0; s < settings; ++s) {
						if (run[static_cast<size_t>(s)] >= 0) {
							continue;
						}
						int best_new = -1;
						int chosen = -1;
						for (int c = 0; c < p_choices[static_cast<size_t>(s)]; ++c) {
							const int place = offsets[static_cast<size_t>(s)] + c;
							int fresh = 0;
							for (int t = 0; t < settings; ++t) {
								if (run[static_cast<size_t>(t)] >= 0) {
									const uint8_t st = pairs[static_cast<size_t>(place * total + run[static_cast<size_t>(t)])];
									if (st == IMPOSSIBLE) {
										fresh = -1;
										break;
									}
									fresh += (st == OPEN) ? 1 : 0;
								}
							}
							if (fresh > best_new) {
								best_new = fresh;
								chosen = place;
							}
						}
						if (best_new < 0) {
							possible = false;
							break;
						}
						run[static_cast<size_t>(s)] = chosen;
					}
					if (!possible) {
						continue;
					}
					std::vector<int32_t> out_row(static_cast<size_t>(settings));
					for (int s = 0; s < settings; ++s) {
						out_row[static_cast<size_t>(s)] = static_cast<int32_t>(run[static_cast<size_t>(s)] - offsets[static_cast<size_t>(s)]);
						for (int t = 0; t < settings; ++t) {
							if (s != t) {
								pairs[static_cast<size_t>(run[static_cast<size_t>(s)] * total + run[static_cast<size_t>(t)])] = COVERED;
							}
						}
					}
					runs.push_back(out_row);
				}
			}
		}
	}
	return runs;
}

int main() {
	using namespace MathdotTileSymmetry;
	using namespace MathdotSprtAudit;

	// =========================================================================
	// 1. Dihedral D4 / C4 Group Algebra, 3x3 Wang Consistency & Burnside Orbits
	// =========================================================================
	require(verify_cayley_axioms(CAYLEY, INVERSE), "D4 Cayley table axioms and 512 associativity triples");

	// Faithful action homomorphism across 1x1..5x5 grids, Wang edges and Wang corners.
	for (int side = 1; side <= 5; ++side) {
		std::vector<int32_t> base(static_cast<size_t>(side * side));
		for (int i = 0; i < side * side; ++i) {
			base[static_cast<size_t>(i)] = 100 + i;
		}
		std::set<std::vector<int32_t>> images;
		for (int g = 0; g < 8; ++g) {
			std::vector<int32_t> direct_g(base.size());
			apply_grid(base.data(), side, g, direct_g.data());
			images.insert(direct_g);
			for (int h = 0; h < 8; ++h) {
				std::vector<int32_t> inner_h(base.size());
				std::vector<int32_t> sequential(base.size());
				std::vector<int32_t> composed(base.size());
				apply_grid(base.data(), side, h, inner_h.data());
				apply_grid(inner_h.data(), side, g, sequential.data());
				apply_grid(base.data(), side, compose(g, h), composed.data());
				require(sequential == composed, "grid left-action homomorphism", side * 100 + g * 10 + h);
			}
		}
		if (side >= 2) {
			require(images.size() == 8, "grid D4 faithfulness for side >= 2", side);
		}
	}

	const int32_t distinct_edges[4] = { 10, 20, 30, 40 };
	const int32_t distinct_corners[4] = { 11, 22, 33, 44 };
	std::set<std::array<int32_t, 4>> edge_images;
	std::set<std::array<int32_t, 4>> corner_images;
	for (int g = 0; g < 8; ++g) {
		std::array<int32_t, 4> eg = {};
		std::array<int32_t, 4> cg = {};
		apply_wang_edges(distinct_edges, g, eg.data());
		apply_wang_corners(distinct_corners, g, cg.data());
		edge_images.insert(eg);
		corner_images.insert(cg);
		for (int h = 0; h < 8; ++h) {
			int32_t eh[4] = {}, eseq[4] = {}, ecomp[4] = {};
			apply_wang_edges(distinct_edges, h, eh);
			apply_wang_edges(eh, g, eseq);
			apply_wang_edges(distinct_edges, compose(g, h), ecomp);
			for (int i = 0; i < 4; ++i) {
				require(eseq[i] == ecomp[i], "Wang edge homomorphism", g * 10 + h);
			}

			int32_t ch[4] = {}, cseq[4] = {}, ccomp[4] = {};
			apply_wang_corners(distinct_corners, h, ch);
			apply_wang_corners(ch, g, cseq);
			apply_wang_corners(distinct_corners, compose(g, h), ccomp);
			for (int i = 0; i < 4; ++i) {
				require(cseq[i] == ccomp[i], "Wang corner homomorphism", g * 10 + h);
			}
		}
	}
	require(edge_images.size() == 8, "Wang 4-edge D4 faithfulness");
	require(corner_images.size() == 8, "Wang 4-corner D4 faithfulness");

	// 3x3 border-midpoint (0,1),(1,2),(2,1),(1,0) and corner (0,0),(0,2),(2,2),(2,0) geometric consistency.
	const int32_t ref_3x3[9] = { 101, 202, 103, 208, 999, 204, 107, 206, 105 };
	const int32_t ref_edges[4] = { ref_3x3[1], ref_3x3[5], ref_3x3[7], ref_3x3[3] };
	const int32_t ref_corners[4] = { ref_3x3[0], ref_3x3[2], ref_3x3[8], ref_3x3[6] };
	for (int op = 0; op < 8; ++op) {
		int32_t e_out[4] = {};
		int32_t c_out[4] = {};
		apply_wang_edges(ref_edges, op, e_out);
		apply_wang_corners(ref_corners, op, c_out);
		require(verify_3x3_wang_consistency(ref_3x3, op, e_out, c_out), "3x3 midpoint and corner consistency", op);
	}

	// Exhaustive 2x2 (k = 2, 3) and 3x3 (k = 2) grid canonicalization & orbit counts.
	struct GridSweep {
		int side;
		int colors;
		int expected_c4;
		int expected_d4;
	};
	const GridSweep sweeps[3] = {
		{ 2, 2, 6, 6 },
		{ 2, 3, 24, 21 },
		{ 3, 2, 140, 102 },
	};
	int64_t verified_grids = 0;
	for (const GridSweep &sw : sweeps) {
		int total_configs = 1;
		for (int i = 0; i < sw.side * sw.side; ++i) {
			total_configs *= sw.colors;
		}
		for (int mirror_flag = 0; mirror_flag < 2; ++mirror_flag) {
			const bool mirror = mirror_flag == 1;
			std::set<std::vector<int32_t>> reps;
			std::vector<int32_t> cells(static_cast<size_t>(sw.side * sw.side));
			for (int code = 0; code < total_configs; ++code) {
				int tmp = code;
				for (int i = 0; i < sw.side * sw.side; ++i) {
					cells[static_cast<size_t>(i)] = tmp % sw.colors;
					tmp /= sw.colors;
				}
				CanonicalGridResult res;
				require(canonical_tile_grid(cells.data(), static_cast<int64_t>(cells.size()), sw.side, mirror, res), "canonical_tile_grid call");
				require(verify_canonical_grid_invariants(cells, sw.side, mirror, res), "grid orbit & stabilizer invariants", code);
				reps.insert(res.cells);
				++verified_grids;
			}
			const int expected = mirror ? sw.expected_d4 : sw.expected_c4;
			require(static_cast<int>(reps.size()) == expected, "exhaustive grid Burnside orbit count", sw.side * 100 + sw.colors * 10 + mirror_flag);
		}
	}

	// Exhaustive k = 1..8 Wang 4-edge & 4-corner deduplication vs count_wang_orbits under C4 and D4.
	int64_t verified_wang = 0;
	for (int mirror_flag = 0; mirror_flag < 2; ++mirror_flag) {
		const bool mirror = mirror_flag == 1;
		const int group_order = mirror ? 8 : 4;
		for (int k = 1; k <= 8; ++k) {
			std::set<std::array<int32_t, 4>> edge_reps;
			std::set<std::array<int32_t, 4>> corner_reps;
			const int total = k * k * k * k;
			int64_t edge_weight_num = 0;
			int64_t corner_weight_num = 0;
			for (int code = 0; code < total; ++code) {
				const int32_t tile[4] = {
					code % k,
					(code / k) % k,
					(code / (k * k)) % k,
					(code / (k * k * k)) % k,
				};
				CanonicalWangResult er, cr;
				require(canonical_wang_edges(tile, 4, mirror, er), "canonical_wang_edges valid");
				require(canonical_wang_corners(tile, 4, mirror, cr), "canonical_wang_corners valid");
				require(er.orbit_size * popcount8(static_cast<uint8_t>(er.stabilizer_mask)) == group_order, "Wang edge orbit-stabilizer", code);
				require(cr.orbit_size * popcount8(static_cast<uint8_t>(cr.stabilizer_mask)) == group_order, "Wang corner orbit-stabilizer", code);

				int32_t rebuilt_e[4] = {}, rebuilt_c[4] = {};
				apply_wang_edges(er.labels.data(), inverse(er.op), rebuilt_e);
				apply_wang_corners(cr.labels.data(), inverse(cr.op), rebuilt_c);
				for (int i = 0; i < 4; ++i) {
					require(rebuilt_e[i] == tile[i], "Wang edge inverse reconstruction", code);
					require(rebuilt_c[i] == tile[i], "Wang corner inverse reconstruction", code);
				}

				edge_reps.insert(er.labels);
				corner_reps.insert(cr.labels);
				edge_weight_num += group_order / er.orbit_size;
				corner_weight_num += group_order / cr.orbit_size;
				verified_wang += 2;
			}
			const int64_t burnside = count_wang_orbits(k, mirror);
			require(static_cast<int64_t>(edge_reps.size()) == burnside, "Wang edge count vs Burnside", k * 10 + mirror_flag);
			require(static_cast<int64_t>(corner_reps.size()) == burnside, "Wang corner count vs Burnside", k * 10 + mirror_flag);
			require(edge_weight_num == burnside * group_order, "Wang edge Cauchy-Frobenius weight sum", k);
			require(corner_weight_num == burnside * group_order, "Wang corner Cauchy-Frobenius weight sum", k);
		}
	}

	// Exact 64-bit signed overflow boundaries.
	require(count_wang_orbits(0, false) == 0, "Wang C4 k=0");
	require(count_wang_orbits(0, true) == 0, "Wang D4 k=0");
	require(count_wang_orbits(77935, false) == 9222956657452217680LL, "Wang C4 k=77935 exact max");
	require(count_wang_orbits(77936, false) == -1, "Wang C4 k=77936 overflow guard");
	require(count_wang_orbits(92681, true) == 9223212803777019531LL, "Wang D4 k=92681 exact max");
	require(count_wang_orbits(92682, true) == -1, "Wang D4 k=92682 overflow guard");
#if defined(__SIZEOF_INT128__)
	for (int64_t k : { int64_t(0), int64_t(1), int64_t(2), int64_t(8), int64_t(255), int64_t(65535), int64_t(65536), int64_t(77934), int64_t(77935) }) {
		__extension__ const __int128 kk = k;
		__extension__ const __int128 exact_c4 = (kk * kk * kk * kk + kk * kk + 2 * kk) / 4;
		require(count_wang_orbits(k, false) == static_cast<int64_t>(exact_c4), "Wang C4 128-bit polynomial identity", k);
	}
	for (int64_t k : { int64_t(0), int64_t(1), int64_t(2), int64_t(8), int64_t(255), int64_t(65535), int64_t(65536), int64_t(92680), int64_t(92681) }) {
		__extension__ const __int128 kk = k;
		__extension__ const __int128 exact_d4 = (kk * kk * kk * kk + 2 * kk * kk * kk + 3 * kk * kk + 2 * kk) / 8;
		require(count_wang_orbits(k, true) == static_cast<int64_t>(exact_d4), "Wang D4 128-bit polynomial identity", k);
	}
#endif
	require(count_wang_orbits(-1, false) == -1, "Wang C4 negative guard");
	require(count_wang_orbits(-1, true) == -1, "Wang D4 negative guard");
	require(count_wang_orbits(std::numeric_limits<int64_t>::min(), true) == -1, "Wang D4 INT64_MIN guard");
	require(count_wang_orbits(std::numeric_limits<int64_t>::max(), false) == -1, "Wang C4 INT64_MAX guard");

	// 256x256 maximum-side round-trip across all 8 D4 operations.
	std::vector<int32_t> grid_256(256 * 256);
	for (int r = 0; r < 256; ++r) {
		for (int c = 0; c < 256; ++c) {
			grid_256[static_cast<size_t>(r * 256 + c)] = r * 513 + c * 19 + ((r ^ (c * 3)) & 31);
		}
	}
	CanonicalGridResult base_256;
	require(canonical_tile_grid(grid_256.data(), 256 * 256, 256, true, base_256), "256x256 canonicalize");
	require(base_256.orbit_size == 8 && base_256.stabilizer_mask == 1, "256x256 asymmetric full D4 orbit");
	for (int op = 0; op < 8; ++op) {
		std::vector<int32_t> transformed(256 * 256);
		apply_grid(grid_256.data(), 256, op, transformed.data());
		CanonicalGridResult canon_op;
		require(canonical_tile_grid(transformed.data(), 256 * 256, 256, true, canon_op), "256x256 op canonicalize", op);
		require(canon_op.cells == base_256.cells, "256x256 orbit invariance", op);
		std::vector<int32_t> roundtrip(256 * 256);
		apply_grid(canon_op.cells.data(), 256, inverse(canon_op.op), roundtrip.data());
		require(roundtrip == transformed, "256x256 inverse round-trip", op);
	}

	// =========================================================================
	// 2. Truncated SPRT Exact 2D DP vs 40,000-Trial Deterministic Simulation
	// =========================================================================
	struct SprtCase {
		double fine_rate;
		double bad_rate;
		double alpha;
		double beta;
		int max_trials;
		double true_rate;
	};
	const SprtCase sprt_cases[4] = {
		{ 0.50, 0.60, 0.05, 0.05, 1000, 0.50 },
		{ 0.50, 0.60, 0.05, 0.05, 1000, 0.60 },
		{ 0.50, 0.60, 0.05, 0.05, 100, 0.55 },
		{ 0.62, 0.48, 0.03, 0.07, 600, 0.48 },
	};
	std::mt19937_64 rng(0x5EED20261229ULL);
	std::uniform_real_distribution<double> unit_dist(0.0, 1.0);
	constexpr int SIM_TRIALS = 40000;

	for (int idx = 0; idx < 4; ++idx) {
		const SprtCase &sc = sprt_cases[idx];
		EarlyJudgeAudit dp;
		require(audit_early_judge(sc.fine_rate, sc.bad_rate, sc.alpha, sc.beta, sc.max_trials, sc.true_rate, dp), "audit_early_judge valid", idx);
		require(verify_sprt_audit_invariants(dp, sc.max_trials), "SPRT DP conservation & bounds", idx);

		if (sc.true_rate == sc.fine_rate) {
			require(dp.accept_bad <= sc.alpha, "SPRT Type-I error <= alpha", idx);
			require(dp.expected_trials < 0.56 * static_cast<double>(dp.fixed_trials), "SPRT ~50% sample savings at H0", idx);
		}
		if (sc.true_rate == sc.bad_rate) {
			require(dp.accept_fine <= sc.beta, "SPRT Type-II error <= beta", idx);
			require(dp.expected_trials < 0.56 * static_cast<double>(dp.fixed_trials), "SPRT ~50% sample savings at H1", idx);
		}
		if (idx == 2) {
			// Midpoint cap: neutral drift must exhibit honest undecided truncation mass > 0.
			require(dp.undecided > 0.15, "SPRT midpoint honest undecided > 0", idx);
		}

		// Independent exact Pascal single-stage check on fixed_trials and fixed_trials - 1.
		require(dp.fixed_trials >= 2, "SPRT fixed_trials positive", dp.fixed_trials);
		require(has_valid_single_stage_test(dp.fixed_trials, sc.fine_rate, sc.bad_rate, sc.alpha, sc.beta), "fixed_trials satisfies single-stage Type-I/II", dp.fixed_trials);
		require(!has_valid_single_stage_test(dp.fixed_trials - 1, sc.fine_rate, sc.bad_rate, sc.alpha, sc.beta), "fixed_trials - 1 is strictly insufficient", dp.fixed_trials - 1);

		// 40,000-trial deterministic Monte Carlo cross-check against exact 2D DP.
		const double step_win = std::log(sc.bad_rate / sc.fine_rate);
		const double step_loss = std::log((1.0 - sc.bad_rate) / (1.0 - sc.fine_rate));
		int sim_fine = 0;
		int sim_bad = 0;
		int sim_undecided = 0;
		int64_t sim_steps = 0;
		for (int trial = 0; trial < SIM_TRIALS; ++trial) {
			int w = 0;
			int outcome = 0;
			int used = sc.max_trials;
			for (int t = 1; t <= sc.max_trials; ++t) {
				if (unit_dist(rng) < sc.true_rate) {
					++w;
				}
				const double score = static_cast<double>(w) * step_win + static_cast<double>(t - w) * step_loss;
				if (score >= dp.upper_bound) {
					outcome = 1;
					used = t;
					break;
				}
				if (score <= dp.lower_bound) {
					outcome = -1;
					used = t;
					break;
				}
			}
			if (outcome == 1) {
				++sim_bad;
			} else if (outcome == -1) {
				++sim_fine;
			} else {
				++sim_undecided;
			}
			sim_steps += used;
		}
		const double emp_fine = static_cast<double>(sim_fine) / SIM_TRIALS;
		const double emp_bad = static_cast<double>(sim_bad) / SIM_TRIALS;
		const double emp_undec = static_cast<double>(sim_undecided) / SIM_TRIALS;
		const double emp_trials = static_cast<double>(sim_steps) / SIM_TRIALS;

		require(std::abs(emp_fine - dp.accept_fine) < 0.012, "40k sim vs DP accept_fine", idx);
		require(std::abs(emp_bad - dp.accept_bad) < 0.012, "40k sim vs DP accept_bad", idx);
		require(std::abs(emp_undec - dp.undecided) < 0.012, "40k sim vs DP undecided", idx);
		require(std::abs(emp_trials - dp.expected_trials) < 0.035 * dp.expected_trials + 1.0, "40k sim vs DP expected_trials", idx);
	}

	// =========================================================================
	// 3. Deterministic Constrained Pairwise Covering Array & CSP Backtracking
	// =========================================================================

	// 3a. Unconstrained 10x4: 720/720 pairs in <= 32 rows, deterministic, triple_ratio < 1.0.
	const std::vector<int32_t> choices_10x4(10, 4);
	std::vector<std::vector<int32_t>> runs_10x4_a, runs_10x4_b;
	require(cover_pairs_deterministic(choices_10x4.data(), 10, nullptr, 0, runs_10x4_a), "10x4 cover_pairs_deterministic A");
	require(cover_pairs_deterministic(choices_10x4.data(), 10, nullptr, 0, runs_10x4_b), "10x4 cover_pairs_deterministic B");
	require(runs_10x4_a == runs_10x4_b, "10x4 bit-exact determinism");
	require(runs_10x4_a.size() <= 32, "10x4 row count <= 32", static_cast<int64_t>(runs_10x4_a.size()));

	PairCoverageAudit audit_10x4;
	require(audit_pair_coverage(runs_10x4_a, choices_10x4.data(), 10, nullptr, 0, true, audit_10x4), "10x4 audit_pair_coverage");
	require(audit_10x4.valid_runs && audit_10x4.forbidden_hits == 0, "10x4 valid runs");
	require(audit_10x4.feasible_pairs == 720 && audit_10x4.covered_pairs == 720, "10x4 720/720 pairs", audit_10x4.covered_pairs);
	require(std::abs(audit_10x4.pair_ratio - 1.0) < 1e-12, "10x4 pair_ratio == 1.0");
	require(audit_10x4.has_triples && audit_10x4.total_triples == 7680, "10x4 7680 total triples", audit_10x4.total_triples);
	require(audit_10x4.triple_ratio > 0.2 && audit_10x4.triple_ratio < 1.0, "10x4 triple_ratio < 1.0");

	// 3b. Constrained non-duplicate 4-hero party (76/76 feasible pairs, 0 forbidden).
	const std::vector<int32_t> party_choices = { 4, 4, 4, 4 };
	std::vector<int32_t> party_impossible;
	for (int32_t hero = 0; hero < 3; ++hero) {
		for (int32_t a = 0; a < 4; ++a) {
			for (int32_t b = a + 1; b < 4; ++b) {
				party_impossible.insert(party_impossible.end(), { a, hero, b, hero });
			}
		}
	}
	party_impossible.insert(party_impossible.end(), { 0, 3, 1, 3, 2, 3, 3, 3 });
	std::vector<std::vector<int32_t>> party_runs;
	require(cover_pairs_deterministic(party_choices.data(), 4, party_impossible.data(), static_cast<int>(party_impossible.size()), party_runs), "4-hero party cover");
	PairCoverageAudit party_audit;
	require(audit_pair_coverage(party_runs, party_choices.data(), 4, party_impossible.data(), static_cast<int>(party_impossible.size()), true, party_audit), "4-hero party audit");
	require(party_audit.valid_runs && party_audit.forbidden_hits == 0, "4-hero party 0 forbidden hits");
	require(party_audit.feasible_pairs == 76 && party_audit.covered_pairs == 76, "4-hero party 76/76 feasible pairs", party_audit.covered_pairs);
	require(std::abs(party_audit.pair_ratio - 1.0) < 1e-12, "4-hero party 100% feasible coverage");

	// 3c. Constructed 3-setting CSP-infeasible pair trap + 4-setting 3-way greedy dead-end trap.
	// First: 3-setting [3, 3, 2] where (S0=0, S2=0) and (S1=0, S2=1) are forbidden, making (S0=0, S1=0)
	// CSP-impossible even though (S0=0, S1=0) is never listed in impossible!
	// Raw pairs = 9 + 6 + 6 = 21; 2 explicit forbidden + 1 induced CSP-infeasible = 18 globally feasible pairs.
	const std::vector<int32_t> csp3_choices = { 3, 3, 2 };
	const std::vector<int32_t> csp3_impossible = {
		0, 0, 2, 0,
		1, 0, 2, 1,
	};
	std::vector<std::vector<int32_t>> csp3_runs;
	require(cover_pairs_deterministic(csp3_choices.data(), 3, csp3_impossible.data(), static_cast<int>(csp3_impossible.size()), csp3_runs), "3-setting CSP filter cover");
	PairCoverageAudit csp3_audit;
	require(audit_pair_coverage(csp3_runs, csp3_choices.data(), 3, csp3_impossible.data(), static_cast<int>(csp3_impossible.size()), true, csp3_audit), "3-setting CSP filter audit");
	require(csp3_audit.valid_runs && csp3_audit.forbidden_hits == 0, "3-setting CSP 0 forbidden");
	require(csp3_audit.feasible_pairs == 18 && csp3_audit.covered_pairs == 18, "3-setting CSP excludes induced infeasible pair (18/18)", csp3_audit.feasible_pairs);

	// Second: [2, 3, 2, 3] pure 3-way greedy dead-end trap:
	// Raw pairs = 6 + 4 + 6 + 6 + 9 + 6 = 37; 5 explicit forbidden pairs -> all 32 non-listed 2-way pairs are
	// globally CSP-feasible, yet naive forward greedy without backtracking hits a 3-way wipeout on S3 and drops a pair (31/32)!
	const std::vector<int32_t> deadend_choices = { 2, 3, 2, 3 };
	const std::vector<int32_t> deadend_impossible = {
		0, 0, 3, 0,
		2, 1, 3, 0,
		0, 1, 3, 2,
		1, 2, 3, 1,
		1, 0, 3, 2,
	};
	const std::vector<std::vector<int32_t>> naive_runs = naive_greedy_without_backtracking(deadend_choices, deadend_impossible);
	PairCoverageAudit naive_audit;
	require(audit_pair_coverage(naive_runs, deadend_choices.data(), 4, deadend_impossible.data(), static_cast<int>(deadend_impossible.size()), false, naive_audit), "naive greedy audit");
	require(naive_audit.feasible_pairs == 32 && naive_audit.covered_pairs == 31, "naive greedy without backtracking drops feasible pair on 3-way dead-end (31/32)", naive_audit.covered_pairs);

	std::vector<std::vector<int32_t>> bt_runs;
	require(cover_pairs_deterministic(deadend_choices.data(), 4, deadend_impossible.data(), static_cast<int>(deadend_impossible.size()), bt_runs), "CSP backtracking dead-end cover");
	PairCoverageAudit bt_audit;
	require(audit_pair_coverage(bt_runs, deadend_choices.data(), 4, deadend_impossible.data(), static_cast<int>(deadend_impossible.size()), true, bt_audit), "CSP backtracking dead-end audit");
	require(bt_audit.valid_runs && bt_audit.forbidden_hits == 0, "CSP backtracking 0 forbidden hits");
	require(bt_audit.feasible_pairs == 32 && bt_audit.covered_pairs == 32, "CSP backtracking recovers 32/32 feasible pairs", bt_audit.covered_pairs);

	// Combined trap with unary exclusion (s, c, s, c) + induced CSP-infeasible pair + 3-way dead-end.
	const std::vector<int32_t> combo_choices = { 2, 2, 2, 3, 2, 3 };
	const std::vector<int32_t> combo_impossible = {
		2, 0, 3, 0,
		1, 0, 3, 1,
		0, 0, 3, 2,
		0, 1, 4, 0,
		1, 1, 4, 1,
		5, 2, 5, 2, // Unary exclusion on setting 5, choice 2.
	};
	std::vector<std::vector<int32_t>> combo_runs;
	require(cover_pairs_deterministic(combo_choices.data(), 6, combo_impossible.data(), static_cast<int>(combo_impossible.size()), combo_runs), "combo unary + CSP trap cover");
	PairCoverageAudit combo_audit;
	require(audit_pair_coverage(combo_runs, combo_choices.data(), 6, combo_impossible.data(), static_cast<int>(combo_impossible.size()), true, combo_audit), "combo unary + CSP trap audit");
	require(combo_audit.valid_runs && combo_audit.forbidden_hits == 0, "combo valid runs");
	require(combo_audit.covered_pairs == combo_audit.feasible_pairs && std::abs(combo_audit.pair_ratio - 1.0) < 1e-12, "combo 100% feasible coverage");

	// =========================================================================
	// 4. Live -DNDEBUG Negative Mutation Controls (>= 8 active failure catches)
	// =========================================================================
	int mutation_catches = 0;

	// Mutation 1: Corrupt one Cayley composition entry -> group axiom verifier must reject.
	{
		int bad_cayley[8][8];
		for (int i = 0; i < 8; ++i) {
			for (int j = 0; j < 8; ++j) {
				bad_cayley[i][j] = CAYLEY[i][j];
			}
		}
		bad_cayley[1][4] ^= 1;
		require(!verify_cayley_axioms(bad_cayley, INVERSE), "Mutation 1: corrupted Cayley table rejected");
		++mutation_catches;
	}

	// Mutation 2: Non-minimal rotated orbit representative -> canonical grid verifier must reject.
	{
		const std::vector<int32_t> asym = { 0, 1, 2, 3, 4, 5, 6, 7, 8 };
		CanonicalGridResult good;
		require(canonical_tile_grid(asym.data(), 9, 3, true, good), "Mutation 2 setup");
		CanonicalGridResult mutated = good;
		apply_grid(asym.data(), 3, R90, mutated.cells.data());
		mutated.op = R90;
		require(!verify_canonical_grid_invariants(asym, 3, true, mutated), "Mutation 2: non-minimal orbit representative rejected");
		++mutation_catches;
	}

	// Mutation 3: Perturb stabilizer_mask bit -> Orbit-Stabilizer / subgroup check must reject.
	{
		const std::vector<int32_t> asym = { 0, 1, 0, 2, 3, 0, 0, 0, 4 };
		CanonicalGridResult mutated;
		require(canonical_tile_grid(asym.data(), 9, 3, true, mutated), "Mutation 3 setup");
		mutated.stabilizer_mask |= (1 << FLIP_H);
		require(!verify_canonical_grid_invariants(asym, 3, true, mutated), "Mutation 3: corrupted stabilizer_mask rejected");
		++mutation_catches;
	}

	// Mutation 4: Swap FlipH with FlipMainDiag on Wang 4-edges -> 3x3 midpoint consistency must reject.
	{
		int32_t wrong_edges[4] = {};
		int32_t right_corners[4] = {};
		apply_wang_edges(ref_edges, FLIP_MAIN_DIAG, wrong_edges);
		apply_wang_corners(ref_corners, FLIP_H, right_corners);
		require(!verify_3x3_wang_consistency(ref_3x3, FLIP_H, wrong_edges, right_corners), "Mutation 4: swapped edge reflection rejected");
		++mutation_catches;
	}

	// Mutation 5: Invalid grid dimensions & Wang lengths must be refused cleanly.
	{
		CanonicalGridResult dummy_g;
		CanonicalWangResult dummy_w;
		const int32_t four[4] = { 1, 2, 3, 4 };
		const bool all_refused = !canonical_tile_grid(four, 4, 0, true, dummy_g) &&
				!canonical_tile_grid(four, 4, 257, true, dummy_g) &&
				!canonical_tile_grid(four, 3, 2, true, dummy_g) &&
				!canonical_wang_edges(four, 3, true, dummy_w) &&
				!canonical_wang_corners(four, 5, true, dummy_w);
		require(all_refused, "Mutation 5: malformed tile shapes refused");
		++mutation_catches;
	}

	// Mutation 6: Perturb SPRT undecided mass -> conservation verifier must reject.
	{
		EarlyJudgeAudit good_sprt;
		require(audit_early_judge(0.50, 0.60, 0.05, 0.05, 200, 0.55, good_sprt), "Mutation 6 setup");
		EarlyJudgeAudit bad_sprt = good_sprt;
		bad_sprt.undecided += 1e-3;
		require(!verify_sprt_audit_invariants(bad_sprt, 200), "Mutation 6: non-conserved SPRT probability mass rejected");
		++mutation_catches;
	}

	// Mutation 7: Out-of-range SPRT parameters (equal rates, alpha >= 0.5, max_trials > 4096) must be refused.
	{
		EarlyJudgeAudit dummy_s;
		const bool all_refused = !audit_early_judge(0.5, 0.5, 0.05, 0.05, 100, 0.5, dummy_s) &&
				!audit_early_judge(0.5, 0.6, 0.50, 0.05, 100, 0.5, dummy_s) &&
				!audit_early_judge(0.5, 0.6, 0.05, 0.50, 100, 0.5, dummy_s) &&
				!audit_early_judge(0.5, 0.6, 0.05, 0.05, 4097, 0.5, dummy_s) &&
				!audit_early_judge(0.5, 0.6, 0.05, 0.05, 100, -0.01, dummy_s);
		require(all_refused, "Mutation 7: invalid SPRT domains refused");
		++mutation_catches;
	}

	// Mutation 8: Inject forbidden duplicate hero into 4-hero party run -> audit_pair_coverage must flag forbidden_hits > 0 and valid_runs == false.
	{
		std::vector<std::vector<int32_t>> corrupted_runs = party_runs;
		corrupted_runs[0][0] = 0;
		corrupted_runs[0][1] = 0; // Hero 0 duplicated across role 0 and role 1.
		PairCoverageAudit bad_audit;
		require(audit_pair_coverage(corrupted_runs, party_choices.data(), 4, party_impossible.data(), static_cast<int>(party_impossible.size()), false, bad_audit), "Mutation 8 audit call");
		require(!bad_audit.valid_runs && bad_audit.forbidden_hits > 0, "Mutation 8: injected forbidden pair caught");
		++mutation_catches;
	}

	// Mutation 9: Drop the final covering row of the 3-way dead-end solution -> audit_pair_coverage must detect incomplete pair coverage.
	{
		std::vector<std::vector<int32_t>> truncated_runs = bt_runs;
		require(!truncated_runs.empty(), "Mutation 9 non-empty");
		truncated_runs.pop_back();
		PairCoverageAudit inc_audit;
		require(audit_pair_coverage(truncated_runs, deadend_choices.data(), 4, deadend_impossible.data(), static_cast<int>(deadend_impossible.size()), false, inc_audit), "Mutation 9 audit call");
		require(inc_audit.covered_pairs < inc_audit.feasible_pairs && inc_audit.pair_ratio < 1.0, "Mutation 9: dropped row coverage deficit caught");
		++mutation_catches;
	}

	// Mutation 10: Inject unary-excluded choice & test same-setting distinct-choice nonsense refusal.
	{
		std::vector<std::vector<int32_t>> unary_bad_runs = combo_runs;
		unary_bad_runs[0][5] = 2; // Choice 2 of setting 5 was unary-excluded by (5, 2, 5, 2).
		PairCoverageAudit unary_bad_audit;
		require(audit_pair_coverage(unary_bad_runs, combo_choices.data(), 6, combo_impossible.data(), static_cast<int>(combo_impossible.size()), false, unary_bad_audit), "Mutation 10 unary audit");
		require(!unary_bad_audit.valid_runs && unary_bad_audit.forbidden_hits > 0, "Mutation 10a: unary exclusion violation caught");

		const std::vector<int32_t> nonsense_imp = { 0, 0, 0, 1 };
		std::vector<std::vector<int32_t>> dummy_runs;
		require(!cover_pairs_deterministic(combo_choices.data(), 6, nonsense_imp.data(), 4, dummy_runs), "Mutation 10b: same-setting distinct-choice nonsense refused");
		++mutation_catches;
	}

	require(mutation_catches >= 8, "at least 8 live -DNDEBUG negative mutation controls", mutation_catches);

	std::printf(
			"OK: D4/C4 Cayley (512 triples), %lld exhaustive grids, %lld exhaustive Wang tiles (k=1..8), "
			"256x256 round-trip, 4x40000 SPRT DP cross-checks, 10x4=%zu rows (720/720 pairs, %d/7680 triples), "
			"4-hero party=%zu rows (76/76 pairs), 3-way CSP dead-end naive=%d/32 vs backtracking=%d/32, "
			"and %d live -DNDEBUG negative mutation catches.\n",
			static_cast<long long>(verified_grids),
			static_cast<long long>(verified_wang),
			runs_10x4_a.size(),
			audit_10x4.covered_triples,
			party_runs.size(),
			naive_audit.covered_pairs,
			bt_audit.covered_pairs,
			mutation_catches);
	return 0;
}
