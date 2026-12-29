/**************************************************************************/
/*  oracle_and_bench.cpp                                                  */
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

// Standalone C++17 verification, benchmark, and live negative-mutation harness
// for the spatial AoI, kinematic/cadence anti-cheat, and dual-trajectory
// space-time causal light-cone partial rollback witness (`authority_rollback.h`).
//
// Intentionally omits <cassert> so every positive invariant and all 10 live
// negative mutation controls remain active under -O2 -DNDEBUG.

#include "authority_rollback.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <sstream>
#include <string>
#include <utility>
#include <vector>

namespace {

using namespace mathdot_authority;

struct TestHarness {
	int64_t assertions = 0;
	int64_t failures = 0;

	void check(bool p_cond, const std::string &p_label) {
		++assertions;
		if (!p_cond) {
			++failures;
			std::cerr << "[FAIL] " << p_label << "\n";
		}
	}
};

struct DeterministicRng {
	uint64_t state = 0x6A09E667F3BCC908ULL;

	explicit DeterministicRng(uint64_t p_seed = 0x6A09E667F3BCC908ULL) : state(p_seed) {}

	uint64_t next_u64() {
		state += 0x9E3779B97F4A7C15ULL;
		return splitmix64(state);
	}

	uint32_t next_u32() {
		return static_cast<uint32_t>(next_u64() >> 32U);
	}

	double next_unit() {
		return static_cast<double>(next_u64() >> 11U) * (1.0 / 9007199254740992.0);
	}

	double next_range(double p_lo, double p_hi) {
		return p_lo + (p_hi - p_lo) * next_unit();
	}

	int next_int(int p_lo, int p_hi) {
		if (p_hi <= p_lo) {
			return p_lo;
		}
		const uint64_t span = static_cast<uint64_t>(p_hi - p_lo + 1);
		return p_lo + static_cast<int>(next_u64() % span);
	}

	Vec3 next_unit_vec3() {
		const double z = next_range(-1.0, 1.0);
		const double phi = next_range(0.0, 2.0 * kPi);
		const double r = std::sqrt(std::max(0.0, 1.0 - z * z));
		return Vec3(r * std::cos(phi), r * std::sin(phi), z);
	}
};

std::string fmt_fix(double p_val, int p_prec = 4) {
	std::ostringstream oss;
	oss << std::fixed << std::setprecision(p_prec) << p_val;
	return oss.str();
}

std::string fmt_sci(double p_val, int p_prec = 4) {
	std::ostringstream oss;
	oss << std::scientific << std::setprecision(p_prec) << p_val;
	return oss.str();
}

//==============================================================================
// Suite 1 — Morton Z-Order Spatial AoI, Schmitt Hysteresis & RTT Fog-of-War
//==============================================================================

struct Suite1Summary {
	int morton_2d_bijection_trials = 0;
	int morton_2d_bijection_exact = 0;
	int morton_3d_bijection_trials = 0;
	int morton_3d_bijection_exact = 0;
	int morton_u32_overflow_trap_collisions = 0;

	int quadtree_entities = 0;
	int quadtree_queries = 0;
	int quadtree_exact_recall_queries = 0;
	double quadtree_recall_pct = 0.0;
	double single_prefix_seam_trap_recall_pct = 0.0;
	double quadtree_bruteforce_check_reduction_ratio = 0.0;

	int64_t schmitt_transitions = 0;
	int64_t single_threshold_transitions = 0;
	double schmitt_chatter_suppression_ratio = 0.0;
	int64_t schmitt_keyframe_bytes = 0;
	int64_t single_threshold_keyframe_bytes = 0;
	int64_t schmitt_wire_bytes = 0;
	int64_t single_threshold_wire_bytes = 0;
	int rear_ambush_entities = 0;
	int rear_ambush_detected_with_acoustic = 0;
	int rear_ambush_detected_without_acoustic_trap = 0;

