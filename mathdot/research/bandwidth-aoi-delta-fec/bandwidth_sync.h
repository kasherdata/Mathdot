/**************************************************************************/
/*  bandwidth_sync.h                                                      */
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

// Pure C++17 reference header studying bandwidth-constrained entity snapshot
// scheduling, drift-free closed-loop kinematic & SO(3) manifold compression,
// and cross-tick diagonally interleaved Cauchy Reed-Solomon erasure coding:
//
//   1. Whittle / Age-of-Information (AoI) kinematic-distortion priority
//      scheduling and 0-1 Knapsack UDP MTU packet packing
//      (`MtuKnapsackScheduler`; Whittle 1988; Kadota et al. 2018; Dantzig 1957):
//        - Exact O(N * B) integer-capacity dynamic programming (`pack_exact_dp`)
//        - O(N log N) 1/2-approximation modified greedy with max-singleton
//          whale guard (`pack_modified_greedy_whale_guarded`)
//        - Comparison baselines (`pack_naive_density_greedy`, `pack_pure_aoi`,
//          `pack_round_robin`) under a 1,200 B unfragmented UDP payload budget.
//   2. Closed-loop kinematic DPCM (zero cumulative drift) and SO(3) manifold
//      quaternion coding (`ClosedLoopKinematicCoder3D`, `SmallestThreeQuat32`):
//        - 32-bit Smallest-Three quaternion quantization (2-bit mode index +
//          3 x 10-bit components on [-1/sqrt(2), 1/sqrt(2)]^3) with mandatory
//          antipodal hemisphere canonicalization
//        - Closed-loop ACK-synchronized integer second-order position lattice
//          predictor + Lie algebra so(3) logarithmic tangent-space rotation
//          residual with bounded drift guard
//        - Overflow-safe 64-bit ZigZag + unsigned LEB128 varint framing with
//          automatic per-channel teleport / snap-turn keyframe escape flags.
//   3. Systematic GF(2^8) (primitive polynomial x^8 + x^4 + x^3 + x^2 + 1,
//      0x11D) Cauchy Reed-Solomon MDS erasure codec and cross-tick diagonally
//      interleaved sliding schedule (`Gf256Field`, `CauchyGf256Codec`,
//      `CrossTickSlidingCauchyInterleaver`; Blomer et al. 1995; Lacan & Fimes
//      2004; Gilbert 1960; Elliott 1963).
//
// Complements `modules/mathdot/mathdot_network.h` without modifying shared
// engine headers:
//   - `MathdotStateCoder` performs closed-loop arithmetic delta coding across
//     all channels of a fixed array simultaneously with scalar modular periods;
//     `MtuKnapsackScheduler` selects optimal per-packet entity subsets upstream
//     under a hard UDP MTU cap, while `SmallestThreeQuat32` and so(3) tangent
//     residuals avoid scalar Euler gimbal lock and support byte-aligned
//     per-entity framing with teleport keyframe escapes.
//   - `MathdotRepair` provides single-group systematic GF(2^8) Cauchy block
//     erasure coding; `CrossTickSlidingCauchyInterleaver` demonstrates the
//     causal diagonal cross-tick interleaving schedule required to survive
//     multi-tick Gilbert-Elliott burst fades at identical wire overhead.
//
// Intentionally omits <cassert> so all preconditions and checks remain active
// under -O2 -DNDEBUG builds.

#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <limits>
#include <utility>
#include <vector>

namespace mathdot_bandwidth {

inline constexpr double kPi = 3.14159265358979323846264338327950288;
inline constexpr double kInvSqrt2 = 0.707106781186547524400844362104849039;
inline constexpr double kSqrt2 = 1.414213562373095048801688724209698079;

//==============================================================================
// Deterministic 64-Bit Mixing & Basic 3D / SO(3) Primitives
//==============================================================================

inline uint64_t splitmix64(uint64_t p_x) {
	p_x += 0x9e3779b97f4a7c15ULL;
	p_x = (p_x ^ (p_x >> 30U)) * 0xbf58476d1ce4e5b9ULL;
	p_x = (p_x ^ (p_x >> 27U)) * 0x94d049bb133111ebULL;
	return p_x ^ (p_x >> 31U);
}

struct Vec3 {
	double x = 0.0;
	double y = 0.0;
	double z = 0.0;

	constexpr Vec3() = default;
	constexpr Vec3(double p_x, double p_y, double p_z) : x(p_x), y(p_y), z(p_z) {}

	double operator[](int p_axis) const {
		return (p_axis == 0) ? x : ((p_axis == 1) ? y : z);
	}

	double &operator[](int p_axis) {
		return (p_axis == 0) ? x : ((p_axis == 1) ? y : z);
	}

	Vec3 operator+(const Vec3 &p_o) const { return Vec3(x + p_o.x, y + p_o.y, z + p_o.z); }
	Vec3 operator-(const Vec3 &p_o) const { return Vec3(x - p_o.x, y - p_o.y, z - p_o.z); }
	Vec3 operator-() const { return Vec3(-x, -y, -z); }
	Vec3 operator*(double p_s) const { return Vec3(x * p_s, y * p_s, z * p_s); }

	Vec3 &operator+=(const Vec3 &p_o) {
		x += p_o.x;
		y += p_o.y;
		z += p_o.z;
		return *this;
	}
};

inline Vec3 operator*(double p_s, const Vec3 &p_v) {
	return Vec3(p_s * p_v.x, p_s * p_v.y, p_s * p_v.z);
}

inline double dot3(const Vec3 &p_a, const Vec3 &p_b) {
	return p_a.x * p_b.x + p_a.y * p_b.y + p_a.z * p_b.z;
}

inline Vec3 cross3(const Vec3 &p_a, const Vec3 &p_b) {
	return Vec3(
			p_a.y * p_b.z - p_a.z * p_b.y,
			p_a.z * p_b.x - p_a.x * p_b.z,
			p_a.x * p_b.y - p_a.y * p_b.x);
}

inline double norm_sq3(const Vec3 &p_v) {
	return dot3(p_v, p_v);
}

inline double norm3(const Vec3 &p_v) {
	return std::sqrt(norm_sq3(p_v));
}

struct Quat {
	double w = 1.0;
	double x = 0.0;
	double y = 0.0;
	double z = 0.0;

	constexpr Quat() = default;
	constexpr Quat(double p_w, double p_x, double p_y, double p_z) :
			w(p_w), x(p_x), y(p_y), z(p_z) {}

	double component(int p_idx) const {
		if (p_idx == 0) {
			return w;
		}
		if (p_idx == 1) {
			return x;
		}
		if (p_idx == 2) {
			return y;
		}
		return z;
	}

	void set_component(int p_idx, double p_val) {
		if (p_idx == 0) {
			w = p_val;
		} else if (p_idx == 1) {
			x = p_val;
		} else if (p_idx == 2) {
			y = p_val;
		} else {
			z = p_val;
		}
	}

