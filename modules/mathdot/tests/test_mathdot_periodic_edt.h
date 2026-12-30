/**************************************************************************/
/*  test_mathdot_periodic_edt.h                                          */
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
#include "../mathdot_periodic_edt.h"
#include "tests/test_macros.h"

namespace TestMathdotPeriodicEDT {

static PackedInt64Array oracle(const PackedByteArray &p_mask, int p_width, int p_height, bool p_wrap_x, bool p_wrap_y) {
	PackedInt64Array out;
	out.resize(p_mask.size());
	for (int y = 0; y < p_height; ++y) {
		for (int x = 0; x < p_width; ++x) {
			int64_t best = -1;
			for (int j = 0; j < p_mask.size(); ++j) {
				if (!p_mask[j]) {
					continue;
				}
				int64_t dx = Math::abs(x - j % p_width);
				int64_t dy = Math::abs(y - j / p_width);
				if (p_wrap_x) {
					dx = MIN(dx, p_width - dx);
				}
				if (p_wrap_y) {
					dy = MIN(dy, p_height - dy);
				}
				const int64_t d = dx * dx + dy * dy;
				best = best < 0 ? d : MIN(best, d);
			}
			out.set(y * p_width + x, best);
		}
	}
	return out;
}

TEST_CASE("[Mathdot][Texture][PeriodicEDT] Exhaustive exact planar and periodic squared distances") {
	PackedByteArray mask;
	mask.resize(9);
	for (int bits = 0; bits < 512; ++bits) {
		for (int i = 0; i < 9; ++i) {
			mask.set(i, bits & (1 << i) ? uint8_t(37 + i) : 0);
		}
		for (int mode = 0; mode < 4; ++mode) {
			CHECK(MathdotTexture::distance_squared(mask, 3, 3, mode & 1, mode & 2) == oracle(mask, 3, 3, mode & 1, mode & 2));
		}
	}
}

TEST_CASE("[Mathdot][Texture][PeriodicEDT] Validation, degenerate rasters and bounded seam arithmetic") {
	CHECK(MathdotTexture::distance_squared({ 0 }, 1, 1)[0] == -1);
	CHECK(MathdotTexture::distance_squared({ 255 }, 1, 1, true, true)[0] == 0);
	const PackedByteArray stripe{ 1, 0, 0, 0, 0, 0, 0, 0 };
	CHECK(MathdotTexture::distance_squared(stripe, 8, 1)[7] == 49);
	CHECK(MathdotTexture::distance_squared(stripe, 8, 1, true, false)[7] == 1);
	CHECK(MathdotTexture::distance_squared(stripe, 1, 8, false, true)[7] == 1);
	CHECK(MathdotTexture::distance_squared(stripe, 1, 8, true, false)[7] == 49);
	PackedByteArray wide;
	wide.resize(8192);
	wide.fill(0);
	wide.set(0, 1);
	const PackedInt64Array planar = MathdotTexture::distance_squared(wide, 8192, 1);
	const PackedInt64Array wrap = MathdotTexture::distance_squared(wide, 8192, 1, true, false);
	REQUIRE(planar.size() == 8192);
	REQUIRE(wrap.size() == 8192);
	for (int i = 0; i < 8192; ++i) {
		const int64_t near_value = MIN(i, 8192 - i);
		CHECK(planar[i] == int64_t(i) * i);
		CHECK(wrap[i] == near_value * near_value);
	}
	ERR_PRINT_OFF;
	CHECK(MathdotTexture::distance_squared(stripe, 0, 1).is_empty());
	CHECK(MathdotTexture::distance_squared(stripe, -8, 1).is_empty());
	CHECK(MathdotTexture::distance_squared(stripe, 2, 2).is_empty());
	CHECK(MathdotTexture::distance_squared(stripe, INT64_MAX, INT64_MAX).is_empty());
	CHECK(MathdotTexture::distance_squared(stripe, 8193, 1).is_empty());
	CHECK(MathdotTexture::distance_squared(stripe, 8192, 8192).is_empty());
	ERR_PRINT_ON;
}

struct FeatureOracle {
	PackedInt32Array sites;
	PackedInt32Array offset_x;
	PackedInt32Array offset_y;
	PackedInt64Array distance_squared;
};

static bool feature_better(int64_t p_dist_a, int32_t p_site_a, int32_t p_dy_a, int32_t p_dx_a,
		int64_t p_dist_b, int32_t p_site_b, int32_t p_dy_b, int32_t p_dx_b) {
	if (p_dist_a != p_dist_b) {
		return p_dist_a < p_dist_b;
	}
	if (p_site_a != p_site_b) {
		return p_site_a < p_site_b;
	}
	if (p_dy_a != p_dy_b) {
		return p_dy_a < p_dy_b;
	}
	return p_dx_a < p_dx_b;
}

static FeatureOracle feature_oracle(const PackedByteArray &p_mask, int p_width, int p_height, bool p_wrap_x, bool p_wrap_y, int64_t p_weight_x = 1, int64_t p_weight_y = 1) {
	FeatureOracle out;
	const int total = p_width * p_height;
	out.sites.resize(total);
	out.offset_x.resize(total);
	out.offset_y.resize(total);
	out.distance_squared.resize(total);
	bool any_site = false;
	for (int i = 0; i < total; ++i) {
		if (p_mask[i]) {
			any_site = true;
			break;
		}
	}
	if (!any_site) {
		out.sites.fill(-1);
		out.offset_x.fill(0);
		out.offset_y.fill(0);
		out.distance_squared.fill(-1);
		return out;
	}
	const int min_mx = p_wrap_x ? -1 : 0;
	const int max_mx = p_wrap_x ? 1 : 0;
	const int min_my = p_wrap_y ? -1 : 0;
	const int max_my = p_wrap_y ? 1 : 0;
	for (int y = 0; y < p_height; ++y) {
		for (int x = 0; x < p_width; ++x) {
			int64_t best_dist = -1;
			int32_t best_site = -1;
			int32_t best_dx = 0;
			int32_t best_dy = 0;
			for (int sy = 0; sy < p_height; ++sy) {
				for (int sx = 0; sx < p_width; ++sx) {
					const int32_t site_id = sy * p_width + sx;
					if (!p_mask[site_id]) {
						continue;
					}
					for (int my = min_my; my <= max_my; ++my) {
						const int32_t dy = y - (sy + my * p_height);
						for (int mx = min_mx; mx <= max_mx; ++mx) {
							const int32_t dx = x - (sx + mx * p_width);
							const int64_t dist = p_weight_x * int64_t(dx) * dx + p_weight_y * int64_t(dy) * dy;
							if (best_site < 0 || feature_better(dist, site_id, dy, dx, best_dist, best_site, best_dy, best_dx)) {
								best_dist = dist;
								best_site = site_id;
								best_dx = dx;
								best_dy = dy;
							}
						}
					}
				}
			}
			const int idx = y * p_width + x;
			out.sites.set(idx, best_site);
			out.offset_x.set(idx, best_dx);
			out.offset_y.set(idx, best_dy);
			out.distance_squared.set(idx, best_dist);
		}
	}
	return out;
}

static void check_nearest_site(const PackedByteArray &p_mask, int p_width, int p_height, bool p_wrap_x, bool p_wrap_y, int64_t p_weight_x = 1, int64_t p_weight_y = 1) {
	const Dictionary got = MathdotTexture::nearest_site(p_mask, p_width, p_height, p_wrap_x, p_wrap_y, p_weight_x, p_weight_y);
	const FeatureOracle expected = feature_oracle(p_mask, p_width, p_height, p_wrap_x, p_wrap_y, p_weight_x, p_weight_y);
	REQUIRE(got.size() == 4);
	const PackedInt32Array sites = got["sites"];
	const PackedInt32Array offset_x = got["offset_x"];
	const PackedInt32Array offset_y = got["offset_y"];
	const PackedInt64Array dist_sq = got["distance_squared"];
	CHECK(sites == expected.sites);
	CHECK(offset_x == expected.offset_x);
	CHECK(offset_y == expected.offset_y);
	CHECK(dist_sq == expected.distance_squared);
}

TEST_CASE("[Mathdot][Texture][PeriodicEDT] Exhaustive exact planar and periodic nearest-site features") {
	const int64_t weights[][2] = { { 1, 1 }, { 2, 5 }, { 7, 3 }, { 1000000000LL, 1 } };
	PackedByteArray mask;
	mask.resize(9);
	for (int bits = 0; bits < 512; ++bits) {
		for (int i = 0; i < 9; ++i) {
			mask.set(i, bits & (1 << i) ? uint8_t(19 + i) : 0);
		}
		for (int mode = 0; mode < 4; ++mode) {
			const bool wx = mode & 1;
			const bool wy = mode & 2;
			for (const auto &w : weights) {
				check_nearest_site(mask, 3, 3, wx, wy, w[0], w[1]);
			}
		}
	}
}

TEST_CASE("[Mathdot][Texture][PeriodicEDT] Canonical Voronoi tie-breaking, antipodes, co-circular rings and 8192 strips") {
	// Empty masks emit -1 for sites and distance_squared, and 0 for both offsets.
	check_nearest_site({ 0 }, 1, 1, false, false);
	check_nearest_site({ 0, 0, 0, 0, 0, 0 }, 3, 2, true, true, 4, 9);

	// Seam-inversion tie on length-8 wrapped line: sites 1 and 7 tie at x = 0 and x = 4, and site 1 < 7 must win both.
	const PackedByteArray seam_tie{ 0, 1, 0, 0, 0, 0, 0, 1 };
	const Dictionary seam_got = MathdotTexture::nearest_site(seam_tie, 8, 1, true, false);
	const PackedInt32Array seam_sites = seam_got["sites"];
	const PackedInt32Array seam_dx = seam_got["offset_x"];
	REQUIRE(seam_sites.size() == 8);
	CHECK(seam_sites[0] == 1);
	CHECK(seam_dx[0] == -1);
	CHECK(seam_sites[4] == 1);
	CHECK(seam_dx[4] == 3);
	check_nearest_site(seam_tie, 8, 1, true, false);

	// Even-period antipodal self-tie resolves deterministically to -width/2 and -height/2.
	PackedByteArray antipode;
	antipode.resize(64);
	antipode.fill(0);
	antipode.set(5 * 8 + 3, 255);
	const Dictionary anti_got = MathdotTexture::nearest_site(antipode, 8, 8, true, true, 3, 5);
	const PackedInt32Array anti_dx = anti_got["offset_x"];
	const PackedInt32Array anti_dy = anti_got["offset_y"];
	const int anti_idx = ((5 + 4) % 8) * 8 + ((3 + 4) % 8);
	CHECK(anti_dx[anti_idx] == -4);
	CHECK(anti_dy[anti_idx] == -4);
	check_nearest_site(antipode, 8, 8, true, true, 3, 5);

	// Co-circular 16-site ring (1^2 + 8^2 == 4^2 + 7^2 == 65) shifted across the periodic seam.
	PackedByteArray ring;
	ring.resize(20 * 20);
	ring.fill(0);
	const int cx = 2;
	const int cy = 3;
	const int ring_offsets[][2] = {
		{ 1, 8 }, { -1, 8 }, { 1, -8 }, { -1, -8 },
		{ 8, 1 }, { -8, 1 }, { 8, -1 }, { -8, -1 },
		{ 4, 7 }, { -4, 7 }, { 4, -7 }, { -4, -7 },
		{ 7, 4 }, { -7, 4 }, { 7, -4 }, { -7, -4 }
	};
	for (const auto & d : ring_offsets) {
		const int sx = ((cx + d[0]) % 20 + 20) % 20;
		const int sy = ((cy + d[1]) % 20 + 20) % 20;
		ring.set(sy * 20 + sx, 1);
	}
	for (int mode = 0; mode < 4; ++mode) {
		check_nearest_site(ring, 20, 20, mode & 1, mode & 2, 1, 1);
		check_nearest_site(ring, 20, 20, mode & 1, mode & 2, 4, 9);
	}

	// Full 8192x1 and 1x8192 strips with extreme step weights.
	PackedByteArray strip;
	strip.resize(8192);
	strip.fill(0);
	strip.set(0, 1);
	const int64_t big_w = 1000000000LL;
	const Dictionary wide_wrap = MathdotTexture::nearest_site(strip, 8192, 1, true, false, big_w, 1);
	const Dictionary tall_wrap = MathdotTexture::nearest_site(strip, 1, 8192, false, true, 1, big_w);
	const PackedInt32Array wide_sites = wide_wrap["sites"];
	const PackedInt32Array wide_dx = wide_wrap["offset_x"];
	const PackedInt32Array wide_dy = wide_wrap["offset_y"];
	const PackedInt64Array wide_d2 = wide_wrap["distance_squared"];
	const PackedInt32Array tall_sites = tall_wrap["sites"];
	const PackedInt32Array tall_dx = tall_wrap["offset_x"];
	const PackedInt32Array tall_dy = tall_wrap["offset_y"];
	const PackedInt64Array tall_d2 = tall_wrap["distance_squared"];
	REQUIRE(wide_sites.size() == 8192);
	REQUIRE(tall_sites.size() == 8192);
	for (int i = 0; i < 8192; ++i) {
		const int32_t expected_step = i < 4096 ? i : i - 8192;
		const int64_t expected_d2 = big_w * int64_t(expected_step) * expected_step;
		CHECK(wide_sites[i] == 0);
		CHECK(wide_dx[i] == expected_step);
		CHECK(wide_dy[i] == 0);
		CHECK(wide_d2[i] == expected_d2);
		CHECK(tall_sites[i] == 0);
		CHECK(tall_dx[i] == 0);
		CHECK(tall_dy[i] == expected_step);
		CHECK(tall_d2[i] == expected_d2);
	}

	ERR_PRINT_OFF;
	CHECK(MathdotTexture::nearest_site(seam_tie, 0, 1).is_empty());
	CHECK(MathdotTexture::nearest_site(seam_tie, 2, 2).is_empty());
	CHECK(MathdotTexture::nearest_site(seam_tie, 8193, 1).is_empty());
	CHECK(MathdotTexture::nearest_site(seam_tie, 8192, 8192).is_empty());
	CHECK(MathdotTexture::nearest_site(seam_tie, 8, 1, false, false, 0, 1).is_empty());
	CHECK(MathdotTexture::nearest_site(seam_tie, 8, 1, false, false, 1, -1).is_empty());
	CHECK(MathdotTexture::nearest_site(seam_tie, 8, 1, false, false, 1000000001LL, 1).is_empty());
	CHECK(MathdotTexture::nearest_site(seam_tie, 8, 1, false, false, 1, INT64_MAX).is_empty());
	ERR_PRINT_ON;

	// Poisoned uninitialized output buffers across mixed empty and seeded rows.
	auto check_poisoned = [](const PackedByteArray &p_mask, int p_w, int p_h, int32_t p_poison32, int64_t p_poison64, int64_t p_wx, int64_t p_wy) {
		const int total = p_w * p_h;
		for (int mode = 0; mode < 4; ++mode) {
			const bool wrap_x = (mode & 1) != 0;
			const bool wrap_y = (mode & 2) != 0;
			PackedInt32Array sites;
			PackedInt32Array offset_x;
			PackedInt32Array offset_y;
			PackedInt64Array dist_sq;
			REQUIRE(sites.resize(total) == OK);
			REQUIRE(offset_x.resize(total) == OK);
			REQUIRE(offset_y.resize(total) == OK);
			REQUIRE(dist_sq.resize(total) == OK);
			sites.fill(p_poison32);
			offset_x.fill(p_poison32);
			offset_y.fill(p_poison32);
			dist_sq.fill(p_poison64);
			MathdotPeriodicEDT::transform_features(p_mask.ptr(), p_w, p_h, wrap_x, wrap_y, p_wx, p_wy, sites.ptrw(), offset_x.ptrw(), offset_y.ptrw(), dist_sq.ptrw());
			const FeatureOracle expected = feature_oracle(p_mask, p_w, p_h, wrap_x, wrap_y, p_wx, p_wy);
			CHECK(sites == expected.sites);
			CHECK(offset_x == expected.offset_x);
			CHECK(offset_y == expected.offset_y);
			CHECK(dist_sq == expected.distance_squared);
		}
	};
	const int32_t poisons32[] = { int32_t(0x7F7F7F7F), int32_t(0x55555555) };
	const int64_t poisons64[] = { int64_t(0x7F7F7F7F7F7F7F7FLL), int64_t(0x5555555555555555LL) };
	// Row 0 empty, row 1 seeded, row 2 empty.
	const PackedByteArray mixed_4x3{
		0, 0, 0, 0,
		0, 1, 0, 1,
		0, 0, 0, 0
	};
	// Alternating empty and seam-seeded rows.
	const PackedByteArray alternating_6x5{
		0, 0, 0, 0, 0, 0,
		1, 0, 0, 0, 0, 0,
		0, 0, 0, 0, 0, 0,
		0, 0, 0, 0, 0, 1,
		0, 0, 0, 0, 0, 0
	};
	const PackedByteArray empty_4x3{
		0, 0, 0, 0,
		0, 0, 0, 0,
		0, 0, 0, 0
	};
	for (int p = 0; p < 2; ++p) {
		check_poisoned(mixed_4x3, 4, 3, poisons32[p], poisons64[p], 1, 1);
		check_poisoned(mixed_4x3, 4, 3, poisons32[p], poisons64[p], 3, 7);
		check_poisoned(alternating_6x5, 6, 5, poisons32[p], poisons64[p], 1, 1);
		check_poisoned(alternating_6x5, 6, 5, poisons32[p], poisons64[p], 4, 9);
		check_poisoned(empty_4x3, 4, 3, poisons32[p], poisons64[p], 2, 5);
	}
}

} // namespace TestMathdotPeriodicEDT