	int analytic_vs_ray_oracle_scenes = 0;
	int analytic_vs_ray_oracle_matches = 0;
	int corner_emergence_trials = 0;
	int minkowski_horizon_pop_in_events = 0;
	int center_ray_zero_horizon_pop_in_events = 0;
	int body_only_zero_rtt_pop_in_events = 0;
	int deep_occluded_trials = 0;
	int minkowski_horizon_wallhack_leaks = 0;
	int unoccluded_radius_only_wallhack_leaks = 0;
};

Suite1Summary run_suite1(TestHarness &r_h) {
	Suite1Summary s;

	// 1A(i). 64-bit 2D & 63-bit 3D Morton encoding/decoding bijection & basis checks.
	{
		for (uint32_t b = 0U; b < 32U; ++b) {
			const uint32_t vx = (1U << b);
			const uint64_t cx = MortonCodec::encode_2d(vx, 0U);
			const uint64_t cy = MortonCodec::encode_2d(0U, vx);
			uint32_t dx0 = 0U, dy0 = 0U, dx1 = 0U, dy1 = 0U;
			MortonCodec::decode_2d(cx, dx0, dy0);
			MortonCodec::decode_2d(cy, dx1, dy1);
			r_h.check(cx == (1ULL << (2U * b)) && dx0 == vx && dy0 == 0U,
					"Suite1A: 2D Morton X basis bit " + std::to_string(b));
			r_h.check(cy == (1ULL << (2U * b + 1U)) && dx1 == 0U && dy1 == vx,
					"Suite1A: 2D Morton Y basis bit " + std::to_string(b));
		}

		for (uint32_t b = 0U; b < 21U; ++b) {
			const uint32_t v = (1U << b);
			const uint64_t cx = MortonCodec::encode_3d(v, 0U, 0U);
			const uint64_t cy = MortonCodec::encode_3d(0U, v, 0U);
			const uint64_t cz = MortonCodec::encode_3d(0U, 0U, v);
			uint32_t rx = 0U, ry = 0U, rz = 0U;
			MortonCodec::decode_3d(cx ^ cy ^ cz, rx, ry, rz);
			r_h.check(cx == (1ULL << (3U * b)) &&
							cy == (1ULL << (3U * b + 1U)) &&
							cz == (1ULL << (3U * b + 2U)) &&
							rx == v && ry == v && rz == v,
					"Suite1A: 3D Morton XYZ basis bit " + std::to_string(b));
		}

		DeterministicRng rng(0x1111222233334444ULL);
		s.morton_2d_bijection_trials = 2048;
		for (int i = 0; i < s.morton_2d_bijection_trials; ++i) {
			const uint32_t x = (i == 0) ? 0U : ((i == 1) ? 0xFFFFFFFFU : rng.next_u32());
			const uint32_t y = (i == 0) ? 0U : ((i == 1) ? 0xFFFFFFFFU : rng.next_u32());
			const uint64_t code = MortonCodec::encode_2d(x, y);
			const uint64_t ref = MortonCodec::encode_2d_ref(x, y);
			uint32_t dx = 0U, dy = 0U;
			MortonCodec::decode_2d(code, dx, dy);
			if (code == ref && dx == x && dy == y) {
				++s.morton_2d_bijection_exact;
			}
			// 32-bit dilation overflow corrupts upper 16-bit coordinate bits and aliases
			// e.g. (1 << 16, 0) onto (1 << 8, 0).
			if (MortonCodec::encode_2d_u32_overflow_trap(x, y) != code) {
				++s.morton_u32_overflow_trap_collisions;
			}
		}
		r_h.check(MortonCodec::encode_2d_u32_overflow_trap(1U << 16U, 0U) ==
						MortonCodec::encode_2d_u32_overflow_trap(1U << 8U, 0U),
				"Suite1A: 32-bit Morton overflow trap aliases (2^16, 0) onto (2^8, 0)");
		r_h.check(s.morton_2d_bijection_exact == s.morton_2d_bijection_trials,
				"Suite1A: 2D 64-bit Morton matches bit-reference and round-trips 2048/2048");

		s.morton_3d_bijection_trials = 2048;
		for (int i = 0; i < s.morton_3d_bijection_trials; ++i) {
			const uint32_t x = (i == 0) ? 0U : ((i == 1) ? 0x1FFFFFU : (rng.next_u32() & 0x1FFFFFU));
			const uint32_t y = (i == 0) ? 0U : ((i == 1) ? 0x1FFFFFU : (rng.next_u32() & 0x1FFFFFU));
			const uint32_t z = (i == 0) ? 0U : ((i == 1) ? 0x1FFFFFU : (rng.next_u32() & 0x1FFFFFU));
			const uint64_t code = MortonCodec::encode_3d(x, y, z);
			const uint64_t ref = MortonCodec::encode_3d_ref(x, y, z);
			uint32_t dx = 0U, dy = 0U, dz = 0U;
			MortonCodec::decode_3d(code, dx, dy, dz);
			if (code == ref && dx == x && dy == y && dz == z) {
				++s.morton_3d_bijection_exact;
			}
		}
		r_h.check(s.morton_3d_bijection_exact == s.morton_3d_bijection_trials,
				"Suite1A: 3D 63-bit Morton matches bit-reference and round-trips 2048/2048");
	}

	// 1A(ii). Path-compressed Morton quadtree AABB-circle range query vs O(N) brute-force.
	{
		DeterministicRng rng(0x2222333344445555ULL);
		constexpr int kNumEntities = 4096;
		constexpr int kNumQueries = 500;
		s.quadtree_entities = kNumEntities;
		s.quadtree_queries = kNumQueries;

		std::vector<MortonSpatialIndex2D::EntityPoint> pts;
		pts.reserve(kNumEntities);
		// Half uniform across [0, 1024]^2, half clustered around 16 hot-spots.
		std::array<Vec2, 16> hubs{};
		for (size_t h = 0U; h < 16U; ++h) {
			hubs[h] = Vec2(rng.next_range(80.0, 944.0), rng.next_range(80.0, 944.0));
		}
		for (int i = 0; i < kNumEntities; ++i) {
			Vec2 p;
			if ((i & 1) == 0) {
				p = Vec2(rng.next_range(0.0, 1024.0), rng.next_range(0.0, 1024.0));
			} else {
				const Vec2 &hub = hubs[static_cast<size_t>(i) % 16U];
				p = Vec2(
						clamp_scalar(hub.x + rng.next_range(-45.0, 45.0), 0.0, 1024.0),
						clamp_scalar(hub.y + rng.next_range(-45.0, 45.0), 0.0, 1024.0));
			}
			pts.push_back({ static_cast<uint32_t>(i), p });
		}

		MortonSpatialIndex2D index;
		index.build(pts, Vec2(0.0, 0.0), Vec2(1024.0, 1024.0), 16U);

		int64_t total_truth_hits = 0;
		int64_t total_quadtree_hits = 0;
		int64_t total_trap_hits = 0;
		int64_t total_leaf_dist_checks = 0;

		std::vector<uint32_t> qt_ids;
		std::vector<uint32_t> bf_ids;
		std::vector<uint32_t> trap_ids;
		for (int q = 0; q < kNumQueries; ++q) {
			// Include deliberate Z-order midpoint seam queries at x=512 or y=512.
			Vec2 center;
			if (q < 50) {
				center = Vec2(512.0 + rng.next_range(-5.0, 5.0), 512.0 + rng.next_range(-5.0, 5.0));
			} else {
				center = Vec2(rng.next_range(0.0, 1024.0), rng.next_range(0.0, 1024.0));
			}
			const double radius = rng.next_range(25.0, 140.0);

			MortonSpatialIndex2D::QueryStats stats;
			index.query_circle(center, radius, qt_ids, &stats);
			MortonSpatialIndex2D::query_circle_bruteforce(pts, center, radius, bf_ids);
			index.query_circle_single_prefix_seam_trap(center, radius, 3, trap_ids);

			total_leaf_dist_checks += stats.leaf_distance_checks;
			total_truth_hits += static_cast<int64_t>(bf_ids.size());
			if (qt_ids == bf_ids) {
				++s.quadtree_exact_recall_queries;
				total_quadtree_hits += static_cast<int64_t>(qt_ids.size());
			}
			// Count true hits retained by the naive single-prefix trap.
			for (uint32_t id : trap_ids) {
				if (std::binary_search(bf_ids.begin(), bf_ids.end(), id)) {
					++total_trap_hits;
				}
			}
		}

		s.quadtree_recall_pct = 100.0 * static_cast<double>(total_quadtree_hits) /
				static_cast<double>(std::max<int64_t>(1, total_truth_hits));
		s.single_prefix_seam_trap_recall_pct = 100.0 * static_cast<double>(total_trap_hits) /
				static_cast<double>(std::max<int64_t>(1, total_truth_hits));
		const double brute_checks = static_cast<double>(kNumEntities) * static_cast<double>(kNumQueries);
		s.quadtree_bruteforce_check_reduction_ratio =
				brute_checks / static_cast<double>(std::max<int64_t>(1, total_leaf_dist_checks));

		r_h.check(s.quadtree_exact_recall_queries == kNumQueries &&
						std::abs(s.quadtree_recall_pct - 100.0) <= 1e-12,
				"Suite1A(ii): Morton quadtree achieves 500/500 (100.0%) exact ID match vs O(N) brute-force");
		r_h.check(s.quadtree_bruteforce_check_reduction_ratio > 8.0,
				"Suite1A(ii): Morton quadtree prunes per-entity distance checks > 8x vs brute-force");
		r_h.check(s.single_prefix_seam_trap_recall_pct < 75.0,
				"Suite1A(ii): Single Morton prefix range trap misses neighbors across Z-curve quadrant seams");
	}

	// 1B. Dual-threshold Schmitt-trigger AoI tracker vs single-threshold & missing acoustic ring.
	{
		constexpr size_t kEntities = 128U;
		constexpr int kTicks = 1200;
		const SchmittAoiConfig schmitt_cfg;
		const SchmittAoiConfig single_cfg = make_single_threshold_aoi_trap(schmitt_cfg);
		const SchmittAoiConfig no_acoustic_cfg = make_missing_acoustic_ring_aoi_trap(schmitt_cfg);

		SchmittAoiTracker2D schmitt_tracker(kEntities, schmitt_cfg);
		SchmittAoiTracker2D single_tracker(kEntities, single_cfg);
		SchmittAoiTracker2D no_acoustic_tracker(kEntities, no_acoustic_cfg);

		const Vec2 obs_pos(0.0, 0.0);
		const Vec2 obs_fwd(1.0, 0.0);
		constexpr double kThetaEnter = 55.0 * kPi / 180.0;

		for (int t = 0; t < kTicks; ++t) {
			const double phase_t = static_cast<double>(t);
			for (size_t e = 0U; e < kEntities; ++e) {
				const double jitter_phase = 0.73 * phase_t + 0.41 * static_cast<double>(e);
				Vec2 pos;
				if (e < 64U) {
					// Radial boundary patrol/jitter around r_enter = 100 m with +/- 2.6 m sway
					// (< 8.0 m Schmitt deadband [100 m, 108 m]).
					const double ang = (-35.0 + 70.0 * (static_cast<double>(e) / 63.0)) * (kPi / 180.0);
					const double r = 100.2 + 2.6 * std::sin(jitter_phase);
					pos = Vec2(r * std::cos(ang), r * std::sin(ang));
				} else if (e < 112U) {
					// View-cone angular boundary sway around theta_enter = 55 deg (+/- 3.8 deg,
					// < 10.0 deg Schmitt cone deadband [55 deg, 65 deg]).
					const double sign = ((e & 1U) == 0U) ? 1.0 : -1.0;
					const double ang = sign * (kThetaEnter + (3.8 * kPi / 180.0) * std::sin(jitter_phase));
					const double r = 72.0 + 4.0 * std::cos(0.11 * phase_t);
					pos = Vec2(r * std::cos(ang), r * std::sin(ang));
				} else {
					// 16 rear-ambush entities behind observer (cos_theta < -0.5) inside/near
					// inner omnidirectional acoustic ring (r = 14..18.8 m < r_acoustic_exit = 21 m).
					const double ang = kPi + (-30.0 + 60.0 * (static_cast<double>(e - 112U) / 15.0)) * (kPi / 180.0);
					const double r = (e < 120U) ? 13.5 : (18.1 + 0.9 * std::sin(jitter_phase));
					pos = Vec2(r * std::cos(ang), r * std::sin(ang));
				}

				schmitt_tracker.update_entity(e, obs_pos, obs_fwd, pos);
				single_tracker.update_entity(e, obs_pos, obs_fwd, pos);
				no_acoustic_tracker.update_entity(e, obs_pos, obs_fwd, pos);
			}
		}

		s.schmitt_transitions = schmitt_tracker.total_transitions();
		s.single_threshold_transitions = single_tracker.total_transitions();
		s.schmitt_chatter_suppression_ratio =
				static_cast<double>(s.single_threshold_transitions) /
				static_cast<double>(std::max<int64_t>(1, s.schmitt_transitions));
		s.schmitt_keyframe_bytes = schmitt_tracker.keyframe_wire_bytes();
		s.single_threshold_keyframe_bytes = single_tracker.keyframe_wire_bytes();
		s.schmitt_wire_bytes = schmitt_tracker.total_wire_bytes();
		s.single_threshold_wire_bytes = single_tracker.total_wire_bytes();

		s.rear_ambush_entities = 16;
		for (size_t e = 112U; e < 128U; ++e) {
			if (schmitt_tracker.is_subscribed(e)) {
				++s.rear_ambush_detected_with_acoustic;
			}
			if (no_acoustic_tracker.is_subscribed(e)) {
				++s.rear_ambush_detected_without_acoustic_trap;
			}
		}

		r_h.check(s.schmitt_chatter_suppression_ratio > 50.0,
				"Suite1B: Dual-threshold Schmitt AoI suppresses ENTER/EXIT boundary chatter > 50x");
		r_h.check(s.single_threshold_keyframe_bytes > 50 * s.schmitt_keyframe_bytes &&
						s.single_threshold_wire_bytes > s.schmitt_wire_bytes,
				"Suite1B: Schmitt AoI eliminates boundary spawn-keyframe bandwidth storm (>50x keyframe reduction)");
		r_h.check(s.rear_ambush_detected_with_acoustic == 16 &&
						s.rear_ambush_detected_without_acoustic_trap == 0,
				"Suite1B: Inner omnidirectional acoustic ring replicates 16/16 rear ambushers vs 0/16 without ring");
	}

	// 1C. Exact segment-vs-Minkowski-reachability-disk RTT-horizon fog-of-war pre-replication.
	{
		// (i) Cross-verify exact analytic Thales-disk interval solver against 2,049-ray oracle
		// across 200 multi-segment scenes (including joined L-corner walls & slit gaps).
		DeterministicRng rng(0x3333444455556666ULL);
		s.analytic_vs_ray_oracle_scenes = 200;
		for (int i = 0; i < s.analytic_vs_ray_oracle_scenes; ++i) {
			const Vec2 obs(0.0, 0.0);
			const Vec2 target(rng.next_range(12.0, 45.0), rng.next_range(-15.0, 15.0));
			const double rho = rng.next_range(0.6, 3.2);

			std::vector<Segment2D> walls;
			if ((i % 3) == 0) {
				// Joined L-shaped wall corner directly between observer and target.
				const Vec2 corner(rng.next_range(5.0, 10.0), rng.next_range(-3.0, 3.0));
				walls.push_back(Segment2D(corner, Vec2(corner.x, corner.y + 18.0)));
				walls.push_back(Segment2D(corner, Vec2(corner.x + 16.0, corner.y)));
			} else {
				const int nw = rng.next_int(1, 4);
				for (int w = 0; w < nw; ++w) {
					const Vec2 a(rng.next_range(3.0, 30.0), rng.next_range(-18.0, 18.0));
					const Vec2 b = a + Vec2(rng.next_range(-4.0, 4.0), rng.next_range(-12.0, 12.0));
					walls.push_back(Segment2D(a, b));
				}
			}

			const bool exact_vis = FogOfWarPreReplicator2D::is_disk_visible(obs, target, rho, walls);
			const bool ray_vis = FogOfWarPreReplicator2D::is_disk_visible_ray_oracle(obs, target, rho, walls, 2049);
			if (exact_vis == ray_vis) {
				++s.analytic_vs_ray_oracle_matches;
			}
		}
		r_h.check(s.analytic_vs_ray_oracle_matches == s.analytic_vs_ray_oracle_scenes,
				"Suite1C(i): Exact Thales-disk visibility solver matches 2049-ray oracle on 200/200 multi-wall scenes");

		// (ii) 120 corner-emergence trials across varying RTTs, observer positions, and mover speeds,
		// plus 120 deep-occluded behind-wall anti-wallhack trials.
		//
		// L-shaped opaque corridor wall: vertical wall x = 10.0 for y in [0.0, 40.0] joined
		// with horizontal return wall y = 0.0 for x in [10.0, 40.0]? Wait: if observer is at
		// (-8, -4) looking past corner (10, 0), let the opaque wall block y >= 0 behind x = 10:
		//   Wall A: (10, 0) -> (10, 40)
		//   Wall B: (10, 0) -> (40, 0) -- wait: if enemy walks down x = 14 from y = +8 toward y = -4,
		//   Wall B along y = 0 would block walking through y = 0! Instead make the L-building
		//   occupy x in [10, 40], y in [0, 40]:
		//   Wall South: (10, 0) -> (40, 0)
		//   Wall West:  (10, 0) -> (10, 40)
		//   Observer stands at (obs_x in [-10, 4], obs_y in [-6, 8])? Wait: if observer stands at
		//   (2.0, 6.0) west of x = 10, and enemy walks WEST along y = -2.5 (south of Wall South y = 0)
		//   from x = 22.0 -> x = 4.0!
		//   Check that geometry!
		//   - Building occupies [10, 40] x [0, 40] (West wall (10,0)->(10,40), South wall (10,0)->(40,0)).
		//   - Observer stands at (obs_x in [0, 6], obs_y in [6, 16]) -> west of West wall!
		//   - Enemy walks WEST in the open street y_enemy in [-4.5, -1.2] (strictly south of y = 0,
		//     never intersecting the building!), starting deep behind the South wall at x = 24.0
		//     and emerging past the corner ray through (10, 0) at speed v_max in [4.5, 8.0] m/s!
		const std::vector<Segment2D> building_walls = {
			Segment2D(Vec2(10.0, 0.0), Vec2(10.0, 40.0)),
			Segment2D(Vec2(10.0, 0.0), Vec2(40.0, 0.0))
		};
		constexpr double kDt = 1.0 / 60.0;
		constexpr double kBodyRadius = 0.50;

		s.corner_emergence_trials = 120;
		for (int tr = 0; tr < s.corner_emergence_trials; ++tr) {
			const Vec2 obs(1.0 + 4.5 * rng.next_unit(), 6.0 + 9.0 * rng.next_unit());
			const double y_lane = -1.2 - 3.0 * rng.next_unit();
			const double v_speed = 4.5 + 3.5 * rng.next_unit();
			// One-way delivery + client interpolation latency in ticks (3..9 ticks = 50..150 ms).
			const int delivery_delay_ticks = 3 + (tr % 7);
			const double tau_horizon = static_cast<double>(delivery_delay_ticks) * kDt;

			int first_true_body_vis_tick = -1;
			int first_minkowski_send_tick = -1;
			int first_center_ray_send_tick = -1;
			int first_body_only_send_tick = -1;

			for (int tick = 0; tick < 240; ++tick) {
				const Vec2 enemy_pos(24.0 - v_speed * (static_cast<double>(tick) * kDt), y_lane);

				// Ground-truth physical body visibility at this tick: D(enemy_pos, r_body).
				const bool body_vis = FogOfWarPreReplicator2D::is_disk_visible(
						obs, enemy_pos, kBodyRadius, building_walls);
				if (body_vis && first_true_body_vis_tick < 0) {
					first_true_body_vis_tick = tick;
				}

				if (first_minkowski_send_tick < 0 &&
						FogOfWarPreReplicator2D::should_pre_replicate(
								obs, enemy_pos, kBodyRadius, v_speed, tau_horizon, building_walls)) {
					first_minkowski_send_tick = tick;
				}
				if (first_center_ray_send_tick < 0 &&
						FogOfWarPreReplicator2D::is_disk_visible(obs, enemy_pos, 0.0, building_walls)) {
					first_center_ray_send_tick = tick;
				}
				if (first_body_only_send_tick < 0 &&
						FogOfWarPreReplicator2D::is_disk_visible(obs, enemy_pos, kBodyRadius, building_walls)) {
					first_body_only_send_tick = tick;
				}
			}

			r_h.check(first_true_body_vis_tick > 15,
					"Suite1C(ii): Corner emergence trial " + std::to_string(tr) + " starts occluded");

			// Pop-in occurs iff packet arrives on client AFTER body is already physically visible.
			if (first_minkowski_send_tick < 0 ||
					first_minkowski_send_tick + delivery_delay_ticks > first_true_body_vis_tick) {
				++s.minkowski_horizon_pop_in_events;
			}
			if (first_center_ray_send_tick < 0 ||
					first_center_ray_send_tick + delivery_delay_ticks > first_true_body_vis_tick) {
				++s.center_ray_zero_horizon_pop_in_events;
			}
			if (first_body_only_send_tick < 0 ||
					first_body_only_send_tick + delivery_delay_ticks > first_true_body_vis_tick) {
				++s.body_only_zero_rtt_pop_in_events;
			}
		}

		// Deep-occluded anti-wallhack trials: enemies inside/behind the opaque L-building
		// well beyond rho = r_body + v_max * tau_horizon from any corner opening.
		s.deep_occluded_trials = 120;
		for (int tr = 0; tr < s.deep_occluded_trials; ++tr) {
			const Vec2 obs(1.0 + 4.0 * rng.next_unit(), 6.0 + 8.0 * rng.next_unit());
			const Vec2 deep_enemy(16.0 + 18.0 * rng.next_unit(), 8.0 + 22.0 * rng.next_unit());
			const double v_speed = 6.0;
			const double tau_horizon = 0.120; // 120 ms one-way + interp horizon -> rho = 1.22 m

			if (FogOfWarPreReplicator2D::should_pre_replicate(
						obs, deep_enemy, kBodyRadius, v_speed, tau_horizon, building_walls)) {
				++s.minkowski_horizon_wallhack_leaks;
			}
			// Pure Euclidean AoI (r_enter = 100 m) without wall visibility gate leaks all 120.
			if ((deep_enemy - obs).norm() <= 100.0) {
				++s.unoccluded_radius_only_wallhack_leaks;
			}
		}

		r_h.check(s.minkowski_horizon_pop_in_events == 0,
				"Suite1C(ii): Minkowski RTT-horizon disk achieves 0/120 corner-emergence pop-in");
		r_h.check(s.center_ray_zero_horizon_pop_in_events == s.corner_emergence_trials &&
						s.body_only_zero_rtt_pop_in_events == s.corner_emergence_trials,
				"Suite1C(ii): Zero-horizon center-ray and body-only LOS suffer 120/120 corner pop-in");
		r_h.check(s.minkowski_horizon_wallhack_leaks == 0 &&
						s.unoccluded_radius_only_wallhack_leaks == s.deep_occluded_trials,
				"Suite1C(ii): Minkowski disk leaks 0/120 deep-occluded entities vs 120/120 radius-only wallhack leaks");
	}

	return s;
}

//==============================================================================
// Suite 2 — Pontryagin K-Step Damped Kinematic Reachability & Cadence Policing
//==============================================================================

struct Suite2Summary {
	int closed_form_envelope_checks = 0;
	double max_closed_form_vs_unrolled_err_m = 0.0;