	Quat operator-() const { return Quat(-w, -x, -y, -z); }
};

inline double quat_dot(const Quat &p_a, const Quat &p_b) {
	return p_a.w * p_b.w + p_a.x * p_b.x + p_a.y * p_b.y + p_a.z * p_b.z;
}

inline double quat_norm(const Quat &p_q) {
	return std::sqrt(quat_dot(p_q, p_q));
}

inline Quat quat_normalize(const Quat &p_q) {
	const double n = quat_norm(p_q);
	if (n <= 1e-15) {
		return Quat(1.0, 0.0, 0.0, 0.0);
	}
	const double inv = 1.0 / n;
	return Quat(p_q.w * inv, p_q.x * inv, p_q.y * inv, p_q.z * inv);
}

inline Quat quat_conj(const Quat &p_q) {
	return Quat(p_q.w, -p_q.x, -p_q.y, -p_q.z);
}

inline Quat quat_mul(const Quat &p_a, const Quat &p_b) {
	return Quat(
			p_a.w * p_b.w - p_a.x * p_b.x - p_a.y * p_b.y - p_a.z * p_b.z,
			p_a.w * p_b.x + p_a.x * p_b.w + p_a.y * p_b.z - p_a.z * p_b.y,
			p_a.w * p_b.y - p_a.x * p_b.z + p_a.y * p_b.w + p_a.z * p_b.x,
			p_a.w * p_b.z + p_a.x * p_b.y - p_a.y * p_b.x + p_a.z * p_b.w);
}

inline Vec3 quat_rotate_vec3(const Quat &p_q, const Vec3 &p_v) {
	const Vec3 u(p_q.x, p_q.y, p_q.z);
	const Vec3 t = 2.0 * cross3(u, p_v);
	return p_v + p_q.w * t + cross3(u, t);
}

// Canonicalizes q in S^3 / {+1, -1} onto the closed upper hemisphere so the
// first non-zero coordinate in (w, x, y, z) is strictly positive.
inline Quat quat_canonical(const Quat &p_q) {
	const Quat u = quat_normalize(p_q);
	constexpr double kEps = 1e-15;
	if (u.w < -kEps) {
		return -u;
	}
	if (std::abs(u.w) <= kEps) {
		if (u.x < -kEps) {
			return -u;
		}
		if (std::abs(u.x) <= kEps) {
			if (u.y < -kEps) {
				return -u;
			}
			if (std::abs(u.y) <= kEps && u.z < 0.0) {
				return -u;
			}
		}
	}
	return u;
}

inline Quat quat_align_hemisphere(const Quat &p_ref, const Quat &p_q) {
	return (quat_dot(p_ref, p_q) < 0.0) ? (-p_q) : p_q;
}

// Numerically stable SO(3) geodesic rotation angle in [0, pi] via atan2,
// avoiding catastrophic acos(1 - eps) precision loss near 0 rad.
// For aligned unit quaternions ua, ub in S^3_+ with <ua, ub> = cos(theta/2) >= 0:
//   ||ua - ub|| = 2*sin(theta/4), ||ua + ub|| = 2*cos(theta/4)
//   => theta = 4 * atan2(||ua - ub||, ||ua + ub||).
inline double geodesic_angle_rad(const Quat &p_a, const Quat &p_b) {
	const Quat ua = quat_normalize(p_a);
	const Quat ub = quat_align_hemisphere(ua, quat_normalize(p_b));
	const Quat diff(ua.w - ub.w, ua.x - ub.x, ua.y - ub.y, ua.z - ub.z);
	const Quat sum(ua.w + ub.w, ua.x + ub.x, ua.y + ub.y, ua.z + ub.z);
	return 4.0 * std::atan2(quat_norm(diff), quat_norm(sum));
}

inline double geodesic_angle_deg(const Quat &p_a, const Quat &p_b) {
	return geodesic_angle_rad(p_a, p_b) * (180.0 / kPi);
}

// Lie group exponential map exp_SO(3): so(3) (R^3 rotation vector) -> S^3.
inline Quat so3_exp(const Vec3 &p_omega) {
	const double theta_sq = norm_sq3(p_omega);
	const double theta = std::sqrt(theta_sq);
	double half_sinc = 0.5;
	double cos_half = 1.0;
	if (theta < 1e-4) {
		half_sinc = 0.5 - theta_sq / 48.0 + (theta_sq * theta_sq) / 3840.0;
		cos_half = 1.0 - theta_sq / 8.0 + (theta_sq * theta_sq) / 384.0;
	} else {
		const double half = 0.5 * theta;
		half_sinc = std::sin(half) / theta;
		cos_half = std::cos(half);
	}
	return quat_normalize(Quat(
			cos_half,
			half_sinc * p_omega.x,
			half_sinc * p_omega.y,
			half_sinc * p_omega.z));
}

// Lie group logarithmic map log_SO(3): S^3 -> so(3) (R^3 rotation vector in ball of radius pi).
inline Vec3 so3_log(const Quat &p_dq) {
	const Quat q = quat_canonical(p_dq);
	const Vec3 v(q.x, q.y, q.z);
	const double v_norm = norm3(v);
	if (v_norm < 1e-7) {
		const double w_safe = std::max(0.5, q.w);
		const double ratio_sq = (v_norm * v_norm) / (w_safe * w_safe);
		const double scale = (2.0 / w_safe) * (1.0 - ratio_sq / 3.0 + (ratio_sq * ratio_sq) / 5.0);
		return v * scale;
	}
	const double theta = 2.0 * std::atan2(v_norm, q.w);
	return v * (theta / v_norm);
}

// Intrinsic YXZ (yaw around Y, pitch around local X, roll around local Z)
// conversion helpers used to benchmark SO(3) tangent coding vs gimbal-locked
// modular Euler deltas near +/-90 deg pitch.
inline Quat quat_from_euler_yxz(double p_yaw, double p_pitch, double p_roll) {
	const Quat qy = so3_exp(Vec3(0.0, p_yaw, 0.0));
	const Quat qx = so3_exp(Vec3(p_pitch, 0.0, 0.0));
	const Quat qz = so3_exp(Vec3(0.0, 0.0, p_roll));
	return quat_canonical(quat_mul(quat_mul(qy, qx), qz));
}

inline void euler_yxz_from_quat(const Quat &p_q, double &r_yaw, double &r_pitch, double &r_roll) {
	const Quat q = quat_normalize(p_q);
	// R = R_y(yaw) * R_x(pitch) * R_z(roll):
	//   R_02 = sin(yaw)*cos(pitch), R_12 = -sin(pitch), R_22 = cos(yaw)*cos(pitch)
	//   R_10 = cos(pitch)*sin(roll), R_11 = cos(pitch)*cos(roll)
	const double r02 = 2.0 * (q.x * q.z + q.w * q.y);
	const double r12 = 2.0 * (q.y * q.z - q.w * q.x);
	const double r22 = 1.0 - 2.0 * (q.x * q.x + q.y * q.y);
	const double r10 = 2.0 * (q.x * q.y + q.w * q.z);
	const double r11 = 1.0 - 2.0 * (q.x * q.x + q.z * q.z);

	const double sin_p = std::clamp(-r12, -1.0, 1.0);
	r_pitch = std::asin(sin_p);
	if (std::abs(sin_p) < 0.9999995) {
		r_yaw = std::atan2(r02, r22);
		r_roll = std::atan2(r10, r11);
	} else {
		// Gimbal singularity at pitch = +/-pi/2: roll becomes coupled with yaw.
		const double r01 = 2.0 * (q.x * q.y - q.w * q.z);
		const double r00 = 1.0 - 2.0 * (q.y * q.y + q.z * q.z);
		r_yaw = std::atan2(-r01, r00);
		r_roll = 0.0;
	}
}

inline double wrap_angle_pi(double p_angle) {
	double a = std::fmod(p_angle + kPi, 2.0 * kPi);
	if (a < 0.0) {
		a += 2.0 * kPi;
	}
	return a - kPi;
}

//==============================================================================
// 1. Whittle/AoI Kinematic-Distortion Priority & 0-1 Knapsack MTU Packing
//==============================================================================

struct AoIKinematicEntity {
	uint32_t entity_id = 0;
	int payload_bytes = 0;
	int age_ticks = 1;
	double aoi_weight = 1.0;
	double dead_reckoning_pos_err = 0.0;
	double dead_reckoning_ang_err_rad = 0.0;
	double speed_mps = 0.0;
	double accel_mps2 = 0.0;
	double loss_prob = 0.0;
};

struct WhittleAoIWeights {
	double dt_sec = 1.0 / 60.0;
	double rot_scale_m_per_rad = 1.0;
	double vel_innovation_gain = 0.25;
	double accel_innovation_gain = 0.50;
	double freshness_floor = 1e-4;
};

// Whittle / broadcast AoI Value-of-Information (VoI) utility index combining
// successful channel delivery probability (1 - p_loss), perceptual AoI saliency,
// actual dead-reckoning discrepancy, and quadratic kinematic innovation growth.
inline double compute_whittle_aoi_utility(
		const AoIKinematicEntity &p_e,
		const WhittleAoIWeights &p_w = WhittleAoIWeights()) {
	const double q_deliver = std::clamp(1.0 - p_e.loss_prob, 0.0, 1.0);
	const double weight = std::max(0.0, p_e.aoi_weight);
	const double tau = static_cast<double>(std::max(1, p_e.age_ticks)) * std::max(1e-6, p_w.dt_sec);

	const double pos_d2 = p_e.dead_reckoning_pos_err * p_e.dead_reckoning_pos_err;
	const double rot_m = p_w.rot_scale_m_per_rad * p_e.dead_reckoning_ang_err_rad;
	const double rot_d2 = rot_m * rot_m;
	const double vel_term = p_w.vel_innovation_gain * (p_e.speed_mps * tau) * (p_e.speed_mps * tau);
	const double acc_disp = 0.5 * p_e.accel_mps2 * tau * tau;
	const double acc_term = p_w.accel_innovation_gain * acc_disp * acc_disp;

	return q_deliver * weight * (pos_d2 + rot_d2 + vel_term + acc_term + p_w.freshness_floor * tau);
}

struct KnapsackItem {
	uint32_t entity_id = 0;
	int bytes = 0;
	double utility = 0.0;
};

struct KnapsackResult {
	std::vector<uint32_t> selected_ids;
	int used_bytes = 0;
	double total_utility = 0.0;
};

class MtuKnapsackScheduler {
public:
	static constexpr int kDefaultUdpMtuBytes = 1200;

	static std::vector<KnapsackItem> build_whittle_items(
			const std::vector<AoIKinematicEntity> &p_entities,
			const WhittleAoIWeights &p_weights = WhittleAoIWeights()) {
		std::vector<KnapsackItem> out;
		out.reserve(p_entities.size());
		for (const AoIKinematicEntity &e : p_entities) {
			out.push_back({ e.entity_id, e.payload_bytes, compute_whittle_aoi_utility(e, p_weights) });
		}
		return out;
	}

	// Exact O(N * B) 0-1 Knapsack dynamic programming over integer byte budget B.
	static KnapsackResult pack_exact_dp(
			const std::vector<KnapsackItem> &p_items,
			int p_budget_bytes = kDefaultUdpMtuBytes) {
		KnapsackResult res;
		if (p_budget_bytes <= 0 || p_items.empty()) {
			return res;
		}

		std::vector<KnapsackItem> valid;
		valid.reserve(p_items.size());
		for (const KnapsackItem &it : p_items) {
			if (it.bytes > 0 && it.bytes <= p_budget_bytes && it.utility > 0.0) {
				valid.push_back(it);
			}
		}
		if (valid.empty()) {
			return res;
		}

		// Canonical order by entity_id ensures deterministic DP tie-breaking.
		std::sort(valid.begin(), valid.end(), [](const KnapsackItem &a, const KnapsackItem &b) {
			return a.entity_id < b.entity_id;
		});

		const size_t n = valid.size();
		const size_t cap = static_cast<size_t>(p_budget_bytes);
		std::vector<double> dp(cap + 1U, 0.0);
		std::vector<uint8_t> take(n * (cap + 1U), 0U);

		for (size_t i = 0; i < n; ++i) {
			const size_t w_item = static_cast<size_t>(valid[i].bytes);
			const double u_item = valid[i].utility;
			for (size_t w = cap; w >= w_item; --w) {
				const double cand = dp[w - w_item] + u_item;
				if (cand > dp[w] + 1e-12) {
					dp[w] = cand;
					take[i * (cap + 1U) + w] = 1U;
				}
				if (w == w_item) {
					break;
				}
			}
		}

		size_t best_w = 0U;
		for (size_t w = 1U; w <= cap; ++w) {
			if (dp[w] > dp[best_w] + 1e-12) {
				best_w = w;
			}
		}

		size_t rem_w = best_w;
		for (size_t idx = n; idx > 0U; --idx) {
			const size_t i = idx - 1U;
			if (take[i * (cap + 1U) + rem_w] != 0U) {
				res.selected_ids.push_back(valid[i].entity_id);
				res.used_bytes += valid[i].bytes;
				res.total_utility += valid[i].utility;
				rem_w -= static_cast<size_t>(valid[i].bytes);
			}
		}
		std::sort(res.selected_ids.begin(), res.selected_ids.end());
		return res;
	}

