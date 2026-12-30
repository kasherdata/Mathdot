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

// Standalone C++17 verification, benchmark, and negative-mutation harness for
// the bandwidth-constrained AoI knapsack scheduling, closed-loop kinematic &
// SO(3) manifold compression, and cross-tick diagonally interleaved Cauchy
// Reed-Solomon erasure coding witness (`bandwidth_sync.h`).
//
// Intentionally omits <cassert> so every positive invariant and all 10 live
// negative mutation controls remain active under -O2 -DNDEBUG.

#include "bandwidth_sync.h"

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

using namespace mathdot_bandwidth;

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
	uint64_t state = 0x6a09e667f3bcc908ULL;

	explicit DeterministicRng(uint64_t p_seed = 0x6a09e667f3bcc908ULL) : state(p_seed) {}

	uint64_t next_u64() {
		state += 0x9e3779b97f4a7c15ULL;
		return splitmix64(state);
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

	// Uniform Haar random unit quaternion on S^3 via Shoemake's cylindrical map.
	Quat next_haar_quat() {
		const double u1 = next_unit();
		const double u2 = 2.0 * kPi * next_unit();
		const double u3 = 2.0 * kPi * next_unit();
		const double s1 = std::sqrt(1.0 - u1);
		const double s2 = std::sqrt(u1);
		return quat_normalize(Quat(
				s2 * std::cos(u3),
				s1 * std::sin(u2),
				s1 * std::cos(u2),
				s2 * std::sin(u3)));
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
// Suite 1 — Whittle/AoI Priority Scheduling & 0-1 Knapsack MTU Packet Packing
//==============================================================================

struct Suite1Summary {
	int dp_bruteforce_trials = 0;
	double max_dp_vs_bruteforce_err = 0.0;
	int approx_trials = 0;
	double min_mod_greedy_over_dp_ratio = 1.0;
	double mean_mod_greedy_over_dp_ratio = 0.0;
	double min_naive_greedy_over_dp_ratio = 1.0;
	double whale_trap_dp_utility = 0.0;
	double whale_trap_mod_greedy_utility = 0.0;
	double whale_trap_naive_greedy_utility = 0.0;
	double whittle_dp_mover_rmse_m = 0.0;
	double whittle_mod_greedy_mover_rmse_m = 0.0;
	double pure_aoi_mover_rmse_m = 0.0;
	double round_robin_mover_rmse_m = 0.0;
	double pure_aoi_vs_whittle_rmse_ratio = 0.0;
	double round_robin_vs_whittle_rmse_ratio = 0.0;
};

Suite1Summary run_suite1(TestHarness &r_h) {
	Suite1Summary s;

	// 1A. Certify exact 0-1 Knapsack DP against O(2^N) brute-force enumeration.
	{
		DeterministicRng rng(0x1111222233334444ULL);
		constexpr int kTrials = 64;
		constexpr int kItems = 13;
		constexpr int kBudget = 240;

		for (int t = 0; t < kTrials; ++t) {
			std::vector<KnapsackItem> items;
			items.reserve(kItems);
			for (int i = 0; i < kItems; ++i) {
				const int b = rng.next_int(8, 96);
				const double u = std::round(rng.next_range(0.25, 80.0) * 1000.0) * 0.001 +
						static_cast<double>(i) * 1e-6;
				items.push_back({ static_cast<uint32_t>(i + 1), b, u });
			}

			const KnapsackResult dp_res = MtuKnapsackScheduler::pack_exact_dp(items, kBudget);
			double best_bf = 0.0;
			const uint32_t total_masks = 1U << static_cast<uint32_t>(kItems);
			for (uint32_t mask = 0U; mask < total_masks; ++mask) {
				int w_sum = 0;
				double u_sum = 0.0;
				for (int i = 0; i < kItems; ++i) {
					if ((mask & (1U << static_cast<uint32_t>(i))) != 0U) {
						w_sum += items[static_cast<size_t>(i)].bytes;
						u_sum += items[static_cast<size_t>(i)].utility;
					}
				}
				if (w_sum <= kBudget && u_sum > best_bf) {
					best_bf = u_sum;
				}
			}

			s.max_dp_vs_bruteforce_err = std::max(
					s.max_dp_vs_bruteforce_err,
					std::abs(dp_res.total_utility - best_bf));
			r_h.check(dp_res.used_bytes <= kBudget, "Suite1A: DP respects MTU byte cap");
			++s.dp_bruteforce_trials;
		}
		r_h.check(s.max_dp_vs_bruteforce_err <= 1e-10,
				"Suite1A: Exact 0-1 Knapsack DP matches exhaustive 2^N optimum across 64 trials");
	}

	// 1B. Certify 1/2-approximation guarantee of whale-guarded modified greedy
	// vs naive density greedy across 256 randomized + whale-trap 1,200 B instances.
	{
		DeterministicRng rng(0x2222333344445555ULL);
		constexpr int kTrials = 256;
		constexpr int kMtu = MtuKnapsackScheduler::kDefaultUdpMtuBytes;
		double sum_mod_ratio = 0.0;

		// Explicit canonical whale-starvation benchmark under 1,200 B MTU:
		// 12 B crumb (u = 2.0, density = 0.1667/B) vs 1,196 B keyframe whale (u = 190.0, density = 0.1589/B).
		{
			const std::vector<KnapsackItem> whale_instance = {
				{ 1U, 12, 2.0 },
				{ 2U, 1196, 190.0 }
			};
			const KnapsackResult dp_w = MtuKnapsackScheduler::pack_exact_dp(whale_instance, kMtu);
			const KnapsackResult mod_w = MtuKnapsackScheduler::pack_modified_greedy_whale_guarded(whale_instance, kMtu);
			const KnapsackResult naive_w = MtuKnapsackScheduler::pack_naive_density_greedy(whale_instance, kMtu);

			s.whale_trap_dp_utility = dp_w.total_utility;
			s.whale_trap_mod_greedy_utility = mod_w.total_utility;
			s.whale_trap_naive_greedy_utility = naive_w.total_utility;

			r_h.check(std::abs(dp_w.total_utility - 190.0) <= 1e-12, "Suite1B: DP picks 1,196 B whale");
			r_h.check(std::abs(mod_w.total_utility - 190.0) <= 1e-12,
					"Suite1B: Whale-guarded modified greedy recovers 1,196 B whale");
			r_h.check(naive_w.total_utility < 3.0,
					"Suite1B: Naive density greedy starves 1,196 B whale behind 12 B crumb");
		}

		for (int t = 0; t < kTrials; ++t) {
			std::vector<KnapsackItem> items;
			if (t % 16 == 0) {
				// Whale-starvation adversarial instances: tiny high-density crumb vs near-MTU whale.
				const int crumb_b = 8 + (t % 7);
				items.push_back({ 1U, crumb_b, 2.0 + 0.05 * static_cast<double>(t % 5) });
				items.push_back({ 2U, kMtu - crumb_b + 4, 190.0 });
			} else if (t % 8 == 0) {
				// Adversarial tight-split instances near 1/2 approximation boundary.
				const int half_plus = 601 + (t % 7) * 15;
				const double eps = 0.01 * static_cast<double>((t % 5) + 1);
				items.push_back({ 1U, 10 + (t % 9), 2.5 + eps });
				items.push_back({ 2U, half_plus, 100.0 });
				items.push_back({ 3U, kMtu - 4, 195.0 - static_cast<double>(t % 11) });
				for (int j = 0; j < 6; ++j) {
					items.push_back({ static_cast<uint32_t>(4 + j),
							rng.next_int(600, 1198),
							rng.next_range(40.0, 180.0) });
				}
			} else {
				const int count = rng.next_int(20, 60);
				for (int j = 0; j < count; ++j) {
					const int b = (j % 12 == 0) ? rng.next_int(700, 1196) : rng.next_int(6, 140);
					const double u = rng.next_range(0.05, 120.0);
					items.push_back({ static_cast<uint32_t>(j + 1), b, u });
				}
			}

			const KnapsackResult dp_r = MtuKnapsackScheduler::pack_exact_dp(items, kMtu);
			const KnapsackResult mod_r = MtuKnapsackScheduler::pack_modified_greedy_whale_guarded(items, kMtu);
			const KnapsackResult naive_r = MtuKnapsackScheduler::pack_naive_density_greedy(items, kMtu);

			r_h.check(mod_r.used_bytes <= kMtu && naive_r.used_bytes <= kMtu,
					"Suite1B: Greedy schedulers respect 1,200 B MTU");
			if (dp_r.total_utility > 1e-12) {
				const double mod_ratio = mod_r.total_utility / dp_r.total_utility;
				const double naive_ratio = naive_r.total_utility / dp_r.total_utility;
				s.min_mod_greedy_over_dp_ratio = std::min(s.min_mod_greedy_over_dp_ratio, mod_ratio);
				s.min_naive_greedy_over_dp_ratio = std::min(s.min_naive_greedy_over_dp_ratio, naive_ratio);
				sum_mod_ratio += mod_ratio;
				++s.approx_trials;
			}
		}
		s.mean_mod_greedy_over_dp_ratio = sum_mod_ratio / static_cast<double>(std::max(1, s.approx_trials));
		r_h.check(s.min_mod_greedy_over_dp_ratio >= 0.5 - 1e-12,
				"Suite1B: Whale-guarded modified greedy satisfies >= 0.5 * U_OPT across all 256 trials");
		r_h.check(s.mean_mod_greedy_over_dp_ratio > 0.98,
				"Suite1B: Whale-guarded modified greedy achieves > 98% mean optimality");
		r_h.check(s.min_naive_greedy_over_dp_ratio < 0.05,
				"Suite1B: Naive density greedy drops below 5% of U_OPT on whale-trap instances");
	}

	// 1C. 300-tick 60 Hz closed-loop 180-entity 1,200 B MTU broadcast tracking simulation:
	// 36 high-speed maneuvering movers + 144 stationary/slow ambient props under 5% packet loss.
	{
		constexpr int kNumEntities = 180;
		constexpr int kNumMovers = 36;
		constexpr int kTicks = 300;
		constexpr double kDt = 1.0 / 60.0;
		constexpr int kMtu = MtuKnapsackScheduler::kDefaultUdpMtuBytes;

		struct TrueEntity {
			bool is_mover = false;
			int payload_bytes = 24;
			double aoi_weight = 1.0;
			double loss_prob = 0.05;
			Vec3 base_pos;
			double radius = 0.0;
			double omega = 0.0;
			double phase = 0.0;
			double z_amp = 0.0;

			void eval_kinematics(int p_tick, Vec3 &r_pos, Vec3 &r_vel, Vec3 &r_acc) const {
				if (!is_mover) {
					r_pos = base_pos;
					r_vel = Vec3(0.0, 0.0, 0.0);
					r_acc = Vec3(0.0, 0.0, 0.0);
					return;
				}
				const double t = static_cast<double>(p_tick) * kDt;
				const double ang = omega * t + phase;
				const double ca = std::cos(ang);
				const double sa = std::sin(ang);
				const double cz = std::cos(1.7 * ang);
				const double sz = std::sin(1.7 * ang);

				r_pos = base_pos + Vec3(radius * ca, radius * sa, z_amp * sz);
				r_vel = Vec3(-radius * omega * sa, radius * omega * ca, 1.7 * z_amp * omega * cz);
				r_acc = Vec3(
						-radius * omega * omega * ca,
						-radius * omega * omega * sa,
						-2.89 * z_amp * omega * omega * sz);
			}
		};

		std::vector<TrueEntity> world(kNumEntities);
		DeterministicRng init_rng(0x3333444455556666ULL);
		for (int i = 0; i < kNumEntities; ++i) {
			TrueEntity &e = world[static_cast<size_t>(i)];
			e.is_mover = (i < kNumMovers);
			e.base_pos = Vec3(
					init_rng.next_range(-80.0, 80.0),
					init_rng.next_range(-80.0, 80.0),
					init_rng.next_range(0.0, 15.0));
			if (e.is_mover) {
				// 36 movers at 32-48 B each => ~1,440 B/tick needed for movers alone (> 1,200 B MTU),
				// while 144 props compete for the same 1,200 B packet!
				e.payload_bytes = init_rng.next_int(32, 48);
				e.aoi_weight = init_rng.next_range(0.8, 1.5);
				e.radius = init_rng.next_range(6.0, 12.0);
				e.omega = init_rng.next_range(2.2, 3.4); // ~18-35 m/s speed, 40-110 m/s^2 centripetal accel
				e.phase = init_rng.next_range(0.0, 2.0 * kPi);
				e.z_amp = init_rng.next_range(1.0, 3.0);
			} else {
				e.payload_bytes = init_rng.next_int(20, 36);
				e.aoi_weight = init_rng.next_range(0.3, 1.0);
			}
		}

		// Pre-draw identical per-(tick, entity) independent Bernoulli reception outcomes across policies.
		std::vector<uint8_t> delivered_draw(static_cast<size_t>(kTicks * kNumEntities), 1U);
		{
			DeterministicRng ch_rng(0x4444555566667777ULL);
			for (int t = 0; t < kTicks; ++t) {
				for (int i = 0; i < kNumEntities; ++i) {
					delivered_draw[static_cast<size_t>(t * kNumEntities + i)] =
							(ch_rng.next_unit() >= world[static_cast<size_t>(i)].loss_prob) ? 1U : 0U;
				}
			}
		}

		auto simulate_policy = [&](int p_policy_id) -> double {
			struct ClientTrack {
				int last_sync_tick = 0;
				Vec3 last_pos;
				Vec3 last_vel;
			};
			std::vector<ClientTrack> client(kNumEntities);
			for (int i = 0; i < kNumEntities; ++i) {
				Vec3 p0, v0, a0;
				world[static_cast<size_t>(i)].eval_kinematics(0, p0, v0, a0);
				client[static_cast<size_t>(i)] = { 0, p0, v0 };
			}

			size_t rr_cursor = 0U;
			WhittleAoIWeights weights;
			weights.dt_sec = kDt;

			double mover_sq_err_sum = 0.0;
			int64_t mover_samples = 0;

			for (int t = 1; t < kTicks; ++t) {
				std::vector<AoIKinematicEntity> snapshot;
				snapshot.reserve(kNumEntities);
				std::vector<Vec3> cur_pos(kNumEntities), cur_vel(kNumEntities), cur_acc(kNumEntities);

				for (int i = 0; i < kNumEntities; ++i) {
					const size_t iu = static_cast<size_t>(i);
					world[iu].eval_kinematics(t, cur_pos[iu], cur_vel[iu], cur_acc[iu]);
					const int age = std::max(1, t - client[iu].last_sync_tick);
					const Vec3 dead_reckoned =
							client[iu].last_pos + client[iu].last_vel * (static_cast<double>(age) * kDt);
					const double dr_err = norm3(cur_pos[iu] - dead_reckoned);

					AoIKinematicEntity cand;
					cand.entity_id = static_cast<uint32_t>(i);
					cand.payload_bytes = world[iu].payload_bytes;
					cand.age_ticks = age;
					cand.aoi_weight = world[iu].aoi_weight;
					cand.dead_reckoning_pos_err = dr_err;
					cand.dead_reckoning_ang_err_rad = 0.0;
					cand.speed_mps = norm3(cur_vel[iu]);
					cand.accel_mps2 = norm3(cur_acc[iu]);
					cand.loss_prob = world[iu].loss_prob;
					snapshot.push_back(cand);
				}

				KnapsackResult packed;
				if (p_policy_id == 0) {
					packed = MtuKnapsackScheduler::pack_exact_dp(
							MtuKnapsackScheduler::build_whittle_items(snapshot, weights), kMtu);
				} else if (p_policy_id == 1) {
					packed = MtuKnapsackScheduler::pack_modified_greedy_whale_guarded(
							MtuKnapsackScheduler::build_whittle_items(snapshot, weights), kMtu);
				} else if (p_policy_id == 2) {
					packed = MtuKnapsackScheduler::pack_pure_aoi(snapshot, kMtu, weights);
				} else {
					packed = MtuKnapsackScheduler::pack_round_robin(snapshot, kMtu, rr_cursor, weights);
				}

				for (uint32_t eid : packed.selected_ids) {
					const size_t iu = static_cast<size_t>(eid);
					if (delivered_draw[static_cast<size_t>(t * kNumEntities) + iu] != 0U) {
						client[iu].last_sync_tick = t;
						client[iu].last_pos = cur_pos[iu];
						client[iu].last_vel = cur_vel[iu];
					}
				}

				for (int i = 0; i < kNumMovers; ++i) {
					const size_t iu = static_cast<size_t>(i);
					const int age_after = t - client[iu].last_sync_tick;
					const Vec3 est =
							client[iu].last_pos + client[iu].last_vel * (static_cast<double>(age_after) * kDt);
					mover_sq_err_sum += norm_sq3(cur_pos[iu] - est);
					++mover_samples;
				}
			}
			return std::sqrt(mover_sq_err_sum / static_cast<double>(std::max<int64_t>(1, mover_samples)));
		};

		s.whittle_dp_mover_rmse_m = simulate_policy(0);
		s.whittle_mod_greedy_mover_rmse_m = simulate_policy(1);
		s.pure_aoi_mover_rmse_m = simulate_policy(2);
		s.round_robin_mover_rmse_m = simulate_policy(3);

		s.pure_aoi_vs_whittle_rmse_ratio =
				s.pure_aoi_mover_rmse_m / std::max(1e-12, s.whittle_mod_greedy_mover_rmse_m);
		s.round_robin_vs_whittle_rmse_ratio =
				s.round_robin_mover_rmse_m / std::max(1e-12, s.whittle_mod_greedy_mover_rmse_m);

		r_h.check(std::abs(s.whittle_mod_greedy_mover_rmse_m - s.whittle_dp_mover_rmse_m) /
						std::max(1e-9, s.whittle_dp_mover_rmse_m) < 0.03,
				"Suite1C: Whale-guarded modified greedy tracks within 3% RMSE of exact DP");
		r_h.check(s.pure_aoi_vs_whittle_rmse_ratio > 5.0,
				"Suite1C: Whittle/AoI kinematic scheduling achieves > 5x lower mover RMSE than pure-AoI");
		r_h.check(s.round_robin_vs_whittle_rmse_ratio > 5.0,
				"Suite1C: Whittle/AoI kinematic scheduling achieves > 5x lower mover RMSE than round-robin");
	}

	return s;
}

//==============================================================================
// Suite 2 — Closed-Loop Kinematic DPCM (0 Drift) & Manifold SO(3) Coding
//==============================================================================

struct Suite2Summary {
	int haar_quat_samples = 0;
	double smallest_three_max_err_deg = 0.0;
	double smallest_three_rms_err_deg = 0.0;
	double near_180_smallest_three_max_err_deg = 0.0;
	double near_180_drop_qw_trap_max_err_deg = 0.0;
	int antipodal_canonical_mismatches = 0;
	double missing_antipodal_trap_err_deg = 0.0;
	int closed_loop_ticks = 0;
	double closed_loop_max_pos_axis_err_m = 0.0;
	double closed_loop_max_rot_err_deg = 0.0;
	double open_loop_drift_after_3600_ticks_m = 0.0;
	double raw_pose_bytes_per_entity = 28.0; // 3x4 B float32 pos + 4x4 B float32 quat
	double closed_loop_moving_avg_packet_bytes = 0.0;
	double closed_loop_moving_avg_entity_bytes = 0.0;
	double closed_loop_stationary_avg_entity_bytes = 0.0;
	double moving_entity_compression_ratio = 0.0;
	double zenith_so3_tangent_err_deg = 0.0;
	double zenith_euler_gimbal_trap_err_deg = 0.0;
	double teleport_keyframe_escape_err_m = 0.0;
	double teleport_int16_wrap_trap_err_m = 0.0;
};

Suite2Summary run_suite2(TestHarness &r_h) {
	Suite2Summary s;

	// 2A. SmallestThreeQuat32 accuracy across 10,000 Haar-uniform SO(3) samples,
	// 1,000 antipodal (q, -q) equivalences, and near-180 deg boundary rotations.
	{
		DeterministicRng rng(0x5555666677778888ULL);
		constexpr int kSamples = 10000;
		double sq_deg_sum = 0.0;

		for (int i = 0; i < kSamples; ++i) {
			const Quat q = rng.next_haar_quat();
			const uint32_t packed = SmallestThreeQuat32::encode(q);
			const Quat q_dec = SmallestThreeQuat32::decode(packed);
			const double err_deg = geodesic_angle_deg(q, q_dec);
			s.smallest_three_max_err_deg = std::max(s.smallest_three_max_err_deg, err_deg);
			sq_deg_sum += err_deg * err_deg;
			++s.haar_quat_samples;

			if (i < 1000) {
				const uint32_t packed_neg = SmallestThreeQuat32::encode(-q);
				if (packed != packed_neg) {
					++s.antipodal_canonical_mismatches;
				}
			}
		}
		s.smallest_three_rms_err_deg = std::sqrt(sq_deg_sum / static_cast<double>(kSamples));

		// Near-180 deg rotation sweep: compare SmallestThreeQuat32 vs naive drop-q_w trap.
		for (int i = 0; i < 200; ++i) {
			const Vec3 raw_axis(
					rng.next_range(-1.0, 1.0) + 0.05,
					rng.next_range(-1.0, 1.0) - 0.03,
					rng.next_range(-1.0, 1.0) + 0.07);
			const Vec3 axis = raw_axis * (1.0 / std::max(1e-9, norm3(raw_axis)));
			const double theta = (179.5 + 0.49 * (static_cast<double>(i) / 199.0)) * (kPi / 180.0);
			const Quat q180 = so3_exp(axis * theta);

			const Quat st_dec = SmallestThreeQuat32::decode(SmallestThreeQuat32::encode(q180));
			const Quat qw_dec = SmallestThreeQuat32::decode_drop_qw_trap(
					SmallestThreeQuat32::encode_drop_qw_trap(q180));

			s.near_180_smallest_three_max_err_deg =
					std::max(s.near_180_smallest_three_max_err_deg, geodesic_angle_deg(q180, st_dec));
			s.near_180_drop_qw_trap_max_err_deg =
					std::max(s.near_180_drop_qw_trap_max_err_deg, geodesic_angle_deg(q180, qw_dec));
		}

		// Missing antipodal sign canonicalization trap on (-cos 45, -sin 45, 0, 0).
		{
			const Quat q_anti(-kInvSqrt2, -kInvSqrt2, 0.0, 0.0);
			const Quat dec_bad = SmallestThreeQuat32::decode(
					SmallestThreeQuat32::encode_missing_antipodal_trap(q_anti));
			s.missing_antipodal_trap_err_deg = geodesic_angle_deg(q_anti, dec_bad);
		}

		r_h.check(s.antipodal_canonical_mismatches == 0,
				"Suite2A: SmallestThreeQuat32 maps q and -q to identical 32-bit codewords (1000/1000)");
		r_h.check(s.smallest_three_max_err_deg < 0.28,
				"Suite2A: SmallestThreeQuat32 max geodesic error < 0.28 deg across 10,000 Haar samples");
		r_h.check(s.near_180_smallest_three_max_err_deg < 0.28,
				"Suite2A: SmallestThreeQuat32 remains < 0.28 deg near 180 deg rotations");
		r_h.check(s.near_180_drop_qw_trap_max_err_deg > 4.5,
				"Suite2A: Naive drop-q_w quantization blows up > 4.5 deg near 180 deg");
		r_h.check(s.missing_antipodal_trap_err_deg > 179.0,
				"Suite2A: Missing antipodal canonicalization causes ~180 deg hemisphere flip");
	}

	// 2B. ZigZag + unsigned LEB128 boundary round-trip & malformed overflow defense.
	{
		const std::array<int64_t, 13> cases = {
			0, -1, 1, -2, 2, -64, 63, -65, 64,
			std::numeric_limits<int32_t>::min(),
			std::numeric_limits<int32_t>::max(),
			std::numeric_limits<int64_t>::min(),
			std::numeric_limits<int64_t>::max()
		};
		bool all_ok = true;
		for (int64_t v : cases) {
			std::vector<uint8_t> buf;
			append_zigzag_leb128(buf, v);
			size_t off = 0U;
			int64_t dec = 0;
			if (!read_zigzag_leb128(buf.data(), buf.size(), off, dec) ||
					off != buf.size() || dec != v ||
					buf.size() != zigzag_leb128_byte_size(v)) {
				all_ok = false;
			}
		}
		r_h.check(all_ok, "Suite2B: 64-bit ZigZag + ULEB128 exact round-trip including INT64_MIN/MAX");

		// Reject 10th byte with >1 payload bit (> 64 bits).
		const std::vector<uint8_t> bad_overflow = {
			0x80U, 0x80U, 0x80U, 0x80U, 0x80U, 0x80U, 0x80U, 0x80U, 0x80U, 0x02U
		};
		size_t bad_off = 0U;
		uint64_t dummy = 0ULL;
		r_h.check(!read_uleb128(bad_overflow.data(), bad_overflow.size(), bad_off, dummy),
				"Suite2B: ULEB128 decoder rejects >64-bit overflow varint");
	}

	// 2C. 3,600-tick (60 s @ 60 Hz) closed-loop 6-DOF kinematic DPCM under 12% packet
	// drops and delayed ACKs vs open-loop delta accumulation drift.
	{
		ClosedLoopKinematicCoder3D::Config cfg;
		cfg.pos_step_m = 0.001; // 1 mm
		cfg.tangent_step_rad = 0.0005;
		ClosedLoopKinematicCoder3D encoder(cfg);
		ClosedLoopKinematicCoder3D decoder(cfg);

		OpenLoopDeltaTrap3D open_loop_trap;
		open_loop_trap.step_m = cfg.pos_step_m;

		DeterministicRng ch_rng(0x6666777788889999ULL);
		constexpr int kTicks = 3600;
		constexpr double kDt = 1.0 / 60.0;
		s.closed_loop_ticks = kTicks;

		std::vector<int64_t> pending_acks;
		int64_t moving_wire_bytes = 0;
		int64_t moving_entity_bytes = 0;
		int64_t moving_packets = 0;
		int decoded_count = 0;
		bool all_decodes_valid = true;

		Quat true_rot(1.0, 0.0, 0.0, 0.0);
		Vec3 creep_pos(0.0, 0.0, 0.0);

		for (int t = 0; t < kTicks; ++t) {
			// Deliver delayed ACKs (~5 ticks RTT) to encoder.
			while (!pending_acks.empty() && pending_acks.front() <= static_cast<int64_t>(t - 5)) {
				encoder.confirm_ack(pending_acks.front());
				pending_acks.erase(pending_acks.begin());
			}

			const double time_s = static_cast<double>(t) * kDt;
			const Vec3 true_pos(
					12.0 * std::cos(0.45 * time_s) + 0.00041 * static_cast<double>(t),
					12.0 * std::sin(0.45 * time_s) - 0.00039 * static_cast<double>(t),
					2.5 * std::sin(0.90 * time_s));
			const Vec3 body_omega(
					0.9 * std::cos(0.7 * time_s) * kDt,
					1.4 * kDt,
					0.6 * std::sin(1.1 * time_s) * kDt);
			true_rot = quat_normalize(quat_mul(true_rot, so3_exp(body_omega)));

			const std::vector<uint8_t> pkt = encoder.encode(t, { true_pos, true_rot });
			const size_t shared_hdr_bytes = uleb128_byte_size(static_cast<uint64_t>(t)) + 2U; // tick + lag1 + lag2
			moving_wire_bytes += static_cast<int64_t>(pkt.size());
			moving_entity_bytes += static_cast<int64_t>(pkt.size() - shared_hdr_bytes);
			++moving_packets;

			// Tick 0 always arrives to bootstrap; subsequent ticks experience 12% packet loss.
			const bool arrives = (t == 0) || (ch_rng.next_unit() >= 0.12);
			if (arrives) {
				int64_t dec_tick = -1;
				Pose3D dec_pose;
				if (!decoder.decode(pkt, dec_tick, dec_pose) || dec_tick != t) {
					all_decodes_valid = false;
				} else {
					++decoded_count;
					pending_acks.push_back(dec_tick);
					const double axis_err = std::max({
							std::abs(dec_pose.pos.x - true_pos.x),
							std::abs(dec_pose.pos.y - true_pos.y),
							std::abs(dec_pose.pos.z - true_pos.z) });
					const double rot_err_deg = geodesic_angle_deg(dec_pose.rot, true_rot);
					s.closed_loop_max_pos_axis_err_m = std::max(s.closed_loop_max_pos_axis_err_m, axis_err);
					s.closed_loop_max_rot_err_deg = std::max(s.closed_loop_max_rot_err_deg, rot_err_deg);
				}
			}

			// Open-loop delta trap on smooth sub-quantum creep + oscillation.
			creep_pos += Vec3(
					0.00042 + 0.00005 * std::sin(0.1 * static_cast<double>(t)),
					-0.00038,
					0.00036);
			const Vec3 open_recon = open_loop_trap.step_unreliable_drift(creep_pos);
			if (t == kTicks - 1) {
				s.open_loop_drift_after_3600_ticks_m = norm3(open_recon - creep_pos);
			}
		}

		// Measure stationary pose framing overhead over 200 ticks.
		{
			ClosedLoopKinematicCoder3D enc_idle(cfg);
			ClosedLoopKinematicCoder3D dec_idle(cfg);
			const Pose3D idle_pose{ Vec3(42.125, -17.500, 3.000), quat_from_euler_yxz(0.7, -0.3, 0.2) };
			int64_t idle_bytes = 0;
			for (int t = 0; t < 200; ++t) {
				const std::vector<uint8_t> pkt = enc_idle.encode(t, idle_pose);
				int64_t dt_out = -1;
				Pose3D dp_out;
				if (!dec_idle.decode(pkt, dt_out, dp_out)) {
					all_decodes_valid = false;
				}
				enc_idle.confirm_ack(t);
				if (t >= 2) {
					const size_t hdr_b = uleb128_byte_size(static_cast<uint64_t>(t)) + 2U;
					idle_bytes += static_cast<int64_t>(pkt.size() - hdr_b);
				}
			}
			s.closed_loop_stationary_avg_entity_bytes = static_cast<double>(idle_bytes) / 198.0;
		}

		s.closed_loop_moving_avg_packet_bytes =
				static_cast<double>(moving_wire_bytes) / static_cast<double>(std::max<int64_t>(1, moving_packets));
		s.closed_loop_moving_avg_entity_bytes =
				static_cast<double>(moving_entity_bytes) / static_cast<double>(std::max<int64_t>(1, moving_packets));
		s.moving_entity_compression_ratio =
				s.raw_pose_bytes_per_entity / std::max(1e-9, s.closed_loop_moving_avg_entity_bytes);

		r_h.check(all_decodes_valid && decoded_count > 3000,
				"Suite2C: Closed-loop kinematic DPCM decoded all surviving packets cleanly");
		r_h.check(s.closed_loop_max_pos_axis_err_m <= 0.500001 * cfg.pos_step_m,
				"Suite2C: Zero cumulative position drift (max axis error <= 0.5 * step_m across 3,600 ticks)");
		r_h.check(s.closed_loop_max_rot_err_deg < 0.30,
				"Suite2C: Bounded SO(3) closed-loop orientation error (< 0.30 deg across 3,600 ticks)");
		r_h.check(s.open_loop_drift_after_3600_ticks_m > 2.0,
				"Suite2C: Open-loop float delta coder drifts > 2.0 m (> 2,000x step) over 3,600 ticks");
		r_h.check(s.moving_entity_compression_ratio > 3.5 && s.closed_loop_stationary_avg_entity_bytes <= 1.05,
				"Suite2C: Per-entity 6-DOF payload compresses > 3.5x moving and 1.0 B (28x) stationary");
	}

	// 2D. Zenith +/-90 deg gimbal-lock pitch loop & +250 m respawn teleport escape.
	{
		// Smooth constant-rate 6.0 deg/tick (0.1047 rad/tick < 0.127 rad/tick Euler delta clamp!)
		// pitch maneuver straight over the +90 deg zenith (88 deg -> 160 deg across 12 ticks).
		Quat true_q = quat_from_euler_yxz(25.0 * (kPi / 180.0), 88.0 * (kPi / 180.0), 10.0 * (kPi / 180.0));
		Quat euler_track_q = true_q;

		ClosedLoopKinematicCoder3D enc_g, dec_g;
		Pose3D p_out;
		int64_t t_out = -1;
		const std::vector<uint8_t> pkt0 = enc_g.encode(0, { Vec3(0.0, 0.0, 0.0), true_q });
		r_h.check(dec_g.decode(pkt0, t_out, p_out), "Suite2D: Bootstrap pre-zenith pose");
		enc_g.confirm_ack(0);

		const Vec3 local_pitch_step(6.0 * (kPi / 180.0), 0.15 * (kPi / 180.0), 0.0);
		for (int step = 1; step <= 12; ++step) {
			true_q = quat_canonical(quat_mul(true_q, so3_exp(local_pitch_step)));
			euler_track_q = step_gimbal_euler_delta_trap(euler_track_q, true_q, 0.001);

			const std::vector<uint8_t> pkt_s = enc_g.encode(step, { Vec3(0.0, 0.0, 0.0), true_q });
			r_h.check(dec_g.decode(pkt_s, t_out, p_out), "Suite2D: Decode zenith loop pose");
			enc_g.confirm_ack(step);

			s.zenith_so3_tangent_err_deg =
					std::max(s.zenith_so3_tangent_err_deg, geodesic_angle_deg(p_out.rot, true_q));
			s.zenith_euler_gimbal_trap_err_deg =
					std::max(s.zenith_euler_gimbal_trap_err_deg, geodesic_angle_deg(euler_track_q, true_q));
		}

		r_h.check(s.zenith_so3_tangent_err_deg < 0.28,
				"Suite2D: Closed-loop SO(3) coder tracks +90 deg zenith pitch loop with < 0.28 deg error");
		r_h.check(s.zenith_euler_gimbal_trap_err_deg > 80.0,
				"Suite2D: Rate-limited modular Euler delta blows up > 80 deg pitching over +90 deg zenith");

		// +250.0 m single-tick respawn teleport: keyframe escape vs int16_t modular wrap.
		ClosedLoopKinematicCoder3D enc_tp, dec_tp;
		const Vec3 pre_tp(10.0, -5.0, 1.0);
		const Vec3 post_tp(260.0, -5.0, 1.0); // +250.0 m = +250,000 mm quanta
		const std::vector<uint8_t> tp0 = enc_tp.encode(0, { pre_tp, Quat() });
		r_h.check(dec_tp.decode(tp0, t_out, p_out), "Suite2D: Bootstrap pre-teleport pose");
		enc_tp.confirm_ack(0);

		uint8_t tp_flags = 0U;
		const std::vector<uint8_t> tp1 = enc_tp.encode(1, { post_tp, Quat() });
		r_h.check(dec_tp.decode(tp1, t_out, p_out, &tp_flags), "Suite2D: Decode teleport pose");
		r_h.check((tp_flags & ClosedLoopKinematicCoder3D::kFlagPosKeyframeEscape) != 0U,
				"Suite2D: +250 m teleport automatically triggers kFlagPosKeyframeEscape");

		s.teleport_keyframe_escape_err_m = norm3(p_out.pos - post_tp);
		const Vec3 wrapped_tp = step_unclamped_int16_teleport_trap(pre_tp, post_tp, 0.001);
		s.teleport_int16_wrap_trap_err_m = norm3(wrapped_tp - post_tp);

		r_h.check(s.teleport_keyframe_escape_err_m <= 0.000501,
				"Suite2D: Keyframe escape reconstructs +250 m teleport on exact tick (<= 0.5 mm error)");
		r_h.check(s.teleport_int16_wrap_trap_err_m > 250.0,
				"Suite2D: Narrow int16_t delta without keyframe escape wraps by > 250 m");
	}

	return s;
}

//==============================================================================
// Suite 3 — GF(2^8) (0x11D) Cauchy Reed-Solomon & Cross-Tick Sliding FEC
//==============================================================================

struct Suite3Summary {
	int gf256_nonzero_inverses_verified = 0;
	int gf256_mod256_bug_broken_inverses = 0;
	int gf256_mod256_bug_broken_products = 0;
	int cauchy_12_choose_8_patterns_tested = 0;
	int cauchy_12_choose_8_full_rank = 0;
	int cauchy_12_choose_8_exact_decodes = 0;
	int naive_vandermonde_12_choose_8_singular = 0;
	int blackout_4tick_sliding_recovered_shards = 0;
	int blackout_4tick_intra_block_recovered_shards = 0;
	int ge_total_source_shards = 0;
	double ge_raw_unprotected_delivery_pct = 0.0;
	double ge_dup_2x_delivery_pct = 0.0;
	double ge_intra_tick_block_fec_delivery_pct = 0.0;
	double ge_cross_tick_sliding_fec_delivery_pct = 0.0;
	double ge_intra_tick_wire_overhead_ratio = 0.0;
	double ge_cross_tick_wire_overhead_ratio = 0.0;
	double ge_dup_2x_wire_overhead_ratio = 2.0;
	double ge_sliding_fec_mean_recovery_lag_ticks = 0.0;
	double ge_arq_1rtt_mean_recovery_lag_ticks = 0.0;
};

Suite3Summary run_suite3(TestHarness &r_h) {
	Suite3Summary s;
	const Gf256Field &f = Gf256Field::instance();

	// 3A. Exhaustive GF(2^8) (0x11D) field axiom & mod-256 bug verification.
	{
		bool comm_ok = true;
		for (int a = 0; a < 256; ++a) {
			if (a > 0) {
				const uint8_t ua = static_cast<uint8_t>(a);
				if (f.mul(ua, f.inv(ua)) == 1U) {
					++s.gf256_nonzero_inverses_verified;
				}
				// Evaluate defective mod-256 inverse inside the true GF(2^8) field!
				if (f.mul(ua, f.inv_mod256_bug_trap(ua)) != 1U) {
					++s.gf256_mod256_bug_broken_inverses;
				}
			}
			for (int b = 0; b < 256; ++b) {
				const uint8_t ua = static_cast<uint8_t>(a);
				const uint8_t ub = static_cast<uint8_t>(b);
				if (f.mul(ua, ub) != f.mul(ub, ua)) {
					comm_ok = false;
				}
				if (a > 0 && b > 0 && f.mul_mod256_bug_trap(ua, ub) != f.mul(ua, ub)) {
					++s.gf256_mod256_bug_broken_products;
				}
			}
		}

		DeterministicRng rng(0x777788889999AAAAULL);
		bool dist_assoc_ok = true;
		for (int i = 0; i < 4096; ++i) {
			const uint8_t a = static_cast<uint8_t>(rng.next_u64() & 0xFFULL);
			const uint8_t b = static_cast<uint8_t>(rng.next_u64() & 0xFFULL);
			const uint8_t c = static_cast<uint8_t>(rng.next_u64() & 0xFFULL);
			if (f.mul(a, Gf256Field::add(b, c)) != Gf256Field::add(f.mul(a, b), f.mul(a, c))) {
				dist_assoc_ok = false;
			}
			if (f.mul(f.mul(a, b), c) != f.mul(a, f.mul(b, c))) {
				dist_assoc_ok = false;
			}
		}

		r_h.check(s.gf256_nonzero_inverses_verified == 255,
				"Suite3A: All 255 non-zero elements in GF(2^8) (0x11D) satisfy a * a^{-1} == 1");
		r_h.check(comm_ok && dist_assoc_ok,
				"Suite3A: GF(2^8) multiplication is commutative, associative, and distributive over XOR");
		r_h.check(s.gf256_mod256_bug_broken_inverses == 254 &&
						s.gf256_mod256_bug_broken_products == 32131,
				"Suite3A: Naive mod-256 exponent wrap breaks 254/255 inverses and 32,131/65,025 products");
	}

	// 3B. Exhaustive MDS verification across ALL C(12, 8) = 495 4-erasure patterns
	// for (k = 8, m = 4): Cauchy C_{r,c} = (r ^ (k + c))^{-1} vs naive [I_k ; V].
	{
		constexpr int kK = 8;
		constexpr int kM = 4;
		constexpr int kN = kK + kM;

		DeterministicRng rng(0x88889999AAAABBBBULL);
		std::vector<std::vector<uint8_t>> orig_data(kK);
		for (int c = 0; c < kK; ++c) {
			// Intentionally variable-length payloads (37..183 B) to exercise 4-byte length framing!
			const size_t len = static_cast<size_t>(37 + c * 19);
			orig_data[static_cast<size_t>(c)].resize(len);
			for (size_t j = 0U; j < len; ++j) {
				orig_data[static_cast<size_t>(c)][j] = static_cast<uint8_t>(rng.next_u64() & 0xFFULL);
			}
		}

		const std::vector<std::vector<uint8_t>> cauchy_par = CauchyGf256Codec::encode_parity(orig_data, kM, false);
		const std::vector<std::vector<uint8_t>> vand_par = CauchyGf256Codec::encode_parity(orig_data, kM, true);

		std::vector<std::vector<uint8_t>> all_cauchy = orig_data;
		all_cauchy.insert(all_cauchy.end(), cauchy_par.begin(), cauchy_par.end());

		std::vector<std::vector<uint8_t>> all_vand = orig_data;
		all_vand.insert(all_vand.end(), vand_par.begin(), vand_par.end());

		for (int e0 = 0; e0 < kN - 3; ++e0) {
			for (int e1 = e0 + 1; e1 < kN - 2; ++e1) {
				for (int e2 = e1 + 1; e2 < kN - 1; ++e2) {
					for (int e3 = e2 + 1; e3 < kN; ++e3) {
						++s.cauchy_12_choose_8_patterns_tested;
						std::vector<bool> present(kN, true);
						present[static_cast<size_t>(e0)] = false;
						present[static_cast<size_t>(e1)] = false;
						present[static_cast<size_t>(e2)] = false;
						present[static_cast<size_t>(e3)] = false;

						// Build explicit 8 x 8 surviving generator submatrix for rank check.
						std::vector<uint8_t> g_cauchy;
						std::vector<uint8_t> g_vand;
						g_cauchy.reserve(kK * kK);
						g_vand.reserve(kK * kK);
						for (int row = 0; row < kN; ++row) {
							if (!present[static_cast<size_t>(row)]) {
								continue;
							}
							for (int col = 0; col < kK; ++col) {
								if (row < kK) {
									const uint8_t id = (row == col) ? 1U : 0U;
									g_cauchy.push_back(id);
									g_vand.push_back(id);
								} else {
									g_cauchy.push_back(CauchyGf256Codec::cauchy_coeff(row - kK, col, kK));
									g_vand.push_back(CauchyGf256Codec::naive_vandermonde_coeff_trap(row - kK, col));
								}
							}
						}

						if (CauchyGf256Codec::matrix_rank(g_cauchy, kK, kK) == kK) {
							++s.cauchy_12_choose_8_full_rank;
						}
						if (CauchyGf256Codec::matrix_rank(g_vand, kK, kK) < kK) {
							++s.naive_vandermonde_12_choose_8_singular;
						}

						std::vector<std::vector<uint8_t>> rx = all_cauchy;
						for (int idx : { e0, e1, e2, e3 }) {
							rx[static_cast<size_t>(idx)].clear();
						}
						std::vector<std::vector<uint8_t>> rec;
						if (CauchyGf256Codec::decode_erasures(kK, kM, rx, present, rec, false) &&
								rec == orig_data) {
							++s.cauchy_12_choose_8_exact_decodes;
						}
					}
				}
			}
		}

		r_h.check(s.cauchy_12_choose_8_patterns_tested == 495 &&
						s.cauchy_12_choose_8_full_rank == 495 &&
						s.cauchy_12_choose_8_exact_decodes == 495,
				"Suite3B: Systematic Cauchy GF(2^8) is full-rank MDS and byte-exact across all 495/495 4-erasure patterns");
		r_h.check(s.naive_vandermonde_12_choose_8_singular > 0,
				"Suite3B: Naive systematic [I_k ; V] Vandermonde exhibits singular 8x8 submatrices over GF(2^8)");
	}

	// 3C. Cross-tick diagonally interleaved sliding Cauchy FEC vs intra-tick block FEC,
	// 2x same-tick duplication, and 1-RTT ARQ under:
	//   (i) Deterministic 4-consecutive-tick (24-packet) 100% burst blackout, and
	//   (ii) 2,000-tick (8,000-shard) tick-coherent Gilbert-Elliott Wi-Fi fade trace.
	{
		// (i) Isolated 4-consecutive-tick total blackout [ticks 20..23] with (k=4, m=2, stride=2).
		constexpr int kK = 4;
		constexpr int kM = 2;
		constexpr int kBlackoutStart = 20;
		constexpr int kBlackoutEnd = 23; // 4 full ticks = 16 source shards + 8 parity shards wiped out!
		constexpr int kTraceTicks = 40;

		CrossTickSlidingCauchyInterleaver sliding_bo(kK, kM, 2);
		std::vector<std::vector<std::vector<uint8_t>>> bo_truth(kTraceTicks);
		std::vector<std::vector<bool>> sliding_got(kTraceTicks, std::vector<bool>(kK, false));
		int intra_recovered_in_blackout = 0;

		for (int t = 0; t < kTraceTicks; ++t) {
			bo_truth[static_cast<size_t>(t)].resize(kK);
			for (int c = 0; c < kK; ++c) {
				bo_truth[static_cast<size_t>(t)][static_cast<size_t>(c)] = {
					static_cast<uint8_t>(t & 0xFF),
					static_cast<uint8_t>(c & 0xFF),
					static_cast<uint8_t>((t * 17 + c * 31) & 0xFF)
				};
			}

			const bool in_blackout = (t >= kBlackoutStart && t <= kBlackoutEnd);

			// Intra-tick block FEC: all 6 packets of tick t experience the blackout together.
			if (!in_blackout) {
				// Unaffected ticks arrive directly.
			} else {
				std::vector<std::vector<uint8_t>> blk_shards(kK + kM);
				std::vector<bool> blk_present(kK + kM, false); // all 6 dropped!
				std::vector<std::vector<uint8_t>> blk_rec;
				if (CauchyGf256Codec::decode_erasures(kK, kM, blk_shards, blk_present, blk_rec)) {
					intra_recovered_in_blackout += kK;
				}
			}

			// Cross-tick sliding Cauchy interleaver (stride = 2).
			const auto wire_pkts = sliding_bo.encode_tick(t, bo_truth[static_cast<size_t>(t)]);
			if (!in_blackout) {
				for (const auto &wp : wire_pkts) {
					const auto delivered = sliding_bo.receive_packet(wp);
					for (const auto &ds : delivered) {
						if (ds.source_tick >= kBlackoutStart && ds.source_tick <= kBlackoutEnd &&
								ds.payload == bo_truth[static_cast<size_t>(ds.source_tick)][static_cast<size_t>(ds.slot)]) {
							sliding_got[static_cast<size_t>(ds.source_tick)][static_cast<size_t>(ds.slot)] = true;
						}
					}
				}
			}
		}
		for (const auto &wp : sliding_bo.flush_tail_parities()) {
			const auto delivered = sliding_bo.receive_packet(wp);
			for (const auto &ds : delivered) {
				if (ds.source_tick >= kBlackoutStart && ds.source_tick <= kBlackoutEnd &&
						ds.payload == bo_truth[static_cast<size_t>(ds.source_tick)][static_cast<size_t>(ds.slot)]) {
					sliding_got[static_cast<size_t>(ds.source_tick)][static_cast<size_t>(ds.slot)] = true;
				}
			}
		}

		for (int t = kBlackoutStart; t <= kBlackoutEnd; ++t) {
			for (int c = 0; c < kK; ++c) {
				if (sliding_got[static_cast<size_t>(t)][static_cast<size_t>(c)]) {
					++s.blackout_4tick_sliding_recovered_shards;
				}
			}
		}
		s.blackout_4tick_intra_block_recovered_shards = intra_recovered_in_blackout;

		r_h.check(s.blackout_4tick_sliding_recovered_shards == 16 &&
						s.blackout_4tick_intra_block_recovered_shards == 0,
				"Suite3C(i): Cross-tick sliding Cauchy (stride=2) recovers 16/16 shards of 4-tick total blackout vs 0/16 intra-tick");

		// (ii) 2,000-tick (8,000 source shards x 240 B) Gilbert-Elliott bursty Wi-Fi fade simulation.
		constexpr int kSimTicks = 2000;
		constexpr size_t kShardBytes = 240U;
		constexpr int kStride = 2;
		constexpr int kArqRttTicks = 10; // ~166.7 ms WAN RTT at 60 Hz

		// Pre-generate tick-coherent Gilbert-Elliott Markov state (G vs B) and
		// per-slot independent uniform draws so every scheme sees the exact same fades.
		// p(G->B) = 0.025, p(B->G) = 0.45 (mean fade = 2.22 ticks = 37 ms),
		// eps_G = 0.003, eps_B = 0.90 (~5.0% overall packet loss).
		const int total_wire_ticks = kSimTicks + (kK - 1 + kM) * kStride + 64;
		std::vector<bool> tick_is_bad(static_cast<size_t>(total_wire_ticks), false);
		std::vector<std::array<bool, 8>> slot_survives(static_cast<size_t>(total_wire_ticks));
		{
			DeterministicRng ge_rng(0x9999AAAABBBBCCCCULL);
			bool bad = false;
			for (int t = 0; t < total_wire_ticks; ++t) {
				if (!bad) {
					if (ge_rng.next_unit() < 0.025) {
						bad = true;
					}
				} else {
					if (ge_rng.next_unit() < 0.45) {
						bad = false;
					}
				}
				tick_is_bad[static_cast<size_t>(t)] = bad;
				const double loss_p = bad ? 0.90 : 0.003;
				for (size_t sl = 0U; sl < 8U; ++sl) {
					slot_survives[static_cast<size_t>(t)][sl] = (ge_rng.next_unit() >= loss_p);
				}
			}
		}

		CrossTickSlidingCauchyInterleaver sliding_ge(kK, kM, kStride);
		s.ge_total_source_shards = kSimTicks * kK;

		int raw_ok = 0;
		int dup_ok = 0;
		int intra_ok = 0;
		int sliding_ok = 0;
		int64_t raw_wire_bytes = 0;
		int64_t intra_wire_bytes = 0;
		int64_t sliding_wire_bytes = 0;

		int64_t sliding_fec_lag_sum = 0;
		int64_t sliding_fec_recovered_count = 0;
		int64_t arq_lag_sum = 0;
		int64_t arq_recovered_count = 0;

		std::vector<std::vector<std::vector<uint8_t>>> sim_truth(kSimTicks);

		for (int t = 0; t < kSimTicks; ++t) {
			const size_t tu = static_cast<size_t>(t);
			sim_truth[tu].assign(kK, std::vector<uint8_t>(kShardBytes, 0U));
			for (int c = 0; c < kK; ++c) {
				std::vector<uint8_t> &sh = sim_truth[tu][static_cast<size_t>(c)];
				sh[0] = static_cast<uint8_t>(t & 0xFF);
				sh[1] = static_cast<uint8_t>((t >> 8) & 0xFF);
				sh[2] = static_cast<uint8_t>(c);
				sh[kShardBytes - 1U] = static_cast<uint8_t>((t * 13 + c * 7) & 0xFF);
				raw_wire_bytes += static_cast<int64_t>(sh.size());
			}

			// 1. Raw unprotected UDP & 1-RTT ARQ latency accounting.
			// 2. 2x same-tick duplication (slots c and c + 4).
			for (int c = 0; c < kK; ++c) {
				const bool s_primary = slot_survives[tu][static_cast<size_t>(c)];
				const bool s_dup = slot_survives[tu][static_cast<size_t>(c + 4)];
				if (s_primary) {
					++raw_ok;
				} else {
					// Simulate 1-RTT NACK/ARQ retransmission attempts every kArqRttTicks.
					int retry_tick = t + kArqRttTicks;
					int attempts = 1;
					while (retry_tick < total_wire_ticks &&
							!slot_survives[static_cast<size_t>(retry_tick)][static_cast<size_t>(c)]) {
						retry_tick += kArqRttTicks;
						++attempts;
					}
					arq_lag_sum += static_cast<int64_t>(attempts * kArqRttTicks);
					++arq_recovered_count;
				}
				if (s_primary || s_dup) {
					++dup_ok;
				}
			}

			// 3. Intra-tick block Cauchy FEC (k = 4, m = 2 on slots 0..5 of tick t).
			{
				const auto par = CauchyGf256Codec::encode_parity(sim_truth[tu], kM);
				std::vector<std::vector<uint8_t>> rx(kK + kM);
				std::vector<bool> pres(kK + kM, false);
				for (int c = 0; c < kK; ++c) {
					const size_t cu = static_cast<size_t>(c);
					intra_wire_bytes += static_cast<int64_t>(sim_truth[tu][cu].size());
					if (slot_survives[tu][cu]) {
						rx[cu] = sim_truth[tu][cu];
						pres[cu] = true;
					}
				}
				for (int r = 0; r < kM; ++r) {
					const size_t idx = static_cast<size_t>(kK + r);
					intra_wire_bytes += static_cast<int64_t>(par[static_cast<size_t>(r)].size());
					if (slot_survives[tu][idx]) {
						rx[idx] = par[static_cast<size_t>(r)];
						pres[idx] = true;
					}
				}
				std::vector<std::vector<uint8_t>> rec;
				if (CauchyGf256Codec::decode_erasures(kK, kM, rx, pres, rec) && rec == sim_truth[tu]) {
					intra_ok += kK;
				} else {
					for (int c = 0; c < kK; ++c) {
						if (pres[static_cast<size_t>(c)]) {
							++intra_ok;
						}
					}
				}
			}

			// 4. Cross-tick diagonally interleaved sliding Cauchy FEC (k = 4, m = 2, stride = 3).
			{
				const auto wire_pkts = sliding_ge.encode_tick(t, sim_truth[tu]);
				for (size_t idx = 0U; idx < wire_pkts.size(); ++idx) {
					const auto &wp = wire_pkts[idx];
					sliding_wire_bytes += static_cast<int64_t>(wp.payload.size());
					const size_t ch_slot = wp.is_parity
							? static_cast<size_t>(kK + wp.slot_or_parity)
							: static_cast<size_t>(wp.slot_or_parity);
					if (slot_survives[tu][ch_slot]) {
						const auto delivered = sliding_ge.receive_packet(wp);
						for (const auto &ds : delivered) {
							if (ds.source_tick >= 0 && ds.source_tick < kSimTicks &&
									ds.payload ==
											sim_truth[static_cast<size_t>(ds.source_tick)][static_cast<size_t>(ds.slot)]) {
								++sliding_ok;
								if (ds.via_fec) {
									sliding_fec_lag_sum += static_cast<int64_t>(ds.delivery_tick - ds.source_tick);
									++sliding_fec_recovered_count;
								}
							}
						}
					}
				}
			}
		}

		for (const auto &wp : sliding_ge.flush_tail_parities()) {
			sliding_wire_bytes += static_cast<int64_t>(wp.payload.size());
			const size_t tu = static_cast<size_t>(wp.send_tick);
			const size_t ch_slot = static_cast<size_t>(kK + wp.slot_or_parity);
			if (tu < slot_survives.size() && slot_survives[tu][ch_slot]) {
				const auto delivered = sliding_ge.receive_packet(wp);
				for (const auto &ds : delivered) {
					if (ds.source_tick >= 0 && ds.source_tick < kSimTicks &&
							ds.payload ==
									sim_truth[static_cast<size_t>(ds.source_tick)][static_cast<size_t>(ds.slot)]) {
						++sliding_ok;
						if (ds.via_fec) {
							sliding_fec_lag_sum += static_cast<int64_t>(ds.delivery_tick - ds.source_tick);
							++sliding_fec_recovered_count;
						}
					}
				}
			}
		}

		const double denom = static_cast<double>(s.ge_total_source_shards);
		s.ge_raw_unprotected_delivery_pct = 100.0 * static_cast<double>(raw_ok) / denom;
		s.ge_dup_2x_delivery_pct = 100.0 * static_cast<double>(dup_ok) / denom;
		s.ge_intra_tick_block_fec_delivery_pct = 100.0 * static_cast<double>(intra_ok) / denom;
		s.ge_cross_tick_sliding_fec_delivery_pct = 100.0 * static_cast<double>(sliding_ok) / denom;

		s.ge_intra_tick_wire_overhead_ratio =
				static_cast<double>(intra_wire_bytes) / static_cast<double>(std::max<int64_t>(1, raw_wire_bytes));
		s.ge_cross_tick_wire_overhead_ratio =
				static_cast<double>(sliding_wire_bytes) / static_cast<double>(std::max<int64_t>(1, raw_wire_bytes));

		s.ge_sliding_fec_mean_recovery_lag_ticks = static_cast<double>(sliding_fec_lag_sum) /
				static_cast<double>(std::max<int64_t>(1, sliding_fec_recovered_count));
		s.ge_arq_1rtt_mean_recovery_lag_ticks = static_cast<double>(arq_lag_sum) /
				static_cast<double>(std::max<int64_t>(1, arq_recovered_count));

		const double intra_loss = 100.0 - s.ge_intra_tick_block_fec_delivery_pct;
		const double dup_loss = 100.0 - s.ge_dup_2x_delivery_pct;
		const double sliding_loss = 100.0 - s.ge_cross_tick_sliding_fec_delivery_pct;

		r_h.check(s.ge_cross_tick_sliding_fec_delivery_pct > 99.4,
				"Suite3C(ii): Cross-tick sliding Cauchy FEC achieves > 99.4% burst-channel delivery");
		r_h.check(intra_loss > 6.0 * std::max(0.01, sliding_loss),
				"Suite3C(ii): Cross-tick sliding Cauchy reduces residual loss > 6x vs intra-tick block FEC at equal overhead");
		r_h.check(dup_loss > 5.0 * std::max(0.01, sliding_loss) &&
						s.ge_cross_tick_wire_overhead_ratio < 1.53,
				"Suite3C(ii): Cross-tick sliding Cauchy reduces residual loss > 5x vs 2x duplication at ~24% lower bandwidth");
		r_h.check(s.ge_sliding_fec_mean_recovery_lag_ticks < 0.60 * s.ge_arq_1rtt_mean_recovery_lag_ticks,
				"Suite3C(ii): Cross-tick sliding Cauchy recovers lost burst shards > 40% faster than 1-RTT WAN ARQ");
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

	// 1. Naive density greedy knapsack whale starvation under 1,200 B MTU.
	{
		const double ratio = p_s1.whale_trap_naive_greedy_utility /
				std::max(1e-12, p_s1.whale_trap_dp_utility);
		const bool caught = (ratio < 0.02 &&
				std::abs(p_s1.whale_trap_mod_greedy_utility - p_s1.whale_trap_dp_utility) <= 1e-12);
		s.mutations.push_back({ "naive_greedy_knapsack_whale_starvation", caught,
				"naive_over_dp=" + fmt_fix(ratio) + "_mod_over_dp=1.0000" });
	}

	// 2. Pure-AoI velocity-blind scheduling distortion blowup.
	{
		const bool caught = (p_s1.pure_aoi_vs_whittle_rmse_ratio > 5.0);
		s.mutations.push_back({ "pure_aoi_velocity_blind_distortion_blowup", caught,
				"rmse_ratio=" + fmt_fix(p_s1.pure_aoi_vs_whittle_rmse_ratio) });
	}

	// 3. Open-loop float delta random-walk / sub-quantum creep drift.
	{
		const bool caught = (p_s2.open_loop_drift_after_3600_ticks_m > 2.0 &&
				p_s2.closed_loop_max_pos_axis_err_m <= 0.000501);
		s.mutations.push_back({ "open_loop_delta_quantization_random_walk_drift", caught,
				"open_drift_m=" + fmt_fix(p_s2.open_loop_drift_after_3600_ticks_m) +
						"_closed_max_m=" + fmt_fix(p_s2.closed_loop_max_pos_axis_err_m, 6) });
	}

	// 4. Naive (q_x, q_y, q_z) drop-q_w Jacobian blowup near 180 deg rotation.
	{
		const bool caught = (p_s2.near_180_drop_qw_trap_max_err_deg > 4.5 &&
				p_s2.near_180_smallest_three_max_err_deg < 0.28);
		s.mutations.push_back({ "naive_drop_qw_180deg_singularity_blowup", caught,
				"drop_qw_deg=" + fmt_fix(p_s2.near_180_drop_qw_trap_max_err_deg) +
						"_smallest3_deg=" + fmt_fix(p_s2.near_180_smallest_three_max_err_deg) });
	}

	// 5. Missing antipodal sign canonicalization hemisphere flip.
	{
		const bool caught = (p_s2.missing_antipodal_trap_err_deg > 179.0 &&
				p_s2.antipodal_canonical_mismatches == 0);
		s.mutations.push_back({ "missing_antipodal_canonicalization_hemisphere_flip", caught,
				"flip_err_deg=" + fmt_fix(p_s2.missing_antipodal_trap_err_deg) });
	}

	// 6. Gimbal-locked modular Euler delta blowup near +/-90 deg pitch.
	{
		const bool caught = (p_s2.zenith_euler_gimbal_trap_err_deg > 80.0 &&
				p_s2.zenith_so3_tangent_err_deg < 0.28);
		s.mutations.push_back({ "gimbal_locked_euler_delta_zenith_blowup", caught,
				"euler_deg=" + fmt_fix(p_s2.zenith_euler_gimbal_trap_err_deg) +
						"_so3_deg=" + fmt_fix(p_s2.zenith_so3_tangent_err_deg) });
	}

	// 7. Unclamped narrow int16_t delta wrap on +250 m teleport without keyframe escape.
	{
		const bool caught = (p_s2.teleport_int16_wrap_trap_err_m > 250.0 &&
				p_s2.teleport_keyframe_escape_err_m <= 0.000501);
		s.mutations.push_back({ "unclamped_narrow_delta_teleport_wrap_corruption", caught,
				"wrap_err_m=" + fmt_fix(p_s2.teleport_int16_wrap_trap_err_m) +
						"_escape_err_m=" + fmt_fix(p_s2.teleport_keyframe_escape_err_m, 6) });
	}

	// 8. GF(2^8) mod-256 (& 0xFF) discrete-log exponent wrap bug vs mod-255 order.
	{
		const Gf256Field &f = Gf256Field::instance();
		const uint8_t a = f.pow(2U, 200);
		const uint8_t b = f.pow(2U, 100);
		const uint8_t good_prod = f.mul(a, b);
		const uint8_t bad_prod = f.mul_mod256_bug_trap(a, b);
		const bool caught = (good_prod == f.pow(2U, 45) &&
				bad_prod != good_prod &&
				p_s3.gf256_mod256_bug_broken_inverses == 254 &&
				p_s3.gf256_nonzero_inverses_verified == 255);
		s.mutations.push_back({ "gf256_mod256_exponent_wrap_inversion_bug", caught,
				"broken_inverses=" + std::to_string(p_s3.gf256_mod256_bug_broken_inverses) + "/255" });
	}

	// 9. Naive systematic [I_k ; V] Vandermonde Frobenius rank-collapse submatrix.
	{
		// Explicit 4-erasure witness on (k = 8, m = 4): erase data {0, 2, 4} and parity r = 2
		// so surviving parities {0, 1, 3} have 2-power exponents {1, 2, 4} and columns {2, 4, 6}
		// satisfy 2^2^j XOR 4^2^j = (2 XOR 4)^2^j = 6^2^j (rank 2 < 3!).
		constexpr int kK = 8;
		constexpr int kM = 4;
		std::vector<std::vector<uint8_t>> data(kK, std::vector<uint8_t>{ 0x5AU, 0xA5U, 0x3CU, 0xC3U });
		for (int c = 0; c < kK; ++c) {
			data[static_cast<size_t>(c)][0] = static_cast<uint8_t>(c + 11);
		}
		const auto v_par = CauchyGf256Codec::encode_parity(data, kM, true);
		const auto c_par = CauchyGf256Codec::encode_parity(data, kM, false);

		std::vector<bool> pres(kK + kM, true);
		pres[0] = false;
		pres[2] = false;
		pres[4] = false;
		pres[kK + 2] = false; // erase parity r = 2

		std::vector<std::vector<uint8_t>> rx_v = data;
		rx_v.insert(rx_v.end(), v_par.begin(), v_par.end());
		std::vector<std::vector<uint8_t>> rx_c = data;
		rx_c.insert(rx_c.end(), c_par.begin(), c_par.end());
		for (size_t idx : { size_t(0), size_t(2), size_t(4), static_cast<size_t>(kK + 2) }) {
			rx_v[idx].clear();
			rx_c[idx].clear();
		}

		std::vector<std::vector<uint8_t>> rec_v, rec_c;
		const bool v_ok = CauchyGf256Codec::decode_erasures(kK, kM, rx_v, pres, rec_v, true);
		const bool c_ok = CauchyGf256Codec::decode_erasures(kK, kM, rx_c, pres, rec_c, false) && (rec_c == data);
		const bool caught = (!v_ok && c_ok && p_s3.naive_vandermonde_12_choose_8_singular > 0);
		s.mutations.push_back({ "naive_systematic_vandermonde_singular_submatrix", caught,
				"singular_patterns=" + std::to_string(p_s3.naive_vandermonde_12_choose_8_singular) + "/495" });
	}

	// 10. Intra-tick block FEC total wipeout under multi-tick burst fade vs cross-tick sliding FEC.
	{
		const bool caught = (p_s3.blackout_4tick_intra_block_recovered_shards == 0 &&
				p_s3.blackout_4tick_sliding_recovered_shards == 16);
		s.mutations.push_back({ "intra_tick_block_fec_burst_fade_wipeout", caught,
				"intra_recovered=0/16_sliding_recovered=16/16" });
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
	out << "  \"study\": \"bandwidth-aoi-delta-fec\",\n";
	out << "  \"all_passed\": " << (p_h.failures == 0 ? "true" : "false") << ",\n";
	out << "  \"total_assertions\": " << p_h.assertions << ",\n";
	out << "  \"total_failures\": " << p_h.failures << ",\n";

	out << "  \"suite1_whittle_aoi_and_mtu_knapsack\": {\n";
	out << "    \"dp_bruteforce_trials\": " << p_s1.dp_bruteforce_trials << ",\n";
	out << "    \"max_dp_vs_bruteforce_err\": " << fmt_sci(p_s1.max_dp_vs_bruteforce_err, 6) << ",\n";
	out << "    \"approx_trials\": " << p_s1.approx_trials << ",\n";
	out << "    \"min_mod_greedy_over_dp_ratio\": " << fmt_fix(p_s1.min_mod_greedy_over_dp_ratio, 6) << ",\n";
	out << "    \"mean_mod_greedy_over_dp_ratio\": " << fmt_fix(p_s1.mean_mod_greedy_over_dp_ratio, 6) << ",\n";
	out << "    \"min_naive_greedy_over_dp_ratio\": " << fmt_fix(p_s1.min_naive_greedy_over_dp_ratio, 6) << ",\n";
	out << "    \"whale_trap_dp_utility\": " << fmt_fix(p_s1.whale_trap_dp_utility, 4) << ",\n";
	out << "    \"whale_trap_mod_greedy_utility\": " << fmt_fix(p_s1.whale_trap_mod_greedy_utility, 4) << ",\n";
	out << "    \"whale_trap_naive_greedy_utility\": " << fmt_fix(p_s1.whale_trap_naive_greedy_utility, 4) << ",\n";
	out << "    \"whittle_dp_mover_rmse_m\": " << fmt_fix(p_s1.whittle_dp_mover_rmse_m, 6) << ",\n";
	out << "    \"whittle_mod_greedy_mover_rmse_m\": " << fmt_fix(p_s1.whittle_mod_greedy_mover_rmse_m, 6) << ",\n";
	out << "    \"pure_aoi_mover_rmse_m\": " << fmt_fix(p_s1.pure_aoi_mover_rmse_m, 6) << ",\n";
	out << "    \"round_robin_mover_rmse_m\": " << fmt_fix(p_s1.round_robin_mover_rmse_m, 6) << ",\n";
	out << "    \"pure_aoi_vs_whittle_rmse_ratio\": " << fmt_fix(p_s1.pure_aoi_vs_whittle_rmse_ratio, 4) << ",\n";
	out << "    \"round_robin_vs_whittle_rmse_ratio\": " << fmt_fix(p_s1.round_robin_vs_whittle_rmse_ratio, 4) << "\n";
	out << "  },\n";

	out << "  \"suite2_closed_loop_kinematic_dpcm_and_so3_coding\": {\n";
	out << "    \"haar_quat_samples\": " << p_s2.haar_quat_samples << ",\n";
	out << "    \"smallest_three_max_err_deg\": " << fmt_fix(p_s2.smallest_three_max_err_deg, 6) << ",\n";
	out << "    \"smallest_three_rms_err_deg\": " << fmt_fix(p_s2.smallest_three_rms_err_deg, 6) << ",\n";
	out << "    \"near_180_smallest_three_max_err_deg\": " << fmt_fix(p_s2.near_180_smallest_three_max_err_deg, 6) << ",\n";
	out << "    \"near_180_drop_qw_trap_max_err_deg\": " << fmt_fix(p_s2.near_180_drop_qw_trap_max_err_deg, 6) << ",\n";
	out << "    \"antipodal_canonical_mismatches\": " << p_s2.antipodal_canonical_mismatches << ",\n";
	out << "    \"missing_antipodal_trap_err_deg\": " << fmt_fix(p_s2.missing_antipodal_trap_err_deg, 4) << ",\n";
	out << "    \"closed_loop_ticks\": " << p_s2.closed_loop_ticks << ",\n";
	out << "    \"closed_loop_max_pos_axis_err_m\": " << fmt_fix(p_s2.closed_loop_max_pos_axis_err_m, 8) << ",\n";
	out << "    \"closed_loop_max_rot_err_deg\": " << fmt_fix(p_s2.closed_loop_max_rot_err_deg, 6) << ",\n";
	out << "    \"open_loop_drift_after_3600_ticks_m\": " << fmt_fix(p_s2.open_loop_drift_after_3600_ticks_m, 6) << ",\n";
	out << "    \"raw_pose_bytes_per_entity\": " << fmt_fix(p_s2.raw_pose_bytes_per_entity, 2) << ",\n";
	out << "    \"closed_loop_moving_avg_packet_bytes\": " << fmt_fix(p_s2.closed_loop_moving_avg_packet_bytes, 4) << ",\n";
	out << "    \"closed_loop_moving_avg_entity_bytes\": " << fmt_fix(p_s2.closed_loop_moving_avg_entity_bytes, 4) << ",\n";
	out << "    \"closed_loop_stationary_avg_entity_bytes\": " << fmt_fix(p_s2.closed_loop_stationary_avg_entity_bytes, 4) << ",\n";
	out << "    \"moving_entity_compression_ratio\": " << fmt_fix(p_s2.moving_entity_compression_ratio, 4) << ",\n";
	out << "    \"zenith_so3_tangent_err_deg\": " << fmt_fix(p_s2.zenith_so3_tangent_err_deg, 6) << ",\n";
	out << "    \"zenith_euler_gimbal_trap_err_deg\": " << fmt_fix(p_s2.zenith_euler_gimbal_trap_err_deg, 4) << ",\n";
	out << "    \"teleport_keyframe_escape_err_m\": " << fmt_fix(p_s2.teleport_keyframe_escape_err_m, 8) << ",\n";
	out << "    \"teleport_int16_wrap_trap_err_m\": " << fmt_fix(p_s2.teleport_int16_wrap_trap_err_m, 4) << "\n";
	out << "  },\n";

	out << "  \"suite3_gf256_cauchy_fec_and_cross_tick_interleaving\": {\n";
	out << "    \"gf256_nonzero_inverses_verified\": " << p_s3.gf256_nonzero_inverses_verified << ",\n";
	out << "    \"gf256_mod256_bug_broken_inverses\": " << p_s3.gf256_mod256_bug_broken_inverses << ",\n";
	out << "    \"gf256_mod256_bug_broken_products\": " << p_s3.gf256_mod256_bug_broken_products << ",\n";
	out << "    \"cauchy_12_choose_8_patterns_tested\": " << p_s3.cauchy_12_choose_8_patterns_tested << ",\n";
	out << "    \"cauchy_12_choose_8_full_rank\": " << p_s3.cauchy_12_choose_8_full_rank << ",\n";
	out << "    \"cauchy_12_choose_8_exact_decodes\": " << p_s3.cauchy_12_choose_8_exact_decodes << ",\n";
	out << "    \"naive_vandermonde_12_choose_8_singular\": " << p_s3.naive_vandermonde_12_choose_8_singular << ",\n";
	out << "    \"blackout_4tick_sliding_recovered_shards\": " << p_s3.blackout_4tick_sliding_recovered_shards << ",\n";
	out << "    \"blackout_4tick_intra_block_recovered_shards\": " << p_s3.blackout_4tick_intra_block_recovered_shards << ",\n";
	out << "    \"ge_total_source_shards\": " << p_s3.ge_total_source_shards << ",\n";
	out << "    \"ge_raw_unprotected_delivery_pct\": " << fmt_fix(p_s3.ge_raw_unprotected_delivery_pct, 4) << ",\n";
	out << "    \"ge_dup_2x_delivery_pct\": " << fmt_fix(p_s3.ge_dup_2x_delivery_pct, 4) << ",\n";
	out << "    \"ge_intra_tick_block_fec_delivery_pct\": " << fmt_fix(p_s3.ge_intra_tick_block_fec_delivery_pct, 4) << ",\n";
	out << "    \"ge_cross_tick_sliding_fec_delivery_pct\": " << fmt_fix(p_s3.ge_cross_tick_sliding_fec_delivery_pct, 4) << ",\n";
	out << "    \"ge_intra_tick_wire_overhead_ratio\": " << fmt_fix(p_s3.ge_intra_tick_wire_overhead_ratio, 4) << ",\n";
	out << "    \"ge_cross_tick_wire_overhead_ratio\": " << fmt_fix(p_s3.ge_cross_tick_wire_overhead_ratio, 4) << ",\n";
	out << "    \"ge_dup_2x_wire_overhead_ratio\": " << fmt_fix(p_s3.ge_dup_2x_wire_overhead_ratio, 4) << ",\n";
	out << "    \"ge_sliding_fec_mean_recovery_lag_ticks\": " << fmt_fix(p_s3.ge_sliding_fec_mean_recovery_lag_ticks, 4) << ",\n";
	out << "    \"ge_arq_1rtt_mean_recovery_lag_ticks\": " << fmt_fix(p_s3.ge_arq_1rtt_mean_recovery_lag_ticks, 4) << "\n";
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
	out << "    \"whittle_aoi_kinematic_and_whale_guarded_mtu_knapsack\": \"ADOPT_CANDIDATE_UPSTREAM_OF_MATHDOT_STATE_CODER\",\n";
	out << "    \"smallest_three_so3_and_tangent_residual_with_escape\": \"ADOPT_CANDIDATE_COMPLEMENTS_SCALAR_MATHDOT_STATE_CODER\",\n";
	out << "    \"cross_tick_diagonal_sliding_interleaver\": \"ADOPT_CANDIDATE_INTERLEAVER_OVER_MATHDOT_REPAIR\",\n";
	out << "    \"duplicate_block_gf256_or_scalar_dpcm_classes\": \"REFUSE_ALREADY_COVERED_BY_MATHDOT_NETWORK\",\n";
	out << "    \"naive_greedy_pure_aoi_open_loop_euler_vandermonde_intra_fec\": \"REFUSE_PROVEN_FAILURE_MODES\",\n";
	out << "    \"kernel_ecn_pacing_and_live_wan_mtu_path_discovery\": \"HOLD_CPU_SYNTHETIC_CHANNEL_STUDY_ONLY\"\n";
	out << "  }\n";
	out << "}\n";

	return out.good();
}

} // namespace

int main(int argc, char **argv) {
	std::string json_out_path;
	for (int i = 1; i < argc; ++i) {
		if (std::string(argv[i]) == "--json-out" && i + 1 < argc) {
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
	std::cout << "[Suite 1] Whittle/AoI & 1,200 B MTU Knapsack: DP vs 2^N err="
			  << fmt_sci(s1.max_dp_vs_bruteforce_err, 2)
			  << ", mod_greedy min/mean=" << s1.min_mod_greedy_over_dp_ratio
			  << "/" << s1.mean_mod_greedy_over_dp_ratio
			  << " (naive min=" << s1.min_naive_greedy_over_dp_ratio << ")\n"
			  << "  Mover Tracking RMSE: Whittle-DP=" << s1.whittle_dp_mover_rmse_m
			  << " m, Whittle-ModGreedy=" << s1.whittle_mod_greedy_mover_rmse_m
			  << " m vs Pure-AoI=" << s1.pure_aoi_mover_rmse_m
			  << " m (" << s1.pure_aoi_vs_whittle_rmse_ratio
			  << "x) & Round-Robin=" << s1.round_robin_mover_rmse_m
			  << " m (" << s1.round_robin_vs_whittle_rmse_ratio << "x)\n";

	std::cout << "[Suite 2] Closed-Loop DPCM & SO(3) Coding: SmallestThree max/rms="
			  << s2.smallest_three_max_err_deg << "/" << s2.smallest_three_rms_err_deg
			  << " deg (180-deg drop-qw trap=" << s2.near_180_drop_qw_trap_max_err_deg << " deg)\n"
			  << "  3,600-tick Pos max=" << fmt_fix(s2.closed_loop_max_pos_axis_err_m, 6)
			  << " m (open-loop drift=" << s2.open_loop_drift_after_3600_ticks_m
			  << " m), moving entity=" << s2.closed_loop_moving_avg_entity_bytes
			  << " B (" << s2.moving_entity_compression_ratio
			  << "x vs 28 B), idle entity=" << s2.closed_loop_stationary_avg_entity_bytes << " B\n"
			  << "  Zenith pitch err: so(3)=" << s2.zenith_so3_tangent_err_deg
			  << " deg vs Euler=" << s2.zenith_euler_gimbal_trap_err_deg
			  << " deg | +250 m teleport err: escape=" << fmt_fix(s2.teleport_keyframe_escape_err_m, 6)
			  << " m vs int16=" << s2.teleport_int16_wrap_trap_err_m << " m\n";

	std::cout << "[Suite 3] GF(2^8) Cauchy & Cross-Tick Sliding FEC: C(12,8) MDS="
			  << s3.cauchy_12_choose_8_exact_decodes << "/495 (naive Vandermonde singular="
			  << s3.naive_vandermonde_12_choose_8_singular << "/495)\n"
			  << "   Gilbert-Elliott Delivery: Raw=" << s3.ge_raw_unprotected_delivery_pct
			  << "%, 2x-Dup=" << s3.ge_dup_2x_delivery_pct
			  << "%, Intra-Block-FEC=" << s3.ge_intra_tick_block_fec_delivery_pct
			  << "%, Cross-Tick-Sliding-FEC=" << s3.ge_cross_tick_sliding_fec_delivery_pct
			  << "% (lag=" << s3.ge_sliding_fec_mean_recovery_lag_ticks
			  << " vs 1-RTT ARQ=" << s3.ge_arq_1rtt_mean_recovery_lag_ticks << " ticks)\n";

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