	int honest_knockback_trials = 0;
	int pontryagin_honest_false_positives = 0;
	int naive_speed_cap_knockback_false_positives = 0;

	int overspeed_teleport_trials = 0;
	int pontryagin_overspeed_caught = 0;
	int from_rest_instant_dash_trials = 0;
	int pontryagin_instant_dash_caught = 0;
	int naive_speed_cap_instant_dash_caught = 0;
	double max_projection_boundary_err_m = 0.0;

	int honest_clumped_150ms_traces = 0;
	int64_t honest_clumped_total_commands = 0;
	int64_t leaky_bucket_honest_false_positives = 0;
	int64_t zero_burst_trap_false_positives = 0;

	int speedhack_plus5pct_traces = 0;
	int leaky_bucket_speedhack_traces_caught = 0;
	double max_policed_effective_hz = 0.0;
};

Suite2Summary run_suite2(TestHarness &r_h) {
	Suite2Summary s;

	// 2A(i). Certify closed-form Pontryagin K-step reachability radius against
	// unrolled K-step co-state bang-bang extremal trajectories across K=1..32 and 4 dampings.
	{
		const std::array<double, 4> gammas = { 0.75, 0.90, 0.98, 1.0 };
		DeterministicRng rng(0x4444555566667777ULL);

		for (double g : gammas) {
			KinematicParams kp;
			kp.gamma = g;
			kp.a_max = 36.0;
			kp.dt = 1.0 / 60.0;
			PontryaginKinematicValidator val(kp);

			for (int K = 1; K <= 32; ++K) {
				++s.closed_form_envelope_checks;
				const Vec3 x0(rng.next_range(-10.0, 10.0), rng.next_range(-10.0, 10.0), rng.next_range(-5.0, 5.0));
				const Vec3 v0(rng.next_range(-4.0, 4.0), rng.next_range(-4.0, 4.0), rng.next_range(-2.0, 2.0));
				const Vec3 dir = rng.next_unit_vec3();

				std::vector<Vec3> controls(static_cast<size_t>(K), dir * kp.a_max);
				std::vector<Vec3> impulses(static_cast<size_t>(K), Vec3(0.0, 0.0, 0.0));
				if (K >= 3) {
					impulses[1] = Vec3(8.5, -4.2, 3.1);
				}

				Vec3 xK_sim, vK_sim;
				val.simulate_steps(x0, v0, controls, impulses, xK_sim, vK_sim);
				const ReachabilityEnvelope3D env = val.compute_envelope(x0, v0, K, impulses);

				const Vec3 xK_pred = env.x_free + dir * env.r_pos;
				const Vec3 vK_pred = env.v_free + dir * env.r_vel;
				const double err_x = (xK_sim - xK_pred).norm();
				const double err_v = (vK_sim - vK_pred).norm();
				s.max_closed_form_vs_unrolled_err_m = std::max(s.max_closed_form_vs_unrolled_err_m, std::max(err_x, err_v));
			}
		}
		r_h.check(s.closed_form_envelope_checks == 128 &&
						s.max_closed_form_vs_unrolled_err_m < 1e-12,
				"Suite2A(i): Closed-form Pontryagin envelope matches unrolled simulation within 1e-12 across 128 (gamma, K) cases");
	}

	// 2A(ii). Honest multi-step trajectories with authoritative knockback impulses
	// vs overspeed/teleport hacks and from-rest instant-steady-speed acceleration cheats.
	{
		DeterministicRng rng(0x5555666677778888ULL);
		KinematicParams kp;
		kp.dt = 1.0 / 60.0;
		kp.gamma = 0.90;
		kp.a_max = 36.0; // steady-state top self-speed = (36/60) / 0.10 = 6.0 m/s
		PontryaginKinematicValidator val(kp);

		s.honest_knockback_trials = 500;
		for (int i = 0; i < s.honest_knockback_trials; ++i) {
			const int K = rng.next_int(1, 16);
			const Vec3 x0(rng.next_range(-50.0, 50.0), rng.next_range(-50.0, 50.0), 0.0);
			const Vec3 v0 = rng.next_unit_vec3() * rng.next_range(0.0, 6.0);

			std::vector<Vec3> controls(static_cast<size_t>(K));
			std::vector<Vec3> impulses(static_cast<size_t>(K), Vec3(0.0, 0.0, 0.0));
			for (int k = 0; k < K; ++k) {
				controls[static_cast<size_t>(k)] = rng.next_unit_vec3() * rng.next_range(0.0, kp.a_max);
			}
			// Inject authoritative rocket / jump-pad knockback (14..18 m/s, ~2.5-3x run speed).
			impulses[0] = rng.next_unit_vec3() * rng.next_range(14.0, 18.0);

			Vec3 xK, vK;
			val.simulate_steps(x0, v0, controls, impulses, xK, vK);

			const KinematicValidationResult res = val.validate_and_clamp(x0, v0, K, impulses, xK, vK);
			if (!res.accepted) {
				++s.pontryagin_honest_false_positives;
			}
			if (!val.validate_naive_speed_cap_trap(x0, K, xK)) {
				++s.naive_speed_cap_knockback_false_positives;
			}
		}

		r_h.check(s.pontryagin_honest_false_positives == 0,
				"Suite2A(ii): Pontryagin validator accepts 500/500 honest knocked-back trajectories (0 false positives)");
		r_h.check(s.naive_speed_cap_knockback_false_positives > 400,
				"Suite2A(ii): Naive steady-speed cap falsely rubber-bands >80% of honest knockback trajectories");

		// Overspeed / teleport hacks (+20%..+300% beyond Pontryagin envelope) & Hilbert boundary projection.
		s.overspeed_teleport_trials = 100;
		for (int i = 0; i < s.overspeed_teleport_trials; ++i) {
			const int K = rng.next_int(1, 12);
			const Vec3 x0(rng.next_range(-20.0, 20.0), rng.next_range(-20.0, 20.0), 0.0);
			const Vec3 v0 = rng.next_unit_vec3() * rng.next_range(0.0, 5.0);
			std::vector<Vec3> impulses(static_cast<size_t>(K), Vec3(0.0, 0.0, 0.0));
			if ((i & 1) != 0) {
				impulses[0] = Vec3(9.0, -3.0, 2.0);
			}
			const ReachabilityEnvelope3D env = val.compute_envelope(x0, v0, K, impulses);
			const Vec3 cheat_dir = rng.next_unit_vec3();
			const double scale = rng.next_range(1.20, 4.00);
			const Vec3 x_cheat = env.x_free + cheat_dir * (env.r_pos * scale);
			const Vec3 v_cheat = env.v_free + cheat_dir * (env.r_vel * scale);

			const KinematicValidationResult res = val.validate_and_clamp(x0, v0, K, impulses, x_cheat, v_cheat);
			if (!res.accepted && res.pos_clamped) {
				++s.pontryagin_overspeed_caught;
			}
			const double r_after = (res.x_authoritative - env.x_free).norm();
			const double proj_dist = (x_cheat - res.x_authoritative).norm();
			const double expected_proj_dist = (x_cheat - env.x_free).norm() - env.r_pos;
			const double b_err = std::max(std::abs(r_after - env.r_pos), std::abs(proj_dist - expected_proj_dist));
			s.max_projection_boundary_err_m = std::max(s.max_projection_boundary_err_m, b_err);
		}

		// From-rest instant-steady-speed dash cheat: v0 = 0, J = 0, client moves at
		// 95% of steady-state top speed v_steady_max = 6.0 m/s from tick 1 (passing naive
		// speed-cap check while violating damped inertia acceleration limit by up to 9.5x!).
		s.from_rest_instant_dash_trials = 100;
		for (int i = 0; i < s.from_rest_instant_dash_trials; ++i) {
			const int K = rng.next_int(1, 5);
			const Vec3 x0(rng.next_range(-20.0, 20.0), rng.next_range(-20.0, 20.0), 0.0);
			const Vec3 v0(0.0, 0.0, 0.0);
			const std::vector<Vec3> impulses;
			const Vec3 dir = rng.next_unit_vec3();
			const double v_steady = (kp.dt * kp.a_max) / (1.0 - kp.gamma); // 6.0 m/s
			const Vec3 x_dash = x0 + dir * (0.95 * static_cast<double>(K) * kp.dt * v_steady);
			const Vec3 v_dash = dir * (0.95 * v_steady);

			const KinematicValidationResult res = val.validate_and_clamp(x0, v0, K, impulses, x_dash, v_dash);
			if (!res.accepted && res.pos_clamped) {
				++s.pontryagin_instant_dash_caught;
			}
			if (!val.validate_naive_speed_cap_trap(x0, K, x_dash)) {
				++s.naive_speed_cap_instant_dash_caught;
			}
		}

		r_h.check(s.pontryagin_overspeed_caught == s.overspeed_teleport_trials &&
						s.max_projection_boundary_err_m < 1e-12,
				"Suite2A(ii): Pontryagin validator catches 100/100 overspeed hacks and projects onto exact Euclidean sphere");
		r_h.check(s.pontryagin_instant_dash_caught == s.from_rest_instant_dash_trials &&
						s.naive_speed_cap_instant_dash_caught == 0,
				"Suite2A(ii): Pontryagin catches 100/100 from-rest instant-top-speed dashes vs 0/100 naive speed cap");
	}

	// 2B. Server-clocked leaky-bucket token-cadence policer:
	//   - 100 honest 60-second (3,600-tick) traces with repeated 150 ms Wi-Fi clumping stalls
	//   - 100 +5% (63.0 Hz) tick-stuffing time-dilation speedhack traces
	{
		DeterministicRng rng(0x6666777788889999ULL);
		constexpr int kTraces = 100;
		constexpr int kDurationSec = 60;
		constexpr int kHonestCommands = kDurationSec * 60; // 3,600
		constexpr int64_t kMaxClumpNs = 150000000LL; // 150 ms packet clumping
		constexpr int64_t kPolicerBurstNs = 160000000LL; // 160 ms tolerance

		s.honest_clumped_150ms_traces = kTraces;
		for (int tr = 0; tr < kTraces; ++tr) {
			LeakyBucketCadencePolicer policer(60.0, 0.005, kPolicerBurstNs);
			LeakyBucketCadencePolicer zero_burst_trap(60.0, 0.005, 0LL);

			int64_t last_arr_ns = 0LL;
			int64_t active_stall_end_ns = 0LL;
			for (int n = 0; n < kHonestCommands; ++n) {
				const int64_t emit_ns = (static_cast<int64_t>(n) * 1000000000LL) / 60LL;
				// Trigger recurring 150 ms Wi-Fi stalls + random FIFO jitter in [0, 150 ms].
				if (emit_ns >= active_stall_end_ns && rng.next_unit() < 0.035) {
					active_stall_end_ns = emit_ns + kMaxClumpNs;
				}
				int64_t arr_ns = emit_ns + static_cast<int64_t>(rng.next_unit() * 12000000.0);
				if (emit_ns < active_stall_end_ns) {
					arr_ns = std::max(arr_ns, active_stall_end_ns);
				}
				// Clamp delay strictly within [0, 150 ms] and maintain FIFO monotonicity.
				arr_ns = std::min(emit_ns + kMaxClumpNs, std::max(emit_ns, arr_ns));
				arr_ns = std::max(last_arr_ns, arr_ns);
				last_arr_ns = arr_ns;

				++s.honest_clumped_total_commands;
				if (!policer.ingest_command(arr_ns)) {
					++s.leaky_bucket_honest_false_positives;
				}
				if (!zero_burst_trap.ingest_command(arr_ns)) {
					++s.zero_burst_trap_false_positives;
				}
			}
		}

		// +5% tick-stuffing time-dilation speedhack (63.0 Hz over 60 seconds = 3,780 commands).
		s.speedhack_plus5pct_traces = kTraces;
		constexpr int kCheatCommands = kDurationSec * 63; // 3,780 (+180 extra stuffed ticks)
		for (int tr = 0; tr < kTraces; ++tr) {
			LeakyBucketCadencePolicer policer(60.0, 0.005, kPolicerBurstNs);
			int64_t last_arr_ns = 0LL;
			for (int n = 0; n < kCheatCommands; ++n) {
				const int64_t emit_ns = (static_cast<int64_t>(n) * 1000000000LL) / 63LL;
				int64_t arr_ns = emit_ns + static_cast<int64_t>(rng.next_unit() * 40000000.0);
				arr_ns = std::max(last_arr_ns, arr_ns);
				last_arr_ns = arr_ns;
				policer.ingest_command(arr_ns);
			}
			// A +5% speedhacker attempts +180 extra ticks; policer absorbs at most ~10 burst
			// tokens + 18 skew tokens (~28 ticks) and rejects > 145 stuffed commands every time.
			if (policer.rejected_commands() >= 140) {
				++s.leaky_bucket_speedhack_traces_caught;
			}
			const double eff_hz = static_cast<double>(policer.accepted_commands()) /
					static_cast<double>(kDurationSec);
			s.max_policed_effective_hz = std::max(s.max_policed_effective_hz, eff_hz);
		}

		r_h.check(s.leaky_bucket_honest_false_positives == 0,
				"Suite2B: Leaky-bucket policer produces 0/360,000 false positives under repeated 150 ms packet clumping");
		r_h.check(s.zero_burst_trap_false_positives > 50000,
				"Suite2B: Zero-burst strict inter-arrival check falsely drops >50,000 honest clumped commands");
		r_h.check(s.leaky_bucket_speedhack_traces_caught == s.speedhack_plus5pct_traces &&
						s.max_policed_effective_hz < 60.55,
				"Suite2B: Leaky-bucket policer catches 100/100 +5% speedhack traces and caps throughput < 60.55 Hz");
	}

	return s;
}

//==============================================================================
// Suite 3 — Dual-Trajectory (Old U New) Space-Time Causal Light-Cone Rollback
//==============================================================================

struct Suite3Summary {
	int lthash_homomorphism_checks = 0;
	bool naive_unindexed_xor_cancelled_duplicates = false;