	// Naive density-sorted greedy without max-singleton whale guard: vulnerable
	// to arbitrarily bad approximation ratio (e.g. a 12 B crumb blocking an
	// 1,196 B keyframe whale inside a 1,200 B MTU).
	static KnapsackResult pack_naive_density_greedy(
			const std::vector<KnapsackItem> &p_items,
			int p_budget_bytes = kDefaultUdpMtuBytes) {
		KnapsackResult res;
		if (p_budget_bytes <= 0 || p_items.empty()) {
			return res;
		}

		std::vector<KnapsackItem> sorted = filter_and_sort_by_density(p_items, p_budget_bytes);
		int rem = p_budget_bytes;
		for (const KnapsackItem &it : sorted) {
			if (it.bytes <= rem) {
				res.selected_ids.push_back(it.entity_id);
				res.used_bytes += it.bytes;
				res.total_utility += it.utility;
				rem -= it.bytes;
			}
		}
		std::sort(res.selected_ids.begin(), res.selected_ids.end());
		return res;
	}

	// Dantzig / Sahni 1/2-approximation modified greedy with max-singleton whale
	// guard + residual capacity fill: guarantees U >= 0.5 * U_OPT on every input
	// in O(N log N) time while eliminating large-keyframe starvation.
	static KnapsackResult pack_modified_greedy_whale_guarded(
			const std::vector<KnapsackItem> &p_items,
			int p_budget_bytes = kDefaultUdpMtuBytes) {
		KnapsackResult res;
		if (p_budget_bytes <= 0 || p_items.empty()) {
			return res;
		}

		const std::vector<KnapsackItem> sorted = filter_and_sort_by_density(p_items, p_budget_bytes);
		if (sorted.empty()) {
			return res;
		}

		// Candidate 1: Standard density-ordered greedy scan.
		KnapsackResult greedy_cand;
		{
			int rem = p_budget_bytes;
			for (const KnapsackItem &it : sorted) {
				if (it.bytes <= rem) {
					greedy_cand.selected_ids.push_back(it.entity_id);
					greedy_cand.used_bytes += it.bytes;
					greedy_cand.total_utility += it.utility;
					rem -= it.bytes;
				}
			}
		}

		// Candidate 2: Seed with the highest-utility single fitting item ("whale"),
		// then fill any remaining MTU headroom in descending density order.
		size_t whale_idx = 0U;
		for (size_t i = 1U; i < sorted.size(); ++i) {
			if (sorted[i].utility > sorted[whale_idx].utility + 1e-12 ||
					(std::abs(sorted[i].utility - sorted[whale_idx].utility) <= 1e-12 &&
							sorted[i].entity_id < sorted[whale_idx].entity_id)) {
				whale_idx = i;
			}
		}

		KnapsackResult whale_cand;
		{
			whale_cand.selected_ids.push_back(sorted[whale_idx].entity_id);
			whale_cand.used_bytes = sorted[whale_idx].bytes;
			whale_cand.total_utility = sorted[whale_idx].utility;
			int rem = p_budget_bytes - sorted[whale_idx].bytes;
			for (size_t i = 0U; i < sorted.size(); ++i) {
				if (i != whale_idx && sorted[i].bytes <= rem) {
					whale_cand.selected_ids.push_back(sorted[i].entity_id);
					whale_cand.used_bytes += sorted[i].bytes;
					whale_cand.total_utility += sorted[i].utility;
					rem -= sorted[i].bytes;
				}
			}
		}

		res = (whale_cand.total_utility > greedy_cand.total_utility + 1e-12) ? whale_cand : greedy_cand;
		std::sort(res.selected_ids.begin(), res.selected_ids.end());
		return res;
	}

	// Velocity-blind pure-AoI baseline: prioritizes oldest age_ticks regardless
	// of whether the entity is stationary or violently maneuvering.
	static KnapsackResult pack_pure_aoi(
			const std::vector<AoIKinematicEntity> &p_entities,
			int p_budget_bytes = kDefaultUdpMtuBytes,
			const WhittleAoIWeights &p_eval_weights = WhittleAoIWeights()) {
		KnapsackResult res;
		if (p_budget_bytes <= 0 || p_entities.empty()) {
			return res;
		}
		std::vector<AoIKinematicEntity> order;
		order.reserve(p_entities.size());
		for (const AoIKinematicEntity &e : p_entities) {
			if (e.payload_bytes > 0 && e.payload_bytes <= p_budget_bytes) {
				order.push_back(e);
			}
		}
		std::sort(order.begin(), order.end(), [](const AoIKinematicEntity &a, const AoIKinematicEntity &b) {
			if (a.age_ticks != b.age_ticks) {
				return a.age_ticks > b.age_ticks;
			}
			return a.entity_id < b.entity_id;
		});

		int rem = p_budget_bytes;
		for (const AoIKinematicEntity &e : order) {
			if (e.payload_bytes <= rem) {
				res.selected_ids.push_back(e.entity_id);
				res.used_bytes += e.payload_bytes;
				res.total_utility += compute_whittle_aoi_utility(e, p_eval_weights);
				rem -= e.payload_bytes;
			}
		}
		std::sort(res.selected_ids.begin(), res.selected_ids.end());
		return res;
	}

	// Cyclic round-robin baseline.
	static KnapsackResult pack_round_robin(
			const std::vector<AoIKinematicEntity> &p_entities,
			int p_budget_bytes,
			size_t &r_cursor,
			const WhittleAoIWeights &p_eval_weights = WhittleAoIWeights()) {
		KnapsackResult res;
		if (p_budget_bytes <= 0 || p_entities.empty()) {
			return res;
		}
		const size_t n = p_entities.size();
		r_cursor %= n;
		int rem = p_budget_bytes;
		size_t steps = 0U;
		while (steps < n && rem > 0) {
			const AoIKinematicEntity &e = p_entities[r_cursor];
			r_cursor = (r_cursor + 1U) % n;
			++steps;
			if (e.payload_bytes > 0 && e.payload_bytes <= rem) {
				res.selected_ids.push_back(e.entity_id);
				res.used_bytes += e.payload_bytes;
				res.total_utility += compute_whittle_aoi_utility(e, p_eval_weights);
				rem -= e.payload_bytes;
			}
		}
		std::sort(res.selected_ids.begin(), res.selected_ids.end());
		return res;
	}

private:
	static std::vector<KnapsackItem> filter_and_sort_by_density(
			const std::vector<KnapsackItem> &p_items,
			int p_budget_bytes) {
		std::vector<KnapsackItem> valid;
		valid.reserve(p_items.size());
		for (const KnapsackItem &it : p_items) {
			if (it.bytes > 0 && it.bytes <= p_budget_bytes && it.utility > 0.0) {
				valid.push_back(it);
			}
		}
		std::sort(valid.begin(), valid.end(), [](const KnapsackItem &a, const KnapsackItem &b) {
			const double lhs = a.utility * static_cast<double>(b.bytes);
			const double rhs = b.utility * static_cast<double>(a.bytes);
			if (std::abs(lhs - rhs) > 1e-12) {
				return lhs > rhs;
			}
			if (std::abs(a.utility - b.utility) > 1e-12) {
				return a.utility > b.utility;
			}
			return a.entity_id < b.entity_id;
		});
		return valid;
	}
};

//==============================================================================
// 2. Closed-Loop Kinematic DPCM (0 Drift) & Manifold SO(3) Quaternion Coding
//==============================================================================

// UB-free 64-bit ZigZag bijection Z -> N: 0->0, -1->1, +1->2, -2->3, +2->4.
inline uint64_t zigzag_encode64(int64_t p_v) {
	const uint64_t u = static_cast<uint64_t>(p_v);
	const uint64_t mask = (p_v < 0) ? ~uint64_t(0) : uint64_t(0);
	return (u << 1U) ^ mask;
}

inline int64_t zigzag_decode64(uint64_t p_z) {
	const uint64_t mag = p_z >> 1U;
	const uint64_t neg = uint64_t(0) - (p_z & uint64_t(1));
	return static_cast<int64_t>(mag ^ neg);
}

inline void append_uleb128(std::vector<uint8_t> &r_buf, uint64_t p_val) {
	while (p_val >= 0x80ULL) {
		r_buf.push_back(static_cast<uint8_t>((p_val & 0x7FULL) | 0x80ULL));
		p_val >>= 7U;
	}
	r_buf.push_back(static_cast<uint8_t>(p_val));
}

inline size_t uleb128_byte_size(uint64_t p_val) {
	size_t bytes = 1U;
	while (p_val >= 0x80ULL) {
		p_val >>= 7U;
		++bytes;
	}
	return bytes;
}

inline bool read_uleb128(
		const uint8_t *p_data,
		size_t p_len,
		size_t &r_offset,
		uint64_t &r_val) {
	r_val = 0ULL;
	for (unsigned int shift = 0U; shift <= 63U; shift += 7U) {
		if (r_offset >= p_len) {
			return false;
		}
		const uint8_t byte = p_data[r_offset++];
		if (shift == 63U && byte > 1U) {
			return false; // Overflow past 64 bits.
		}
		r_val |= static_cast<uint64_t>(byte & 0x7FU) << shift;
		if ((byte & 0x80U) == 0U) {
			return true;
		}
	}
	return false;
}

inline void append_zigzag_leb128(std::vector<uint8_t> &r_buf, int64_t p_val) {
	append_uleb128(r_buf, zigzag_encode64(p_val));
}

inline size_t zigzag_leb128_byte_size(int64_t p_val) {
	return uleb128_byte_size(zigzag_encode64(p_val));
}

inline bool read_zigzag_leb128(
		const uint8_t *p_data,
		size_t p_len,
		size_t &r_offset,
		int64_t &r_val) {
	uint64_t z = 0ULL;
	if (!read_uleb128(p_data, p_len, r_offset, z)) {
		return false;
	}
	r_val = zigzag_decode64(z);
	return true;
}

inline void append_le32(std::vector<uint8_t> &r_buf, uint32_t p_val) {
	r_buf.push_back(static_cast<uint8_t>(p_val & 0xFFU));
	r_buf.push_back(static_cast<uint8_t>((p_val >> 8U) & 0xFFU));
	r_buf.push_back(static_cast<uint8_t>((p_val >> 16U) & 0xFFU));
	r_buf.push_back(static_cast<uint8_t>((p_val >> 24U) & 0xFFU));
}

inline bool read_le32(const uint8_t *p_data, size_t p_len, size_t &r_offset, uint32_t &r_val) {
	if (r_offset + 4U > p_len) {
		return false;
	}
	r_val = static_cast<uint32_t>(p_data[r_offset]) |
			(static_cast<uint32_t>(p_data[r_offset + 1U]) << 8U) |
			(static_cast<uint32_t>(p_data[r_offset + 2U]) << 16U) |
			(static_cast<uint32_t>(p_data[r_offset + 3U]) << 24U);
	r_offset += 4U;
	return true;
}

// 32-bit Smallest-Three SO(3) quaternion codec:
//   - Bits 31..30: 2-bit index m in {0, 1, 2, 3} of largest |q_m| (>= 0.5)
//   - Sign canonicalization: if q_m < 0, negate entire quaternion q <- -q
//   - Bits 29..0:  3 x 10-bit uniform quantizers on [-1/sqrt(2), +1/sqrt(2)]^3
class SmallestThreeQuat32 {
public:
	static constexpr uint32_t kMax10Bit = 1023U;

