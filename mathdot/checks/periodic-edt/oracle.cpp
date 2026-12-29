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
#include <cstring>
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

struct FeatureBuffers {
	std::vector<int32_t> sites;
	std::vector<int32_t> offset_x;
	std::vector<int32_t> offset_y;
	std::vector<int64_t> distance_squared;

	explicit FeatureBuffers(size_t n = 0) :
			sites(n), offset_x(n), offset_y(n), distance_squared(n) {}
};

static bool feature_less(int64_t dist_a, int32_t site_a, int32_t dy_a, int32_t dx_a,
		int64_t dist_b, int32_t site_b, int32_t dy_b, int32_t dx_b) {
	if (dist_a != dist_b) {
		return dist_a < dist_b;
	}
	if (site_a != site_b) {
		return site_a < site_b;
	}
	if (dy_a != dy_b) {
		return dy_a < dy_b;
	}
	return dx_a < dx_b;
}

static FeatureBuffers brute_features(const std::vector<uint8_t> &mask, int w, int h, bool wx, bool wy, int64_t weight_x, int64_t weight_y) {
	const size_t total = static_cast<size_t>(w) * static_cast<size_t>(h);
	FeatureBuffers out(total);
	std::vector<int32_t> active_sites;
	for (int i = 0; i < w * h; ++i) {
		if (mask[i]) {
			active_sites.push_back(i);
		}
	}
	if (active_sites.empty()) {
		std::fill(out.sites.begin(), out.sites.end(), -1);
		std::fill(out.offset_x.begin(), out.offset_x.end(), 0);
		std::fill(out.offset_y.begin(), out.offset_y.end(), 0);
		std::fill(out.distance_squared.begin(), out.distance_squared.end(), EMPTY);
		return out;
	}
	const int min_mx = wx ? -1 : 0;
	const int max_mx = wx ? 1 : 0;
	const int min_my = wy ? -1 : 0;
	const int max_my = wy ? 1 : 0;
	for (int y = 0; y < h; ++y) {
		for (int x = 0; x < w; ++x) {
			int64_t best_dist = -1;
			int32_t best_site = -1;
			int32_t best_dx = 0;
			int32_t best_dy = 0;
			for (int32_t site_id : active_sites) {
				const int sx = site_id % w;
				const int sy = site_id / w;
				for (int my = min_my; my <= max_my; ++my) {
					const int32_t dy = y - (sy + my * h);
					for (int mx = min_mx; mx <= max_mx; ++mx) {
						const int32_t dx = x - (sx + mx * w);
						const int64_t dist = weight_x * int64_t(dx) * dx + weight_y * int64_t(dy) * dy;
						if (best_site < 0 || feature_less(dist, site_id, dy, dx, best_dist, best_site, best_dy, best_dx)) {
							best_dist = dist;
							best_site = site_id;
							best_dx = dx;
							best_dy = dy;
						}
					}
				}
			}
			const size_t idx = static_cast<size_t>(y * w + x);
			out.sites[idx] = best_site;
			out.offset_x[idx] = best_dx;
			out.offset_y[idx] = best_dy;
			out.distance_squared[idx] = best_dist;
		}
	}
	return out;
}

static FeatureBuffers run_features(const std::vector<uint8_t> &mask, int w, int h, bool wx, bool wy, int64_t weight_x, int64_t weight_y, int poison_byte = 0x7F) {
	const size_t total = static_cast<size_t>(w) * static_cast<size_t>(h);
	FeatureBuffers out(total);
	if (total > 0) {
		std::memset(out.sites.data(), poison_byte, total * sizeof(int32_t));
		std::memset(out.offset_x.data(), poison_byte, total * sizeof(int32_t));
		std::memset(out.offset_y.data(), poison_byte, total * sizeof(int32_t));
		std::memset(out.distance_squared.data(), poison_byte, total * sizeof(int64_t));
	}
	transform_features(mask.data(), w, h, wx, wy, weight_x, weight_y, out.sites.data(), out.offset_x.data(), out.offset_y.data(), out.distance_squared.data());
	return out;
}

