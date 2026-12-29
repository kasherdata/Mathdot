/**************************************************************************/
/*  test_mathdot_tile_symmetry_and_sprt.h                                 */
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

#include "../mathdot_shapes.h"
#include "../mathdot_sprt_audit.h"
#include "../mathdot_statistics.h"
#include "../mathdot_tile_symmetry.h"

#include "tests/test_macros.h"

namespace TestMathdotTileSymmetryAndSprt {

TEST_CASE("[Mathdot][Shapes][TileSymmetry] Dihedral group laws, 3x3 Wang consistency and Burnside orbit counts") {
	using namespace MathdotTileSymmetry;

	// Group axioms and 512 associativity triples.
	for (int a = 0; a < 8; a++) {
		CHECK(compose(R0, a) == a);
		CHECK(compose(a, R0) == a);
		CHECK(compose(a, inverse(a)) == R0);
		CHECK(compose(inverse(a), a) == R0);
		for (int b = 0; b < 8; b++) {
			if (a < 4 && b < 4) {
				CHECK(compose(a, b) < 4);
			}
			for (int c = 0; c < 8; c++) {
				CHECK(compose(compose(a, b), c) == compose(a, compose(b, c)));
			}
		}
	}

	// 3x3 grid border-midpoint and outer-corner geometric consistency across all 8 D4 operations.
	const int32_t sample_3x3[9] = { 10, 21, 12, 27, 99, 23, 16, 25, 14 };
	const int32_t sample_edges[4] = { sample_3x3[1], sample_3x3[5], sample_3x3[7], sample_3x3[3] };
	const int32_t sample_corners[4] = { sample_3x3[0], sample_3x3[2], sample_3x3[8], sample_3x3[6] };
	for (int op = 0; op < 8; op++) {
		int32_t grid_out[9] = {};
		int32_t edge_out[4] = {};
		int32_t corner_out[4] = {};
		apply_grid(sample_3x3, 3, op, grid_out);
		apply_wang_edges(sample_edges, op, edge_out);
		apply_wang_corners(sample_corners, op, corner_out);
		CHECK(grid_out[1] == edge_out[0]);
		CHECK(grid_out[5] == edge_out[1]);
		CHECK(grid_out[7] == edge_out[2]);
		CHECK(grid_out[3] == edge_out[3]);
		CHECK(grid_out[0] == corner_out[0]);
		CHECK(grid_out[2] == corner_out[1]);
		CHECK(grid_out[8] == corner_out[2]);
		CHECK(grid_out[6] == corner_out[3]);
	}

	// Exhaustive Wang 4-edge and 4-corner deduplication vs Burnside count for k = 1..5.
	for (int mirror_flag = 0; mirror_flag < 2; mirror_flag++) {
		const bool mirror = mirror_flag == 1;
		const int group_order = mirror ? 8 : 4;
		for (int k = 1; k <= 5; k++) {
			HashSet<Vector4i> unique_edges;
			HashSet<Vector4i> unique_corners;
			const int total = k * k * k * k;
			int orbit_weight_edges = 0;
			int orbit_weight_corners = 0;
			for (int idx = 0; idx < total; idx++) {
				PackedInt32Array tile;
				tile.resize(4);
				tile.set(0, idx % k);
				tile.set(1, (idx / k) % k);
				tile.set(2, (idx / (k * k)) % k);
				tile.set(3, (idx / (k * k * k)) % k);

				const Dictionary ce = MathdotShapes::canonical_wang_edges(tile, mirror);
				const PackedInt32Array edges = ce["edges"];
				REQUIRE(edges.size() == 4);
				unique_edges.insert(Vector4i(edges[0], edges[1], edges[2], edges[3]));
				const int stab_e = ce["stabilizer_mask"];
				const int orb_e = ce["orbit_size"];
				CHECK(orb_e * popcount8(static_cast<uint8_t>(stab_e)) == group_order);
				orbit_weight_edges += group_order / orb_e;

				const Dictionary cc = MathdotShapes::canonical_wang_corners(tile, mirror);
				const PackedInt32Array corners = cc["corners"];
				REQUIRE(corners.size() == 4);
				unique_corners.insert(Vector4i(corners[0], corners[1], corners[2], corners[3]));
				const int stab_c = cc["stabilizer_mask"];
				const int orb_c = cc["orbit_size"];
				CHECK(orb_c * popcount8(static_cast<uint8_t>(stab_c)) == group_order);
				orbit_weight_corners += group_order / orb_c;
			}
			const int64_t expected = MathdotShapes::count_wang_orbits(k, mirror);
			CHECK(static_cast<int64_t>(unique_edges.size()) == expected);
			CHECK(static_cast<int64_t>(unique_corners.size()) == expected);
			CHECK(orbit_weight_edges == static_cast<int>(expected) * group_order);
			CHECK(orbit_weight_corners == static_cast<int>(expected) * group_order);
		}
	}

	// Exhaustive 3x3 binary grid orbits (140 under C4, 102 under D4) and 256x256 round-trip.
	for (int mirror_flag = 0; mirror_flag < 2; mirror_flag++) {
		const bool mirror = mirror_flag == 1;
		HashSet<int> unique_masks;
		PackedInt32Array grid;
		grid.resize(9);
		for (int bits = 0; bits < 512; bits++) {
			for (int i = 0; i < 9; i++) {
				grid.set(i, (bits >> i) & 1);
			}
			const Dictionary canon = MathdotShapes::canonical_tile_grid(grid, 3, mirror);
			const PackedInt32Array cells = canon["cells"];
			REQUIRE(cells.size() == 9);
			int mask = 0;
			for (int i = 0; i < 9; i++) {
				mask |= (cells[i] << i);
			}
			unique_masks.insert(mask);
		}
		CHECK(static_cast<int>(unique_masks.size()) == (mirror ? 102 : 140));
	}

	PackedInt32Array big;
	big.resize(256 * 256);
	for (int i = 0; i < big.size(); i++) {
		big.set(i, (i * 17 + (i / 256) * 3) ^ 0x5a);
	}
	const Dictionary big_base = MathdotShapes::canonical_tile_grid(big, 256, true);
	REQUIRE(!big_base.is_empty());
	CHECK(int(big_base["orbit_size"]) == 8);
	CHECK(int(big_base["stabilizer_mask"]) == 1);

	// 64-bit signed Burnside overflow boundaries and invalid inputs.
	CHECK(MathdotShapes::count_wang_orbits(0, false) == 0);
	CHECK(MathdotShapes::count_wang_orbits(0, true) == 0);
	CHECK(MathdotShapes::count_wang_orbits(77935, false) == 9222956657452217680LL);
	CHECK(MathdotShapes::count_wang_orbits(92681, true) == 9223212803777019531LL);
	ERR_PRINT_OFF;
	CHECK(MathdotShapes::count_wang_orbits(-1, true) == -1);
	CHECK(MathdotShapes::count_wang_orbits(77936, false) == -1);
	CHECK(MathdotShapes::count_wang_orbits(92682, true) == -1);
	CHECK(MathdotShapes::canonical_tile_grid({ 1, 2, 3 }, 2, true).is_empty());
	CHECK(MathdotShapes::canonical_tile_grid(PackedInt32Array(), 0, true).is_empty());
	CHECK(MathdotShapes::canonical_tile_grid(PackedInt32Array(), 257, true).is_empty());
	CHECK(MathdotShapes::canonical_wang_edges({ 1, 2, 3 }, true).is_empty());
	CHECK(MathdotShapes::canonical_wang_corners({ 1, 2, 3, 4, 5 }, true).is_empty());
	ERR_PRINT_ON;
}

TEST_CASE("[Mathdot][Statistics][SPRT] Exact 2D DP audit verifies Type-I/II bounds, sample savings and truncation") {
	const Dictionary at_fine = MathdotStatistics::audit_early_judge(0.50, 0.60, 0.05, 0.05, 1000, 0.50);
	const Dictionary at_bad = MathdotStatistics::audit_early_judge(0.50, 0.60, 0.05, 0.05, 1000, 0.60);
	const Dictionary at_mid = MathdotStatistics::audit_early_judge(0.50, 0.60, 0.05, 0.05, 100, 0.55);
	REQUIRE(!at_fine.is_empty());
	REQUIRE(!at_bad.is_empty());
	REQUIRE(!at_mid.is_empty());

	CHECK(double(at_fine["accept_fine"]) + double(at_fine["accept_bad"]) + double(at_fine["undecided"]) == doctest::Approx(1.0));
	CHECK(double(at_bad["accept_fine"]) + double(at_bad["accept_bad"]) + double(at_bad["undecided"]) == doctest::Approx(1.0));
	CHECK(double(at_mid["accept_fine"]) + double(at_mid["accept_bad"]) + double(at_mid["undecided"]) == doctest::Approx(1.0));

	CHECK(double(at_fine["accept_bad"]) <= 0.05);
	CHECK(double(at_bad["accept_fine"]) <= 0.05);
	const int fixed = at_fine["fixed_trials"];
	CHECK(fixed > 200);
	CHECK(fixed == int(at_bad["fixed_trials"]));
	CHECK(double(at_fine["expected_trials"]) < 0.56 * fixed);
	CHECK(double(at_bad["expected_trials"]) < 0.56 * fixed);
	CHECK(double(at_mid["undecided"]) > 0.15);

	ERR_PRINT_OFF;
	CHECK(MathdotStatistics::audit_early_judge(0.50, 0.50, 0.05, 0.05, 100, 0.50).is_empty());
	CHECK(MathdotStatistics::audit_early_judge(0.0, 0.60, 0.05, 0.05, 100, 0.50).is_empty());
	CHECK(MathdotStatistics::audit_early_judge(0.50, 0.60, 0.50, 0.05, 100, 0.50).is_empty());
	CHECK(MathdotStatistics::audit_early_judge(0.50, 0.60, 0.05, 0.05, 0, 0.50).is_empty());
	CHECK(MathdotStatistics::audit_early_judge(0.50, 0.60, 0.05, 0.05, 4097, 0.50).is_empty());
	CHECK(MathdotStatistics::audit_early_judge(0.50, 0.60, 0.05, 0.05, 100, 1.1).is_empty());
	ERR_PRINT_ON;
}

TEST_CASE("[Mathdot][Statistics][Pairwise] Deterministic covering array handles 10x4, 4-hero party and 3-way CSP dead-ends") {
	// 10x4 unconstrained: 720 pairs in <= 32 rows, deterministic across calls, < 1.0 triple ratio.
	const PackedInt32Array ten_fours = { 4, 4, 4, 4, 4, 4, 4, 4, 4, 4 };
	const TypedArray<PackedInt32Array> runs_a = MathdotStatistics::cover_pairs_deterministic(ten_fours);
	const TypedArray<PackedInt32Array> runs_b = MathdotStatistics::cover_pairs_deterministic(ten_fours);
	CHECK(runs_a == runs_b);
	CHECK(runs_a.size() <= 32);
	const Dictionary audit_10x4 = MathdotStatistics::audit_pair_coverage(runs_a, ten_fours, PackedInt32Array(), true);
	REQUIRE(!audit_10x4.is_empty());
	CHECK(bool(audit_10x4["valid_runs"]));
	CHECK(int(audit_10x4["forbidden_hits"]) == 0);
	CHECK(int(audit_10x4["feasible_pairs"]) == 720);
	CHECK(int(audit_10x4["covered_pairs"]) == 720);
	CHECK(double(audit_10x4["pair_ratio"]) == doctest::Approx(1.0));
	CHECK(int(audit_10x4["total_triples"]) == 7680);
	CHECK(double(audit_10x4["triple_ratio"]) < 1.0);

	// 4-role non-duplicate hero party (3 flex heroes across all 4 roles + 2 dual-role heroes = 20 forbidden pairs -> 76 feasible pairs).
	const PackedInt32Array party_choices = { 4, 4, 4, 4 };
	PackedInt32Array party_impossible;
	for (int hero = 0; hero < 3; hero++) {
		for (int a = 0; a < 4; a++) {
			for (int b = a + 1; b < 4; b++) {
				party_impossible.append_array({ a, hero, b, hero });
			}
		}
	}
	party_impossible.append_array({ 0, 3, 1, 3 });
	party_impossible.append_array({ 2, 3, 3, 3 });
	const TypedArray<PackedInt32Array> party_runs = MathdotStatistics::cover_pairs_deterministic(party_choices, party_impossible);
	const Dictionary party_audit = MathdotStatistics::audit_pair_coverage(party_runs, party_choices, party_impossible, true);
	CHECK(bool(party_audit["valid_runs"]));
	CHECK(int(party_audit["forbidden_hits"]) == 0);
	CHECK(int(party_audit["feasible_pairs"]) == 76);
	CHECK(int(party_audit["covered_pairs"]) == 76);
	CHECK(double(party_audit["pair_ratio"]) == doctest::Approx(1.0));

	// Multi-setting CSP dead-end trap + CSP-infeasible pair exclusion + unary exclusion.
	const PackedInt32Array trap_choices = { 2, 3, 2, 3, 2 };
	const PackedInt32Array trap_impossible = {
		0, 0, 3, 0,
		2, 1, 3, 0,
		0, 1, 3, 2,
		1, 2, 3, 1,
		1, 0, 3, 2,
		0, 1, 4, 0,
		1, 1, 4, 1,
	};
	const TypedArray<PackedInt32Array> trap_runs = MathdotStatistics::cover_pairs_deterministic(trap_choices, trap_impossible);
	const Dictionary trap_audit = MathdotStatistics::audit_pair_coverage(trap_runs, trap_choices, trap_impossible, true);
	CHECK(bool(trap_audit["valid_runs"]));
	CHECK(int(trap_audit["forbidden_hits"]) == 0);
	CHECK(int(trap_audit["covered_pairs"]) == int(trap_audit["feasible_pairs"]));
	CHECK(double(trap_audit["pair_ratio"]) == doctest::Approx(1.0));

	// Unary exclusion (s, c, s, c) works; same-setting distinct-choice (s, c1, s, c2) is rejected.
	const PackedInt32Array unary_choices = { 3, 2 };
	const PackedInt32Array unary_imp = { 0, 1, 0, 1 };
	const TypedArray<PackedInt32Array> unary_runs = MathdotStatistics::cover_pairs_deterministic(unary_choices, unary_imp);
	const Dictionary unary_audit = MathdotStatistics::audit_pair_coverage(unary_runs, unary_choices, unary_imp);
	CHECK(bool(unary_audit["valid_runs"]));
	CHECK(int(unary_audit["feasible_pairs"]) == 4);
	CHECK(int(unary_audit["covered_pairs"]) == 4);

	ERR_PRINT_OFF;
	CHECK(MathdotStatistics::cover_pairs_deterministic({ 3, 2 }, { 0, 0, 0, 1 }).is_empty());
	CHECK(MathdotStatistics::cover_pairs_deterministic({ 3, 2 }, { 0, 0, 1 }).is_empty());
	CHECK(MathdotStatistics::audit_pair_coverage(unary_runs, { 3, 2 }, { 0, 0, 0, 1 }).is_empty());
	ERR_PRINT_ON;
}

} // namespace TestMathdotTileSymmetryAndSprt