	static uint32_t encode(const Quat &p_q) {
		Quat q = quat_normalize(p_q);
		int best_m = 0;
		double best_abs = std::abs(q.w);
		for (int k = 1; k < 4; ++k) {
			const double a = std::abs(q.component(k));
			if (a > best_abs) {
				best_abs = a;
				best_m = k;
			}
		}
		if (q.component(best_m) < 0.0) {
			q = -q;
		}

		uint32_t u[3] = { 0U, 0U, 0U };
		int slot = 0;
		for (int k = 0; k < 4; ++k) {
			if (k == best_m) {
				continue;
			}
			const double clamped = std::clamp(q.component(k), -kInvSqrt2, kInvSqrt2);
			const double norm01 = (clamped + kInvSqrt2) / kSqrt2;
			const long q_int = std::lround(norm01 * static_cast<double>(kMax10Bit));
			u[slot++] = static_cast<uint32_t>(std::clamp<long>(q_int, 0L, static_cast<long>(kMax10Bit)));
		}
		return (static_cast<uint32_t>(best_m) << 30U) | (u[0] << 20U) | (u[1] << 10U) | u[2];
	}

	static Quat decode(uint32_t p_packed) {
		const int best_m = static_cast<int>((p_packed >> 30U) & 0x3U);
		const uint32_t u[3] = {
			(p_packed >> 20U) & 0x3FFU,
			(p_packed >> 10U) & 0x3FFU,
			p_packed & 0x3FFU
		};

		double c[3] = { 0.0, 0.0, 0.0 };
		double sum_sq = 0.0;
		for (int s = 0; s < 3; ++s) {
			const double norm01 = static_cast<double>(u[s]) / static_cast<double>(kMax10Bit);
			c[s] = -kInvSqrt2 + kSqrt2 * norm01;
			sum_sq += c[s] * c[s];
		}

		const double q_m = std::sqrt(std::max(0.0, 1.0 - sum_sq));
		Quat out;
		int slot = 0;
		for (int k = 0; k < 4; ++k) {
			if (k == best_m) {
				out.set_component(k, q_m);
			} else {
				out.set_component(k, c[slot++]);
			}
		}
		return quat_normalize(out);
	}

	// Negative-control trap 1: Always drops q_w and quantizes (q_x, q_y, q_z)
	// on [-1, 1]^3 into 3 x 10 bits (plus 1 sign bit for q_w), exposing severe
	// d(q_w)/d(q_x) = -q_x/q_w Jacobian amplification near 180 deg rotations.
	static uint32_t encode_drop_qw_trap(const Quat &p_q) {
		Quat q = quat_normalize(p_q);
		if (q.w < 0.0) {
			q = -q;
		}
		uint32_t u[3] = { 0U, 0U, 0U };
		const double comps[3] = { q.x, q.y, q.z };
		for (int s = 0; s < 3; ++s) {
			const double clamped = std::clamp(comps[s], -1.0, 1.0);
			const double norm01 = 0.5 * (clamped + 1.0);
			const long q_int = std::lround(norm01 * static_cast<double>(kMax10Bit));
			u[s] = static_cast<uint32_t>(std::clamp<long>(q_int, 0L, static_cast<long>(kMax10Bit)));
		}
		return (u[0] << 20U) | (u[1] << 10U) | u[2];
	}

	static Quat decode_drop_qw_trap(uint32_t p_packed) {
		const uint32_t u[3] = {
			(p_packed >> 20U) & 0x3FFU,
			(p_packed >> 10U) & 0x3FFU,
			p_packed & 0x3FFU
		};
		double c[3] = { 0.0, 0.0, 0.0 };
		double sum_sq = 0.0;
		for (int s = 0; s < 3; ++s) {
			c[s] = -1.0 + 2.0 * (static_cast<double>(u[s]) / static_cast<double>(kMax10Bit));
			sum_sq += c[s] * c[s];
		}
		const double qw = std::sqrt(std::max(0.0, 1.0 - sum_sq));
		return quat_normalize(Quat(qw, c[0], c[1], c[2]));
	}

	// Negative-control trap 2: Picks largest index m without antipodal sign
	// canonicalization (fails to negate q when q_m < 0), causing hemisphere flip.
	static uint32_t encode_missing_antipodal_trap(const Quat &p_q) {
		const Quat q = quat_normalize(p_q);
		int best_m = 0;
		double best_abs = std::abs(q.w);
		for (int k = 1; k < 4; ++k) {
			const double a = std::abs(q.component(k));
			if (a > best_abs) {
				best_abs = a;
				best_m = k;
			}
		}
		// BUG: omits `if (q.component(best_m) < 0.0) q = -q;`!
		uint32_t u[3] = { 0U, 0U, 0U };
		int slot = 0;
		for (int k = 0; k < 4; ++k) {
			if (k == best_m) {
				continue;
			}
			const double clamped = std::clamp(q.component(k), -kInvSqrt2, kInvSqrt2);
			const double norm01 = (clamped + kInvSqrt2) / kSqrt2;
			const long q_int = std::lround(norm01 * static_cast<double>(kMax10Bit));
			u[slot++] = static_cast<uint32_t>(std::clamp<long>(q_int, 0L, static_cast<long>(kMax10Bit)));
		}
		return (static_cast<uint32_t>(best_m) << 30U) | (u[0] << 20U) | (u[1] << 10U) | u[2];
	}
};

struct Pose3D {
	Vec3 pos;
	Quat rot;
};

// Closed-loop ACK-synchronized 6-DOF kinematic DPCM & SO(3) tangent-space coder.
// Guarantees strictly zero cumulative drift across arbitrary horizons and packet
// loss patterns, with automatic teleport / snap-turn keyframe escapes.
class ClosedLoopKinematicCoder3D {
public:
	static constexpr int kRingSize = 256;
	static constexpr uint8_t kFlagPosZero = 1U << 0U;
	static constexpr uint8_t kFlagPosKeyframeEscape = 1U << 1U;
	static constexpr uint8_t kFlagRotZero = 1U << 2U;
	static constexpr uint8_t kFlagRotKeyframeEscape = 1U << 3U;

	struct Config {
		double pos_step_m = 0.001; // 1 mm lattice step
		double tangent_step_rad = 0.0005; // ~0.0286 deg tangent step
		int64_t pos_escape_quanta = 32767; // Escape threshold (~32.7 m single-tick jump)
		double max_tangent_step_rad = 0.35; // Escape threshold (~20 deg snap turn)
		double rot_drift_guard_rad = 0.0045; // Uniform <= ~0.26 deg geodesic cap
	};

	ClosedLoopKinematicCoder3D() : ClosedLoopKinematicCoder3D(Config()) {}

	explicit ClosedLoopKinematicCoder3D(const Config &p_cfg) : cfg_(p_cfg) {
		cfg_.pos_step_m = std::max(1e-9, cfg_.pos_step_m);
		cfg_.tangent_step_rad = std::max(1e-9, cfg_.tangent_step_rad);
		reset();
	}

	void reset() {
		for (Slot &s : ring_) {
			s.tick = -1;
		}
		ack_ticks_[0] = -1;
		ack_ticks_[1] = -1;
		newest_tick_ = -1;
	}

	// Marks a previously encoded (or decoded) tick as acknowledged by the peer.
	void confirm_ack(int64_t p_tick) {
		if (p_tick <= ack_ticks_[0] || find_slot(p_tick) == nullptr) {
			return;
		}
		ack_ticks_[1] = ack_ticks_[0];
		ack_ticks_[0] = p_tick;
	}