	int total_trials = 0;
	int avoided_old_trials = 0;
	int created_new_trials = 0;
	int multi_hop_chain_trials = 0;

	int old_union_new_exact_state_matches = 0;
	int old_union_new_exact_lthash_matches = 0;
	int old_only_desync_trials = 0;
	int new_only_desync_trials = 0;

	int avoided_old_new_only_desyncs = 0;
	int created_new_old_only_desyncs = 0;
	int multi_hop_old_only_desyncs = 0;
	int multi_hop_new_only_desyncs = 0;
	int min_multi_hop_depth_observed = 999;

	int64_t full_world_total_body_steps = 0;
	int64_t light_cone_total_body_steps = 0;
	double body_step_reduction_ratio = 0.0;
};

// Populates all 16 islands (256 bodies) with active deterministic background motion
// and configures the focal island (`p_focal_island`) for one of the three controlled
// causal topologies:
//   mode 0 = avoided-old-collision
//   mode 1 = created-new-collision
//   mode 2 = multi-hop-chain (simultaneous undone 2-hop old chain + created 2-hop new chain)
void build_causal_trial_initial_state(
		const CausalRollbackArena2D &p_arena,
		DeterministicRng &r_rng,
		int p_focal_island,
		int p_mode,
		int p_variant,
		std::vector<BodyStateFp2D> &r_init_states,
		std::vector<std::vector<BodyInputFp2D>> &r_pred_inputs,
		uint32_t &r_actor_id,
		BodyInputFp2D &r_late_auth_input_t0) {
	constexpr int kWindowTicks = 16;
	r_init_states.assign(CausalRollbackArena2D::kNumBodies, BodyStateFp2D());
	r_pred_inputs.assign(
			static_cast<size_t>(kWindowTicks),
			std::vector<BodyInputFp2D>(CausalRollbackArena2D::kNumBodies, BodyInputFp2D()));

	// Populate every island with non-overlapping moving bodies on a 4x4 subgrid
	// inside its 48 m x 48 m chamber so background islands actively collide too.
	for (int isl = 0; isl < CausalRollbackArena2D::kNumIslands; ++isl) {
		const Vec2 center = CausalRollbackArena2D::island_center_fp(isl);
		const int64_t cx = static_cast<int64_t>(center.x);
		const int64_t cy = static_cast<int64_t>(center.y);

		for (int b = 0; b < CausalRollbackArena2D::kBodiesPerIsland; ++b) {
			const uint32_t id = static_cast<uint32_t>(isl * CausalRollbackArena2D::kBodiesPerIsland + b);
			const int gx = b % 4;
			const int gy = b / 4;
			BodyStateFp2D st;
			st.x = cx + static_cast<int64_t>((gx - 1) * 9200 - 4600 + r_rng.next_int(-700, 700));
			st.y = cy + static_cast<int64_t>((gy - 1) * 9200 - 4600 + r_rng.next_int(-700, 700));
			st.vx = static_cast<int64_t>(r_rng.next_int(-950, 950));
			st.vy = static_cast<int64_t>(r_rng.next_int(-950, 950));
			r_init_states[id] = st;

			for (int t = 0; t < kWindowTicks; ++t) {
				r_pred_inputs[static_cast<size_t>(t)][id] = {
					static_cast<int64_t>(r_rng.next_int(-120, 120)),
					static_cast<int64_t>(r_rng.next_int(-120, 120))
				};
			}
		}
	}

	// Override the focal island's foreground bodies in the upper/central half while
	// keeping the remaining bodies of the focal island parked/active in the bottom strip
	// so they don't accidentally interfere with the controlled billiard witnesses.
	const Vec2 fcenter = CausalRollbackArena2D::island_center_fp(p_focal_island);
	const int64_t cx = static_cast<int64_t>(fcenter.x);
	const int64_t cy = static_cast<int64_t>(fcenter.y);
	const uint32_t base = static_cast<uint32_t>(p_focal_island * CausalRollbackArena2D::kBodiesPerIsland);
	r_actor_id = base;

	// Rotate/flip orientation across 4 orthogonal symmetries by `p_variant % 4`.
	const int orient = p_variant % 4;
	auto map_offset = [&](int64_t ox, int64_t oy) -> std::pair<int64_t, int64_t> {
		switch (orient) {
			case 0:
				return { ox, oy };
			case 1:
				return { -ox, oy };
			case 2:
				return { oy, ox };
			default:
				return { -oy, -ox };
		}
	};

	// Place background bodies 5..15 of focal island safely along the far negative-y rim.
	for (uint32_t k = 5U; k < static_cast<uint32_t>(CausalRollbackArena2D::kBodiesPerIsland); ++k) {
		const int64_t slot_x = -20000 + static_cast<int64_t>((k - 5U) % 6U) * 7200;
		const int64_t slot_y = (k < 11U) ? -19000 : -13500;
		const auto p = map_offset(slot_x, slot_y);
		r_init_states[base + k] = { cx + p.first, cy + p.second, 0, 0 };
		for (int t = 0; t < kWindowTicks; ++t) {
			r_pred_inputs[static_cast<size_t>(t)][base + k] = { 0, 0 };
		}
	}
	for (uint32_t k = 0U; k < 5U; ++k) {
		for (int t = 0; t < kWindowTicks; ++t) {
			r_pred_inputs[static_cast<size_t>(t)][base + k] = { 0, 0 };
		}
	}

	const int64_t speed_mag = 2300 + static_cast<int64_t>((p_variant % 5) * 140);
	const auto dir_old = map_offset(speed_mag, 0);
	const auto dir_new = map_offset(0, speed_mag);
	const auto dir_brake = map_offset(-speed_mag, 0);

	// Park unused foreground bodies 2..4 cleanly when not needed.
	for (uint32_t k = 2U; k < 5U; ++k) {
		const auto p = map_offset(-18000 + static_cast<int64_t>(k) * 5500, 18500);
		r_init_states[base + k] = { cx + p.first, cy + p.second, 0, 0 };
	}

	if (p_mode == 0) {
		// Category A: Avoided-Old-Collision.
		// Predicted: actor launches along +dir_old into body 1 at distance 5400 (< 3 ticks).
		// Late authoritative input at t0: actor reverses/dodges along dir_brake -> avoids body 1!
		const auto p_actor = map_offset(-4000, 2000);
		const auto p_victim = map_offset(1400, 2000 + static_cast<int64_t>((p_variant % 3 - 1) * 400));
		r_init_states[base + 0U] = { cx + p_actor.first, cy + p_actor.second, 0, 0 };
		r_init_states[base + 1U] = { cx + p_victim.first, cy + p_victim.second, 0, 0 };
		r_pred_inputs[0][r_actor_id] = { dir_old.first, dir_old.second };
		r_late_auth_input_t0 = { dir_brake.first, dir_brake.second };
	} else if (p_mode == 1) {
		// Category B: Created-New-Collision.
		// Predicted: actor stands still (0, 0), never touching body 1.
		// Late authoritative input at t0: actor dashes along +dir_new straight into body 1!
		const auto p_actor = map_offset(-2000, 0);
		const auto p_target = map_offset(-2000 + static_cast<int64_t>((p_variant % 3 - 1) * 400), 5400);
		r_init_states[base + 0U] = { cx + p_actor.first, cy + p_actor.second, 0, 0 };
		r_init_states[base + 1U] = { cx + p_target.first, cy + p_target.second, 0, 0 };
		r_pred_inputs[0][r_actor_id] = { 0, 0 };
		r_late_auth_input_t0 = { dir_new.first, dir_new.second };
	} else {
		// Category C: Multi-Hop-Chain (undoes 2-hop old billiard chain actor -> b1 -> b2
		// AND creates 2-hop new billiard chain actor -> b3 -> b4 within the 16-tick window!).
		const auto p_actor = map_offset(-5000, -2000);
		const auto p_old1 = map_offset(400, -2000); // dist 5400 (> 4096 initially)
		const auto p_old2 = map_offset(5800, -2000); // dist 5400 from old1 (> 4096 initially)
		const auto p_new1 = map_offset(-5000, 3400); // dist 5400 along +new axis
		const auto p_new2 = map_offset(-5000, 8800); // dist 5400 from new1 along +new axis

		r_init_states[base + 0U] = { cx + p_actor.first, cy + p_actor.second, 0, 0 };
		r_init_states[base + 1U] = { cx + p_old1.first, cy + p_old1.second, 0, 0 };
		r_init_states[base + 2U] = { cx + p_old2.first, cy + p_old2.second, 0, 0 };
		r_init_states[base + 3U] = { cx + p_new1.first, cy + p_new1.second, 0, 0 };
		r_init_states[base + 4U] = { cx + p_new2.first, cy + p_new2.second, 0, 0 };

		r_pred_inputs[0][r_actor_id] = { dir_old.first, dir_old.second };
		r_late_auth_input_t0 = { dir_new.first, dir_new.second };
	}

	(void)p_arena;
}

Suite3Summary run_suite3(TestHarness &r_h) {
	Suite3Summary s;

	// 3A. Certify 256-bit LtHash ((Z_{2^64})^4) Abelian group homomorphism,
	// order-independence, exact incremental patch invertibility, and multi-set
	// collision resistance vs naive unindexed XOR cancellation.
	{
		DeterministicRng rng(0x777788889999AAAAULL);
		std::vector<BodyStateFp2D> states(64U);
		for (size_t i = 0U; i < states.size(); ++i) {
			states[i] = {
				static_cast<int64_t>(rng.next_int(-50000, 50000)),
				static_cast<int64_t>(rng.next_int(-50000, 50000)),
				static_cast<int64_t>(rng.next_int(-2000, 2000)),
				static_cast<int64_t>(rng.next_int(-2000, 2000))
			};
		}
		const LtHash256 h_fwd = LtHash256::compute_full(states);

		// Add in reverse order -> identical digest in (Z_{2^64})^4.
		LtHash256 h_rev;
		for (int i = static_cast<int>(states.size()) - 1; i >= 0; --i) {
			h_rev.add_body(static_cast<uint32_t>(i), states[static_cast<size_t>(i)]);
		}
		r_h.check(h_fwd == h_rev, "Suite3A: LtHash256 is insertion-order independent");
		++s.lthash_homomorphism_checks;

		// Apply 20 incremental single/multi-body mutations and verify O(|D|) homomorphic
		// update equals full recomputation every time.
		LtHash256 h_inc = h_fwd;
		for (int m = 0; m < 20; ++m) {
			const uint32_t idx = static_cast<uint32_t>(rng.next_int(0, 63));
			const BodyStateFp2D next_st{
				states[idx].x + static_cast<int64_t>(rng.next_int(-300, 300)),
				states[idx].y + static_cast<int64_t>(rng.next_int(-300, 300)),
				states[idx].vx + 17,
				states[idx].vy - 29
			};
			h_inc.remove_body(idx, states[idx]);
			h_inc.add_body(idx, next_st);
			states[idx] = next_st;
			const LtHash256 h_check = LtHash256::compute_full(states);
			if (h_inc == h_check) {
				++s.lthash_homomorphism_checks;
			}
			r_h.check(h_inc == h_check,
					"Suite3A: LtHash256 incremental homomorphic patch " + std::to_string(m));
		}

		// Multi-set / symmetric duplicate state witness: two distinct pairs of identical
		// body states cancel to 0 under naive unindexed XOR while remaining distinct in LtHash256.
		const BodyStateFp2D st_a{ 1000, 2000, 50, -50 };
		const BodyStateFp2D st_b{ 9000, -4000, -120, 330 };
		const std::vector<BodyStateFp2D> dup_a = { st_a, st_a };
		const std::vector<BodyStateFp2D> dup_b = { st_b, st_b };
		const uint64_t xor_a = LtHash256::naive_unindexed_xor_trap(dup_a);
		const uint64_t xor_b = LtHash256::naive_unindexed_xor_trap(dup_b);
		const LtHash256 lt_a = LtHash256::compute_full(dup_a);
		const LtHash256 lt_b = LtHash256::compute_full(dup_b);
		s.naive_unindexed_xor_cancelled_duplicates = (xor_a == 0ULL && xor_b == 0ULL && xor_a == xor_b && lt_a != lt_b);
		r_h.check(s.naive_unindexed_xor_cancelled_duplicates,
				"Suite3A: LtHash256 distinguishes symmetric duplicate states where unindexed XOR cancels to 0");
	}

	// 3B. 240 Multi-Island Collision Rollback Trials (80 avoided-old + 80 created-new + 80 multi-hop).
	{
		CausalRollbackArena2D arena;
		DeterministicRng rng(0x88889999AAAABBBBULL);
		constexpr int kTrialsPerMode = 80;
		constexpr int kWindowTicks = 16;

		for (int mode = 0; mode < 3; ++mode) {
			for (int tr = 0; tr < kTrialsPerMode; ++tr) {
				++s.total_trials;
				if (mode == 0) {
					++s.avoided_old_trials;
				} else if (mode == 1) {
					++s.created_new_trials;
				} else {
					++s.multi_hop_chain_trials;
				}

				const int focal_island = tr % CausalRollbackArena2D::kNumIslands;
				std::vector<BodyStateFp2D> init_states;
				std::vector<std::vector<BodyInputFp2D>> pred_inputs;
				uint32_t actor_id = 0U;
				BodyInputFp2D late_input;

				build_causal_trial_initial_state(
						arena, rng, focal_island, mode, tr,
						init_states, pred_inputs, actor_id, late_input);

				// Record forward predicted 16-tick history across all 256 bodies.
				std::vector<CausalRollbackArena2D::HistoryTick> history;
				history.reserve(kWindowTicks);
				std::vector<BodyStateFp2D> cur = init_states;
				for (int t = 0; t < kWindowTicks; ++t) {
					history.push_back(arena.step_and_record(cur, pred_inputs[static_cast<size_t>(t)]));
					cur = history.back().state_end;
				}

				// Run Full-World Rollback vs Old U New vs Old-Only vs New-Only.
				const auto full_res = arena.rollback_full_world(history, actor_id, late_input);
				const auto lc_both = arena.rollback_light_cone(history, actor_id, late_input, true, true);
				const auto lc_old_only = arena.rollback_light_cone(history, actor_id, late_input, true, false);
				const auto lc_new_only = arena.rollback_light_cone(history, actor_id, late_input, false, true);

				s.full_world_total_body_steps += full_res.simulated_body_steps;
				s.light_cone_total_body_steps += lc_both.simulated_body_steps;

				const bool state_ok = (lc_both.final_states == full_res.final_states);
				const LtHash256 recomputed_both = LtHash256::compute_full(lc_both.final_states);
				const bool hash_ok = (lc_both.final_digest == full_res.final_digest) &&
						(lc_both.final_digest == recomputed_both);

				if (state_ok) {
					++s.old_union_new_exact_state_matches;
				}
				if (hash_ok) {
					++s.old_union_new_exact_lthash_matches;
				}
				r_h.check(state_ok && hash_ok,
						"Suite3B: Old U New bit-exact state & LtHash256 match on mode=" +
								std::to_string(mode) + " trial=" + std::to_string(tr));

				if (lc_old_only.final_digest != full_res.final_digest) {
					++s.old_only_desync_trials;
					if (mode == 1) {
						++s.created_new_old_only_desyncs;
					} else if (mode == 2) {
						++s.multi_hop_old_only_desyncs;
					}
				}
				if (lc_new_only.final_digest != full_res.final_digest) {
					++s.new_only_desync_trials;
					if (mode == 0) {
						++s.avoided_old_new_only_desyncs;
					} else if (mode == 2) {
						++s.multi_hop_new_only_desyncs;
					}
				}
				if (mode == 2) {
					s.min_multi_hop_depth_observed =
							std::min(s.min_multi_hop_depth_observed, lc_both.max_causal_hop_depth);
				}
			}
		}

		s.body_step_reduction_ratio =
				static_cast<double>(s.full_world_total_body_steps) /
				static_cast<double>(std::max<int64_t>(1, s.light_cone_total_body_steps));

		r_h.check(s.old_union_new_exact_state_matches == 240 &&
						s.old_union_new_exact_lthash_matches == 240,
				"Suite3B: Old U New causal light-cone achieves 240/240 (100%) bit-exact state & LtHash256 equivalence");
		r_h.check(s.body_step_reduction_ratio > 10.0,
				"Suite3B: Old U New causal light-cone cuts simulated body-steps > 10x vs full-world rollback");
		r_h.check(s.avoided_old_new_only_desyncs == 80,
				"Suite3B: New-Only partial rollback desyncs on 80/80 avoided-old-collision trials");
		r_h.check(s.created_new_old_only_desyncs == 80,
				"Suite3B: Old-Only partial rollback desyncs on 80/80 created-new-collision trials");
		r_h.check(s.multi_hop_old_only_desyncs == 80 &&
						s.multi_hop_new_only_desyncs == 80 &&
						s.min_multi_hop_depth_observed >= 2,
				"Suite3B: Multi-hop chains reach hop depth >= 2 and break both Old-Only (80/80) and New-Only (80/80)");
	}

	return s;
}

//==============================================================================
// Suite 4 — 10 Live -DNDEBUG Negative Mutation Controls (Zero <cassert>)
//==============================================================================

struct MutationRecord {
	std::string name;
	bool caught = false;
	std::string detail;
};

struct Suite4Summary {
	std::vector<MutationRecord> mutations;
};

Suite4Summary run_suite4(
		TestHarness &r_h,
		const Suite1Summary &p_s1,
		const Suite2Summary &p_s2,
		const Suite3Summary &p_s3) {
	Suite4Summary s;
	s.mutations.reserve(10U);

	// 1. Morton 32-bit dilation overflow & naive single-prefix Z-seam query recall collapse.
	{
		const bool caught = (p_s1.morton_u32_overflow_trap_collisions > 1000 &&
				p_s1.single_prefix_seam_trap_recall_pct < 75.0 &&
				p_s1.quadtree_exact_recall_queries == p_s1.quadtree_queries);
		s.mutations.push_back({ "morton_u32_overflow_and_z_seam_prefix_recall_loss", caught,
				"seam_trap_recall_pct=" + fmt_fix(p_s1.single_prefix_seam_trap_recall_pct, 2) +
						"_quadtree_recall_pct=100.00" });
	}

	// 2. Single-threshold AoI boundary chattering spawn-keyframe storm.
	{
		const bool caught = (p_s1.schmitt_chatter_suppression_ratio > 50.0 &&
				p_s1.single_threshold_keyframe_bytes > 50 * p_s1.schmitt_keyframe_bytes &&
				p_s1.single_threshold_wire_bytes > p_s1.schmitt_wire_bytes);
		s.mutations.push_back({ "single_threshold_aoi_boundary_keyframe_storm", caught,
				"suppression_ratio=" + fmt_fix(p_s1.schmitt_chatter_suppression_ratio, 2) + "x" });
	}

	// 3. Missing inner omnidirectional acoustic ring rear-ambush blindspot.
	{
		const bool caught = (p_s1.rear_ambush_detected_without_acoustic_trap == 0 &&
				p_s1.rear_ambush_detected_with_acoustic == p_s1.rear_ambush_entities);
		s.mutations.push_back({ "missing_inner_acoustic_ring_rear_ambush_blindspot", caught,
				"without_ring=0/16_with_ring=16/16" });
	}

	// 4. Zero-horizon center-ray LOS corner-emergence pop-in across network RTT.
	{
		const bool caught = (p_s1.center_ray_zero_horizon_pop_in_events == p_s1.corner_emergence_trials &&
				p_s1.minkowski_horizon_pop_in_events == 0);
		s.mutations.push_back({ "center_ray_zero_horizon_corner_emergence_pop_in", caught,
				"center_ray_pop_in=120/120_minkowski_pop_in=0/120" });
	}

	// 5. Unoccluded radius-only AoI behind-wall entity replication (wallhack leak).
	{
		const bool caught = (p_s1.unoccluded_radius_only_wallhack_leaks == p_s1.deep_occluded_trials &&
				p_s1.minkowski_horizon_wallhack_leaks == 0);
		s.mutations.push_back({ "unoccluded_radius_only_deep_wallhack_leak", caught,
				"radius_only_leaks=120/120_minkowski_leaks=0/120" });
	}

	// 6. Naive speed-cap anti-cheat omitting authoritative knockback impulse subtraction.
	{
		const bool caught = (p_s2.naive_speed_cap_knockback_false_positives > 400 &&
				p_s2.pontryagin_honest_false_positives == 0);
		s.mutations.push_back({ "naive_speed_cap_knockback_rubberband_false_positive", caught,
				"naive_fp=" + std::to_string(p_s2.naive_speed_cap_knockback_false_positives) +
						"/500_pontryagin_fp=0/500" });
	}

	// 7. Steady-state speed cap bypassed by from-rest instant-top-speed dash cheat.
	{
		const bool caught = (p_s2.naive_speed_cap_instant_dash_caught == 0 &&
				p_s2.pontryagin_instant_dash_caught == p_s2.from_rest_instant_dash_trials);
		s.mutations.push_back({ "steady_speed_cap_from_rest_instant_dash_bypass", caught,
				"naive_caught=0/100_pontryagin_caught=100/100" });
	}

	// 8. Zero-burst strict inter-arrival cadence check dropping honest 150 ms Wi-Fi clumps.
	{
		const bool caught = (p_s2.zero_burst_trap_false_positives > 50000 &&
				p_s2.leaky_bucket_honest_false_positives == 0 &&
				p_s2.leaky_bucket_speedhack_traces_caught == p_s2.speedhack_plus5pct_traces);
		s.mutations.push_back({ "zero_burst_interarrival_wifi_clump_false_positive", caught,
				"zero_burst_fp=" + std::to_string(p_s2.zero_burst_trap_false_positives) +
						"_leaky_bucket_fp=0" });
	}

	// 9. New-Only partial rollback leaving phantom ghost knockback on avoided old collisions.
	{
		const bool caught = (p_s3.avoided_old_new_only_desyncs == 80 &&
				p_s3.multi_hop_new_only_desyncs == 80 &&
				p_s3.old_union_new_exact_lthash_matches == 240);
		s.mutations.push_back({ "new_only_partial_rollback_phantom_knockback_desync", caught,
				"new_only_desyncs=" + std::to_string(p_s3.new_only_desync_trials) +
						"_old_union_new_desyncs=0" });
	}

	// 10. Old-Only partial rollback missing newly created impacts + unindexed XOR cancellation.
	{
		const bool caught = (p_s3.created_new_old_only_desyncs == 80 &&
				p_s3.multi_hop_old_only_desyncs == 80 &&
				p_s3.naive_unindexed_xor_cancelled_duplicates &&
				p_s3.old_union_new_exact_state_matches == 240);
		s.mutations.push_back({ "old_only_partial_rollback_missed_impact_and_xor_trap", caught,
				"old_only_desyncs=" + std::to_string(p_s3.old_only_desync_trials) +
						"_xor_cancelled=true" });
	}

	for (const MutationRecord &m : s.mutations) {
		r_h.check(m.caught, "Suite4 negative mutation caught: " + m.name);
	}
	return s;
}

//==============================================================================
// Deterministic Fixed-Precision Structured JSON Emitter
//==============================================================================

bool write_results_json(
		const std::string &p_path,
		const TestHarness &p_h,
		const Suite1Summary &p_s1,
		const Suite2Summary &p_s2,
		const Suite3Summary &p_s3,
		const Suite4Summary &p_s4) {
	std::ofstream out(p_path, std::ios::binary | std::ios::trunc);
	if (!out) {
		return false;
	}

	out << "{\n";
	out << "  \"study\": \"spatial-aoi-kinematic-rollback\",\n";
	out << "  \"all_passed\": " << (p_h.failures == 0 ? "true" : "false") << ",\n";
	out << "  \"total_assertions\": " << p_h.assertions << ",\n";
	out << "  \"total_failures\": " << p_h.failures << ",\n";

	out << "  \"suite1_morton_schmitt_aoi_and_fog_of_war\": {\n";
	out << "    \"morton_2d_bijection_trials\": " << p_s1.morton_2d_bijection_trials << ",\n";
	out << "    \"morton_2d_bijection_exact\": " << p_s1.morton_2d_bijection_exact << ",\n";
	out << "    \"morton_3d_bijection_trials\": " << p_s1.morton_3d_bijection_trials << ",\n";
	out << "    \"morton_3d_bijection_exact\": " << p_s1.morton_3d_bijection_exact << ",\n";
	out << "    \"morton_u32_overflow_trap_collisions\": " << p_s1.morton_u32_overflow_trap_collisions << ",\n";
	out << "    \"quadtree_entities\": " << p_s1.quadtree_entities << ",\n";
	out << "    \"quadtree_queries\": " << p_s1.quadtree_queries << ",\n";
	out << "    \"quadtree_exact_recall_queries\": " << p_s1.quadtree_exact_recall_queries << ",\n";
	out << "    \"quadtree_recall_pct\": " << fmt_fix(p_s1.quadtree_recall_pct, 6) << ",\n";
	out << "    \"single_prefix_seam_trap_recall_pct\": " << fmt_fix(p_s1.single_prefix_seam_trap_recall_pct, 4) << ",\n";
	out << "    \"quadtree_bruteforce_check_reduction_ratio\": " << fmt_fix(p_s1.quadtree_bruteforce_check_reduction_ratio, 4) << ",\n";
	out << "    \"schmitt_transitions\": " << p_s1.schmitt_transitions << ",\n";
	out << "    \"single_threshold_transitions\": " << p_s1.single_threshold_transitions << ",\n";
	out << "    \"schmitt_chatter_suppression_ratio\": " << fmt_fix(p_s1.schmitt_chatter_suppression_ratio, 4) << ",\n";
	out << "    \"schmitt_keyframe_bytes\": " << p_s1.schmitt_keyframe_bytes << ",\n";
	out << "    \"single_threshold_keyframe_bytes\": " << p_s1.single_threshold_keyframe_bytes << ",\n";
	out << "    \"schmitt_wire_bytes\": " << p_s1.schmitt_wire_bytes << ",\n";
	out << "    \"single_threshold_wire_bytes\": " << p_s1.single_threshold_wire_bytes << ",\n";
	out << "    \"rear_ambush_entities\": " << p_s1.rear_ambush_entities << ",\n";
	out << "    \"rear_ambush_detected_with_acoustic\": " << p_s1.rear_ambush_detected_with_acoustic << ",\n";
	out << "    \"rear_ambush_detected_without_acoustic_trap\": " << p_s1.rear_ambush_detected_without_acoustic_trap << ",\n";
	out << "    \"analytic_vs_ray_oracle_scenes\": " << p_s1.analytic_vs_ray_oracle_scenes << ",\n";
	out << "    \"analytic_vs_ray_oracle_matches\": " << p_s1.analytic_vs_ray_oracle_matches << ",\n";
	out << "    \"corner_emergence_trials\": " << p_s1.corner_emergence_trials << ",\n";
	out << "    \"minkowski_horizon_pop_in_events\": " << p_s1.minkowski_horizon_pop_in_events << ",\n";
	out << "    \"center_ray_zero_horizon_pop_in_events\": " << p_s1.center_ray_zero_horizon_pop_in_events << ",\n";
	out << "    \"body_only_zero_rtt_pop_in_events\": " << p_s1.body_only_zero_rtt_pop_in_events << ",\n";
	out << "    \"deep_occluded_trials\": " << p_s1.deep_occluded_trials << ",\n";
	out << "    \"minkowski_horizon_wallhack_leaks\": " << p_s1.minkowski_horizon_wallhack_leaks << ",\n";
	out << "    \"unoccluded_radius_only_wallhack_leaks\": " << p_s1.unoccluded_radius_only_wallhack_leaks << "\n";
	out << "  },\n";

	out << "  \"suite2_pontryagin_kinematics_and_leaky_bucket_cadence\": {\n";
	out << "    \"closed_form_envelope_checks\": " << p_s2.closed_form_envelope_checks << ",\n";
	out << "    \"max_closed_form_vs_unrolled_err_m\": " << fmt_sci(p_s2.max_closed_form_vs_unrolled_err_m, 6) << ",\n";
	out << "    \"honest_knockback_trials\": " << p_s2.honest_knockback_trials << ",\n";
	out << "    \"pontryagin_honest_false_positives\": " << p_s2.pontryagin_honest_false_positives << ",\n";
	out << "    \"naive_speed_cap_knockback_false_positives\": " << p_s2.naive_speed_cap_knockback_false_positives << ",\n";
	out << "    \"overspeed_teleport_trials\": " << p_s2.overspeed_teleport_trials << ",\n";
	out << "    \"pontryagin_overspeed_caught\": " << p_s2.pontryagin_overspeed_caught << ",\n";
	out << "    \"from_rest_instant_dash_trials\": " << p_s2.from_rest_instant_dash_trials << ",\n";
	out << "    \"pontryagin_instant_dash_caught\": " << p_s2.pontryagin_instant_dash_caught << ",\n";
	out << "    \"naive_speed_cap_instant_dash_caught\": " << p_s2.naive_speed_cap_instant_dash_caught << ",\n";
	out << "    \"max_projection_boundary_err_m\": " << fmt_sci(p_s2.max_projection_boundary_err_m, 6) << ",\n";
	out << "    \"honest_clumped_150ms_traces\": " << p_s2.honest_clumped_150ms_traces << ",\n";
	out << "    \"honest_clumped_total_commands\": " << p_s2.honest_clumped_total_commands << ",\n";
	out << "    \"leaky_bucket_honest_false_positives\": " << p_s2.leaky_bucket_honest_false_positives << ",\n";
	out << "    \"zero_burst_trap_false_positives\": " << p_s2.zero_burst_trap_false_positives << ",\n";
	out << "    \"speedhack_plus5pct_traces\": " << p_s2.speedhack_plus5pct_traces << ",\n";
	out << "    \"leaky_bucket_speedhack_traces_caught\": " << p_s2.leaky_bucket_speedhack_traces_caught << ",\n";
	out << "    \"max_policed_effective_hz\": " << fmt_fix(p_s2.max_policed_effective_hz, 4) << "\n";
	out << "  },\n";

	out << "  \"suite3_dual_trajectory_causal_light_cone_rollback\": {\n";
	out << "    \"lthash_homomorphism_checks\": " << p_s3.lthash_homomorphism_checks << ",\n";
	out << "    \"naive_unindexed_xor_cancelled_duplicates\": " << (p_s3.naive_unindexed_xor_cancelled_duplicates ? "true" : "false") << ",\n";
	out << "    \"total_trials\": " << p_s3.total_trials << ",\n";
	out << "    \"avoided_old_trials\": " << p_s3.avoided_old_trials << ",\n";
	out << "    \"created_new_trials\": " << p_s3.created_new_trials << ",\n";
	out << "    \"multi_hop_chain_trials\": " << p_s3.multi_hop_chain_trials << ",\n";
	out << "    \"old_union_new_exact_state_matches\": " << p_s3.old_union_new_exact_state_matches << ",\n";
	out << "    \"old_union_new_exact_lthash_matches\": " << p_s3.old_union_new_exact_lthash_matches << ",\n";
	out << "    \"old_only_desync_trials\": " << p_s3.old_only_desync_trials << ",\n";
	out << "    \"new_only_desync_trials\": " << p_s3.new_only_desync_trials << ",\n";
	out << "    \"avoided_old_new_only_desyncs\": " << p_s3.avoided_old_new_only_desyncs << ",\n";
	out << "    \"created_new_old_only_desyncs\": " << p_s3.created_new_old_only_desyncs << ",\n";
	out << "    \"multi_hop_old_only_desyncs\": " << p_s3.multi_hop_old_only_desyncs << ",\n";
	out << "    \"multi_hop_new_only_desyncs\": " << p_s3.multi_hop_new_only_desyncs << ",\n";
	out << "    \"min_multi_hop_depth_observed\": " << p_s3.min_multi_hop_depth_observed << ",\n";
	out << "    \"full_world_total_body_steps\": " << p_s3.full_world_total_body_steps << ",\n";
	out << "    \"light_cone_total_body_steps\": " << p_s3.light_cone_total_body_steps << ",\n";
	out << "    \"body_step_reduction_ratio\": " << fmt_fix(p_s3.body_step_reduction_ratio, 4) << "\n";
	out << "  },\n";

	out << "  \"suite4_negative_mutations\": {\n";
	out << "    \"total_mutations\": " << p_s4.mutations.size() << ",\n";
	int caught_n = 0;
	for (const MutationRecord &m : p_s4.mutations) {
		if (m.caught) {
			++caught_n;
		}
	}
	out << "    \"caught_mutations\": " << caught_n << ",\n";
	out << "    \"mutations\": [\n";
	for (size_t i = 0U; i < p_s4.mutations.size(); ++i) {
		out << "      { \"name\": \"" << p_s4.mutations[i].name
			<< "\", \"caught\": " << (p_s4.mutations[i].caught ? "true" : "false")
			<< ", \"detail\": \"" << p_s4.mutations[i].detail << "\" }"
			<< (i + 1U < p_s4.mutations.size() ? "," : "") << "\n";
	}
	out << "    ]\n";
	out << "  },\n";

	out << "  \"decision_summary\": {\n";
	out << "    \"morton_quadtree_schmitt_aoi_and_minkowski_fog_of_war\": \"ADOPT_CANDIDATE_UPSTREAM_SPATIAL_FILTER_FOR_MATHDOT_NETWORK\",\n";
	out << "    \"pontryagin_damped_reachability_and_leaky_bucket_cadence\": \"ADOPT_CANDIDATE_SERVER_AUTHORITY_VALIDATOR\",\n";
	out << "    \"old_union_new_causal_light_cone_rollback_with_lthash256\": \"ADOPT_CANDIDATE_PARTIAL_ROLLBACK_KERNEL\",\n";
	out << "    \"duplicate_state_coder_iblt_diff_or_block_repair\": \"REFUSE_ALREADY_COVERED_BY_MATHDOT_NETWORK\",\n";
	out << "    \"single_threshold_aoi_naive_speed_cap_one_sided_rollback\": \"REFUSE_PROVEN_FAILURE_MODES\",\n";
	out << "    \"jolt_3d_manifold_warm_start_partial_rollback\": \"HOLD_REQUIRES_SOLVER_CACHE_ISOLATION_STUDY\"\n";
	out << "  }\n";
	out << "}\n";

	return out.good();
}

} // namespace