static bool validate_features(const std::vector<uint8_t> &mask, int w, int h, bool wx, bool wy, int64_t weight_x, int64_t weight_y, const FeatureBuffers &got, const FeatureBuffers &expected, int *r_bad_index = nullptr) {
	const size_t total = static_cast<size_t>(w) * static_cast<size_t>(h);
	if (got.sites.size() != total || got.offset_x.size() != total || got.offset_y.size() != total || got.distance_squared.size() != total) {
		return false;
	}
	bool any_site = false;
	for (uint8_t v : mask) {
		if (v) {
			any_site = true;
			break;
		}
	}
	for (int y = 0; y < h; ++y) {
		for (int x = 0; x < w; ++x) {
			const size_t idx = static_cast<size_t>(y * w + x);
			if (!any_site) {
				if (got.sites[idx] != -1 || got.offset_x[idx] != 0 || got.offset_y[idx] != 0 || got.distance_squared[idx] != EMPTY) {
					if (r_bad_index) {
						*r_bad_index = static_cast<int>(idx);
					}
					return false;
				}
				continue;
			}
			const int32_t site_id = got.sites[idx];
			if (site_id < 0 || site_id >= w * h || !mask[site_id]) {
				if (r_bad_index) {
					*r_bad_index = static_cast<int>(idx);
				}
				return false;
			}
			const int sx = site_id % w;
			const int sy = site_id / w;
			const int32_t dx = got.offset_x[idx];
			const int32_t dy = got.offset_y[idx];
			if (wx) {
				if (((x - dx) % w + w) % w != sx || dx < -(w / 2) || dx > (w - 1) / 2) {
					if (r_bad_index) {
						*r_bad_index = static_cast<int>(idx);
					}
					return false;
				}
			} else if (x - dx != sx) {
				if (r_bad_index) {
					*r_bad_index = static_cast<int>(idx);
				}
				return false;
			}
			if (wy) {
				if (((y - dy) % h + h) % h != sy || dy < -(h / 2) || dy > (h - 1) / 2) {
					if (r_bad_index) {
						*r_bad_index = static_cast<int>(idx);
					}
					return false;
				}
			} else if (y - dy != sy) {
				if (r_bad_index) {
					*r_bad_index = static_cast<int>(idx);
				}
				return false;
			}
			const int64_t metric = weight_x * int64_t(dx) * dx + weight_y * int64_t(dy) * dy;
			if (metric != got.distance_squared[idx] ||
					got.sites[idx] != expected.sites[idx] ||
					got.offset_x[idx] != expected.offset_x[idx] ||
					got.offset_y[idx] != expected.offset_y[idx] ||
					got.distance_squared[idx] != expected.distance_squared[idx]) {
				if (r_bad_index) {
					*r_bad_index = static_cast<int>(idx);
				}
				return false;
			}
		}
	}
	return true;
}

static void check_features(const char *what, const std::vector<uint8_t> &mask, int w, int h, int mode, int64_t weight_x, int64_t weight_y) {
	const bool wx = (mode & 1) != 0;
	const bool wy = (mode & 2) != 0;
	const FeatureBuffers got = run_features(mask, w, h, wx, wy, weight_x, weight_y);
	const FeatureBuffers expected = brute_features(mask, w, h, wx, wy, weight_x, weight_y);
	int bad_index = -1;
	if (!validate_features(mask, w, h, wx, wy, weight_x, weight_y, got, expected, &bad_index)) {
		if (bad_index >= 0) {
			const size_t i = static_cast<size_t>(bad_index);
			std::fprintf(stderr, "%s mismatch at %d: expected (site=%d, dx=%d, dy=%d, d2=%lld), got (site=%d, dx=%d, dy=%d, d2=%lld)\n",
					what, bad_index,
					expected.sites[i], expected.offset_x[i], expected.offset_y[i], static_cast<long long>(expected.distance_squared[i]),
					got.sites[i], got.offset_x[i], got.offset_y[i], static_cast<long long>(got.distance_squared[i]));
		}
		require(false, what, w, h, mode, bad_index);
	}
}