	std::vector<uint8_t> encode(int64_t p_tick, const Pose3D &p_pose, Pose3D *r_reconstructed = nullptr) {
		std::vector<uint8_t> pkt;
		if (p_tick < 0 || p_tick <= newest_tick_) {
			return pkt;
		}

		const std::array<int64_t, 3> target_p = quantize_pos(p_pose.pos);
		const Quat target_q = quat_canonical(p_pose.rot);

		const Slot *ref1 = (ack_ticks_[0] >= 0 && (p_tick - ack_ticks_[0]) < kRingSize / 2)
				? find_slot(ack_ticks_[0])
				: nullptr;
		const Slot *ref2 = (ref1 != nullptr && ack_ticks_[1] >= 0 &&
								   (p_tick - ack_ticks_[1]) < kRingSize / 2 &&
								   (ref1->tick - ack_ticks_[1]) > 0 &&
								   (ref1->tick - ack_ticks_[1]) < 128)
				? find_slot(ack_ticks_[1])
				: nullptr;

		const uint8_t lag1 = (ref1 != nullptr) ? static_cast<uint8_t>(p_tick - ref1->tick) : 0U;
		const uint8_t lag2 = (ref2 != nullptr) ? static_cast<uint8_t>(ref1->tick - ref2->tick) : 0U;

		append_uleb128(pkt, static_cast<uint64_t>(p_tick));
		pkt.push_back(lag1);
		pkt.push_back(lag2);

		const size_t flags_pos = pkt.size();
		pkt.push_back(0U);
		uint8_t flags = 0U;

		// 1. Closed-loop 3D integer position DPCM + automatic teleport escape.
		if (ref1 == nullptr) {
			flags |= kFlagPosKeyframeEscape;
			for (int a = 0; a < 3; ++a) {
				append_zigzag_leb128(pkt, target_p[static_cast<size_t>(a)]);
			}
		} else {
			const std::array<int64_t, 3> pred_p = predict_pos(ref1, ref2, p_tick);
			const std::array<int64_t, 3> res_p = {
				target_p[0] - pred_p[0],
				target_p[1] - pred_p[1],
				target_p[2] - pred_p[2]
			};
			if (res_p[0] == 0 && res_p[1] == 0 && res_p[2] == 0) {
				flags |= kFlagPosZero;
			} else {
				const int64_t max_abs = std::max({
						std::abs(res_p[0]),
						std::abs(res_p[1]),
						std::abs(res_p[2]) });
				const size_t delta_bytes =
						zigzag_leb128_byte_size(res_p[0]) +
						zigzag_leb128_byte_size(res_p[1]) +
						zigzag_leb128_byte_size(res_p[2]);
				const size_t key_bytes =
						zigzag_leb128_byte_size(target_p[0]) +
						zigzag_leb128_byte_size(target_p[1]) +
						zigzag_leb128_byte_size(target_p[2]);
				if (max_abs > cfg_.pos_escape_quanta || key_bytes < delta_bytes) {
					flags |= kFlagPosKeyframeEscape;
					for (int a = 0; a < 3; ++a) {
						append_zigzag_leb128(pkt, target_p[static_cast<size_t>(a)]);
					}
				} else {
					for (int a = 0; a < 3; ++a) {
						append_zigzag_leb128(pkt, res_p[static_cast<size_t>(a)]);
					}
				}
			}
		}

		// 2. Closed-loop SO(3) geodesic angular-velocity prediction + so(3) tangent residual.
		Quat recon_q;
		if (ref1 == nullptr) {
			flags |= kFlagRotKeyframeEscape;
			const uint32_t packed_q = SmallestThreeQuat32::encode(target_q);
			append_le32(pkt, packed_q);
			recon_q = SmallestThreeQuat32::decode(packed_q);
		} else {
			const Quat pred_q = predict_rot(ref1, ref2, p_tick);
			const Quat q_aligned = quat_align_hemisphere(pred_q, target_q);
			const Quat dq = quat_mul(quat_conj(pred_q), q_aligned);
			const Vec3 omega = so3_log(dq);
			const double max_w = std::max({ std::abs(omega.x), std::abs(omega.y), std::abs(omega.z) });

			bool emitted_tangent = false;
			if (max_w <= cfg_.max_tangent_step_rad) {
				const std::array<int64_t, 3> k_rot = {
					static_cast<int64_t>(std::llround(omega.x / cfg_.tangent_step_rad)),
					static_cast<int64_t>(std::llround(omega.y / cfg_.tangent_step_rad)),
					static_cast<int64_t>(std::llround(omega.z / cfg_.tangent_step_rad))
				};
				if (k_rot[0] == 0 && k_rot[1] == 0 && k_rot[2] == 0) {
					if (geodesic_angle_rad(pred_q, target_q) <= cfg_.rot_drift_guard_rad) {
						flags |= kFlagRotZero;
						recon_q = pred_q;
						emitted_tangent = true;
					}
				} else {
					const size_t t_bytes =
							zigzag_leb128_byte_size(k_rot[0]) +
							zigzag_leb128_byte_size(k_rot[1]) +
							zigzag_leb128_byte_size(k_rot[2]);
					if (t_bytes < 4U) {
						const Vec3 omega_q(
								static_cast<double>(k_rot[0]) * cfg_.tangent_step_rad,
								static_cast<double>(k_rot[1]) * cfg_.tangent_step_rad,
								static_cast<double>(k_rot[2]) * cfg_.tangent_step_rad);
						const Quat cand_q = quat_canonical(quat_mul(pred_q, so3_exp(omega_q)));
						if (geodesic_angle_rad(cand_q, target_q) <= cfg_.rot_drift_guard_rad) {
							for (int a = 0; a < 3; ++a) {
								append_zigzag_leb128(pkt, k_rot[static_cast<size_t>(a)]);
							}
							recon_q = cand_q;
							emitted_tangent = true;
						}
					}
				}
			}

			if (!emitted_tangent) {
				flags |= kFlagRotKeyframeEscape;
				const uint32_t packed_q = SmallestThreeQuat32::encode(target_q);
				append_le32(pkt, packed_q);
				recon_q = SmallestThreeQuat32::decode(packed_q);
			}
		}

		pkt[flags_pos] = flags;
		store_slot(p_tick, target_p, recon_q);
		newest_tick_ = p_tick;
		if (r_reconstructed != nullptr) {
			r_reconstructed->pos = dequantize_pos(target_p);
			r_reconstructed->rot = recon_q;
		}
		return pkt;
	}

	bool decode(
			const std::vector<uint8_t> &p_pkt,
			int64_t &r_tick,
			Pose3D &r_pose,
			uint8_t *r_flags_out = nullptr) {
		size_t off = 0U;
		uint64_t raw_tick = 0ULL;
		if (!read_uleb128(p_pkt.data(), p_pkt.size(), off, raw_tick) ||
				raw_tick > static_cast<uint64_t>(std::numeric_limits<int64_t>::max()) ||
				off + 3U > p_pkt.size()) {
			return false;
		}
		const int64_t tick = static_cast<int64_t>(raw_tick);
		const uint8_t lag1 = p_pkt[off++];
		const uint8_t lag2 = p_pkt[off++];
		const uint8_t flags = p_pkt[off++];
		if (r_flags_out != nullptr) {
			*r_flags_out = flags;
		}

		const Slot *ref1 = nullptr;
		const Slot *ref2 = nullptr;
		if (lag1 > 0U) {
			ref1 = find_slot(tick - static_cast<int64_t>(lag1));
			if (ref1 == nullptr) {
				return false;
			}
			if (lag2 > 0U) {
				ref2 = find_slot(ref1->tick - static_cast<int64_t>(lag2));
				if (ref2 == nullptr) {
					return false;
				}
			}
		}

		// 1. Decode 3D integer lattice position.
		std::array<int64_t, 3> recon_p = { 0, 0, 0 };
		if ((flags & kFlagPosKeyframeEscape) != 0U) {
			for (int a = 0; a < 3; ++a) {
				if (!read_zigzag_leb128(p_pkt.data(), p_pkt.size(), off, recon_p[static_cast<size_t>(a)])) {
					return false;
				}
			}
		} else {
			if (ref1 == nullptr) {
				return false;
			}
			recon_p = predict_pos(ref1, ref2, tick);
			if ((flags & kFlagPosZero) == 0U) {
				for (int a = 0; a < 3; ++a) {
					int64_t res_a = 0;
					if (!read_zigzag_leb128(p_pkt.data(), p_pkt.size(), off, res_a)) {
						return false;
					}
					recon_p[static_cast<size_t>(a)] += res_a;
				}
			}
		}

		// 2. Decode SO(3) orientation.
		Quat recon_q;
		if ((flags & kFlagRotKeyframeEscape) != 0U) {
			uint32_t packed_q = 0U;
			if (!read_le32(p_pkt.data(), p_pkt.size(), off, packed_q)) {
				return false;
			}
			recon_q = SmallestThreeQuat32::decode(packed_q);
		} else {
			if (ref1 == nullptr) {
				return false;
			}
			const Quat pred_q = predict_rot(ref1, ref2, tick);
			if ((flags & kFlagRotZero) != 0U) {
				recon_q = pred_q;
			} else {
				std::array<int64_t, 3> k_rot = { 0, 0, 0 };
				for (int a = 0; a < 3; ++a) {
					if (!read_zigzag_leb128(p_pkt.data(), p_pkt.size(), off, k_rot[static_cast<size_t>(a)])) {
						return false;
					}
				}
				const Vec3 omega_q(
						static_cast<double>(k_rot[0]) * cfg_.tangent_step_rad,
						static_cast<double>(k_rot[1]) * cfg_.tangent_step_rad,
						static_cast<double>(k_rot[2]) * cfg_.tangent_step_rad);
				recon_q = quat_canonical(quat_mul(pred_q, so3_exp(omega_q)));
			}
		}

		if (off != p_pkt.size()) {
			return false;
		}

		store_slot(tick, recon_p, recon_q);
		newest_tick_ = std::max(newest_tick_, tick);
		r_tick = tick;
		r_pose.pos = dequantize_pos(recon_p);
		r_pose.rot = recon_q;
		return true;
	}

private:
	struct Slot {
		int64_t tick = -1;
		std::array<int64_t, 3> pos_lattice = { 0, 0, 0 };
		Quat rot_recon;
	};

	Config cfg_;
	std::array<Slot, kRingSize> ring_{};
	int64_t ack_ticks_[2] = { -1, -1 };
	int64_t newest_tick_ = -1;

	const Slot *find_slot(int64_t p_tick) const {
		if (p_tick < 0) {
			return nullptr;
		}
		const Slot &s = ring_[static_cast<size_t>(p_tick % kRingSize)];
		return (s.tick == p_tick) ? &s : nullptr;
	}

	void store_slot(int64_t p_tick, const std::array<int64_t, 3> &p_pos, const Quat &p_rot) {
		Slot &s = ring_[static_cast<size_t>(p_tick % kRingSize)];
		s.tick = p_tick;
		s.pos_lattice = p_pos;
		s.rot_recon = p_rot;
	}

	std::array<int64_t, 3> quantize_pos(const Vec3 &p_v) const {
		return {
			static_cast<int64_t>(std::llround(p_v.x / cfg_.pos_step_m)),
			static_cast<int64_t>(std::llround(p_v.y / cfg_.pos_step_m)),
			static_cast<int64_t>(std::llround(p_v.z / cfg_.pos_step_m))
		};
	}

	Vec3 dequantize_pos(const std::array<int64_t, 3> &p_q) const {
		return Vec3(
				static_cast<double>(p_q[0]) * cfg_.pos_step_m,
				static_cast<double>(p_q[1]) * cfg_.pos_step_m,
				static_cast<double>(p_q[2]) * cfg_.pos_step_m);
	}