int main(int argc, char **argv) {
	std::string json_out_path;
	for (int i = 1; i < argc; ++i) {
		const std::string arg(argv[i]);
		if ((arg == "--write-json" || arg == "--json-out") && i + 1 < argc) {
			json_out_path = argv[++i];
		}
	}

	TestHarness harness;
	const Suite1Summary s1 = run_suite1(harness);
	const Suite2Summary s2 = run_suite2(harness);
	const Suite3Summary s3 = run_suite3(harness);
	const Suite4Summary s4 = run_suite4(harness, s1, s2, s3);
	harness.check(s4.mutations.size() == 10U, "Suite4: executed all 10 live negative mutation controls");

	if (!json_out_path.empty()) {
		const bool wrote = write_results_json(json_out_path, harness, s1, s2, s3, s4);
		if (!wrote) {
			++harness.failures;
			std::cerr << "[FAIL] Unable to write JSON output to " << json_out_path << "\n";
		}
	}

	std::cout << std::fixed << std::setprecision(4);
	std::cout << "[Suite 1] Morton Quadtree & Schmitt/Minkowski AoI: 2D="
			  << s1.morton_2d_bijection_exact << "/" << s1.morton_2d_bijection_trials
			  << ", 3D=" << s1.morton_3d_bijection_exact << "/" << s1.morton_3d_bijection_trials
			  << ", Quadtree recall=" << s1.quadtree_recall_pct << "% ("
			  << s1.quadtree_bruteforce_check_reduction_ratio << "x check pruning)\n"
			  << "  Schmitt chatter suppression=" << s1.schmitt_chatter_suppression_ratio
			  << "x (" << s1.single_threshold_transitions << " -> " << s1.schmitt_transitions
			  << " transitions), rear acoustic=" << s1.rear_ambush_detected_with_acoustic
			  << "/16, Minkowski corner pop-in=" << s1.minkowski_horizon_pop_in_events
			  << "/120 (center-ray=" << s1.center_ray_zero_horizon_pop_in_events
			  << "/120), wallhack leaks=" << s1.minkowski_horizon_wallhack_leaks << "/120\n";

	std::cout << "[Suite 2] Pontryagin Kinematics & Leaky-Bucket Cadence: closed-form err="
			  << fmt_sci(s2.max_closed_form_vs_unrolled_err_m, 2)
			  << " m, honest knockback FP=" << s2.pontryagin_honest_false_positives
			  << "/500 (naive=" << s2.naive_speed_cap_knockback_false_positives << "/500), "
			  << "instant-dash caught=" << s2.pontryagin_instant_dash_caught
			  << "/100 (naive=" << s2.naive_speed_cap_instant_dash_caught << "/100)\n"
			  << "  150ms clump FP=" << s2.leaky_bucket_honest_false_positives
			  << "/" << s2.honest_clumped_total_commands
			  << " (zero-burst trap=" << s2.zero_burst_trap_false_positives
			  << "), +5% speedhack caught=" << s2.leaky_bucket_speedhack_traces_caught
			  << "/100 (max eff Hz=" << s2.max_policed_effective_hz << ")\n";

	std::cout << "[Suite 3] Old U New Causal Light-Cone Rollback: exact state="
			  << s3.old_union_new_exact_state_matches << "/" << s3.total_trials
			  << ", exact LtHash256=" << s3.old_union_new_exact_lthash_matches << "/" << s3.total_trials
			  << ", body-step reduction=" << s3.body_step_reduction_ratio << "x ("
			  << s3.full_world_total_body_steps << " -> " << s3.light_cone_total_body_steps
			  << "), Old-Only desyncs=" << s3.old_only_desync_trials
			  << ", New-Only desyncs=" << s3.new_only_desync_trials << "\n";

	int caught_count = 0;
	for (const MutationRecord &m : s4.mutations) {
		if (m.caught) {
			++caught_count;
		}
	}
	std::cout << "[Suite 4] Live -DNDEBUG Negative Mutations Caught: "
			  << caught_count << "/" << s4.mutations.size() << "\n";
	std::cout << "[Total] Assertions: " << harness.assertions
			  << ", Failures: " << harness.failures << "\n";

	return (harness.failures == 0) ? 0 : 1;
}
