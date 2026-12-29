/**************************************************************************/
/*  netcode_sync.h                                                        */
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

// Pure C++17 reference header studying deterministic lockstep, rollback,
// clock synchronization, incremental world hashing, client prediction,
// snapshot interpolation, and server lag compensation:
//
//   1. Discrete-convex delay-vs-rollback optimal control (`optimal_input_delay`):
//        J(d; R) = c_lat * d
//                + c_rb * E[min((X - d)_+, R)]
//                + c_stall * E[(X - d - R)_+]
//      over Gilbert-Elliott 2-state Markov bursty loss channels (Gilbert 1960;
//      Elliott 1963) with k-packet redundant UDP input piggybacking and exact
//      multi-peer order-statistic barriers max_{p=1..P} X_p.
//   2. Cristian-Mills minimum-wedge asymmetric clock filter & Jury-certified
//      two-peer rift pacesetter (`CristianWedgeFilter`, `RiftPacesetter`,
//      `BresenhamCadenceAccumulator`; Cristian 1989; Mills 1995) with exact
//      delayed-feedback stability limit k_crit(M) = sin(pi / (4M + 2)).
//   3. Abelian homomorphic incremental world digest (`LtHash256` over
//      (Z_{2^64})^4, Bellare & Micciancio 1997) with canonical length-framed
//      entity mixing and 2-phase dyadic-tick + radix-b Merkle bucket desync
//      localization.
//   4. Client-server reconciliation ring (`ClientPredictionRing`), exact
//      zero-order-hold (ZOH) critically-damped spring error propagator
//      (`CriticallyDampedSmoother3D`), and Fritsch-Carlson monotone-clamped
//      cubic Hermite 3D sampler (`sample_hermite_clamped_3d`, Fritsch &
//      Carlson 1980).
//   5. Server-side fractional-tick continuous ray-vs-capsule lag compensator
//      with Cristian causal anti-backtrack timestamp clamping
//      (`LagCompensatedHistory3D`, Bernier 2001; Cristian 1989).
//
// Complements existing classes in `modules/mathdot/mathdot_network.h` without
// overlap: `MathdotStateCoder` handles arithmetic delta coding of state arrays,
// `MathdotStateDiff` performs IBLT set-difference decoding on flat 64-bit items,
// and `MathdotRepair` provides GF(2^8) packet erasure coding.
//
// Intentionally omits <cassert> so all preconditions and runtime checks remain
// active under -O2 -DNDEBUG builds.

#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <limits>
#include <utility>
#include <vector>

namespace mathdot_netcode {

inline constexpr double kPi = 3.14159265358979323846264338327950288;

//==============================================================================
// Basic 3D Vector & 64-Bit Mixing Primitives
//==============================================================================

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
	Vec3 operator/(double p_s) const {
		const double inv = 1.0 / p_s;
		return Vec3(x * inv, y * inv, z * inv);
	}

	Vec3 &operator+=(const Vec3 &p_o) {
		x += p_o.x;
		y += p_o.y;
		z += p_o.z;
		return *this;
	}