	static int64_t div_round_nearest(int64_t p_num, int64_t p_den) {
		if (p_den <= 0) {
			return 0;
		}
		if (p_num >= 0) {
			return (p_num + p_den / 2) / p_den;
		}
		return -((-p_num + p_den / 2) / p_den);
	}

	static std::array<int64_t, 3> predict_pos(const Slot *p_ref1, const Slot *p_ref2, int64_t p_tick) {
		if (p_ref1 == nullptr) {
			return { 0, 0, 0 };
		}
		if (p_ref2 == nullptr || p_ref1->tick <= p_ref2->tick) {
			return p_ref1->pos_lattice;
		}
		const int64_t dt_prev = p_ref1->tick - p_ref2->tick;
		const int64_t dt_fwd = p_tick - p_ref1->tick;
		std::array<int64_t, 3> pred = p_ref1->pos_lattice;
		for (size_t a = 0U; a < 3U; ++a) {
			const int64_t vel_diff = p_ref1->pos_lattice[a] - p_ref2->pos_lattice[a];
			pred[a] += div_round_nearest(vel_diff * dt_fwd, dt_prev);
		}
		return pred;
	}

	static Quat predict_rot(const Slot *p_ref1, const Slot *p_ref2, int64_t p_tick) {
		if (p_ref1 == nullptr) {
			return Quat();
		}
		if (p_ref2 == nullptr || p_ref1->tick <= p_ref2->tick) {
			return p_ref1->rot_recon;
		}
		const double ratio = static_cast<double>(p_tick - p_ref1->tick) /
				static_cast<double>(p_ref1->tick - p_ref2->tick);
		const Quat r1_aligned = quat_align_hemisphere(p_ref2->rot_recon, p_ref1->rot_recon);
		const Vec3 step_omega = so3_log(quat_mul(quat_conj(p_ref2->rot_recon), r1_aligned));
		return quat_canonical(quat_mul(p_ref1->rot_recon, so3_exp(step_omega * ratio)));
	}
};

// Negative-control traps for Suite 2 / Suite 4:
// (A) Open-loop float delta coder (no decoder quantization feedback -> drift).
struct OpenLoopDeltaTrap3D {
	double step_m = 0.001;
	bool initialized = false;
	Vec3 encoder_unquantized_prev;
	Vec3 decoder_accumulated;

	Vec3 step_unreliable_drift(const Vec3 &p_true_pos) {
		if (!initialized) {
			initialized = true;
			encoder_unquantized_prev = p_true_pos;
			decoder_accumulated = Vec3(
					std::round(p_true_pos.x / step_m) * step_m,
					std::round(p_true_pos.y / step_m) * step_m,
					std::round(p_true_pos.z / step_m) * step_m);
			return decoder_accumulated;
		}
		// BUG: computes delta from unquantized encoder truth rather than the
		// decoder's quantized reconstruction!
		const Vec3 raw_delta = p_true_pos - encoder_unquantized_prev;
		encoder_unquantized_prev = p_true_pos;
		const Vec3 q_delta(
				std::round(raw_delta.x / step_m) * step_m,
				std::round(raw_delta.y / step_m) * step_m,
				std::round(raw_delta.z / step_m) * step_m);
		decoder_accumulated += q_delta;
		return decoder_accumulated;
	}
};

// (B) Rate-limited 1-byte modular YXZ Euler delta coder (blows up near +/-90 deg pitch).
inline Quat step_gimbal_euler_delta_trap(const Quat &p_prev, const Quat &p_target, double p_step_rad) {
	double y0 = 0.0, p0 = 0.0, r0 = 0.0;
	double y1 = 0.0, p1 = 0.0, r1 = 0.0;
	euler_yxz_from_quat(p_prev, y0, p0, r0);
	euler_yxz_from_quat(p_target, y1, p1, r1);

	const long dy = std::clamp<long>(std::lround(wrap_angle_pi(y1 - y0) / p_step_rad), -127L, 127L);
	const long dp = std::clamp<long>(std::lround(wrap_angle_pi(p1 - p0) / p_step_rad), -127L, 127L);
	const long dr = std::clamp<long>(std::lround(wrap_angle_pi(r1 - r0) / p_step_rad), -127L, 127L);

	return quat_from_euler_yxz(
			y0 + static_cast<double>(dy) * p_step_rad,
			p0 + static_cast<double>(dp) * p_step_rad,
			r0 + static_cast<double>(dr) * p_step_rad);
}

// (C) Fixed narrow int16_t modular delta without teleport keyframe escape.
inline Vec3 step_unclamped_int16_teleport_trap(const Vec3 &p_prev_recon, const Vec3 &p_target, double p_step_m) {
	const int64_t p0_x = static_cast<int64_t>(std::llround(p_prev_recon.x / p_step_m));
	const int64_t p0_y = static_cast<int64_t>(std::llround(p_prev_recon.y / p_step_m));
	const int64_t p0_z = static_cast<int64_t>(std::llround(p_prev_recon.z / p_step_m));

	const int64_t p1_x = static_cast<int64_t>(std::llround(p_target.x / p_step_m));
	const int64_t p1_y = static_cast<int64_t>(std::llround(p_target.y / p_step_m));
	const int64_t p1_z = static_cast<int64_t>(std::llround(p_target.z / p_step_m));

	// BUG: silent 16-bit two's-complement wrap without keyframe escape flag!
	const int16_t dx16 = static_cast<int16_t>(static_cast<uint16_t>(static_cast<uint64_t>(p1_x - p0_x)));
	const int16_t dy16 = static_cast<int16_t>(static_cast<uint16_t>(static_cast<uint64_t>(p1_y - p0_y)));
	const int16_t dz16 = static_cast<int16_t>(static_cast<uint16_t>(static_cast<uint64_t>(p1_z - p0_z)));

	return Vec3(
			static_cast<double>(p0_x + static_cast<int64_t>(dx16)) * p_step_m,
			static_cast<double>(p0_y + static_cast<int64_t>(dy16)) * p_step_m,
			static_cast<double>(p0_z + static_cast<int64_t>(dz16)) * p_step_m);
}

//==============================================================================
// 3. Systematic GF(2^8) (0x11D) Cauchy Reed-Solomon & Cross-Tick Interleaving
//==============================================================================

class Gf256Field {
public:
	static constexpr int kPrimitivePoly = 0x11D; // x^8 + x^4 + x^3 + x^2 + 1

	Gf256Field() {
		int val = 1;
		log_table_[0] = 0U;
		for (int i = 0; i < 255; ++i) {
			exp_table_[static_cast<size_t>(i)] = static_cast<uint8_t>(val);
			exp_table_[static_cast<size_t>(i + 255)] = static_cast<uint8_t>(val);
			log_table_[static_cast<size_t>(val)] = static_cast<uint8_t>(i);
			val <<= 1;
			if ((val & 0x100) != 0) {
				val ^= kPrimitivePoly;
			}
		}
		exp_table_[510] = 1U;
		exp_table_[511] = 2U;
	}

	static const Gf256Field &instance() {
		static const Gf256Field kField;
		return kField;
	}

	static uint8_t add(uint8_t p_a, uint8_t p_b) { return static_cast<uint8_t>(p_a ^ p_b); }
	static uint8_t sub(uint8_t p_a, uint8_t p_b) { return static_cast<uint8_t>(p_a ^ p_b); }

	uint8_t mul(uint8_t p_a, uint8_t p_b) const {
		if (p_a == 0U || p_b == 0U) {
			return 0U;
		}
		const int sum = static_cast<int>(log_table_[p_a]) + static_cast<int>(log_table_[p_b]);
		return exp_table_[static_cast<size_t>(sum)]; // exp_table_ repeats period 255!
	}

	uint8_t inv(uint8_t p_a) const {
		if (p_a == 0U) {
			return 0U;
		}
		return exp_table_[static_cast<size_t>(255 - static_cast<int>(log_table_[p_a]))];
	}

	uint8_t div(uint8_t p_a, uint8_t p_b) const {
		if (p_a == 0U || p_b == 0U) {
			return 0U;
		}
		return mul(p_a, inv(p_b));
	}

	uint8_t pow(uint8_t p_base, int p_exp) const {
		if (p_exp == 0) {
			return 1U;
		}
		if (p_base == 0U) {
			return 0U;
		}
		int e = (static_cast<int>(log_table_[p_base]) * p_exp) % 255;
		if (e < 0) {
			e += 255;
		}
		return exp_table_[static_cast<size_t>(e)];
	}

	void add_scaled_row(uint8_t *r_dst, const uint8_t *p_src, uint8_t p_factor, size_t p_len) const {
		if (p_factor == 0U || p_len == 0U) {
			return;
		}
		if (p_factor == 1U) {
			for (size_t i = 0U; i < p_len; ++i) {
				r_dst[i] ^= p_src[i];
			}
			return;
		}
		const size_t log_f = static_cast<size_t>(log_table_[p_factor]);
		uint8_t mul_lut[256];
		mul_lut[0] = 0U;
		for (size_t x = 1U; x < 256U; ++x) {
			mul_lut[x] = exp_table_[static_cast<size_t>(log_table_[x]) + log_f];
		}
		for (size_t i = 0U; i < p_len; ++i) {
			r_dst[i] ^= mul_lut[p_src[i]];
		}
	}

	// Negative-control trap: reduces log exponents modulo 256 (& 0xFF) instead
	// of multiplicative group order |GF(2^8)*| = 2^8 - 1 = 255.
	uint8_t mul_mod256_bug_trap(uint8_t p_a, uint8_t p_b) const {
		if (p_a == 0U || p_b == 0U) {
			return 0U;
		}
		const size_t bad_exp = (static_cast<size_t>(log_table_[p_a]) +
									   static_cast<size_t>(log_table_[p_b])) &
				0xFFU;
		return exp_table_[bad_exp];
	}