// Negative mutation self-checks stay active under -DNDEBUG and verify that the
// oracle validator rejects sentinel, canonical tie-break, antipodal sign and
// distance corruptions.
static int64_t check_negative_mutations() {
	int64_t mutations = 0;
	{
		const std::vector<uint8_t> empty(6, 0);
		const FeatureBuffers ref = brute_features(empty, 3, 2, true, true, 1, 1);
		const FeatureBuffers ok = run_features(empty, 3, 2, true, true, 1, 1);
		require(validate_features(empty, 3, 2, true, true, 1, 1, ok, ref), "empty baseline", 3, 2, 3);
		FeatureBuffers bad = ok;
		bad.sites[0] = 0;
		require(!validate_features(empty, 3, 2, true, true, 1, 1, bad, ref), "mutation empty site", 3, 2, 3);
		++mutations;
		bad = ok;
		bad.offset_x[2] = 1;
		require(!validate_features(empty, 3, 2, true, true, 1, 1, bad, ref), "mutation empty dx", 3, 2, 3);
		++mutations;
		bad = ok;
		bad.offset_y[4] = -1;
		require(!validate_features(empty, 3, 2, true, true, 1, 1, bad, ref), "mutation empty dy", 3, 2, 3);
		++mutations;
		bad = ok;
		bad.distance_squared[5] = 0;
		require(!validate_features(empty, 3, 2, true, true, 1, 1, bad, ref), "mutation empty dist", 3, 2, 3);
		++mutations;
	}
	{
		// Seam-inversion tie on 8x1 wrapped: sites 1 and 7 both lie at distance 1 from x = 0; site 1 must win.
		const std::vector<uint8_t> seam = { 0, 1, 0, 0, 0, 0, 0, 1 };
		const FeatureBuffers ref = brute_features(seam, 8, 1, true, false, 1, 1);
		const FeatureBuffers ok = run_features(seam, 8, 1, true, false, 1, 1);
		require(ok.sites[0] == 1 && ok.offset_x[0] == -1 && ok.sites[4] == 1 && ok.offset_x[4] == 3, "seam tie winner", 8, 1, 1);
		require(validate_features(seam, 8, 1, true, false, 1, 1, ok, ref), "seam tie baseline", 8, 1, 1);
		FeatureBuffers bad = ok;
		bad.sites[0] = 7;
		bad.offset_x[0] = 1; // Equal distance and valid marked site, but wrong canonical site-ID tie-break.
		require(!validate_features(seam, 8, 1, true, false, 1, 1, bad, ref), "mutation wrong tie site", 8, 1, 1);
		++mutations;
	}
	{
		// Even-period 8x8 antipodal self-tie: +4 has the same squared distance and site as -4, but must be rejected.
		std::vector<uint8_t> anti(64, 0);
		anti[0] = 1;
		const FeatureBuffers ref = brute_features(anti, 8, 8, true, true, 3, 7);
		const FeatureBuffers ok = run_features(anti, 8, 8, true, true, 3, 7);
		const size_t mid = 4 * 8 + 4;
		require(ok.offset_x[mid] == -4 && ok.offset_y[mid] == -4, "antipode sign", 8, 8, 3, static_cast<int>(mid));
		require(validate_features(anti, 8, 8, true, true, 3, 7, ok, ref), "antipode baseline", 8, 8, 3);
		FeatureBuffers bad = ok;
		bad.offset_x[mid] = 4;
		require(!validate_features(anti, 8, 8, true, true, 3, 7, bad, ref), "mutation antipode +dx", 8, 8, 3);
		++mutations;
		bad = ok;
		bad.offset_y[mid] = 4;
		require(!validate_features(anti, 8, 8, true, true, 3, 7, bad, ref), "mutation antipode +dy", 8, 8, 3);
		++mutations;
		bad = ok;
		bad.distance_squared[mid] += 1;
		require(!validate_features(anti, 8, 8, true, true, 3, 7, bad, ref), "mutation distance +1", 8, 8, 3);
		++mutations;
		bad = ok;
		bad.sites[mid] = 1; // Unmarked pixel.
		require(!validate_features(anti, 8, 8, true, true, 3, 7, bad, ref), "mutation unmarked site", 8, 8, 3);
		++mutations;
	}
	return mutations;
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
	int64_t feature_cases = 0, feature_pixels = 0;
	const int64_t mutations_checked = check_negative_mutations();
	auto test = [&](const std::vector<uint8_t> &mask, int w, int h) {
		for (int mode = 0; mode < 4; ++mode) {
			std::vector<int64_t> out(w * h);
			transform(mask.data(), w, h, mode & 1, mode & 2, out.data());
			const auto reference = brute(mask, w, h, mode & 1, mode & 2);
			check_values("binary distance", out, reference, w, h, mode);
			check_signed(mask, reference, w, h, mode);
			const FeatureBuffers feat_unit = run_features(mask, w, h, mode & 1, mode & 2, 1, 1);
			const FeatureBuffers ref_unit = brute_features(mask, w, h, mode & 1, mode & 2, 1, 1);
			int bad_idx = -1;
			require(validate_features(mask, w, h, mode & 1, mode & 2, 1, 1, feat_unit, ref_unit, &bad_idx), "unit feature transform", w, h, mode, bad_idx);
			check_values("feature unit distance parity", feat_unit.distance_squared, reference, w, h, mode);
			++cases;
			values += w * h;
			++feature_cases;
			feature_pixels += w * h;
		}
	};
	const int64_t weight_pairs[][2] = {
		{ 2, 5 },
		{ 7, 3 },
		{ MAX_CURVATURE, 1 },
		{ 1, MAX_CURVATURE }
	};
	for (int bits = 0; bits < 512; ++bits) {
		std::vector<uint8_t> mask(9);
		for (int i = 0; i < 9; ++i) {
			if (bits & (1 << i)) {
				mask[i] = 1 + rng() % 255;
			}
		}
		test(mask, 3, 3);
		for (int mode = 0; mode < 4; ++mode) {
			for (const auto &wp : weight_pairs) {
				check_features("3x3 anisotropic feature transform", mask, 3, 3, mode, wp[0], wp[1]);
				++feature_cases;
				feature_pixels += 9;
			}
		}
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
		const int64_t wx_step = (t & 1) ? (1 + int64_t(rng() % MAX_CURVATURE)) : (1 + int64_t(rng() % 23));
		const int64_t wy_step = (t & 1) ? (1 + int64_t(rng() % MAX_CURVATURE)) : (1 + int64_t(rng() % 23));
		for (int mode = 0; mode < 4; ++mode) {
			check_features("random anisotropic feature transform", mask, w, h, mode, wx_step, wy_step);
			++feature_cases;
			feature_pixels += w * h;
		}
	}
	// Even-period antipodal self-ties and circular seam-shift multi-site ties.
	for (auto even_shape : { std::pair<int, int>{ 2, 2 }, { 4, 4 }, { 6, 10 }, { 8, 8 }, { 12, 16 } }) {
		const int ew = even_shape.first;
		const int eh = even_shape.second;
		for (int sy = 0; sy < eh; sy += std::max(1, eh / 3)) {
			for (int sx = 0; sx < ew; sx += std::max(1, ew / 3)) {
				std::vector<uint8_t> single(ew * eh, 0);
				single[sy * ew + sx] = 255;
				for (int mode = 0; mode < 4; ++mode) {
					check_features("even-period antipodal self-tie", single, ew, eh, mode, 3, 5);
					++feature_cases;
					feature_pixels += ew * eh;
				}
				const FeatureBuffers wrapped = run_features(single, ew, eh, true, true, 3, 5);
				const int anti_x = (sx + ew / 2) % ew;
				const int anti_y = (sy + eh / 2) % eh;
				const size_t anti_idx = static_cast<size_t>(anti_y * ew + anti_x);
				require(wrapped.offset_x[anti_idx] == -(ew / 2) && wrapped.offset_y[anti_idx] == -(eh / 2), "antipodal -L/2 tie-break", ew, eh, 3, static_cast<int>(anti_idx));
			}
		}
	}
	for (int shift = 0; shift < 8; ++shift) {
		std::vector<uint8_t> row_pair(8, 0);
		row_pair[(1 + shift) % 8] = 1;
		row_pair[(7 + shift) % 8] = 1;
		for (int mode = 0; mode < 4; ++mode) {
			check_features("shifted 8x1 seam tie", row_pair, 8, 1, mode, 1, 1);
			check_features("shifted 1x8 seam tie", row_pair, 1, 8, mode, 1, 1);
			feature_cases += 2;
			feature_pixels += 16;
		}
	}
	// Co-circular 8-site (r^2 = 25), 16-site (r^2 = 65 across periodic seam), and co-elliptical (wx=4, wy=9) ties.
	{
		std::vector<uint8_t> circle25(13 * 13, 0);
		const int d25[][2] = { { 5, 0 }, { -5, 0 }, { 0, 5 }, { 0, -5 }, { 3, 4 }, { -3, 4 }, { 3, -4 }, { -3, -4 }, { 4, 3 }, { -4, 3 }, { 4, -3 }, { -4, -3 } };
		for (const auto &d : d25) {
			circle25[(6 + d[1]) * 13 + (6 + d[0])] = 1;
		}
		for (int mode = 0; mode < 4; ++mode) {
			check_features("12-site r^2=25 co-circular tie", circle25, 13, 13, mode, 1, 1);
			++feature_cases;
			feature_pixels += 13 * 13;
		}
		std::vector<uint8_t> circle65(20 * 20, 0);
		const int d65[][2] = {
			{ 1, 8 }, { -1, 8 }, { 1, -8 }, { -1, -8 },
			{ 8, 1 }, { -8, 1 }, { 8, -1 }, { -8, -1 },
			{ 4, 7 }, { -4, 7 }, { 4, -7 }, { -4, -7 },
			{ 7, 4 }, { -7, 4 }, { 7, -4 }, { -7, -4 }
		};
		for (const auto &d : d65) {
			const int sx = ((2 + d[0]) % 20 + 20) % 20;
			const int sy = ((3 + d[1]) % 20 + 20) % 20;
			circle65[sy * 20 + sx] = 1;
		}
		for (int mode = 0; mode < 4; ++mode) {
			check_features("16-site r^2=65 seam co-circular tie", circle65, 20, 20, mode, 1, 1);
			check_features("16-site anisotropic tie", circle65, 20, 20, mode, 4, 9);
			feature_cases += 2;
			feature_pixels += 2 * 20 * 20;
		}
		std::vector<uint8_t> ellipse36(16 * 16, 0);
		const int de[][2] = { { 3, 0 }, { -3, 0 }, { 0, 2 }, { 0, -2 } };
		for (const auto &d : de) {
			const int sx = ((1 + d[0]) % 16 + 16) % 16;
			const int sy = ((15 + d[1]) % 16 + 16) % 16;
			ellipse36[sy * 16 + sx] = 1;
		}
		for (int mode = 0; mode < 4; ++mode) {
			check_features("co-elliptical wx=4 wy=9 seam tie", ellipse36, 16, 16, mode, 4, 9);
			++feature_cases;
			feature_pixels += 16 * 16;
		}
	}
	// Very long thin dimensions and sparse points; all outputs compared with the direct reference.
	for (auto shape : { std::pair<int, int>{ 8192, 1 }, { 1, 8192 }, { 8192, 17 }, { 19, 8192 } }) {
		int w = shape.first, h = shape.second;
		std::vector<uint8_t> mask(w * h);
		for (int i = 0; i < 13; ++i) {
			mask[rng() % mask.size()] = 255;
		}
		test(mask, w, h);
		for (int mode = 0; mode < 4; ++mode) {
			check_features("max-axis anisotropic feature strip", mask, w, h, mode, MAX_CURVATURE, 3);
			check_features("max-axis anisotropic feature strip y", mask, w, h, mode, 3, MAX_CURVATURE);
			feature_cases += 2;
			feature_pixels += 2 * int64_t(w) * h;
		}
	}
	// Single-site 8192x1 and 1x8192 antipodal strips at MAX_CURVATURE.
	{
		std::vector<uint8_t> single_strip(MAX_AXIS, 0);
		single_strip[0] = 1;
		for (int mode = 0; mode < 4; ++mode) {
			check_features("8192x1 single-site antipode", single_strip, MAX_AXIS, 1, mode, MAX_CURVATURE, 1);
			check_features("1x8192 single-site antipode", single_strip, 1, MAX_AXIS, mode, 1, MAX_CURVATURE);
			feature_cases += 2;
			feature_pixels += 2 * MAX_AXIS;
		}
	}
	// Poisoned uninitialized output buffers (0x7F7F7F7F and 0x55555555) on mixed empty/seeded row grids.
	{
		const std::vector<std::pair<std::pair<int, int>, std::vector<uint8_t>>> mixed_grids = {
			// Row 0 empty, row 1 seeded, row 2 empty.
			{ { 4, 3 }, { 0, 0, 0, 0, 0, 1, 0, 1, 0, 0, 0, 0 } },
			// Alternating empty and seam-seeded rows.
			{ { 6, 5 }, {
				0, 0, 0, 0, 0, 0,
				1, 0, 0, 0, 0, 0,
				0, 0, 0, 0, 0, 0,
				0, 0, 0, 0, 0, 1,
				0, 0, 0, 0, 0, 0
			} },
			// First row seeded, remaining rows empty.
			{ { 5, 4 }, {
				0, 0, 1, 0, 0,
				0, 0, 0, 0, 0,
				0, 0, 0, 0, 0,
				0, 0, 0, 0, 0
			} },
			// Leading rows empty, last row seeded.
			{ { 5, 4 }, {
				0, 0, 0, 0, 0,
				0, 0, 0, 0, 0,
				0, 0, 0, 0, 0,
				0, 0, 1, 0, 0
			} },
			// Completely empty multi-row grid.
			{ { 4, 3 }, std::vector<uint8_t>(12, 0) }
		};
		const int poisons[] = { 0x7F, 0x55 };
		const int64_t poison_weights[][2] = { { 1, 1 }, { 3, 7 } };
		for (const auto &grid : mixed_grids) {
			const int gw = grid.first.first;
			const int gh = grid.first.second;
			for (int mode = 0; mode < 4; ++mode) {
				const bool wx_flag = (mode & 1) != 0;
				const bool wy_flag = (mode & 2) != 0;
				for (const auto &pw : poison_weights) {
					const FeatureBuffers expected = brute_features(grid.second, gw, gh, wx_flag, wy_flag, pw[0], pw[1]);
					for (int pb : poisons) {
						const FeatureBuffers got = run_features(grid.second, gw, gh, wx_flag, wy_flag, pw[0], pw[1], pb);
						int bad_idx = -1;
						require(validate_features(grid.second, gw, gh, wx_flag, wy_flag, pw[0], pw[1], got, expected, &bad_idx),
								"poisoned mixed-empty-row feature transform", gw, gh, mode, bad_idx);
						++feature_cases;
						feature_pixels += gw * gh;
					}
				}
			}
		}
	}
	check_crossing(false);
	check_crossing(true);
	require(valid_dimensions(8192, 512, 4194304), "max area", 8192, 512, 0);
	require(!valid_dimensions(INT64_MAX, INT64_MAX, 1), "oversized dimensions", 0, 0, 0);
	require(!valid_dimensions(8192, 513, 4202496), "oversized area", 8192, 513, 0);
	require(!valid_dimensions(4, 4, 15), "size mismatch", 4, 4, 0);
	require(!valid_dimensions(4294967304LL, 1, 8), "width truncation", 8, 1, 0);
	require(valid_step_weights(1, 1), "unit step weights", 1, 1, 0);
	require(valid_step_weights(MAX_CURVATURE, MAX_CURVATURE), "max step weights", 1, 1, 0);
	require(!valid_step_weights(0, 1), "zero step weight x", 1, 1, 0);
	require(!valid_step_weights(1, 0), "zero step weight y", 1, 1, 0);
	require(!valid_step_weights(-1, 1), "negative step weight", 1, 1, 0);
	require(!valid_step_weights(MAX_CURVATURE + 1, 1), "oversized step weight x", 1, 1, 0);
	require(!valid_step_weights(1, MAX_CURVATURE + 1), "oversized step weight y", 1, 1, 0);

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

	std::printf("Verified %lld masks/wraps, %lld binary distances, %lld signed values, %lld feature cases (%lld pixels / %lld output entries), %lld negative mutations and 8192 crossing values.\n",
			static_cast<long long>(cases),
			static_cast<long long>(values),
			static_cast<long long>(2 * values),
			static_cast<long long>(feature_cases),
			static_cast<long long>(feature_pixels),
			static_cast<long long>(4 * feature_pixels),
			static_cast<long long>(mutations_checked));
}