	Vec3 &operator-=(const Vec3 &p_o) {
		x -= p_o.x;
		y -= p_o.y;
		z -= p_o.z;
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

inline Vec3 lerp3(const Vec3 &p_a, const Vec3 &p_b, double p_t) {
	return p_a + (p_b - p_a) * p_t;
}

inline uint64_t rotl64(uint64_t p_x, int p_r) {
	return (p_x << p_r) | (p_x >> (64 - p_r));
}

inline uint64_t splitmix64(uint64_t p_x) {
	p_x += 0x9e3779b97f4a7c15ULL;
	p_x = (p_x ^ (p_x >> 30)) * 0xbf58476d1ce4e5b9ULL;
	p_x = (p_x ^ (p_x >> 27)) * 0x94d049bb133111ebULL;
	return p_x ^ (p_x >> 31);
}

inline uint64_t load_le64_padded(const uint8_t *p_src, size_t p_rem, uint8_t p_pad_marker) {
	uint64_t word = 0ULL;
	for (size_t i = 0; i < p_rem && i < 8U; ++i) {
		word |= static_cast<uint64_t>(p_src[i]) << (8U * i);
	}
	if (p_rem < 8U) {
		word |= static_cast<uint64_t>(p_pad_marker) << (8U * p_rem);
	}
	return word;
}

//==============================================================================
// 1. Discrete-Convex Delay-vs-Rollback Optimal Control & Multi-Peer Barrier
//==============================================================================

struct GilbertElliottChannel {
	// Two-state Markov bursty loss parameters (G = low-loss state, B = burst state).
	double p_good_to_bad = 0.02;
	double p_bad_to_good = 0.25;
	double loss_good = 0.002;
	double loss_bad = 0.75;
	// Number of consecutive outgoing tick packets piggybacking each input frame.
	int k_redundancy = 3;
	// Additional fallback recovery ticks if all k_redundancy packets drop.
	int nack_penalty_ticks = 6;
	// Discrete support cap D_max (ticks).
	int max_delay_ticks = 32;
	// Base one-way network transit + jitter PMF (index = delay in ticks).
	std::vector<double> base_transit_pmf = { 0.0, 0.2, 0.6, 0.2 };
};

inline std::vector<double> build_peer_arrival_pmf(const GilbertElliottChannel &p_ch) {
	const int d_max = std::max(1, p_ch.max_delay_ticks);
	std::vector<double> out(static_cast<size_t>(d_max + 1), 0.0);

	const double p_gb = std::clamp(p_ch.p_good_to_bad, 0.0, 1.0);
	const double p_bg = std::clamp(p_ch.p_bad_to_good, 0.0, 1.0);
	const double eps_g = std::clamp(p_ch.loss_good, 0.0, 0.999999);
	const double eps_b = std::clamp(p_ch.loss_bad, 0.0, 0.999999);
	const int k_red = std::max(1, p_ch.k_redundancy);
	const int nack_pen = std::max(0, p_ch.nack_penalty_ticks);

	// Stationary state probabilities (pi_G, pi_B) of the 2-state Markov chain.
	double pi_g = 1.0;
	double pi_b = 0.0;
	if (p_gb + p_bg > 1e-15) {
		pi_g = p_bg / (p_gb + p_bg);
		pi_b = p_gb / (p_gb + p_bg);
	}

	// Exact phase-type propagation for index j >= 0 of first surviving UDP packet
	// carrying or recovering tick t's input.
	const int horizon = std::max(128, d_max * 4);
	std::vector<double> loss_lag_pmf(static_cast<size_t>(d_max + 1), 0.0);
	double w_g = pi_g;
	double w_b = pi_b;
	for (int j = 0; j < horizon; ++j) {
		const double p_deliver = w_g * (1.0 - eps_g) + w_b * (1.0 - eps_b);
		const int lag_ticks = (j < k_red) ? std::min(d_max, j) : std::min(d_max, j + nack_pen);
		loss_lag_pmf[static_cast<size_t>(lag_ticks)] += p_deliver;

		const double u_g = w_g * eps_g;
		const double u_b = w_b * eps_b;
		w_g = u_g * (1.0 - p_gb) + u_b * p_bg;
		w_b = u_g * p_gb + u_b * (1.0 - p_bg);
		if (w_g + w_b < 1e-16) {
			w_g = 0.0;
			w_b = 0.0;
			break;
		}
	}
	loss_lag_pmf[static_cast<size_t>(d_max)] += (w_g + w_b);

	// Normalize base transit PMF (fallback to 1-tick transit if empty/degenerate).
	std::vector<double> transit = p_ch.base_transit_pmf;
	double transit_sum = 0.0;
	for (double &v : transit) {
		v = std::max(0.0, v);
		transit_sum += v;
	}
	if (transit.empty() || transit_sum <= 1e-15) {
		transit = { 0.0, 1.0 };
		transit_sum = 1.0;
	}
	for (double &v : transit) {
		v /= transit_sum;
	}

	// Exact discrete convolution clamped at D_max.
	for (size_t i = 0; i < transit.size(); ++i) {
		if (transit[i] == 0.0) {
			continue;
		}
		for (int lag = 0; lag <= d_max; ++lag) {
			const double p_l = loss_lag_pmf[static_cast<size_t>(lag)];
			if (p_l == 0.0) {
				continue;
			}
			const int total_d = std::min(d_max, static_cast<int>(i) + lag);
			out[static_cast<size_t>(total_d)] += transit[i] * p_l;
		}
	}

	double total_mass = 0.0;
	for (double v : out) {
		total_mass += v;
	}
	if (total_mass > 0.0) {
		for (double &v : out) {
			v /= total_mass;
		}
	}
	return out;
}

// Exact arrival-delay PMF for the multi-peer synchronization barrier
// X_max = max_{p = 1..P} X_p via CDF multiplication F_max(k) = prod_p F_p(k).
inline std::vector<double> max_order_statistic_pmf(
		const std::vector<std::vector<double>> &p_peer_pmfs) {
	if (p_peer_pmfs.empty()) {
		return {};
	}
	size_t max_len = 0;
	for (const std::vector<double> &pmf : p_peer_pmfs) {
		max_len = std::max(max_len, pmf.size());
	}
	if (max_len == 0U) {
		return {};
	}

	std::vector<double> cdf_prod(max_len, 1.0);
	for (const std::vector<double> &pmf : p_peer_pmfs) {
		double peer_sum = 0.0;
		for (double v : pmf) {
			peer_sum += std::max(0.0, v);
		}
		if (peer_sum <= 1e-15) {
			return {};
		}
		double running_cdf = 0.0;
		for (size_t k = 0; k < max_len; ++k) {
			if (k < pmf.size()) {
				running_cdf += std::max(0.0, pmf[k]) / peer_sum;
			}
			cdf_prod[k] *= std::min(1.0, running_cdf);
		}
	}

	std::vector<double> out(max_len, 0.0);
	out[0] = std::max(0.0, cdf_prod[0]);
	for (size_t k = 1U; k < max_len; ++k) {
		out[k] = std::max(0.0, cdf_prod[k] - cdf_prod[k - 1U]);
	}
	double total_mass = 0.0;
	for (double v : out) {
		total_mass += v;
	}
	if (total_mass > 0.0) {
		for (double &v : out) {
			v /= total_mass;
		}
	}
	return out;
}

struct DelayControlWeights {
	double c_latency = 1.0;
	double c_rollback = 1.5;
	double c_stall = 40.0;
	// R = 0 selects pure lockstep; R > 0 selects bounded R-tick rollback + stall.
	int max_rollback_ticks = 0;
};

inline double evaluate_delay_cost(
		const std::vector<double> &p_pmf,
		int p_delay,
		const DelayControlWeights &p_w) {
	const int d = std::max(0, p_delay);
	const int r_cap = std::max(0, p_w.max_rollback_ticks);
	double exp_rb = 0.0;
	double exp_stall = 0.0;
	for (size_t x = 0; x < p_pmf.size(); ++x) {
		const double px = p_pmf[x];
		const int xi = static_cast<int>(x);
		const int excess = std::max(0, xi - d);
		const int rb = std::min(excess, r_cap);
		const int stall = std::max(0, xi - d - r_cap);
		exp_rb += px * static_cast<double>(rb);
		exp_stall += px * static_cast<double>(stall);
	}
	return p_w.c_latency * static_cast<double>(d) +
			p_w.c_rollback * exp_rb +
			p_w.c_stall * exp_stall;
}

struct DelayControlSolution {
	bool valid = false;
	int optimal_delay_ticks = 0;
	double optimal_cost = 0.0;
	double expected_arrival_ticks = 0.0;
	double expected_rollback_ticks = 0.0;
	double expected_stall_ticks = 0.0;
	double stall_probability = 0.0;
	double min_second_difference = 0.0;
};

// Solves min_{d in {0..D_max}} J(d; R) in O(D_max) survival-prefix build +
// O(log D_max) binary search on the monotone discrete first difference:
//   Delta J(d; R) = c_lat - c_rb * S(d) - (c_stall - c_rb) * S(d + R),
// where S(k) = P(X > k). Discrete convexity Delta^2 J(d; R) >= 0 holds for all
// distributions whenever 0 <= c_rb <= c_stall and R >= 0.
inline DelayControlSolution optimal_input_delay(
		const std::vector<double> &p_pmf,
		const DelayControlWeights &p_w) {
	DelayControlSolution sol;
	if (p_pmf.empty()) {
		return sol;
	}

	const int d_max = static_cast<int>(p_pmf.size()) - 1;
	double min_d2 = std::numeric_limits<double>::infinity();
	for (int d = 0; d <= std::max(0, d_max - 2); ++d) {
		const double j0 = evaluate_delay_cost(p_pmf, d, p_w);
		const double j1 = evaluate_delay_cost(p_pmf, d + 1, p_w);
		const double j2 = evaluate_delay_cost(p_pmf, d + 2, p_w);
		min_d2 = std::min(min_d2, j2 - 2.0 * j1 + j0);
	}
	if (!std::isfinite(min_d2)) {
		min_d2 = 0.0;
	}
	sol.min_second_difference = min_d2;

	if (p_w.c_latency < 0.0 || p_w.c_rollback < 0.0 ||
			p_w.max_rollback_ticks < 0 || p_w.c_stall < p_w.c_rollback) {
		sol.valid = false;
		return sol;
	}

	double mass = 0.0;
	double mean_x = 0.0;
	for (int x = 0; x <= d_max; ++x) {
		const double px = p_pmf[static_cast<size_t>(x)];
		if (px < -1e-15) {
			return sol;
		}
		const double clamped_p = std::max(0.0, px);
		mass += clamped_p;
		mean_x += clamped_p * static_cast<double>(x);
	}
	if (mass <= 1e-12) {
		return sol;
	}

	// Tail survival S[k] = P(X > k) for k = 0..d_max.
	std::vector<double> survival(static_cast<size_t>(d_max + 1), 0.0);
	double tail = 0.0;
	for (int k = d_max; k >= 0; --k) {
		survival[static_cast<size_t>(k)] = tail;
		tail += std::max(0.0, p_pmf[static_cast<size_t>(k)]) / mass;
	}

	const int r_cap = p_w.max_rollback_ticks;
	auto delta_j = [&](int p_d) -> double {
		const double s_d = (p_d <= d_max) ? survival[static_cast<size_t>(p_d)] : 0.0;
		const int dr = p_d + r_cap;
		const double s_dr = (dr <= d_max) ? survival[static_cast<size_t>(dr)] : 0.0;
		return p_w.c_latency -
				p_w.c_rollback * s_d -
				(p_w.c_stall - p_w.c_rollback) * s_dr;
	};

	// Monotone binary search for smallest d in [0, d_max] with Delta J(d; R) >= 0.
	int lo = 0;
	int hi = d_max;
	while (lo < hi) {
		const int mid = lo + (hi - lo) / 2;
		if (delta_j(mid) >= -1e-14) {
			hi = mid;
		} else {
			lo = mid + 1;
		}
	}

	const int d_star = lo;
	double exp_rb = 0.0;
	double exp_stall = 0.0;
	for (int x = 0; x <= d_max; ++x) {
		const double px = std::max(0.0, p_pmf[static_cast<size_t>(x)]) / mass;
		const int excess = std::max(0, x - d_star);
		exp_rb += px * static_cast<double>(std::min(excess, r_cap));
		exp_stall += px * static_cast<double>(std::max(0, x - d_star - r_cap));
	}

	sol.valid = true;
	sol.optimal_delay_ticks = d_star;
	sol.optimal_cost = p_w.c_latency * static_cast<double>(d_star) +
			p_w.c_rollback * exp_rb +
			p_w.c_stall * exp_stall;
	sol.expected_arrival_ticks = mean_x / mass;
	sol.expected_rollback_ticks = exp_rb;
	sol.expected_stall_ticks = exp_stall;
	sol.stall_probability = (d_star + r_cap <= d_max)
			? survival[static_cast<size_t>(d_star + r_cap)]
			: 0.0;
	return sol;
}

//==============================================================================
// 2. Cristian-Mills Minimum-Wedge Filter & Jury-Certified Rift Pacesetter
//==============================================================================

struct PingPongSample {
	double t1_send_local = 0.0;
	double t2_recv_remote = 0.0;
	double t3_send_remote = 0.0;
	double t4_recv_local = 0.0;
};

struct WedgeClockEstimate {
	bool valid = false;
	double rtt_min_wedge = 0.0;
	double forward_wedge = 0.0;
	double reverse_wedge = 0.0;
	// Half-difference (u_wedge - v_wedge) / 2: driving rift_advantage -> 0
	// equalizes minimum arrival lag on asymmetric paths while rejecting
	// one-sided queuing jitter spikes.
	double rift_advantage = 0.0;
	// Cristian causal clock-offset interval [theta_lower, theta_upper] for
	// true offset theta = C_remote - C_local.
	double theta_lower = 0.0;
	double theta_upper = 0.0;
	double theta_midpoint = 0.0;
	double uncertainty_radius = 0.0;
};

class CristianWedgeFilter {
	std::vector<PingPongSample> ring_;
	size_t head_ = 0;
	size_t count_ = 0;
	double max_drift_rate_ = 1e-4; // 100 ppm crystal drift allowance.
	double min_uplink_sec_ = 0.0;
	double min_downlink_sec_ = 0.0;

public:
	explicit CristianWedgeFilter(
			size_t p_window_size = 32U,
			double p_max_drift_rate = 1e-4,
			double p_min_uplink_sec = 0.0,
			double p_min_downlink_sec = 0.0) :
			ring_(std::max<size_t>(1U, p_window_size)),
			max_drift_rate_(std::max(0.0, p_max_drift_rate)),
			min_uplink_sec_(std::max(0.0, p_min_uplink_sec)),
			min_downlink_sec_(std::max(0.0, p_min_downlink_sec)) {}

	void clear() {
		head_ = 0;
		count_ = 0;
	}

	bool push_sample(const PingPongSample &p_s) {
		if (p_s.t4_recv_local < p_s.t1_send_local ||
				p_s.t3_send_remote < p_s.t2_recv_remote) {
			return false;
		}
		const double rtt = (p_s.t4_recv_local - p_s.t1_send_local) -
				(p_s.t3_send_remote - p_s.t2_recv_remote);
		if (rtt < -1e-12) {
			return false;
		}
		ring_[head_] = p_s;
		head_ = (head_ + 1U) % ring_.size();
		if (count_ < ring_.size()) {
			++count_;
		}
		return true;
	}

	WedgeClockEstimate estimate(double p_now_local) const {
		WedgeClockEstimate est;
		if (count_ == 0U) {
			return est;
		}

		double u_min = std::numeric_limits<double>::infinity();
		double v_min = std::numeric_limits<double>::infinity();
		for (size_t i = 0; i < count_; ++i) {
			const PingPongSample &s = ring_[i];
			const double age = std::max(0.0, p_now_local - s.t4_recv_local);
			const double drift_pad = max_drift_rate_ * age;
			// Forward apparent delay u_i = T_2 - T_1 = theta + d_up
			// Reverse apparent delay v_i = T_4 - T_3 = -theta + d_down
			const double u_i = (s.t2_recv_remote - s.t1_send_local) + drift_pad;
			const double v_i = (s.t4_recv_local - s.t3_send_remote) + drift_pad;
			u_min = std::min(u_min, u_i);
			v_min = std::min(v_min, v_i);
		}

		est.valid = true;
		est.forward_wedge = u_min;
		est.reverse_wedge = v_min;
		est.rtt_min_wedge = std::max(0.0, u_min + v_min);
		est.rift_advantage = 0.5 * (u_min - v_min);
		est.theta_lower = -v_min + min_downlink_sec_;
		est.theta_upper = u_min - min_uplink_sec_;
		est.theta_midpoint = 0.5 * (est.theta_lower + est.theta_upper);
		est.uncertainty_radius = std::max(0.0, 0.5 * (est.theta_upper - est.theta_lower));
		return est;
	}
};

// Exact Jury / unit-circle Hopf stability limit for symmetric two-peer delayed
// rift control e_{t+1} = e_t - 2 * k * e_{t-M}:
//   z^{M+1} - z^M + 2k = 0  ==>  rho(A) < 1  iff  0 < k < sin(pi / (4M + 2)).
inline double rift_critical_gain(int p_delay_epochs) {
	const int m = std::max(0, p_delay_epochs);
	return std::sin(kPi / static_cast<double>(4 * m + 2));
}

// Overflow-safe exact 64-bit integer Bresenham fractional cadence accumulator.
// Converts elapsed microseconds + signed parts-per-million rate trim into
// deterministic integer tick steps with zero floating-point drift.
class BresenhamCadenceAccumulator {
public:
	static constexpr int64_t kPpmScale = 1000000LL;
	static constexpr int64_t kUsecPerSec = 1000000LL;
	static constexpr int64_t kDenominator = kPpmScale * kUsecPerSec; // 10^12
	static constexpr int64_t kMaxAbsTrimPpm = 100000LL; // +/- 10%

private:
	int64_t tick_hz_ = 60;
	int64_t phase_rem_ = 0;
	int64_t total_ticks_ = 0;

public:
	explicit BresenhamCadenceAccumulator(int64_t p_tick_hz = 60) :
			tick_hz_(std::max<int64_t>(1, p_tick_hz)) {}

	void reset() {
		phase_rem_ = 0;
		total_ticks_ = 0;
	}

	int step_usec(int64_t p_dt_usec, int64_t p_trim_ppm = 0) {
		if (p_dt_usec <= 0) {
			return 0;
		}
		const int64_t clamped_ppm = std::clamp(p_trim_ppm, -kMaxAbsTrimPpm, kMaxAbsTrimPpm);
		const int64_t rate_num = tick_hz_ * (kPpmScale + clamped_ppm);

		// Decompose p_dt_usec = q_sec * 10^6 + r_usec so intermediate products
		// never exceed ~10^14 inside signed 64-bit integers.
		const int64_t q_sec = p_dt_usec / kUsecPerSec;
		const int64_t r_usec = p_dt_usec % kUsecPerSec;

		const int64_t q_prod = q_sec * rate_num;
		int64_t whole_ticks = q_prod / kPpmScale;
		const int64_t q_rem = (q_prod % kPpmScale) * kUsecPerSec;

		const int64_t accum = phase_rem_ + q_rem + r_usec * rate_num;
		whole_ticks += accum / kDenominator;
		phase_rem_ = accum % kDenominator;
		total_ticks_ += whole_ticks;
		return static_cast<int>(whole_ticks);
	}

	int64_t total_ticks() const { return total_ticks_; }
	int64_t phase_remainder() const { return phase_rem_; }
	double interpolation_alpha() const {
		return static_cast<double>(phase_rem_) / static_cast<double>(kDenominator);
	}
};

class RiftPacesetter {
	int delay_epochs_ = 2;
	double gain_k_ = 0.15;
	int64_t max_trim_ppm_ = 25000; // +/- 2.5% subtle cadence trim cap.
	BresenhamCadenceAccumulator cadence_;

public:
	RiftPacesetter(
			int64_t p_tick_hz = 60,
			int p_delay_epochs = 2,
			double p_safety_fraction = 0.5,
			int64_t p_max_trim_ppm = 25000) :
			delay_epochs_(std::max(0, p_delay_epochs)),
			gain_k_(std::clamp(p_safety_fraction, 0.01, 0.95) * rift_critical_gain(delay_epochs_)),
			max_trim_ppm_(std::clamp<int64_t>(p_max_trim_ppm, 100, BresenhamCadenceAccumulator::kMaxAbsTrimPpm)),
			cadence_(p_tick_hz) {}

	double gain() const { return gain_k_; }
	double critical_gain() const { return rift_critical_gain(delay_epochs_); }
	bool is_jury_stable() const { return gain_k_ > 0.0 && gain_k_ < critical_gain(); }

	// Converts delayed tick-rift error (local_tick_phase - remote_tick_phase)
	// measured over an epoch of p_ticks_per_epoch ticks into integer ppm trim.
	int64_t compute_trim_ppm(double p_delayed_rift_ticks, double p_ticks_per_epoch = 1.0) const {
		const double denom = std::max(1e-6, p_ticks_per_epoch);
		const double raw_ppm = -(gain_k_ * p_delayed_rift_ticks / denom) *
				static_cast<double>(BresenhamCadenceAccumulator::kPpmScale);
		const int64_t rounded = static_cast<int64_t>(std::llround(raw_ppm));
		return std::clamp(rounded, -max_trim_ppm_, max_trim_ppm_);
	}

	int step_frame_usec(int64_t p_dt_usec, double p_delayed_rift_ticks, double p_ticks_per_epoch = 1.0) {
		const int64_t trim = compute_trim_ppm(p_delayed_rift_ticks, p_ticks_per_epoch);
		return cadence_.step_usec(p_dt_usec, trim);
	}

	const BresenhamCadenceAccumulator &cadence() const { return cadence_; }
};

//==============================================================================
// 3. Abelian Homomorphic LtHash256 & 2-Phase Dyadic + Radix-b Desync Localizer
//==============================================================================

// Abelian homomorphic multiset/set digest over (Z_{2^64})^4 following
// Bellare & Micciancio (EUROCRYPT 1997, DOI: 10.1007/3-540-69053-0_13).
// Wrapping 64-bit integer addition per lane gives O(1) order-independent
// insert, remove, in-place entity state update, and parallel shard merge
// without the h ^ h == 0 duplicate-cancellation flaw of GF(2) XOR digests.
struct LtHash256 {
	std::array<uint64_t, 4> lanes = { 0ULL, 0ULL, 0ULL, 0ULL };

	bool operator==(const LtHash256 &p_o) const { return lanes == p_o.lanes; }
	bool operator!=(const LtHash256 &p_o) const { return lanes != p_o.lanes; }

	bool is_zero() const {
		return (lanes[0] | lanes[1] | lanes[2] | lanes[3]) == 0ULL;
	}

	void clear() { lanes = { 0ULL, 0ULL, 0ULL, 0ULL }; }

	void add(const LtHash256 &p_o) {
		for (size_t i = 0; i < 4U; ++i) {
			lanes[i] += p_o.lanes[i];
		}
	}

	void sub(const LtHash256 &p_o) {
		for (size_t i = 0; i < 4U; ++i) {
			lanes[i] -= p_o.lanes[i];
		}
	}

	static LtHash256 sum(const LtHash256 &p_a, const LtHash256 &p_b) {
		LtHash256 r = p_a;
		r.add(p_b);
		return r;
	}

	static LtHash256 diff(const LtHash256 &p_a, const LtHash256 &p_b) {
		LtHash256 r = p_a;
		r.sub(p_b);
		return r;
	}

	static void sip_round_4lane(std::array<uint64_t, 4> &r_v) {
		r_v[0] += r_v[1];
		r_v[1] = rotl64(r_v[1], 13) ^ r_v[0];
		r_v[0] = rotl64(r_v[0], 32);
		r_v[2] += r_v[3];
		r_v[3] = rotl64(r_v[3], 16) ^ r_v[2];
		r_v[0] += r_v[3];
		r_v[3] = rotl64(r_v[3], 21) ^ r_v[0];
		r_v[2] += r_v[1];
		r_v[1] = rotl64(r_v[1], 17) ^ r_v[2];
		r_v[2] = rotl64(r_v[2], 32);
	}

	static void absorb_word(std::array<uint64_t, 4> &r_v, uint64_t p_word) {
		r_v[3] ^= p_word;
		sip_round_4lane(r_v);
		sip_round_4lane(r_v);
		r_v[0] ^= p_word;
	}

	// Canonical length-framed multi-field entity hash:
	// absorbs (domain_seed, entity_id, field_count), then for each field absorbs
	// explicit byte length before 0x80-delimited 64-bit payload blocks.
	static LtHash256 hash_entity_fields_framed(
			uint64_t p_entity_id,
			const std::vector<std::vector<uint8_t>> &p_fields,
			uint64_t p_domain_seed = 0x4d415448444f5437ULL) {
		std::array<uint64_t, 4> v = {
			0x736f6d6570736575ULL ^ splitmix64(p_domain_seed),
			0x646f72616e646f6dULL ^ splitmix64(p_domain_seed ^ 0x101ULL),
			0x6c7967656e657261ULL ^ splitmix64(p_domain_seed ^ 0x202ULL),
			0x7465646279746573ULL ^ splitmix64(p_domain_seed ^ 0x303ULL)
		};

		absorb_word(v, p_entity_id);
		absorb_word(v, static_cast<uint64_t>(p_fields.size()) ^ 0x9e3779b97f4a7c15ULL);

		for (const std::vector<uint8_t> &field : p_fields) {
			absorb_word(v, static_cast<uint64_t>(field.size()));
			size_t offset = 0;
			while (offset < field.size()) {
				const size_t rem = field.size() - offset;
				const uint64_t w = load_le64_padded(field.data() + offset, std::min<size_t>(8U, rem), 0x80U);
				absorb_word(v, w);
				offset += 8U;
			}
			if ((field.size() % 8U) == 0U) {
				absorb_word(v, 0x80ULL);
			}
		}

		v[2] ^= 0xffULL;
		sip_round_4lane(v);
		sip_round_4lane(v);
		sip_round_4lane(v);
		sip_round_4lane(v);

		LtHash256 h;
		h.lanes[0] = splitmix64(v[0] ^ v[2]);
		h.lanes[1] = splitmix64(v[1] ^ v[3]);
		h.lanes[2] = splitmix64(rotl64(v[0], 17) + v[3]);
		h.lanes[3] = splitmix64(rotl64(v[1], 29) + v[2]);
		return h;
	}

	static LtHash256 hash_entity_framed(
			uint64_t p_entity_id,
			const uint8_t *p_data,
			size_t p_len,
			uint64_t p_domain_seed = 0x4d415448444f5437ULL) {
		std::vector<uint8_t> single_field;
		if (p_data != nullptr && p_len > 0U) {
			single_field.assign(p_data, p_data + p_len);
		}
		return hash_entity_fields_framed(p_entity_id, { single_field }, p_domain_seed);
	}

	void insert_entity(uint64_t p_entity_id, const uint8_t *p_data, size_t p_len) {
		add(hash_entity_framed(p_entity_id, p_data, p_len));
	}

	void remove_entity(uint64_t p_entity_id, const uint8_t *p_data, size_t p_len) {
		sub(hash_entity_framed(p_entity_id, p_data, p_len));
	}

	void update_entity(
			uint64_t p_entity_id,
			const uint8_t *p_old_data,
			size_t p_old_len,
			const uint8_t *p_new_data,
			size_t p_new_len) {
		sub(hash_entity_framed(p_entity_id, p_old_data, p_old_len));
		add(hash_entity_framed(p_entity_id, p_new_data, p_new_len));
	}
};

// Incremental Radix-b Homomorphic Merkle Bucket Tree backed by LtHash256.
// Every internal bucket stores the exact (Z_{2^64})^4 sum of its children, so:
//   1. An entity update refreshes ceil(log_b N) buckets in O(log_b N) time.
//   2. During desync localization at a mismatching parent bucket with m
//      children, transmitting (m - 1) child digests suffices because the last
//      child digest is algebraically D_{m-1} = D_parent - sum_{c=0}^{m-2} D_c.
class RadixHomomorphicTree {
	size_t num_slots_ = 0;
	size_t radix_ = 8;
	// levels_[0] = root (size 1), ..., levels_.back() = leaves (size num_slots_).
	std::vector<std::vector<LtHash256>> levels_;
	std::vector<uint64_t> entity_ids_;
	std::vector<std::vector<uint8_t>> payloads_;

public:
	RadixHomomorphicTree() = default;

	RadixHomomorphicTree(size_t p_num_slots, size_t p_radix = 8U) {
		init(p_num_slots, p_radix);
	}

	void init(size_t p_num_slots, size_t p_radix = 8U) {
		num_slots_ = std::max<size_t>(1U, p_num_slots);
		radix_ = std::max<size_t>(2U, p_radix);
		entity_ids_.assign(num_slots_, 0ULL);
		payloads_.assign(num_slots_, {});

		std::vector<size_t> level_sizes;
		size_t cur = num_slots_;
		level_sizes.push_back(cur);
		while (cur > 1U) {
			cur = (cur + radix_ - 1U) / radix_;
			level_sizes.push_back(cur);
		}
		std::reverse(level_sizes.begin(), level_sizes.end());
		levels_.clear();
		for (size_t sz : level_sizes) {
			levels_.emplace_back(sz);
		}
	}

	size_t num_slots() const { return num_slots_; }
	size_t radix() const { return radix_; }
	size_t num_levels() const { return levels_.size(); }

	const LtHash256 &root_digest() const { return levels_.front()[0]; }

	const LtHash256 &node_digest(size_t p_level, size_t p_index) const {
		return levels_[p_level][p_index];
	}

	size_t level_size(size_t p_level) const {
		return levels_[p_level].size();
	}

	uint64_t slot_entity_id(size_t p_slot) const { return entity_ids_[p_slot]; }
	const std::vector<uint8_t> &slot_payload(size_t p_slot) const { return payloads_[p_slot]; }

	void set_slot(size_t p_slot, uint64_t p_entity_id, const std::vector<uint8_t> &p_bytes) {
		if (p_slot >= num_slots_) {
			return;
		}
		const size_t leaf_lvl = levels_.size() - 1U;
		const LtHash256 old_h = levels_[leaf_lvl][p_slot];
		const LtHash256 new_h = p_bytes.empty()
				? LtHash256()
				: LtHash256::hash_entity_framed(p_entity_id, p_bytes.data(), p_bytes.size());
		const LtHash256 delta = LtHash256::diff(new_h, old_h);

		entity_ids_[p_slot] = p_entity_id;
		payloads_[p_slot] = p_bytes;

		size_t idx = p_slot;
		for (size_t lvl = leaf_lvl + 1U; lvl > 0U; --lvl) {
			levels_[lvl - 1U][idx].add(delta);
			idx /= radix_;
		}
	}
};

struct DesyncLocalizationReport {
	bool desync_detected = false;
	int first_diverging_tick = -1;
	std::vector<size_t> diverging_slots;
	size_t phase1_rounds = 0;
	size_t phase1_wire_bytes = 0;
	size_t phase2_internal_levels = 0;
	size_t phase2_wire_bytes = 0;
	size_t total_wire_bytes = 0;
	size_t full_snapshot_wire_bytes = 0;
	double wire_reduction_ratio = 0.0;
};

// Two-phase logarithmic desync forensics between Peer A and Peer B:
//   Phase 1: Binary tick bisection over W-tick LtHash256 history ring
//            (ceil(log_2 W) probes * 37 B/probe) to pinpoint the exact first
//            diverging tick t*.
//   Phase 2: Radix-b homomorphic Merkle bucket descent at tick t* transmitting
//            only (m - 1) child 32-byte LtHash256 digests per active node
//            (reconstructing child m - 1 via Abelian subtraction from the
//            already-known parent digest) + 2-byte child mismatch bitmask.
template <typename TreeAtTickFn>
inline DesyncLocalizationReport localize_desync_two_phase(
		const std::vector<LtHash256> &p_history_a,
		const std::vector<LtHash256> &p_history_b,
		TreeAtTickFn &&p_build_trees_at_tick) {
	DesyncLocalizationReport rep;
	const size_t w = std::min(p_history_a.size(), p_history_b.size());
	if (w == 0U || p_history_a[w - 1U] == p_history_b[w - 1U]) {
		return rep;
	}

	rep.desync_detected = true;

	// Phase 1: Dyadic bisection for smallest t in [0, w - 1] with D_A(t) != D_B(t).
	size_t lo = 0U;
	size_t hi = w - 1U;
	while (lo < hi) {
		const size_t mid = lo + (hi - lo) / 2U;
		// Wire accounting: Peer A sends (uint32_t tick + 32B LtHash256 = 36 B),
		// Peer B replies with 1-byte match flag (total 37 B per round).
		++rep.phase1_rounds;
		rep.phase1_wire_bytes += sizeof(uint32_t) + sizeof(uint64_t) * 4U + sizeof(uint8_t);
		if (p_history_a[mid] != p_history_b[mid]) {
			hi = mid;
		} else {
			lo = mid + 1U;
		}
	}
	rep.first_diverging_tick = static_cast<int>(lo);

	// Phase 2: Radix-b homomorphic bucket descent at tick t* = lo.
	std::pair<RadixHomomorphicTree, RadixHomomorphicTree> trees =
			p_build_trees_at_tick(rep.first_diverging_tick);
	const RadixHomomorphicTree &tree_a = trees.first;
	const RadixHomomorphicTree &tree_b = trees.second;

	for (size_t s = 0; s < tree_a.num_slots(); ++s) {
		rep.full_snapshot_wire_bytes += sizeof(uint32_t) + tree_a.slot_payload(s).size();
	}

	if (tree_a.root_digest() == tree_b.root_digest()) {
		rep.total_wire_bytes = rep.phase1_wire_bytes;
		return rep;
	}

	const size_t radix = tree_a.radix();
	const size_t num_lvls = tree_a.num_levels();
	rep.phase2_internal_levels = (num_lvls > 1U) ? (num_lvls - 1U) : 0U;

	// Track active mismatching nodes at current level along with Peer A's known
	// digest at each active node so Peer B can reconstruct the last child digest.
	std::vector<std::pair<size_t, LtHash256>> active = { { 0U, tree_a.root_digest() } };

	for (size_t lvl = 0U; lvl + 1U < num_lvls; ++lvl) {
		const size_t next_sz = tree_a.level_size(lvl + 1U);
		std::vector<std::pair<size_t, LtHash256>> next_active;

		for (const auto &entry : active) {
			const size_t parent_idx = entry.first;
			const LtHash256 &parent_digest_a = entry.second;
			const size_t child_begin = parent_idx * radix;
			if (child_begin >= next_sz) {
				continue;
			}
			const size_t child_end = std::min(next_sz, child_begin + radix);
			const size_t m = child_end - child_begin;

			// Peer A sends first (m - 1) child digests (32 B each); Peer B
			// reconstructs child (m - 1) via Abelian subtraction from parent_digest_a
			// and replies with a 2-byte mismatch bitmask.
			if (m > 1U) {
				rep.phase2_wire_bytes += (m - 1U) * (sizeof(uint64_t) * 4U) + sizeof(uint16_t);
			}

			LtHash256 partial_sum;
			for (size_t c = 0U; c + 1U < m; ++c) {
				const LtHash256 &d_ca = tree_a.node_digest(lvl + 1U, child_begin + c);
				partial_sum.add(d_ca);
				if (d_ca != tree_b.node_digest(lvl + 1U, child_begin + c)) {
					next_active.emplace_back(child_begin + c, d_ca);
				}
			}
			const LtHash256 reconstructed_last_a = LtHash256::diff(parent_digest_a, partial_sum);
			if (reconstructed_last_a != tree_b.node_digest(lvl + 1U, child_begin + m - 1U)) {
				next_active.emplace_back(child_begin + m - 1U, reconstructed_last_a);
			}
		}
		active = std::move(next_active);
	}

	// Leaf confirmation / state diff exchange for isolated diverging slots.
	for (const auto &leaf : active) {
		const size_t slot = leaf.first;
		rep.diverging_slots.push_back(slot);
		rep.phase2_wire_bytes += sizeof(uint32_t) + tree_a.slot_payload(slot).size();
	}

	rep.total_wire_bytes = rep.phase1_wire_bytes + rep.phase2_wire_bytes;
	if (rep.total_wire_bytes > 0U) {
		rep.wire_reduction_ratio = static_cast<double>(rep.full_snapshot_wire_bytes) /
				static_cast<double>(rep.total_wire_bytes);
	}
	return rep;
}

//==============================================================================
// 4. Client Reconciliation Ring, Exact ZOH Spring & Clamped Cubic Hermite
//==============================================================================

// Exact Zero-Order-Hold (ZOH) critically-damped 2nd-order visual error
// propagator for e''(t) + 2 * omega * e'(t) + omega^2 * e(t) = 0:
//   Phi(dt) = exp(-omega * dt) * [  1 + omega * dt,          dt       ]
//                                [ -omega^2 * dt,     1 - omega * dt  ]
// Obeys the exact continuous semigroup law Phi(dt_1) Phi(dt_2) = Phi(dt_1 + dt_2)
// across arbitrary variable frame rates and multi-hundred-millisecond freezes.
class CriticallyDampedSmoother3D {
	double omega_ = 18.0;
	Vec3 offset_;
	Vec3 velocity_;

public:
	// Solution u* of (1 + u) exp(-u) = 0.5 gives exact half-life omega = u* / T_half.
	static constexpr double kCriticallyDampedHalflifeFactor = 1.6783469900166608;

	explicit CriticallyDampedSmoother3D(double p_omega = 18.0) :
			omega_(std::max(1e-6, p_omega)) {}

	static CriticallyDampedSmoother3D from_halflife(double p_halflife_sec) {
		const double hl = std::max(1e-4, p_halflife_sec);
		return CriticallyDampedSmoother3D(kCriticallyDampedHalflifeFactor / hl);
	}

	static std::array<double, 4> transition_matrix(double p_omega, double p_dt) {
		const double w = std::max(0.0, p_omega);
		const double dt = std::max(0.0, p_dt);
		const double e = std::exp(-w * dt);
		const double w_dt = w * dt;
		return {
			e * (1.0 + w_dt),
			e * dt,
			e * (-w * w * dt),
			e * (1.0 - w_dt)
		};
	}

	void reset() {
		offset_ = Vec3();
		velocity_ = Vec3();
	}

	void inject_discontinuity(const Vec3 &p_pos_error, const Vec3 &p_vel_error = Vec3()) {
		offset_ += p_pos_error;
		velocity_ += p_vel_error;
	}

	void step(double p_dt) {
		if (p_dt <= 0.0) {
			return;
		}
		const std::array<double, 4> phi = transition_matrix(omega_, p_dt);
		for (int axis = 0; axis < 3; ++axis) {
			const double x0 = offset_[axis];
			const double v0 = velocity_[axis];
			offset_[axis] = phi[0] * x0 + phi[1] * v0;
			velocity_[axis] = phi[2] * x0 + phi[3] * v0;
		}
	}

	double omega() const { return omega_; }
	const Vec3 &offset() const { return offset_; }
	const Vec3 &velocity() const { return velocity_; }
};

// Standard unclamped C^1 cubic Hermite sampler on normalized phase u in [0, 1].
// Provided as an explicit reference baseline; overshoots a hard wall stop
// (p1 == p0, v0 != 0, v1 == 0) by exact (4 / 27) ||v0|| dt_seg at u = 1 / 3.
inline Vec3 sample_hermite_unclamped_3d(
		const Vec3 &p_p0,
		const Vec3 &p_v0,
		const Vec3 &p_p1,
		const Vec3 &p_v1,
		double p_dt_seg,
		double p_u) {
	const double u = std::clamp(p_u, 0.0, 1.0);
	const double u2 = u * u;
	const double u3 = u2 * u;
	const double h00 = 2.0 * u3 - 3.0 * u2 + 1.0;
	const double h10 = u3 - 2.0 * u2 + u;
	const double h01 = -2.0 * u3 + 3.0 * u2;
	const double h11 = u3 - u2;
	const Vec3 m0 = p_v0 * p_dt_seg;
	const Vec3 m1 = p_v1 * p_dt_seg;
	return p_p0 * h00 + m0 * h10 + p_p1 * h01 + m1 * h11;
}

// Fritsch-Carlson (SIAM J. Numer. Anal. 17(2), 1980, DOI: 10.1137/0717021)
// monotone-clamped cubic Hermite 3D snapshot / dead-reckoning sampler.
// Preserves 4th-order C^1 cubic accuracy on smooth curved trajectories while
// guaranteeing per-axis monotonicity (zero wall-stop or landing overshoot) for
// u in [0, 1], with exponentially-damped bounded dead-reckoning for u > 1.
inline Vec3 sample_hermite_clamped_3d(
		const Vec3 &p_p0,
		const Vec3 &p_v0,
		const Vec3 &p_p1,
		const Vec3 &p_v1,
		double p_dt_seg,
		double p_u,
		double p_max_dead_reckon_u = 1.25) {
	const double dt = std::max(1e-12, p_dt_seg);
	if (p_u > 1.0) {
		const double u_clamped = std::min(p_u, std::max(1.0, p_max_dead_reckon_u));
		const double extra_t = (u_clamped - 1.0) * dt;
		constexpr double kDecayRate = 6.0;
		const double eff_t = (1.0 - std::exp(-kDecayRate * extra_t)) / kDecayRate;
		return p_p1 + p_v1 * eff_t;
	}

	const double u = std::clamp(p_u, 0.0, 1.0);
	const double u2 = u * u;
	const double u3 = u2 * u;
	const double h10 = u3 - 2.0 * u2 + u;
	const double h01 = -2.0 * u3 + 3.0 * u2;
	const double h11 = u3 - u2;

	Vec3 v0_clamped = p_v0;
	Vec3 v1_clamped = p_v1;
	for (int axis = 0; axis < 3; ++axis) {
		const double chord_delta = (p_p1[axis] - p_p0[axis]) / dt;
		if (std::abs(chord_delta) <= 1e-15) {
			v0_clamped[axis] = 0.0;
			v1_clamped[axis] = 0.0;
			continue;
		}
		double alpha = v0_clamped[axis] / chord_delta;
		double beta = v1_clamped[axis] / chord_delta;
		if (alpha < 0.0) {
			alpha = 0.0;
			v0_clamped[axis] = 0.0;
		}
		if (beta < 0.0) {
			beta = 0.0;
			v1_clamped[axis] = 0.0;
		}
		const double rad_sq = alpha * alpha + beta * beta;
		if (rad_sq > 9.0) {
			const double tau = 3.0 / std::sqrt(rad_sq);
			v0_clamped[axis] = tau * alpha * chord_delta;
			v1_clamped[axis] = tau * beta * chord_delta;
		}
	}

	const Vec3 m0 = v0_clamped * dt;
	const Vec3 m1 = v1_clamped * dt;
	return p_p0 + (p_p1 - p_p0) * h01 + m0 * h10 + m1 * h11;
}

struct KinematicState3D {
	Vec3 position;
	Vec3 velocity;
};

struct ReconciliationStats {
	bool accepted = false;
	bool mispredicted = false;
	int64_t replayed_ticks = 0;
	double correction_magnitude = 0.0;
};

template <typename InputT>
class ClientPredictionRing {
	struct Slot {
		int64_t tick = -1;
		InputT input{};
		KinematicState3D state{};
	};

	std::vector<Slot> ring_;
	int64_t head_tick_ = -1;
	int64_t last_acked_tick_ = -1;
	KinematicState3D head_state_{};

public:
	explicit ClientPredictionRing(
			size_t p_capacity = 256U,
			const KinematicState3D &p_initial_state = KinematicState3D(),
			int64_t p_initial_tick = 0) :
			ring_(std::max<size_t>(4U, p_capacity)),
			head_tick_(p_initial_tick),
			last_acked_tick_(p_initial_tick),
			head_state_(p_initial_state) {
		const size_t idx = static_cast<size_t>(p_initial_tick) % ring_.size();
		ring_[idx].tick = p_initial_tick;
		ring_[idx].state = p_initial_state;
	}

	int64_t head_tick() const { return head_tick_; }
	int64_t last_acked_tick() const { return last_acked_tick_; }
	const KinematicState3D &head_state() const { return head_state_; }

	Vec3 rendered_position(const CriticallyDampedSmoother3D &p_smoother) const {
		return head_state_.position + p_smoother.offset();
	}

	template <typename StepFn>
	KinematicState3D predict_next(const InputT &p_input, StepFn &&p_step_fn) {
		++head_tick_;
		head_state_ = p_step_fn(head_state_, p_input);
		const size_t idx = static_cast<size_t>(head_tick_) % ring_.size();
		ring_[idx].tick = head_tick_;
		ring_[idx].input = p_input;
		ring_[idx].state = head_state_;
		return head_state_;
	}

	template <typename StepFn>
	ReconciliationStats reconcile_authoritative(
			int64_t p_ack_tick,
			const KinematicState3D &p_auth_state,
			StepFn &&p_step_fn,
			CriticallyDampedSmoother3D *p_smoother = nullptr,
			double p_pos_eps = 1e-6) {
		ReconciliationStats stats;
		if (p_ack_tick <= last_acked_tick_ || p_ack_tick > head_tick_) {
			return stats;
		}
		if (static_cast<size_t>(head_tick_ - p_ack_tick) >= ring_.size()) {
			return stats;
		}

		const size_t ack_idx = static_cast<size_t>(p_ack_tick) % ring_.size();
		if (ring_[ack_idx].tick != p_ack_tick) {
			return stats;
		}

		stats.accepted = true;
		last_acked_tick_ = p_ack_tick;

		const double pos_err = norm3(ring_[ack_idx].state.position - p_auth_state.position);
		const double vel_err = norm3(ring_[ack_idx].state.velocity - p_auth_state.velocity);
		if (pos_err <= p_pos_eps && vel_err <= p_pos_eps) {
			return stats;
		}

		stats.mispredicted = true;
		const Vec3 old_head_pos = head_state_.position;

		ring_[ack_idx].state = p_auth_state;
		KinematicState3D cur = p_auth_state;
		for (int64_t t = p_ack_tick + 1; t <= head_tick_; ++t) {
			const size_t idx = static_cast<size_t>(t) % ring_.size();
			cur = p_step_fn(cur, ring_[idx].input);
			ring_[idx].state = cur;
			++stats.replayed_ticks;
		}
		head_state_ = cur;

		const Vec3 visual_delta = old_head_pos - head_state_.position;
		stats.correction_magnitude = norm3(visual_delta);
		if (p_smoother != nullptr) {
			p_smoother->inject_discontinuity(visual_delta);
		}
		return stats;
	}
};

//==============================================================================
// 5. Server Fractional-Tick Ray-vs-Capsule Rewind & Cristian Causal Clamp
//==============================================================================

struct Capsule3D {
	Vec3 a;
	Vec3 b;
	double radius = 0.35;
};

struct RayHit3D {
	bool hit = false;
	double distance = 0.0;
	Vec3 point;
	Vec3 normal;
};

inline double point_segment_dist_sq_3d(
		const Vec3 &p_pt,
		const Vec3 &p_a,
		const Vec3 &p_b,
		Vec3 *r_closest = nullptr) {
	const Vec3 ab = p_b - p_a;
	const double len_sq = norm_sq3(ab);
	double t = 0.0;
	if (len_sq > 1e-24) {
		t = std::clamp(dot3(p_pt - p_a, ab) / len_sq, 0.0, 1.0);
	}
	const Vec3 closest = p_a + ab * t;
	if (r_closest != nullptr) {
		*r_closest = closest;
	}
	return norm_sq3(p_pt - closest);
}

// Exact analytical ray-vs-capsule entry intersection over [0, p_max_dist].
// Evaluates the minimum non-negative entry root across the finite cylindrical
// barrel (0 <= axial_proj <= L) and both hemispherical endcap spheres B(a, r),
// B(b, r), handling degenerate L -> 0 capsules and interior ray origins.
inline RayHit3D intersect_ray_capsule_3d(
		const Vec3 &p_origin,
		const Vec3 &p_dir,
		double p_max_dist,
		const Capsule3D &p_cap) {
	RayHit3D best;
	const double dir_len = norm3(p_dir);
	if (dir_len <= 1e-15 || p_max_dist < 0.0 || p_cap.radius <= 0.0) {
		return best;
	}
	const Vec3 d = p_dir / dir_len;
	const double r = p_cap.radius;
	const double r_sq = r * r;

	// Interior origin check.
	Vec3 closest_seg;
	const double orig_dist_sq = point_segment_dist_sq_3d(p_origin, p_cap.a, p_cap.b, &closest_seg);
	if (orig_dist_sq <= r_sq) {
		best.hit = true;
		best.distance = 0.0;
		best.point = p_origin;
		const Vec3 out = p_origin - closest_seg;
		const double out_len = norm3(out);
		best.normal = (out_len > 1e-12) ? (out / out_len) : (-d);
		return best;
	}

	double best_s = std::numeric_limits<double>::infinity();
	Vec3 best_normal;

	auto test_sphere = [&](const Vec3 &p_center) {
		const Vec3 oc = p_origin - p_center;
		const double b_coef = dot3(oc, d);
		const double c_coef = norm_sq3(oc) - r_sq;
		const double disc = b_coef * b_coef - c_coef;
		if (disc < 0.0) {
			return;
		}
		const double s_cand = -b_coef - std::sqrt(disc);
		if (s_cand >= 0.0 && s_cand <= p_max_dist && s_cand < best_s) {
			best_s = s_cand;
			best_normal = ((p_origin + d * s_cand) - p_center) / r;
		}
	};

	const Vec3 seg = p_cap.b - p_cap.a;
	const double seg_len = norm3(seg);
	if (seg_len > 1e-12) {
		const Vec3 u = seg / seg_len;
		const Vec3 m = p_origin - p_cap.a;
		const double md = dot3(m, u);
		const double nd = dot3(d, u);
		const Vec3 m_perp = m - u * md;
		const Vec3 d_perp = d - u * nd;

		const double a_coef = norm_sq3(d_perp);
		const double b_coef = dot3(m_perp, d_perp);
		const double c_coef = norm_sq3(m_perp) - r_sq;
		if (a_coef > 1e-15) {
			const double disc = b_coef * b_coef - a_coef * c_coef;
			if (disc >= 0.0) {
				const double s_cyl = (-b_coef - std::sqrt(disc)) / a_coef;
				if (s_cyl >= 0.0 && s_cyl <= p_max_dist) {
					const double axial = md + s_cyl * nd;
					if (axial >= 0.0 && axial <= seg_len && s_cyl < best_s) {
						best_s = s_cyl;
						best_normal = (m_perp + d_perp * s_cyl) / r;
					}
				}
			}
		}
	}

	test_sphere(p_cap.a);
	if (seg_len > 1e-12) {
		test_sphere(p_cap.b);
	}

	if (std::isfinite(best_s)) {
		best.hit = true;
		best.distance = best_s;
		best.point = p_origin + d * best_s;
		best.normal = best_normal;
	}
	return best;
}

struct CapsuleSnapshot3D {
	int64_t tick = 0;
	double server_time = 0.0;
	Vec3 center;
	Vec3 velocity;
	Vec3 half_axis = Vec3(0.0, 0.55, 0.0);
	double radius = 0.35;
};

struct CausalClampConfig {
	double interp_buffer_sec = 2.0 / 60.0;
	double jitter_margin_sec = 0.025;
	double max_protocol_rewind_sec = 0.250;
	bool enable_causal_clamp = true;
};

struct LagCompensatedRayResult {
	bool valid = false;
	bool hit = false;
	bool was_clamped = false;
	bool backtrack_violation = false;
	double requested_time = 0.0;
	double evaluated_time = 0.0;
	double causal_min_time = 0.0;
	double causal_max_time = 0.0;
	Capsule3D rewound_capsule;
	RayHit3D ray_hit;
};

class LagCompensatedHistory3D {
	std::vector<CapsuleSnapshot3D> ring_;
	std::vector<uint8_t> occupied_;
	double tick_dt_ = 1.0 / 60.0;
	int64_t oldest_tick_ = -1;
	int64_t newest_tick_ = -1;

public:
	LagCompensatedHistory3D(size_t p_capacity = 256U, double p_tick_dt = 1.0 / 60.0) :
			ring_(std::max<size_t>(4U, p_capacity)),
			occupied_(std::max<size_t>(4U, p_capacity), 0U),
			tick_dt_(std::max(1e-6, p_tick_dt)) {}

	double tick_dt() const { return tick_dt_; }

	void record_tick(const CapsuleSnapshot3D &p_snap) {
		const size_t idx = static_cast<size_t>(p_snap.tick) % ring_.size();
		ring_[idx] = p_snap;
		occupied_[idx] = 1U;
		if (newest_tick_ < 0 || p_snap.tick > newest_tick_) {
			newest_tick_ = p_snap.tick;
		}
		if (oldest_tick_ < 0) {
			oldest_tick_ = p_snap.tick;
		}
		const int64_t min_retained = newest_tick_ - static_cast<int64_t>(ring_.size()) + 1;
		if (oldest_tick_ < min_retained) {
			oldest_tick_ = min_retained;
		}
	}

	bool sample_capsule(
			double p_server_time,
			Capsule3D *r_out,
			bool p_integer_tick_snap = false) const {
		if (newest_tick_ < 0 || oldest_tick_ < 0 || r_out == nullptr) {
			return false;
		}
		const double oldest_t = static_cast<double>(oldest_tick_) * tick_dt_;
		const double newest_t = static_cast<double>(newest_tick_) * tick_dt_;
		const double t = std::clamp(p_server_time, oldest_t, newest_t);

		if (p_integer_tick_snap) {
			const int64_t snapped = std::clamp(
					static_cast<int64_t>(std::llround(t / tick_dt_)),
					oldest_tick_,
					newest_tick_);
			const size_t idx = static_cast<size_t>(snapped) % ring_.size();
			if (occupied_[idx] == 0U || ring_[idx].tick != snapped) {
				return false;
			}
			const CapsuleSnapshot3D &s = ring_[idx];
			r_out->a = s.center - s.half_axis;
			r_out->b = s.center + s.half_axis;
			r_out->radius = s.radius;
			return true;
		}

		const double exact_tick = t / tick_dt_;
		int64_t k0 = static_cast<int64_t>(std::floor(exact_tick));
		k0 = std::clamp(k0, oldest_tick_, newest_tick_);
		const int64_t k1 = std::min(newest_tick_, k0 + 1);
		const size_t i0 = static_cast<size_t>(k0) % ring_.size();
		const size_t i1 = static_cast<size_t>(k1) % ring_.size();
		if (occupied_[i0] == 0U || ring_[i0].tick != k0 ||
				occupied_[i1] == 0U || ring_[i1].tick != k1) {
			return false;
		}

		const CapsuleSnapshot3D &s0 = ring_[i0];
		const CapsuleSnapshot3D &s1 = ring_[i1];
		if (k0 == k1) {
			r_out->a = s0.center - s0.half_axis;
			r_out->b = s0.center + s0.half_axis;
			r_out->radius = s0.radius;
			return true;
		}

		const double alpha = std::clamp(exact_tick - static_cast<double>(k0), 0.0, 1.0);
		const Vec3 center = sample_hermite_clamped_3d(
				s0.center, s0.velocity, s1.center, s1.velocity, tick_dt_, alpha);
		const Vec3 half_axis = lerp3(s0.half_axis, s1.half_axis, alpha);
		r_out->a = center - half_axis;
		r_out->b = center + half_axis;
		r_out->radius = s0.radius + (s1.radius - s0.radius) * alpha;
		return true;
	}

	LagCompensatedRayResult rewind_and_raycast(
			double p_server_now,
			double p_client_claimed_time,
			const WedgeClockEstimate &p_client_clock,
			const CausalClampConfig &p_cfg,
			const Vec3 &p_ray_origin,
			const Vec3 &p_ray_dir,
			double p_max_dist,
			bool p_integer_tick_snap = false) const {
		LagCompensatedRayResult res;
		if (newest_tick_ < 0 || !p_client_clock.valid) {
			return res;
		}

		const double oldest_t = static_cast<double>(oldest_tick_) * tick_dt_;
		const double newest_t = static_cast<double>(newest_tick_) * tick_dt_;

		// Cristian causal expected view time at the shooter client:
		// server receipt time minus estimated one-way transit minus client
		// snapshot interpolation delay, bracketed by wedge uncertainty + jitter.
		const double expected_view_time = p_server_now -
				0.5 * p_client_clock.rtt_min_wedge -
				std::max(0.0, p_cfg.interp_buffer_sec);
		const double tol = p_client_clock.uncertainty_radius +
				std::max(0.0, p_cfg.jitter_margin_sec);

		const double protocol_floor = p_server_now - std::max(0.0, p_cfg.max_protocol_rewind_sec);
		const double min_valid = std::max({ oldest_t, protocol_floor, expected_view_time - tol });
		const double max_valid = std::max(min_valid, std::min({ newest_t, p_server_now, expected_view_time + tol }));

		res.requested_time = p_client_claimed_time;
		res.causal_min_time = min_valid;
		res.causal_max_time = max_valid;
		res.backtrack_violation = (p_client_claimed_time < min_valid - 1e-9);

		double eval_t = p_client_claimed_time;
		if (p_cfg.enable_causal_clamp) {
			if (eval_t < min_valid || eval_t > max_valid) {
				res.was_clamped = true;
				eval_t = std::clamp(eval_t, min_valid, max_valid);
			}
		} else {
			eval_t = std::clamp(eval_t, oldest_t, newest_t);
		}
		res.evaluated_time = eval_t;

		if (!sample_capsule(eval_t, &res.rewound_capsule, p_integer_tick_snap)) {
			return res;
		}

		res.valid = true;
		res.ray_hit = intersect_ray_capsule_3d(
				p_ray_origin, p_ray_dir, p_max_dist, res.rewound_capsule);
		res.hit = res.ray_hit.hit;
		return res;
	}
};

} // namespace mathdot_netcode