	uint8_t inv_mod256_bug_trap(uint8_t p_a) const {
		if (p_a == 0U) {
			return 0U;
		}
		const size_t bad_exp = (256U - static_cast<size_t>(log_table_[p_a])) & 0xFFU;
		return exp_table_[bad_exp];
	}

private:
	std::array<uint8_t, 512> exp_table_{};
	std::array<uint8_t, 256> log_table_{};
};

class CauchyGf256Codec {
public:
	// Cauchy parity entry C_{r, c} = (r XOR (k + c))^{-1} in GF(2^8) for
	// x_r = r in [0, m - 1], y_c = k + c in [k, k + m - 1], k + m <= 256.
	// Every square submatrix is strictly non-singular (MDS).
	static uint8_t cauchy_coeff(int p_r, int p_c, int p_k) {
		const uint8_t x_r = static_cast<uint8_t>(p_r);
		const uint8_t y_c = static_cast<uint8_t>(p_k + p_c);
		return Gf256Field::instance().inv(static_cast<uint8_t>(x_r ^ y_c));
	}

	// Negative-control trap (Lacan & Fimes 2004): naive systematic [I_k ; V]
	// stacking raw Vandermonde V_{r, c} = (c + 2)^{r + 1} over GF(2^8), whose
	// minors collapse in rank under Frobenius F_2-linearity (2^2^j ^ 4^2^j = 6^2^j).
	static uint8_t naive_vandermonde_coeff_trap(int p_r, int p_c) {
		return Gf256Field::instance().pow(static_cast<uint8_t>(p_c + 2), p_r + 1);
	}

	static int matrix_rank(std::vector<uint8_t> p_mat, int p_rows, int p_cols) {
		if (p_rows <= 0 || p_cols <= 0) {
			return 0;
		}
		const Gf256Field &f = Gf256Field::instance();
		int rank = 0;
		const size_t cols = static_cast<size_t>(p_cols);
		for (int c = 0; c < p_cols && rank < p_rows; ++c) {
			int pivot = rank;
			while (pivot < p_rows &&
					p_mat[static_cast<size_t>(pivot) * cols + static_cast<size_t>(c)] == 0U) {
				++pivot;
			}
			if (pivot == p_rows) {
				continue;
			}
			if (pivot != rank) {
				for (int j = 0; j < p_cols; ++j) {
					std::swap(
							p_mat[static_cast<size_t>(rank) * cols + static_cast<size_t>(j)],
							p_mat[static_cast<size_t>(pivot) * cols + static_cast<size_t>(j)]);
				}
			}
			const uint8_t inv_p = f.inv(p_mat[static_cast<size_t>(rank) * cols + static_cast<size_t>(c)]);
			for (int j = c; j < p_cols; ++j) {
				uint8_t &entry = p_mat[static_cast<size_t>(rank) * cols + static_cast<size_t>(j)];
				entry = f.mul(entry, inv_p);
			}
			for (int r = 0; r < p_rows; ++r) {
				if (r != rank) {
					const uint8_t factor = p_mat[static_cast<size_t>(r) * cols + static_cast<size_t>(c)];
					if (factor != 0U) {
						f.add_scaled_row(
								&p_mat[static_cast<size_t>(r) * cols],
								&p_mat[static_cast<size_t>(rank) * cols],
								factor,
								cols);
					}
				}
			}
			++rank;
		}
		return rank;
	}

	// Encodes m systematic parity shards from k variable-length data shards
	// (each framed with a 4-byte little-endian length prefix before zero-padding).
	static std::vector<std::vector<uint8_t>> encode_parity(
			const std::vector<std::vector<uint8_t>> &p_data_shards,
			int p_m,
			bool p_use_naive_vandermonde_trap = false) {
		std::vector<std::vector<uint8_t>> parities;
		const int k = static_cast<int>(p_data_shards.size());
		if (k <= 0 || p_m <= 0 || k + p_m > 256) {
			return parities;
		}

		size_t framed_len = 4U;
		for (const std::vector<uint8_t> &d : p_data_shards) {
			framed_len = std::max(framed_len, d.size() + 4U);
		}

		parities.assign(static_cast<size_t>(p_m), std::vector<uint8_t>(framed_len, 0U));
		std::vector<uint8_t> padded(framed_len, 0U);
		const Gf256Field &f = Gf256Field::instance();

		for (int c = 0; c < k; ++c) {
			frame_shard(p_data_shards[static_cast<size_t>(c)], padded);
			for (int r = 0; r < p_m; ++r) {
				const uint8_t coeff = p_use_naive_vandermonde_trap
						? naive_vandermonde_coeff_trap(r, c)
						: cauchy_coeff(r, c, k);
				f.add_scaled_row(
						parities[static_cast<size_t>(r)].data(),
						padded.data(),
						coeff,
						framed_len);
			}
		}
		return parities;
	}

	// Recovers all k source shards from any >= k surviving shards out of (k + m).
	// `p_shards` has length (k + m): indices [0, k) are source data shards and
	// indices [k, k + m) are framed parity shards.
	static bool decode_erasures(
			int p_k,
			int p_m,
			const std::vector<std::vector<uint8_t>> &p_shards,
			const std::vector<bool> &p_present,
			std::vector<std::vector<uint8_t>> &r_recovered_data,
			bool p_use_naive_vandermonde_trap = false) {
		if (p_k <= 0 || p_m < 0 || p_k + p_m > 256 ||
				static_cast<int>(p_shards.size()) != p_k + p_m ||
				static_cast<int>(p_present.size()) != p_k + p_m) {
			return false;
		}

		std::vector<int> missing_data;
		for (int c = 0; c < p_k; ++c) {
			if (!p_present[static_cast<size_t>(c)]) {
				missing_data.push_back(c);
			}
		}
		if (missing_data.empty()) {
			r_recovered_data.assign(p_shards.begin(), p_shards.begin() + p_k);
			return true;
		}

		const size_t need = missing_data.size();
		std::vector<int> used_parities;
		used_parities.reserve(need);
		size_t framed_len = 0U;
		for (int r = 0; r < p_m && used_parities.size() < need; ++r) {
			const size_t idx = static_cast<size_t>(p_k + r);
			if (!p_present[idx]) {
				continue;
			}
			const size_t sz = p_shards[idx].size();
			if (sz < 4U || (framed_len != 0U && sz != framed_len)) {
				return false;
			}
			framed_len = sz;
			used_parities.push_back(r);
		}
		if (used_parities.size() < need) {
			return false;
		}

		const Gf256Field &f = Gf256Field::instance();
		std::vector<std::vector<uint8_t>> rhs(need);
		std::vector<uint8_t> mat(need * need, 0U);
		for (size_t i = 0U; i < need; ++i) {
			const int r = used_parities[i];
			rhs[i] = p_shards[static_cast<size_t>(p_k + r)];
			for (size_t j = 0U; j < need; ++j) {
				const int c = missing_data[j];
				mat[i * need + j] = p_use_naive_vandermonde_trap
						? naive_vandermonde_coeff_trap(r, c)
						: cauchy_coeff(r, c, p_k);
			}
		}

		// Subtract known data shards from the selected parity equations.
		std::vector<uint8_t> padded(framed_len, 0U);
		for (int c = 0; c < p_k; ++c) {
			if (!p_present[static_cast<size_t>(c)]) {
				continue;
			}
			if (p_shards[static_cast<size_t>(c)].size() + 4U > framed_len) {
				return false;
			}
			frame_shard(p_shards[static_cast<size_t>(c)], padded);
			for (size_t i = 0U; i < need; ++i) {
				const int r = used_parities[i];
				const uint8_t coeff = p_use_naive_vandermonde_trap
						? naive_vandermonde_coeff_trap(r, c)
						: cauchy_coeff(r, c, p_k);
				f.add_scaled_row(rhs[i].data(), padded.data(), coeff, framed_len);
			}
		}

		// Gauss-Jordan elimination over GF(2^8) on the (need x need) missing submatrix.
		for (size_t col = 0U; col < need; ++col) {
			size_t pivot = col;
			while (pivot < need && mat[pivot * need + col] == 0U) {
				++pivot;
			}
			if (pivot == need) {
				return false; // Singular submatrix!
			}
			if (pivot != col) {
				for (size_t j = 0U; j < need; ++j) {
					std::swap(mat[col * need + j], mat[pivot * need + j]);
				}
				std::swap(rhs[col], rhs[pivot]);
			}
			const uint8_t inv_p = f.inv(mat[col * need + col]);
			for (size_t j = col; j < need; ++j) {
				mat[col * need + j] = f.mul(mat[col * need + j], inv_p);
			}
			for (uint8_t &b : rhs[col]) {
				b = f.mul(b, inv_p);
			}
			for (size_t row = 0U; row < need; ++row) {
				if (row != col) {
					const uint8_t factor = mat[row * need + col];
					if (factor != 0U) {
						f.add_scaled_row(&mat[row * need], &mat[col * need], factor, need);
						f.add_scaled_row(rhs[row].data(), rhs[col].data(), factor, framed_len);
					}
				}
			}
		}

		r_recovered_data.resize(static_cast<size_t>(p_k));
		size_t miss_cursor = 0U;
		for (int c = 0; c < p_k; ++c) {
			if (p_present[static_cast<size_t>(c)]) {
				r_recovered_data[static_cast<size_t>(c)] = p_shards[static_cast<size_t>(c)];
			} else {
				const std::vector<uint8_t> &solved = rhs[miss_cursor++];
				const uint32_t orig_len =
						static_cast<uint32_t>(solved[0]) |
						(static_cast<uint32_t>(solved[1]) << 8U) |
						(static_cast<uint32_t>(solved[2]) << 16U) |
						(static_cast<uint32_t>(solved[3]) << 24U);
				if (static_cast<size_t>(orig_len) + 4U > framed_len) {
					return false;
				}
				r_recovered_data[static_cast<size_t>(c)].assign(
						solved.begin() + 4,
						solved.begin() + 4 + static_cast<std::ptrdiff_t>(orig_len));
			}
		}
		return true;
	}

private:
	static void frame_shard(const std::vector<uint8_t> &p_src, std::vector<uint8_t> &r_padded) {
		std::fill(r_padded.begin(), r_padded.end(), 0U);
		const uint32_t sz = static_cast<uint32_t>(p_src.size());
		r_padded[0] = static_cast<uint8_t>(sz & 0xFFU);
		r_padded[1] = static_cast<uint8_t>((sz >> 8U) & 0xFFU);
		r_padded[2] = static_cast<uint8_t>((sz >> 16U) & 0xFFU);
		r_padded[3] = static_cast<uint8_t>((sz >> 24U) & 0xFFU);
		if (!p_src.empty()) {
			std::memcpy(r_padded.data() + 4, p_src.data(), p_src.size());
		}
	}
};

// Causal zero-source-delay cross-tick diagonally interleaved Cauchy FEC:
//   - Source shard (t, c) for c in [0, k - 1] is sent immediately at tick t
//     and participates in diagonal codeword g = t + (k - 1 - c) * stride.
//   - Diagonal codeword g gathers k shards {(g - (k - 1 - c) * stride, c)}_{c=0}^{k-1}
//     (treating pre-start ticks < 0 as implicit 0-byte virtual shards) and
//     emits parity r in [0, m - 1] staggered at tick g + (r + 1) * stride.
//   - Any burst blackout of up to m * stride consecutive ticks hits at most m
//     packets per diagonal codeword and is 100% recovered without ARQ RTT wait!
class CrossTickSlidingCauchyInterleaver {
public:
	struct WirePacket {
		int send_tick = 0;
		bool is_parity = false;
		int codeword_id = 0;
		int slot_or_parity = 0; // c in [0, k) if !is_parity, else r in [0, m)
		int source_tick = 0; // equal to send_tick for source shards
		int stream_end_tick = -1; // >= 0 on tail-flush parity packets
		std::vector<uint8_t> payload;
	};

	struct DeliveredShard {
		int source_tick = 0;
		int slot = 0;
		int delivery_tick = 0; // send_tick at which shard became available (before base transit)
		bool via_fec = false;
		std::vector<uint8_t> payload;
	};

	CrossTickSlidingCauchyInterleaver(int p_k, int p_m, int p_stride_ticks) :
			k_(std::max(1, p_k)),
			m_(std::max(1, p_m)),
			stride_(std::max(1, p_stride_ticks)) {}

	int k() const { return k_; }
	int m() const { return m_; }
	int stride() const { return stride_; }

	// Encodes one simulation tick's k source shards and emits both the k
	// immediate source packets and the m staggered diagonal parity packets due
	// at `p_tick`.
	std::vector<WirePacket> encode_tick(
			int p_tick,
			const std::vector<std::vector<uint8_t>> &p_data_shards) {
		std::vector<WirePacket> out;
		if (p_tick < 0 || static_cast<int>(p_data_shards.size()) != k_) {
			return out;
		}
		if (static_cast<int>(enc_source_history_.size()) <= p_tick) {
			enc_source_history_.resize(static_cast<size_t>(p_tick + 1));
		}
		enc_source_history_[static_cast<size_t>(p_tick)] = p_data_shards;
		max_encoded_tick_ = std::max(max_encoded_tick_, p_tick);

		out.reserve(static_cast<size_t>(k_ + m_));
		for (int c = 0; c < k_; ++c) {
			const int g = p_tick + (k_ - 1 - c) * stride_;
			out.push_back({ p_tick, false, g, c, p_tick, -1, p_data_shards[static_cast<size_t>(c)] });
		}
		append_due_parities_for_tick(p_tick, -1, out);
		return out;
	}

	// Emits trailing diagonal parity packets after the final source tick so
	// finite streams receive full parity protection on tail ticks.
	std::vector<WirePacket> flush_tail_parities() {
		std::vector<WirePacket> out;
		if (max_encoded_tick_ < 0) {
			return out;
		}
		const int last_parity_tick = max_encoded_tick_ + (k_ - 1 + m_) * stride_;
		for (int t = max_encoded_tick_ + 1; t <= last_parity_tick; ++t) {
			append_due_parities_for_tick(t, max_encoded_tick_, out);
		}
		return out;
	}

	// Incremental receiver: accepts surviving wire packets and outputs any
	// newly delivered or Cauchy-reconstructed source shards at `p_pkt.send_tick`.
	std::vector<DeliveredShard> receive_packet(const WirePacket &p_pkt) {
		std::vector<DeliveredShard> newly_delivered;
		if (p_pkt.codeword_id < 0) {
			return newly_delivered;
		}

		ensure_decoder_codeword(p_pkt.codeword_id, p_pkt.stream_end_tick);
		DecoderCodeword &cw = dec_codewords_[static_cast<size_t>(p_pkt.codeword_id)];

		if (!p_pkt.is_parity) {
			const int c = p_pkt.slot_or_parity;
			if (c < 0 || c >= k_) {
				return newly_delivered;
			}
			if (!cw.present[static_cast<size_t>(c)]) {
				cw.present[static_cast<size_t>(c)] = true;
				cw.shards[static_cast<size_t>(c)] = p_pkt.payload;
				++cw.present_count;
			}
			if (!cw.delivered[static_cast<size_t>(c)]) {
				cw.delivered[static_cast<size_t>(c)] = true;
				if (p_pkt.source_tick >= 0) {
					newly_delivered.push_back({ p_pkt.source_tick, c, p_pkt.send_tick, false, p_pkt.payload });
				}
			}
		} else {
			const int r = p_pkt.slot_or_parity;
			if (r < 0 || r >= m_) {
				return newly_delivered;
			}
			const size_t idx = static_cast<size_t>(k_ + r);
			if (!cw.present[idx]) {
				cw.present[idx] = true;
				cw.shards[idx] = p_pkt.payload;
				++cw.present_count;
			}
		}

		// Attempt Cauchy erasure decode whenever >= k shards are present and at
		// least one real source slot in this diagonal codeword is still missing.
		if (!cw.all_delivered && cw.present_count >= k_) {
			bool any_missing = false;
			for (int c = 0; c < k_; ++c) {
				if (!cw.delivered[static_cast<size_t>(c)]) {
					any_missing = true;
					break;
				}
			}
			if (!any_missing) {
				cw.all_delivered = true;
			} else {
				std::vector<std::vector<uint8_t>> recovered;
				if (CauchyGf256Codec::decode_erasures(k_, m_, cw.shards, cw.present, recovered)) {
					for (int c = 0; c < k_; ++c) {
						const size_t cu = static_cast<size_t>(c);
						if (!cw.delivered[cu]) {
							cw.present[cu] = true;
							cw.shards[cu] = recovered[cu];
							cw.delivered[cu] = true;
							const int src_tick = p_pkt.codeword_id - (k_ - 1 - c) * stride_;
							if (src_tick >= 0 && (p_pkt.stream_end_tick < 0 || src_tick <= p_pkt.stream_end_tick)) {
								newly_delivered.push_back({ src_tick, c, p_pkt.send_tick, true, recovered[cu] });
							}
						}
					}
					cw.present_count = std::max(cw.present_count, k_);
					cw.all_delivered = true;
				}
			}
		}
		return newly_delivered;
	}

private:
	struct DecoderCodeword {
		bool initialized = false;
		bool all_delivered = false;
		int present_count = 0;
		std::vector<std::vector<uint8_t>> shards;
		std::vector<bool> present;
		std::vector<bool> delivered;
	};

	int k_ = 4;
	int m_ = 2;
	int stride_ = 2;
	int max_encoded_tick_ = -1;
	std::vector<std::vector<std::vector<uint8_t>>> enc_source_history_;
	std::vector<DecoderCodeword> dec_codewords_;

	void ensure_encoded_parities(int p_g, std::vector<std::vector<uint8_t>> &r_parities) const {
		std::vector<std::vector<uint8_t>> group(static_cast<size_t>(k_));
		for (int c = 0; c < k_; ++c) {
			const int src_t = p_g - (k_ - 1 - c) * stride_;
			if (src_t >= 0 && src_t <= max_encoded_tick_ &&
					!enc_source_history_[static_cast<size_t>(src_t)].empty()) {
				group[static_cast<size_t>(c)] =
						enc_source_history_[static_cast<size_t>(src_t)][static_cast<size_t>(c)];
			}
			// Pre-start (< 0) or post-end (> max_encoded_tick_) virtual slots are empty 0-byte shards.
		}
		r_parities = CauchyGf256Codec::encode_parity(group, m_);
	}

	void append_due_parities_for_tick(
			int p_tick,
			int p_stream_end_tick,
			std::vector<WirePacket> &r_out) const {
		const int max_valid_g = max_encoded_tick_ + (k_ - 1) * stride_;
		for (int r = 0; r < m_; ++r) {
			const int g = p_tick - (r + 1) * stride_;
			if (g >= 0 && g <= max_valid_g) {
				std::vector<std::vector<uint8_t>> parities;
				ensure_encoded_parities(g, parities);
				if (r < static_cast<int>(parities.size())) {
					r_out.push_back({ p_tick, true, g, r, -1, p_stream_end_tick,
							std::move(parities[static_cast<size_t>(r)]) });
				}
			}
		}
	}

	void ensure_decoder_codeword(int p_g, int p_stream_end_tick) {
		if (static_cast<int>(dec_codewords_.size()) <= p_g) {
			dec_codewords_.resize(static_cast<size_t>(p_g + 1));
		}
		DecoderCodeword &cw = dec_codewords_[static_cast<size_t>(p_g)];
		if (!cw.initialized) {
			cw.initialized = true;
			cw.shards.resize(static_cast<size_t>(k_ + m_));
			cw.present.assign(static_cast<size_t>(k_ + m_), false);
			cw.delivered.assign(static_cast<size_t>(k_), false);
			for (int c = 0; c < k_; ++c) {
				const int src_t = p_g - (k_ - 1 - c) * stride_;
				if (src_t < 0) {
					cw.present[static_cast<size_t>(c)] = true;
					cw.delivered[static_cast<size_t>(c)] = true;
					++cw.present_count;
				}
			}
		}
		if (p_stream_end_tick >= 0) {
			for (int c = 0; c < k_; ++c) {
				const int src_t = p_g - (k_ - 1 - c) * stride_;
				if (src_t > p_stream_end_tick && !cw.present[static_cast<size_t>(c)]) {
					cw.present[static_cast<size_t>(c)] = true;
					cw.delivered[static_cast<size_t>(c)] = true;
					++cw.present_count;
				}
			}
		}
	}
};

} // namespace mathdot_bandwidth
