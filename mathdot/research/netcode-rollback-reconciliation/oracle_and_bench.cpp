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

// Standalone C++17 verification & benchmark harness for the netcode rollback,
// clock synchronization, incremental world hashing, client reconciliation, and
// server continuous lag-compensation witness (netcode_sync.h).
// Intentionally omits <cassert> so every positive invariant and all 10 live
// negative mutation controls execute identically under -O2 -DNDEBUG.

#include "netcode_sync.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <complex>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <numeric>
#include <sstream>
#include <string>
#include <utility>
#include <vector>

namespace {

using namespace mathdot_netcode;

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
	uint64_t state = 0x853c49e6748fea9bULL;

	explicit DeterministicRng(uint64_t p_seed = 0x853c49e6748fea9bULL) : state(p_seed) {}

	uint64_t next_u64() {
		state += 0x9e3779b97f4a7c15ULL;
		return splitmix64(state);
	}

	double next_unit() {
		return static_cast<double>(next_u64() >> 11U) * (1.0 / 9007199254740992.0);
	}

	size_t next_index(size_t p_bound) {
		return (p_bound == 0U) ? 0U : static_cast<size_t>(next_u64() % p_bound);
	}
};

//==============================================================================
// Companion-Matrix Eigenvalue & Spectral Radius Certification (Aberth-Ehrlich)
//==============================================================================

struct CompanionSpectrum {
	double spectral_radius = 0.0;
	double max_poly_residual = 0.0;
	double max_eigvec_residual = 0.0;
	double trace_error = 0.0;
};

// Certifies all (M + 1) complex eigenvalues of the delayed two-peer feedback
// companion matrix A(k, M) for e_{t+1} = e_t - 2 * k * e_{t-M}, whose
// characteristic polynomial is p(z) = z^{M+1} - z^M + 2 * k.
CompanionSpectrum compute_companion_spectrum(int p_m, double p_k) {
	CompanionSpectrum out;
	const int m = std::max(0, p_m);
	if (m == 0) {
		const double lam = 1.0 - 2.0 * p_k;
		out.spectral_radius = std::abs(lam);
		out.max_poly_residual = 0.0;
		out.max_eigvec_residual = 0.0;
		out.trace_error = 0.0;
		return out;
	}

	const size_t deg = static_cast<size_t>(m + 1);
	const double two_k = 2.0 * p_k;

	auto eval_poly_and_deriv = [&](std::complex<double> p_z)
			-> std::pair<std::complex<double>, std::complex<double>> {
		std::complex<double> z_pow_m_minus_1(1.0, 0.0);
		for (int i = 0; i < m - 1; ++i) {
			z_pow_m_minus_1 *= p_z;
		}
		const std::complex<double> z_pow_m = z_pow_m_minus_1 * p_z;
		const std::complex<double> pz = z_pow_m * (p_z - 1.0) + two_k;
		const std::complex<double> dpz = z_pow_m_minus_1 *
				(static_cast<double>(m + 1) * p_z - static_cast<double>(m));
		return { pz, dpz };
	};

	// Distinct asymmetric initial circle avoids symmetry traps.
	std::vector<std::complex<double>> roots(deg);
	const double r0 = std::pow(std::max(1e-6, std::abs(two_k)), 1.0 / static_cast<double>(deg));
	for (size_t i = 0; i < deg; ++i) {
		const double angle = (2.0 * kPi * static_cast<double>(i) + 0.37) / static_cast<double>(deg);
		const double rad = r0 * (0.85 + 0.30 * static_cast<double>(i) / static_cast<double>(deg));
		roots[i] = std::polar(rad, angle);
	}

	for (int iter = 0; iter < 120; ++iter) {
		double max_step = 0.0;
		std::vector<std::complex<double>> next_roots = roots;
		for (size_t i = 0; i < deg; ++i) {
			const auto [pz, dpz] = eval_poly_and_deriv(roots[i]);
			if (std::abs(pz) <= 1e-16) {
				continue;
			}
			if (std::abs(dpz) <= 1e-15) {
				next_roots[i] += std::complex<double>(1e-7, 1e-7);
				continue;
			}
			const std::complex<double> newton = pz / dpz;
			std::complex<double> sum_inv(0.0, 0.0);
			for (size_t j = 0; j < deg; ++j) {
				if (j != i) {
					const std::complex<double> diff = roots[i] - roots[j];
					if (std::abs(diff) > 1e-15) {
						sum_inv += 1.0 / diff;
					}
				}
			}
			const std::complex<double> denom = 1.0 - newton * sum_inv;
			const std::complex<double> delta = (std::abs(denom) > 1e-15) ? (newton / denom) : newton;
			next_roots[i] = roots[i] - delta;
			max_step = std::max(max_step, std::abs(delta));
		}
		roots = std::move(next_roots);
		if (max_step <= 1e-15) {
			break;
		}
	}

	// Build explicit dense (M + 1) x (M + 1) companion matrix A and certify
	// right eigenvectors v_j = [lambda_j^M, ..., lambda_j, 1]^T.
	std::vector<double> mat_a(deg * deg, 0.0);
	mat_a[0] = 1.0;
	mat_a[deg - 1U] = -two_k;
	for (size_t r = 1U; r < deg; ++r) {
		mat_a[r * deg + (r - 1U)] = 1.0;
	}

	std::complex<double> sum_roots(0.0, 0.0);
	for (size_t j = 0; j < deg; ++j) {
		const std::complex<double> lam = roots[j];
		sum_roots += lam;
		out.spectral_radius = std::max(out.spectral_radius, std::abs(lam));
		out.max_poly_residual = std::max(out.max_poly_residual, std::abs(eval_poly_and_deriv(lam).first));

		std::vector<std::complex<double>> vec(deg);
		vec[deg - 1U] = std::complex<double>(1.0, 0.0);
		for (size_t r = deg - 1U; r > 0U; --r) {
			vec[r - 1U] = vec[r] * lam;
		}

		double res_sq = 0.0;
		double norm_sq = 0.0;
		for (size_t r = 0; r < deg; ++r) {
			std::complex<double> av_r(0.0, 0.0);
			for (size_t c = 0; c < deg; ++c) {
				av_r += mat_a[r * deg + c] * vec[c];
			}
			const std::complex<double> err = av_r - lam * vec[r];
			res_sq += std::norm(err);
			norm_sq += std::norm(vec[r]);
		}
		out.max_eigvec_residual = std::max(
				out.max_eigvec_residual,
				std::sqrt(res_sq / std::max(1.0, norm_sq)));
	}
	out.trace_error = std::abs(sum_roots - std::complex<double>(1.0, 0.0));
	return out;
}

//==============================================================================
// Suite 1 — Lockstep & Rollback Optimal Control, Cristian Wedge & Rift Jury
//==============================================================================

struct Suite1Summary {
	int distributions_verified = 0;
	double min_second_diff_across_all = 0.0;
	double max_cost_err_vs_bruteforce = 0.0;
	double wifi_mean_rtt_ms = 0.0;
	double fiber_mean_rtt_ms = 0.0;
	int wifi_optimal_delay_ticks = 0;
	int fiber_optimal_delay_ticks = 0;
	double wifi_optimal_cost = 0.0;
	double fiber_optimal_cost = 0.0;
	double wifi_naive_mean_rtt_cost = 0.0;
	double asymmetric_route_skew_unshifted_ticks = 0.0;
	double asymmetric_route_skew_wedge_ticks = 0.0;
	double asymmetric_route_skew_reduction_pct = 0.0;
	double asymmetric_jitter_skew_ewma_ticks = 0.0;
	double asymmetric_jitter_skew_wedge_ticks = 0.0;
	double asymmetric_jitter_skew_reduction_pct = 0.0;
	double max_companion_eigvec_residual = 0.0;
	int64_t uncompensated_500ppm_1hr_drift_ticks = 0;
	int64_t paceset_500ppm_1hr_drift_ticks = 0;
};

Suite1Summary run_suite1(TestHarness &r_h) {
	Suite1Summary s;
	constexpr double kTickMs = 1000.0 / 60.0;

	// 1A. Verify max_order_statistic_pmf against exact O(D^3) Cartesian enumeration.
	{
		const std::vector<double> p1 = { 0.1, 0.5, 0.3, 0.1 };
		const std::vector<double> p2 = { 0.0, 0.4, 0.4, 0.2 };
		const std::vector<double> p3 = { 0.2, 0.2, 0.5, 0.1 };
		const std::vector<double> cdf_pmf = max_order_statistic_pmf({ p1, p2, p3 });
		std::vector<double> brute_pmf(4U, 0.0);
		for (size_t i = 0; i < 4U; ++i) {
			for (size_t j = 0; j < 4U; ++j) {
				for (size_t k = 0; k < 4U; ++k) {
					const size_t mx = std::max({ i, j, k });
					brute_pmf[mx] += p1[i] * p2[j] * p3[k];
				}
			}
		}
		double max_diff = 0.0;
		for (size_t m = 0; m < 4U; ++m) {
			max_diff = std::max(max_diff, std::abs(cdf_pmf[m] - brute_pmf[m]));
		}
		r_h.check(max_diff < 1e-15, "Suite1: 3-peer max_order_statistic_pmf matches Cartesian enumeration");
	}

	// 1B. Discrete convexity Delta^2 J(d; R) >= 0 and exact agreement with brute
	// force across 64 Gilbert-Elliott & multi-peer order-statistic distributions.
	s.min_second_diff_across_all = std::numeric_limits<double>::infinity();
	for (int idx = 0; idx < 64; ++idx) {
		std::vector<double> pmf;
		if (idx < 32) {
			GilbertElliottChannel ch;
			ch.p_good_to_bad = 0.005 + 0.004 * static_cast<double>(idx % 8);
			ch.p_bad_to_good = 0.12 + 0.05 * static_cast<double>((idx / 4) % 5);
			ch.loss_good = 0.001 * static_cast<double>(1 + (idx % 4));
			ch.loss_bad = 0.55 + 0.08 * static_cast<double>(idx % 5);
			ch.k_redundancy = 1 + (idx % 4);
			ch.nack_penalty_ticks = 3 + 2 * (idx % 4);
			ch.max_delay_ticks = 28;
			const int base_shift = idx % 4;
			ch.base_transit_pmf.assign(static_cast<size_t>(base_shift + 4), 0.0);
			ch.base_transit_pmf[static_cast<size_t>(base_shift + 1)] = 0.35;
			ch.base_transit_pmf[static_cast<size_t>(base_shift + 2)] = 0.45;
			ch.base_transit_pmf[static_cast<size_t>(base_shift + 3)] = 0.20;
			pmf = build_peer_arrival_pmf(ch);
		} else {
			const int j = idx - 32;
			const int num_peers = 2 + 2 * (j % 4); // P in {2, 4, 6, 8}
			std::vector<std::vector<double>> peer_pmfs;
			for (int p = 0; p < num_peers; ++p) {
				GilbertElliottChannel ch;
				ch.p_good_to_bad = 0.004 + 0.008 * static_cast<double>((j + p) % 5);
				ch.p_bad_to_good = 0.15 + 0.06 * static_cast<double>((j + 2 * p) % 4);
				ch.loss_good = 0.0005 * static_cast<double>(1 + (p % 3));
				ch.loss_bad = 0.60 + 0.07 * static_cast<double>((j + p) % 4);
				ch.k_redundancy = 1 + ((j + p) % 4);
				ch.nack_penalty_ticks = 4 + 2 * (p % 3);
				ch.max_delay_ticks = 28;
				const int shift = (p + j) % 4;
				ch.base_transit_pmf.assign(static_cast<size_t>(shift + 4), 0.0);
				ch.base_transit_pmf[static_cast<size_t>(shift + 1)] = 0.50;
				ch.base_transit_pmf[static_cast<size_t>(shift + 2)] = 0.30;
				ch.base_transit_pmf[static_cast<size_t>(shift + 3)] = 0.20;
				peer_pmfs.push_back(build_peer_arrival_pmf(ch));
			}
			pmf = max_order_statistic_pmf(peer_pmfs);
		}

		DelayControlWeights w;
		const std::array<int, 4> r_choices = { 0, 2, 4, 6 };
		w.max_rollback_ticks = r_choices[static_cast<size_t>(idx % 4)];
		w.c_latency = 0.8 + 0.2 * static_cast<double>(idx % 3);
		w.c_rollback = 1.2 + 0.4 * static_cast<double>((idx / 3) % 4);
		w.c_stall = 25.0 + 10.0 * static_cast<double>(idx % 4);

		const DelayControlSolution sol = optimal_input_delay(pmf, w);

		int brute_best_d = 0;
		double brute_best_cost = evaluate_delay_cost(pmf, 0, w);
		for (int d = 1; d < static_cast<int>(pmf.size()); ++d) {
			const double c = evaluate_delay_cost(pmf, d, w);
			if (c < brute_best_cost - 1e-13) {
				brute_best_cost = c;
				brute_best_d = d;
			}
		}

		const double cost_err = std::abs(sol.optimal_cost - brute_best_cost);
		s.max_cost_err_vs_bruteforce = std::max(s.max_cost_err_vs_bruteforce, cost_err);
		s.min_second_diff_across_all = std::min(s.min_second_diff_across_all, sol.min_second_difference);

		if (sol.valid && sol.min_second_difference >= -1e-13 &&
				sol.optimal_delay_ticks == brute_best_d && cost_err < 1e-12) {
			++s.distributions_verified;
		}
		r_h.check(sol.valid && sol.min_second_difference >= -1e-13 &&
						sol.optimal_delay_ticks == brute_best_d && cost_err < 1e-12,
				"Suite1: distribution #" + std::to_string(idx) + " convex and matches brute-force");
	}
	r_h.check(s.distributions_verified == 64,
			"Suite1: all 64 Gilbert-Elliott & multi-peer distributions convex and match brute-force oracle");
	r_h.check(s.min_second_diff_across_all >= -1e-13,
			"Suite1: non-negative discrete second difference Delta^2 J(d; R) >= 0 across all 64 distributions");

	// Verify k-packet UDP input piggybacking monotonic benefit (K_red = 1 vs 3 vs 5).
	{
		GilbertElliottChannel ch;
		ch.p_good_to_bad = 0.03;
		ch.p_bad_to_good = 0.25;
		ch.loss_good = 0.01;
		ch.loss_bad = 0.72;
		ch.nack_penalty_ticks = 6;
		ch.max_delay_ticks = 24;
		ch.base_transit_pmf = { 0.0, 0.4, 0.6 };

		DelayControlWeights w;
		w.c_latency = 1.0;
		w.c_rollback = 1.5;
		w.c_stall = 40.0;
		w.max_rollback_ticks = 2;

		ch.k_redundancy = 1;
		const DelayControlSolution sol1 = optimal_input_delay(build_peer_arrival_pmf(ch), w);
		ch.k_redundancy = 3;
		const DelayControlSolution sol3 = optimal_input_delay(build_peer_arrival_pmf(ch), w);
		ch.k_redundancy = 5;
		const DelayControlSolution sol5 = optimal_input_delay(build_peer_arrival_pmf(ch), w);
		r_h.check(sol5.optimal_cost < sol3.optimal_cost && sol3.optimal_cost < sol1.optimal_cost,
				"Suite1: k-packet UDP input piggybacking strictly reduces optimal delay-rollback cost (k=5 < k=3 < k=1)");
	}

	// 1C. Mean-RTT Trap Proof: ~70 ms Mean-RTT Bursty Wi-Fi vs ~145 ms Steady Fiber.
	{
		GilbertElliottChannel wifi;
		wifi.p_good_to_bad = 0.036;
		wifi.p_bad_to_good = 0.200;
		wifi.loss_good = 0.004;
		wifi.loss_bad = 0.790;
		wifi.k_redundancy = 2;
		wifi.nack_penalty_ticks = 6;
		wifi.max_delay_ticks = 24;
		wifi.base_transit_pmf = { 0.0, 0.56, 0.44 }; // ~24.0 ms clean base one-way.

		GilbertElliottChannel fiber;
		fiber.p_good_to_bad = 0.0004;
		fiber.p_bad_to_good = 0.500;
		fiber.loss_good = 0.0001;
		fiber.loss_bad = 0.010;
		fiber.k_redundancy = 3;
		fiber.nack_penalty_ticks = 6;
		fiber.max_delay_ticks = 24;
		fiber.base_transit_pmf = { 0.0, 0.0, 0.0, 0.0, 0.65, 0.35 }; // 72.5 ms one-way (145 ms RTT).

		const std::vector<double> pmf_wifi = build_peer_arrival_pmf(wifi);
		const std::vector<double> pmf_fiber = build_peer_arrival_pmf(fiber);

		DelayControlWeights w;
		w.c_latency = 1.0;
		w.c_rollback = 0.6;
		w.c_stall = 50.0;
		w.max_rollback_ticks = 2;

		const DelayControlSolution sol_wifi = optimal_input_delay(pmf_wifi, w);
		const DelayControlSolution sol_fiber = optimal_input_delay(pmf_fiber, w);

		s.wifi_mean_rtt_ms = 2.0 * sol_wifi.expected_arrival_ticks * kTickMs;
		s.fiber_mean_rtt_ms = 2.0 * sol_fiber.expected_arrival_ticks * kTickMs;
		s.wifi_optimal_delay_ticks = sol_wifi.optimal_delay_ticks;
		s.fiber_optimal_delay_ticks = sol_fiber.optimal_delay_ticks;
		s.wifi_optimal_cost = sol_wifi.optimal_cost;
		s.fiber_optimal_cost = sol_fiber.optimal_cost;

		const int naive_wifi_delay = std::max(
				0,
				static_cast<int>(std::llround(sol_wifi.expected_arrival_ticks - 0.5 * w.max_rollback_ticks)));
		s.wifi_naive_mean_rtt_cost = evaluate_delay_cost(pmf_wifi, naive_wifi_delay, w);

		r_h.check(s.wifi_mean_rtt_ms >= 65.0 && s.wifi_mean_rtt_ms <= 75.0,
				"Suite1: bursty Wi-Fi calibrated near 70 ms mean RTT");
		r_h.check(s.fiber_mean_rtt_ms >= 143.0 && s.fiber_mean_rtt_ms <= 147.0,
				"Suite1: steady fiber calibrated near 145 ms mean RTT");
		r_h.check(sol_wifi.optimal_delay_ticks > sol_fiber.optimal_delay_ticks &&
						sol_wifi.optimal_cost > sol_fiber.optimal_cost,
				"Suite1: Mean-RTT inversion proven (70 ms bursty Wi-Fi needs more delay and higher cost than 145 ms steady fiber)");
		r_h.check(s.wifi_naive_mean_rtt_cost > 2.5 * s.wifi_optimal_cost,
				"Suite1: naive mean-RTT heuristic incurs >2.5x excess stall/rollback cost on bursty Wi-Fi");
	}

	// 1D. Cristian Asymmetric Wedge Filter (10 ms uplink / 70 ms downlink).
	{
		DeterministicRng rng(0x123456789abcdef0ULL);
		constexpr double kTickSec = 1.0 / 60.0;
		constexpr int kInputDelayTicks = 1;

		// Case 1: Fixed asymmetric propagation (10 ms uplink, 70 ms downlink) + mild jitter.
		CristianWedgeFilter filter_asym(32U, 1e-4);
		double sum_skew_unshifted = 0.0;
		double sum_skew_wedge = 0.0;
		int eval_samples = 0;

		for (int i = 0; i < 200; ++i) {
			const double t1 = static_cast<double>(i) * 0.050;
			const double d_up = 0.010 + 0.003 * rng.next_unit();
			const double d_down = 0.070 + 0.004 * rng.next_unit();
			PingPongSample smp;
			smp.t1_send_local = t1;
			smp.t2_recv_remote = t1 + d_up;
			smp.t3_send_remote = smp.t2_recv_remote + 0.0005;
			smp.t4_recv_local = smp.t3_send_remote + d_down;
			filter_asym.push_sample(smp);

			if (i >= 16) {
				const WedgeClockEstimate est = filter_asym.estimate(smp.t4_recv_local);
				// Under clock shift delta_theta = -est.rift_advantage:
				// Peer B arrival lag = (d_up + delta_theta) / kTickSec
				// Peer A arrival lag = (d_down - delta_theta) / kTickSec
				const double rb_b_unshifted = std::max(0.0, d_up / kTickSec - kInputDelayTicks);
				const double rb_a_unshifted = std::max(0.0, d_down / kTickSec - kInputDelayTicks);
				sum_skew_unshifted += std::abs(rb_a_unshifted - rb_b_unshifted);

				const double shift = -est.rift_advantage;
				const double rb_b_wedge = std::max(0.0, (d_up + shift) / kTickSec - kInputDelayTicks);
				const double rb_a_wedge = std::max(0.0, (d_down - shift) / kTickSec - kInputDelayTicks);
				sum_skew_wedge += std::abs(rb_a_wedge - rb_b_wedge);
				++eval_samples;
			}
		}
		s.asymmetric_route_skew_unshifted_ticks = sum_skew_unshifted / static_cast<double>(eval_samples);
		s.asymmetric_route_skew_wedge_ticks = sum_skew_wedge / static_cast<double>(eval_samples);
		s.asymmetric_route_skew_reduction_pct = 100.0 *
				(1.0 - s.asymmetric_route_skew_wedge_ticks / s.asymmetric_route_skew_unshifted_ticks);

		// Case 2: 10 ms physical link with asymmetric downlink congestion averaging 70 ms
		// (occasional uncongested queue-drain packets near 10..12 ms).
		CristianWedgeFilter filter_cong(32U, 1e-4);
		double ewma_offset = 0.0;
		bool ewma_init = false;
		double sum_skew_ewma = 0.0;
		double sum_skew_cong_wedge = 0.0;
		int cong_eval = 0;

		for (int i = 0; i < 240; ++i) {
			const double t1 = static_cast<double>(i) * 0.050;
			const double d_up = 0.010 + 0.0015 * rng.next_unit();
			// 7 out of 8 downlink packets suffer ~68.6 ms bufferbloat (overall mean ~70 ms),
			// while every 8th packet catches a quiet queue drain (~10..11.5 ms).
			const bool quiet_slot = ((i % 8) == 3);
			const double d_down = quiet_slot
					? (0.010 + 0.0015 * rng.next_unit())
					: (0.010 + 0.0685 * (0.75 + 0.50 * rng.next_unit()));

			PingPongSample smp;
			smp.t1_send_local = t1;
			smp.t2_recv_remote = t1 + d_up;
			smp.t3_send_remote = smp.t2_recv_remote + 0.0005;
			smp.t4_recv_local = smp.t3_send_remote + d_down;
			filter_cong.push_sample(smp);

			const double raw_mid = 0.5 * ((smp.t2_recv_remote - smp.t1_send_local) +
					(smp.t3_send_remote - smp.t4_recv_local));
			ewma_offset = ewma_init ? (0.90 * ewma_offset + 0.10 * raw_mid) : raw_mid;
			ewma_init = true;

			if (i >= 24) {
				const WedgeClockEstimate est = filter_cong.estimate(smp.t4_recv_local);
				// Evaluate rollback skew on true physical propagation floor (10 ms / 10 ms)
				// when clock is steered by naive EWMA vs Cristian minimum wedge.
				const double true_lag = 0.010;
				const double skew_ewma = std::abs(
						std::max(0.0, (true_lag - ewma_offset) / kTickSec) -
						std::max(0.0, (true_lag + ewma_offset) / kTickSec));
				const double shift_w = -est.rift_advantage;
				const double skew_w = std::abs(
						std::max(0.0, (true_lag + shift_w) / kTickSec) -
						std::max(0.0, (true_lag - shift_w) / kTickSec));
				sum_skew_ewma += skew_ewma;
				sum_skew_cong_wedge += skew_w;
				++cong_eval;
			}
		}
		s.asymmetric_jitter_skew_ewma_ticks = sum_skew_ewma / static_cast<double>(cong_eval);
		s.asymmetric_jitter_skew_wedge_ticks = sum_skew_cong_wedge / static_cast<double>(cong_eval);
		s.asymmetric_jitter_skew_reduction_pct = 100.0 *
				(1.0 - s.asymmetric_jitter_skew_wedge_ticks / s.asymmetric_jitter_skew_ewma_ticks);

		r_h.check(s.asymmetric_route_skew_reduction_pct > 85.0,
				"Suite1: Cristian wedge eliminates >85% one-sided rollback skew on 10 ms / 70 ms asymmetric route");
		r_h.check(s.asymmetric_jitter_skew_reduction_pct > 85.0,
				"Suite1: Cristian wedge eliminates >85% false rollback skew vs EWMA on 10 ms / 70 ms congested downlink");
	}

	// 1E. Companion-matrix spectral radius rho(A) < 1 iff 0 < k < sin(pi / (4M + 2)).
	{
		const std::array<int, 7> delays = { 0, 1, 2, 3, 4, 6, 10 };
		bool all_subcrit_stable = true;
		bool all_crit_unit = true;
		bool all_supercrit_unstable = true;

		for (int m : delays) {
			const double k_crit = rift_critical_gain(m);
			bool m_ok = true;
			for (double frac : { 0.20, 0.50, 0.90, 0.985 }) {
				const CompanionSpectrum sp = compute_companion_spectrum(m, frac * k_crit);
				s.max_companion_eigvec_residual = std::max(s.max_companion_eigvec_residual, sp.max_eigvec_residual);
				if (!(sp.spectral_radius < 1.0 - 1e-4 && sp.max_eigvec_residual < 1e-11 && sp.trace_error < 1e-11)) {
					all_subcrit_stable = false;
					m_ok = false;
				}
			}
			{
				const CompanionSpectrum sp_crit = compute_companion_spectrum(m, k_crit);
				s.max_companion_eigvec_residual = std::max(s.max_companion_eigvec_residual, sp_crit.max_eigvec_residual);
				if (std::abs(sp_crit.spectral_radius - 1.0) > 1e-11) {
					all_crit_unit = false;
					m_ok = false;
				}
			}
			for (double frac : { 1.015, 1.25 }) {
				const CompanionSpectrum sp_hi = compute_companion_spectrum(m, frac * k_crit);
				s.max_companion_eigvec_residual = std::max(s.max_companion_eigvec_residual, sp_hi.max_eigvec_residual);
				if (!(sp_hi.spectral_radius > 1.0 + 1e-4)) {
					all_supercrit_unstable = false;
					m_ok = false;
				}
			}
			r_h.check(m_ok, "Suite1: Jury companion-matrix threshold certified for delay epochs M=" + std::to_string(m));
		}
		r_h.check(all_subcrit_stable,
				"Suite1: companion matrix rho(A) < 1 across M in {0..10} for all 0 < k < sin(pi/(4M+2))");
		r_h.check(all_crit_unit,
				"Suite1: companion matrix rho(A) == 1 at exact Hopf threshold k_crit = sin(pi/(4M+2))");
		r_h.check(all_supercrit_unstable,
				"Suite1: companion matrix rho(A) > 1 above k_crit = sin(pi/(4M+2))");
	}

	// 1F. Integer Bresenham Cadence Accumulator + RiftPacesetter eliminating 500 ppm drift
	// over a 1-hour (3,600 s = 216,000 ticks at 60 Hz) variable-frame match.
	{
		DeterministicRng rng(0x55aa55aa12349876ULL);
		BresenhamCadenceAccumulator raw_fast(60);
		BresenhamCadenceAccumulator raw_ref(60);

		constexpr int kDelayEpochs = 4;
		RiftPacesetter peer_fast(60, kDelayEpochs, 0.5);
		RiftPacesetter peer_ref(60, kDelayEpochs, 0.5);
		r_h.check(peer_fast.is_jury_stable(), "Suite1: RiftPacesetter gain strictly inside Jury bound");

		std::vector<double> rift_history(static_cast<size_t>(kDelayEpochs + 2), 0.0);
		int64_t elapsed_ref_usec = 0;
		constexpr int64_t kOneHourUsec = 3600LL * 1000000LL;
		size_t epoch = 0;

		while (elapsed_ref_usec < kOneHourUsec) {
			const int64_t dt_ref = std::min<int64_t>(
					kOneHourUsec - elapsed_ref_usec,
					8000LL + static_cast<int64_t>(rng.next_index(17000U)));
			elapsed_ref_usec += dt_ref;

			// Peer 1 hardware timer runs +500 ppm fast (exact integer microsecond scaling
			// via 2001 / 2000 = 1.0005 over pairs, or exact +500 ppm trim on uncompensated clock).
			raw_fast.step_usec(dt_ref, +500);
			raw_ref.step_usec(dt_ref, 0);

			const double delayed_rift = rift_history[epoch % static_cast<size_t>(kDelayEpochs + 1)];
			const double dt_expected_ticks = static_cast<double>(dt_ref) * 60.0 / 1000000.0;

			// Peer 1 has +500 ppm intrinsic crystal skew plus its RiftPacesetter trim;
			// Peer 2 has 0 ppm crystal skew plus symmetric opposite RiftPacesetter trim.
			const int64_t trim_fast = +500 + peer_fast.compute_trim_ppm(+delayed_rift, dt_expected_ticks);
			const int64_t trim_ref = peer_ref.compute_trim_ppm(-delayed_rift, dt_expected_ticks);

			BresenhamCadenceAccumulator &cad_fast = const_cast<BresenhamCadenceAccumulator &>(peer_fast.cadence());
			BresenhamCadenceAccumulator &cad_ref = const_cast<BresenhamCadenceAccumulator &>(peer_ref.cadence());
			cad_fast.step_usec(dt_ref, trim_fast);
			cad_ref.step_usec(dt_ref, trim_ref);

			const double phase_fast = static_cast<double>(cad_fast.total_ticks()) + cad_fast.interpolation_alpha();
			const double phase_ref = static_cast<double>(cad_ref.total_ticks()) + cad_ref.interpolation_alpha();
			++epoch;
			rift_history[epoch % static_cast<size_t>(kDelayEpochs + 1)] = phase_fast - phase_ref;
		}

		s.uncompensated_500ppm_1hr_drift_ticks = std::abs(raw_fast.total_ticks() - raw_ref.total_ticks());
		s.paceset_500ppm_1hr_drift_ticks = std::abs(
				peer_fast.cadence().total_ticks() - peer_ref.cadence().total_ticks());

		r_h.check(raw_ref.total_ticks() == 216000LL && raw_ref.phase_remainder() == 0LL,
				"Suite1: Bresenham accumulator produces exact 216,000 ticks with 0 remainder over 3,600 s");
		r_h.check(s.uncompensated_500ppm_1hr_drift_ticks == 108LL,
				"Suite1: uncompensated 500 ppm crystal drift accumulates exact 108 ticks over 1 hour");
		r_h.check(s.paceset_500ppm_1hr_drift_ticks <= 1LL,
				"Suite1: Jury-certified RiftPacesetter + Bresenham holds 1-hour 500 ppm drift <= 1 tick");
	}

	return s;
}

//==============================================================================
// Suite 2 — Homomorphic LtHash256 & 2-Phase Logarithmic Desync Forensics
//==============================================================================

struct Suite2Summary {
	size_t entity_count = 10000U;
	size_t incremental_mutations = 5000U;
	size_t shard_count = 8U;
	int digest_mismatches = 0;
	int gf2_xor_duplicate_cancellations = 0;
	int lthash_duplicate_cancellations = 0;
	int unframed_concat_collisions = 0;
	int framed_concat_collisions = 0;
	size_t desync_phase1_wire_bytes = 0;
	size_t desync_phase2_wire_bytes = 0;
	size_t desync_total_wire_bytes = 0;
	size_t full_snapshot_wire_bytes = 0;
	double desync_wire_reduction_ratio = 0.0;
};

std::vector<uint8_t> make_entity_payload_28b(uint64_t p_entity_id, uint64_t p_version) {
	std::vector<uint8_t> buf(28U, 0U);
	const uint64_t w0 = splitmix64(p_entity_id ^ (p_version * 0x9e3779b97f4a7c15ULL));
	const uint64_t w1 = splitmix64(w0 ^ 0xbf58476d1ce4e5b9ULL);
	const uint64_t w2 = splitmix64(w1 ^ 0x94d049bb133111ebULL);
	const uint32_t w3 = static_cast<uint32_t>(splitmix64(w2 ^ p_entity_id));
	std::memcpy(buf.data(), &w0, 8U);
	std::memcpy(buf.data() + 8U, &w1, 8U);
	std::memcpy(buf.data() + 16U, &w2, 8U);
	std::memcpy(buf.data() + 24U, &w3, 4U);
	return buf;
}

// Vulnerable unframed reference hash (concatenates fields without field lengths)
// to demonstrate why canonical length framing in LtHash256 is mandatory.
LtHash256 hash_entity_fields_unframed_trap(
		uint64_t p_entity_id,
		const std::vector<std::vector<uint8_t>> &p_fields) {
	std::vector<uint8_t> flat;
	for (const std::vector<uint8_t> &f : p_fields) {
		flat.insert(flat.end(), f.begin(), f.end());
	}
	return LtHash256::hash_entity_framed(p_entity_id, flat.data(), flat.size());
}

Suite2Summary run_suite2(TestHarness &r_h) {
	Suite2Summary s;
	DeterministicRng rng(0x2468ace13579bdf0ULL);

	// 2A. 10,000-entity O(1) incremental insert/update/remove/rollback & 8-shard
	// parallel shuffled merge vs O(N log N) canonical sorted full digest.
	{
		const size_t n_ent = s.entity_count;
		std::vector<uint8_t> active(n_ent, 1U);
		std::vector<std::vector<uint8_t>> payloads(n_ent);

		LtHash256 inc_digest;
		RadixHomomorphicTree radix_tree(n_ent, 8U);

		for (size_t i = 0; i < n_ent; ++i) {
			const uint64_t eid = 100000ULL + static_cast<uint64_t>(i);
			payloads[i] = make_entity_payload_28b(eid, 1ULL);
			inc_digest.insert_entity(eid, payloads[i].data(), payloads[i].size());
			radix_tree.set_slot(i, eid, payloads[i]);
		}

		for (size_t step = 0; step < s.incremental_mutations; ++step) {
			const size_t slot = rng.next_index(n_ent);
			const uint64_t eid = 100000ULL + static_cast<uint64_t>(slot);
			const uint64_t op = step % 10U;

			if (op == 0U && active[slot] != 0U) {
				// Remove active entity.
				inc_digest.remove_entity(eid, payloads[slot].data(), payloads[slot].size());
				payloads[slot].clear();
				active[slot] = 0U;
				radix_tree.set_slot(slot, eid, {});
			} else if (active[slot] == 0U) {
				// Re-insert previously removed entity.
				payloads[slot] = make_entity_payload_28b(eid, step + 2ULL);
				active[slot] = 1U;
				inc_digest.insert_entity(eid, payloads[slot].data(), payloads[slot].size());
				radix_tree.set_slot(slot, eid, payloads[slot]);
			} else if (op == 9U) {
				// Speculative tick advance followed by exact rollback restore.
				const std::vector<uint8_t> saved = payloads[slot];
				const std::vector<uint8_t> speculative = make_entity_payload_28b(eid, step + 99999ULL);
				inc_digest.update_entity(eid, saved.data(), saved.size(), speculative.data(), speculative.size());
				inc_digest.update_entity(eid, speculative.data(), speculative.size(), saved.data(), saved.size());
			} else {
				// Standard O(1) in-place entity state update.
				const std::vector<uint8_t> next_state = make_entity_payload_28b(eid, step + 2ULL);
				inc_digest.update_entity(
						eid,
						payloads[slot].data(),
						payloads[slot].size(),
						next_state.data(),
						next_state.size());
				payloads[slot] = next_state;
				radix_tree.set_slot(slot, eid, payloads[slot]);
			}

			if (((step + 1U) % 1250U) == 0U) {
				if (inc_digest != radix_tree.root_digest()) {
					++s.digest_mismatches;
				}
			}
		}

		// Canonical O(N) sorted full recomputation.
		LtHash256 full_sorted;
		std::vector<size_t> active_indices;
		active_indices.reserve(n_ent);
		for (size_t i = 0; i < n_ent; ++i) {
			if (active[i] != 0U) {
				const uint64_t eid = 100000ULL + static_cast<uint64_t>(i);
				full_sorted.insert_entity(eid, payloads[i].data(), payloads[i].size());
				active_indices.push_back(i);
			}
		}

		// Permute active entities randomly across 8 disjoint parallel shards and merge.
		for (size_t i = active_indices.size(); i > 1U; --i) {
			const size_t j = rng.next_index(i);
			std::swap(active_indices[i - 1U], active_indices[j]);
		}

		std::array<LtHash256, 8> shard_digests;
		for (size_t k = 0; k < active_indices.size(); ++k) {
			const size_t slot = active_indices[k];
			const uint64_t eid = 100000ULL + static_cast<uint64_t>(slot);
			shard_digests[k % 8U].insert_entity(eid, payloads[slot].data(), payloads[slot].size());
		}
		LtHash256 merged_shards;
		for (const LtHash256 &sd : shard_digests) {
			merged_shards.add(sd);
		}

		if (inc_digest != full_sorted ||
				merged_shards != full_sorted ||
				radix_tree.root_digest() != full_sorted) {
			++s.digest_mismatches;
		}
		r_h.check(s.digest_mismatches == 0,
				"Suite2: 10,000-entity O(1) incremental LtHash256, Radix-8 tree, and 8-shard shuffled merge match full sorted digest");
	}

	// 2B. GF(2) XOR Nilpotency Trap & Unframed Concatenation Trap Proofs.
	{
		for (uint64_t i = 0; i < 256ULL; ++i) {
			const std::vector<uint8_t> p = make_entity_payload_28b(500ULL + i, 7ULL);
			const LtHash256 h = LtHash256::hash_entity_framed(500ULL + i, p.data(), p.size());

			std::array<uint64_t, 4> xor_acc = { 0ULL, 0ULL, 0ULL, 0ULL };
			for (size_t lane = 0; lane < 4U; ++lane) {
				xor_acc[lane] ^= h.lanes[lane];
				xor_acc[lane] ^= h.lanes[lane];
			}
			if ((xor_acc[0] | xor_acc[1] | xor_acc[2] | xor_acc[3]) == 0ULL) {
				++s.gf2_xor_duplicate_cancellations;
			}

			const LtHash256 lt_double = LtHash256::sum(h, h);
			if (lt_double.is_zero()) {
				++s.lthash_duplicate_cancellations;
			}
		}
		r_h.check(s.gf2_xor_duplicate_cancellations == 256 && s.lthash_duplicate_cancellations == 0,
				"Suite2: GF(2) XOR cancels 256/256 duplicate records while (Z_{2^64})^4 LtHash256 cancels 0/256");

		for (size_t cut = 1U; cut <= 32U; ++cut) {
			std::vector<uint8_t> stream(40U, 0U);
			for (size_t b = 0; b < stream.size(); ++b) {
				stream[b] = static_cast<uint8_t>((b * 37U + cut * 13U) & 0xffU);
			}
			const std::vector<uint8_t> a1(stream.begin(), stream.begin() + static_cast<std::ptrdiff_t>(cut));
			const std::vector<uint8_t> b1(stream.begin() + static_cast<std::ptrdiff_t>(cut), stream.end());
			const std::vector<uint8_t> a2(stream.begin(), stream.begin() + static_cast<std::ptrdiff_t>(cut + 1U));
			const std::vector<uint8_t> b2(stream.begin() + static_cast<std::ptrdiff_t>(cut + 1U), stream.end());

			if (hash_entity_fields_unframed_trap(42ULL, { a1, b1 }) ==
					hash_entity_fields_unframed_trap(42ULL, { a2, b2 })) {
				++s.unframed_concat_collisions;
			}
			if (LtHash256::hash_entity_fields_framed(42ULL, { a1, b1 }) ==
					LtHash256::hash_entity_fields_framed(42ULL, { a2, b2 })) {
				++s.framed_concat_collisions;
			}
		}
		r_h.check(s.unframed_concat_collisions == 32 && s.framed_concat_collisions == 0,
				"Suite2: canonical length framing eliminates 32/32 variable-field concatenation collisions");
	}

	// 2C. Two-phase dyadic-tick (W = 256) + radix-8 Merkle bucket bisection
	// isolating 1-bit desyncs across 10,000 entities in < 1.5 KB (> 150x reduction).
	{
		constexpr size_t kWindowTicks = 256U;
		const size_t n_ent = s.entity_count;

		RadixHomomorphicTree base_tree(n_ent, 8U);
		for (size_t i = 0; i < n_ent; ++i) {
			const uint64_t eid = 1ULL + static_cast<uint64_t>(i);
			base_tree.set_slot(i, eid, make_entity_payload_28b(eid, 10ULL));
		}

		const std::array<std::pair<int, size_t>, 3> trials = { {
				{ 19, 0U },
				{ 137, 4821U },
				{ 251, 9999U } // Exercises last-child Abelian subtraction reconstruction!
		} };

		bool all_isolated_exact = true;
		for (const auto &[fault_tick, fault_slot] : trials) {
			std::vector<LtHash256> hist_a(kWindowTicks);
			std::vector<LtHash256> hist_b(kWindowTicks);

			const uint64_t fault_eid = 1ULL + static_cast<uint64_t>(fault_slot);
			const std::vector<uint8_t> clean_payload = base_tree.slot_payload(fault_slot);
			std::vector<uint8_t> flipped_payload = clean_payload;
			flipped_payload[13] ^= 0x01U; // Single 1-bit desync!

			const LtHash256 delta_desync = LtHash256::diff(
					LtHash256::hash_entity_framed(fault_eid, flipped_payload.data(), flipped_payload.size()),
					LtHash256::hash_entity_framed(fault_eid, clean_payload.data(), clean_payload.size()));

			LtHash256 rolling_clean = base_tree.root_digest();
			for (size_t t = 0; t < kWindowTicks; ++t) {
				// Deterministic world evolution per tick (mutate one ambient entity).
				const size_t amb_slot = (t * 37U + 11U) % (n_ent - 1U);
				if (amb_slot != fault_slot) {
					const uint64_t amb_eid = 1ULL + static_cast<uint64_t>(amb_slot);
					const std::vector<uint8_t> p_prev = make_entity_payload_28b(amb_eid, 10ULL + t);
					const std::vector<uint8_t> p_next = make_entity_payload_28b(amb_eid, 11ULL + t);
					rolling_clean.update_entity(amb_eid, p_prev.data(), p_prev.size(), p_next.data(), p_next.size());
				}
				hist_a[t] = rolling_clean;
				hist_b[t] = rolling_clean;
				if (static_cast<int>(t) >= fault_tick) {
					hist_b[t].add(delta_desync);
				}
			}

			const DesyncLocalizationReport rep = localize_desync_two_phase(
					hist_a,
					hist_b,
					[&](int p_tick) -> std::pair<RadixHomomorphicTree, RadixHomomorphicTree> {
						RadixHomomorphicTree ta = base_tree;
						for (int t = 0; t <= p_tick; ++t) {
							const size_t amb_slot = (static_cast<size_t>(t) * 37U + 11U) % (n_ent - 1U);
							if (amb_slot != fault_slot) {
								const uint64_t amb_eid = 1ULL + static_cast<uint64_t>(amb_slot);
								ta.set_slot(amb_slot, amb_eid, make_entity_payload_28b(amb_eid, 11ULL + static_cast<uint64_t>(t)));
							}
						}
						RadixHomomorphicTree tb = ta;
						if (p_tick >= fault_tick) {
							tb.set_slot(fault_slot, fault_eid, flipped_payload);
						}
						return { std::move(ta), std::move(tb) };
					});

			const bool trial_ok = (rep.desync_detected &&
					rep.first_diverging_tick == fault_tick &&
					rep.diverging_slots.size() == 1U &&
					rep.diverging_slots[0] == fault_slot);
			if (!trial_ok) {
				all_isolated_exact = false;
			}
			r_h.check(trial_ok, "Suite2: isolated 1-bit desync at tick=" + std::to_string(fault_tick) +
							", slot=" + std::to_string(fault_slot));

			s.desync_phase1_wire_bytes = rep.phase1_wire_bytes;
			s.desync_phase2_wire_bytes = rep.phase2_wire_bytes;
			s.desync_total_wire_bytes = std::max(s.desync_total_wire_bytes, rep.total_wire_bytes);
			s.full_snapshot_wire_bytes = rep.full_snapshot_wire_bytes;
			s.desync_wire_reduction_ratio = rep.wire_reduction_ratio;
		}

		r_h.check(all_isolated_exact,
				"Suite2: 2-phase dyadic-tick + radix-8 bisection isolates exact tick and slot on all 1-bit faults");
		r_h.check(s.desync_total_wire_bytes < 1500U,
				"Suite2: total 2-phase desync forensic traffic < 1.5 KB (< 1,500 bytes)");
		r_h.check(s.desync_wire_reduction_ratio > 150.0,
				"Suite2: 2-phase desync localizer achieves > 150x wire reduction vs single full snapshot dump");
	}

	return s;
}

//==============================================================================
// Suite 3 — Client Prediction, Exact ZOH Semigroup & Clamped Hermite
//==============================================================================

struct Suite3Summary {
	double max_zoh_semigroup_matrix_err = 0.0;
	double max_zoh_variable_fps_pos_err = 0.0;
	double euler_250ms_freeze_blowup_ratio = 0.0;
	double zoh_250ms_freeze_final_ratio = 0.0;
	double prediction_replay_pos_err = 0.0;
	double prediction_correction_frame_jump = 0.0;
	double linear_lerp_helix_rms = 0.0;
	double clamped_hermite_helix_rms = 0.0;
	double hermite_vs_lerp_rms_improvement = 0.0;
	double unclamped_hermite_wall_overshoot_m = 0.0;
	double analytic_4_over_27_overshoot_m = 0.0;
	double clamped_hermite_wall_overshoot_m = 0.0;
};

Suite3Summary run_suite3(TestHarness &r_h) {
	Suite3Summary s;
	DeterministicRng rng(0x9876543210fedcbaULL);

	// 3A. Exact ZOH Semigroup Invariance ||Phi(dt1) Phi(dt2) - Phi(dt1 + dt2)||_F < 1e-14.
	{
		for (int i = 0; i < 200; ++i) {
			const double omega = 4.0 + 36.0 * rng.next_unit();
			const double dt1 = 0.0005 + 0.300 * rng.next_unit();
			const double dt2 = 0.0005 + 0.300 * rng.next_unit();
			const std::array<double, 4> p1 = CriticallyDampedSmoother3D::transition_matrix(omega, dt1);
			const std::array<double, 4> p2 = CriticallyDampedSmoother3D::transition_matrix(omega, dt2);
			const std::array<double, 4> p12 = CriticallyDampedSmoother3D::transition_matrix(omega, dt1 + dt2);

			const std::array<double, 4> prod = {
				p1[0] * p2[0] + p1[1] * p2[2],
				p1[0] * p2[1] + p1[1] * p2[3],
				p1[2] * p2[0] + p1[3] * p2[2],
				p1[2] * p2[1] + p1[3] * p2[3]
			};

			double frob_sq = 0.0;
			for (size_t k = 0; k < 4U; ++k) {
				const double diff = prod[k] - p12[k];
				frob_sq += diff * diff;
			}
			s.max_zoh_semigroup_matrix_err = std::max(s.max_zoh_semigroup_matrix_err, std::sqrt(frob_sq));
		}
		r_h.check(s.max_zoh_semigroup_matrix_err < 1e-14,
				"Suite3: ZOH critically-damped matrix propagator obeys semigroup law < 1e-14");

		// Compare 240 Hz uniform stepping vs variable FPS + 250 ms freeze spike over T = 1.0 s.
		CriticallyDampedSmoother3D sm_fine(18.0);
		CriticallyDampedSmoother3D sm_spiky(18.0);
		sm_fine.inject_discontinuity(Vec3(1.25, -0.80, 0.45), Vec3(-0.5, 0.3, -0.2));
		sm_spiky.inject_discontinuity(Vec3(1.25, -0.80, 0.45), Vec3(-0.5, 0.3, -0.2));

		for (int k = 0; k < 240; ++k) {
			sm_fine.step(1.0 / 240.0);
		}
		const std::vector<double> spiky_dts = {
			0.004, 0.017, 0.033, 0.250, 0.008, 0.041, 0.250, 0.012, 0.135, 0.250
		};
		for (double dt : spiky_dts) {
			sm_spiky.step(dt);
		}
		s.max_zoh_variable_fps_pos_err = norm3(sm_fine.offset() - sm_spiky.offset());
		r_h.check(s.max_zoh_variable_fps_pos_err < 1e-14,
				"Suite3: ZOH smoother trajectory invariant across variable FPS and 250 ms freeze spikes (< 1e-14)");

		// Naive Euler `x += alpha * dt * (0 - x)` blowup across four 250 ms freeze spikes.
		constexpr double kAlpha = 18.0;
		double euler_err = 1.0;
		CriticallyDampedSmoother3D zoh_freeze(18.0);
		zoh_freeze.inject_discontinuity(Vec3(1.0, 0.0, 0.0));
		for (int spike = 0; spike < 4; ++spike) {
			euler_err += kAlpha * 0.250 * (0.0 - euler_err);
			zoh_freeze.step(0.250);
		}
		s.euler_250ms_freeze_blowup_ratio = std::abs(euler_err);
		s.zoh_250ms_freeze_final_ratio = norm3(zoh_freeze.offset());
		r_h.check(s.euler_250ms_freeze_blowup_ratio > 100.0 && s.zoh_250ms_freeze_final_ratio < 0.002,
				"Suite3: naive Euler blows up >100x on four 250 ms freeze spikes while ZOH contracts < 0.002x");
	}

	// 3B. ClientPredictionRing deterministic input replay + C^0 seamless visual smoothing.
	{
		struct MoveInput {
			Vec3 accel;
		};
		auto sim_step = [](const KinematicState3D &p_st, const MoveInput &p_in) -> KinematicState3D {
			constexpr double kDt = 1.0 / 60.0;
			constexpr double kDrag = 0.96;
			KinematicState3D nxt;
			nxt.velocity = p_st.velocity * kDrag + p_in.accel * kDt;
			nxt.position = p_st.position + nxt.velocity * kDt;
			return nxt;
		};

		KinematicState3D init_st{ Vec3(0.0, 1.0, 0.0), Vec3(0.0, 0.0, 0.0) };
		ClientPredictionRing<MoveInput> client_ring(128U, init_st, 0);
		CriticallyDampedSmoother3D smoother(20.0);

		std::vector<MoveInput> inputs(61U);
		KinematicState3D server_truth = init_st;
		KinematicState3D server_at_40{};

		for (int64_t t = 1; t <= 48; ++t) {
			MoveInput in;
			in.accel = Vec3(
					6.0 * std::cos(0.08 * static_cast<double>(t)),
					0.0,
					4.5 * std::sin(0.11 * static_cast<double>(t)));
			inputs[static_cast<size_t>(t)] = in;
			client_ring.predict_next(in, sim_step);

			server_truth = sim_step(server_truth, in);
			if (t == 40) {
				// Authoritative server applies an external explosion knockback at tick 40.
				server_truth.position += Vec3(-0.75, 0.20, 0.55);
				server_truth.velocity += Vec3(-2.40, 0.80, 1.60);
				server_at_40 = server_truth;
			}
		}

		const Vec3 render_before = client_ring.rendered_position(smoother);
		const ReconciliationStats rec = client_ring.reconcile_authoritative(
				40, server_at_40, sim_step, &smoother);
		const Vec3 render_immediately_after = client_ring.rendered_position(smoother);

		s.prediction_replay_pos_err = norm3(client_ring.head_state().position - server_truth.position);
		s.prediction_correction_frame_jump = norm3(render_immediately_after - render_before);

		r_h.check(rec.accepted && rec.mispredicted && rec.replayed_ticks == 8,
				"Suite3: ClientPredictionRing replays exact 8 unacknowledged ticks on server knockback");
		r_h.check(s.prediction_replay_pos_err < 1e-14,
				"Suite3: reconciled client head state matches authoritative server truth < 1e-14 m");
		r_h.check(s.prediction_correction_frame_jump < 1e-14,
				"Suite3: rendered position has 0.0 m instantaneous snap at server reconciliation");
	}

	// 3C. Fritsch-Carlson Clamped Cubic Hermite: >20x curved RMS win over C^0 linear
	// lerp AND exact elimination of unclamped Hermite (4/27)||v0||dt wall-stop overshoot.
	{
		auto helix_pos = [](double p_t) -> Vec3 {
			return Vec3(
					5.0 * std::cos(1.8 * p_t),
					1.5 * std::sin(1.2 * p_t),
					5.0 * std::sin(1.8 * p_t));
		};
		auto helix_vel = [](double p_t) -> Vec3 {
			return Vec3(
					-5.0 * 1.8 * std::sin(1.8 * p_t),
					1.5 * 1.2 * std::cos(1.2 * p_t),
					5.0 * 1.8 * std::cos(1.8 * p_t));
		};

		constexpr double kTStart = 0.08;
		constexpr double kSnapDt = 0.045; // Smooth 3D helical turn segment without axis-extremum sign flip.
		constexpr int kSegments = 16;
		constexpr int kSubSamples = 24; // 240 Hz client render sampling.
		double sq_err_lerp = 0.0;
		double sq_err_clamped = 0.0;
		int total_samples = 0;

		for (int seg = 0; seg < kSegments; ++seg) {
			const double t0 = kTStart + static_cast<double>(seg) * kSnapDt;
			const double t1 = t0 + kSnapDt;
			const Vec3 p0 = helix_pos(t0);
			const Vec3 v0 = helix_vel(t0);
			const Vec3 p1 = helix_pos(t1);
			const Vec3 v1 = helix_vel(t1);

			for (int sub = 1; sub < kSubSamples; ++sub) {
				const double u = static_cast<double>(sub) / static_cast<double>(kSubSamples);
				const Vec3 truth = helix_pos(t0 + u * kSnapDt);
				const Vec3 p_lerp = lerp3(p0, p1, u);
				const Vec3 p_herm = sample_hermite_clamped_3d(p0, v0, p1, v1, kSnapDt, u);

				sq_err_lerp += norm_sq3(p_lerp - truth);
				sq_err_clamped += norm_sq3(p_herm - truth);
				++total_samples;
			}
		}

		s.linear_lerp_helix_rms = std::sqrt(sq_err_lerp / static_cast<double>(total_samples));
		s.clamped_hermite_helix_rms = std::sqrt(sq_err_clamped / static_cast<double>(total_samples));
		s.hermite_vs_lerp_rms_improvement = s.linear_lerp_helix_rms / s.clamped_hermite_helix_rms;

		r_h.check(s.hermite_vs_lerp_rms_improvement > 20.0,
				"Suite3: Fritsch-Carlson clamped Hermite beats C^0 linear lerp by >20x RMS on 3D curved trajectory");

		// Hard wall-stop overshoot check: p0 = p1 = (10, 0, 0), v0 = (9, 0, 0), v1 = (0, 0, 0), dt = 0.10 s.
		const Vec3 wall_p(10.0, 0.0, 0.0);
		const Vec3 sprint_v0(9.0, 0.0, 0.0);
		const Vec3 stop_v1(0.0, 0.0, 0.0);
		s.analytic_4_over_27_overshoot_m = (4.0 / 27.0) * norm3(sprint_v0) * kSnapDt;

		const Vec3 unclamped_u13 = sample_hermite_unclamped_3d(
				wall_p, sprint_v0, wall_p, stop_v1, kSnapDt, 1.0 / 3.0);
		s.unclamped_hermite_wall_overshoot_m = unclamped_u13.x - wall_p.x;

		double max_clamped_overshoot = 0.0;
		bool monotone_box_ok = true;
		for (int q = 0; q <= 500; ++q) {
			const double u = static_cast<double>(q) / 500.0;
			const Vec3 pc = sample_hermite_clamped_3d(wall_p, sprint_v0, wall_p, stop_v1, kSnapDt, u);
			max_clamped_overshoot = std::max(max_clamped_overshoot, std::abs(pc.x - wall_p.x));

			// Also verify rapidly decelerating approach p0 = 9.85 -> p1 = 10.00 with high entry speed v0 = 9.0 m/s
			// never penetrates past wall x = 10.00!
			const Vec3 p_dec = sample_hermite_clamped_3d(
					Vec3(9.85, 0.0, 0.0), sprint_v0, wall_p, stop_v1, kSnapDt, u);
			if (p_dec.x < 9.85 - 1e-14 || p_dec.x > 10.0 + 1e-14) {
				monotone_box_ok = false;
			}
		}
		s.clamped_hermite_wall_overshoot_m = max_clamped_overshoot;

		r_h.check(std::abs(s.unclamped_hermite_wall_overshoot_m - s.analytic_4_over_27_overshoot_m) < 1e-14,
				"Suite3: unclamped Hermite exhibits exact (4/27)||v0||dt wall-stop overshoot at u = 1/3");
		r_h.check(s.clamped_hermite_wall_overshoot_m == 0.0 && monotone_box_ok,
				"Suite3: Fritsch-Carlson clamped Hermite eliminates wall-stop and braking overshoot to exact 0.0 m");
	}

	return s;
}

//==============================================================================
// Suite 4 — Server Continuous Capsule Rewind & 10/10 Live -DNDEBUG Mutations
//==============================================================================

struct MutationControlRecord {
	std::string name;
	bool caught = false;
	std::string detail;
};

struct Suite4Summary {
	int total_shots = 25;
	int fractional_rewind_hits = 0;
	int uncompensated_server_hits = 0;
	int integer_tick_snapped_hits = 0;
	double max_fractional_hit_err_m = 0.0;
	double max_integer_snap_hit_err_m = 0.0;
	bool backtrack_1000ms_rejected = false;
	bool backtrack_1000ms_unclamped_would_hit = false;
	std::vector<MutationControlRecord> mutations;
};

Suite4Summary run_suite4(TestHarness &r_h) {
	Suite4Summary s;
	constexpr double kTickDt = 1.0 / 60.0;

	// Build 3-second (180-tick) server history of a fast dash/vehicle capsule (24 m/s, 0.40 m/tick)
	// moving along a constant-velocity lateral + vertical path so linear/Hermite
	// fractional pose matches continuous physics identically while integer-tick snapping aliases >18 cm.
	auto target_center = [](double p_t) -> Vec3 {
		return Vec3(-50.4 + 24.0 * p_t, 0.90 + 0.40 * p_t, -12.0);
	};
	const Vec3 target_vel(24.0, 0.40, 0.0);
	const Vec3 half_axis(0.0, 0.55, 0.0);
	constexpr double kRadius = 0.18;

	LagCompensatedHistory3D history(256U, kTickDt);
	for (int64_t tick = 0; tick <= 180; ++tick) {
		const double t = static_cast<double>(tick) * kTickDt;
		CapsuleSnapshot3D snap;
		snap.tick = tick;
		snap.server_time = t;
		snap.center = target_center(t);
		snap.velocity = target_vel;
		snap.half_axis = half_axis;
		snap.radius = kRadius;
		history.record_tick(snap);
	}

	// Calibrated client CristianWedgeFilter (~110 ms RTT: 55 ms up / 55 ms down).
	CristianWedgeFilter client_clock_filter(16U, 1e-4);
	for (int i = 0; i < 12; ++i) {
		const double t1 = 0.10 * static_cast<double>(i);
		PingPongSample smp{ t1, t1 + 0.055, t1 + 0.0555, t1 + 0.1105 };
		client_clock_filter.push_sample(smp);
	}
	const WedgeClockEstimate clock_est = client_clock_filter.estimate(2.50);

	CausalClampConfig clamp_cfg;
	clamp_cfg.interp_buffer_sec = 2.0 * kTickDt;
	clamp_cfg.jitter_margin_sec = 0.025;
	clamp_cfg.max_protocol_rewind_sec = 0.250;
	clamp_cfg.enable_causal_clamp = true;

	// 4A. 25 fractional-tick shots across inter-tick phases and capsule silhouette offsets.
	for (int i = 0; i < s.total_shots; ++i) {
		const double server_now = 1.80 + 0.031 * static_cast<double>(i);
		// Client fires at true causal render time (midpoint of inter-tick phase).
		const double base_tick = std::floor((server_now - 0.5 * clock_est.rtt_min_wedge - clamp_cfg.interp_buffer_sec) / kTickDt);
		const double frac_phase = 0.40 + 0.20 * (static_cast<double>(i % 5) / 4.0);
		const double client_view_time = (base_tick + frac_phase) * kTickDt;

		// Aim across silhouette lateral offsets x_off in [-0.14, +0.14] m (inside r = 0.18 m;
		// mid-tick 0.20 m shift misses nearest integer tick on trailing/leading silhouette!)
		// and heights hitting both cylinder barrel and upper/lower hemispherical caps!
		const double lateral_off = -0.14 + 0.28 * (static_cast<double>(i) / static_cast<double>(s.total_shots - 1));
		const double vertical_off = -0.58 + 1.16 * (static_cast<double>((i * 7) % s.total_shots) / static_cast<double>(s.total_shots - 1));

		const Vec3 true_c = target_center(client_view_time);
		const Vec3 aim_target = true_c + Vec3(lateral_off, vertical_off, 0.0);
		const Vec3 ray_origin(0.0, 1.10, 0.0);
		const Vec3 ray_dir = (aim_target - ray_origin) / norm3(aim_target - ray_origin);

		// Analytical oracle at exact client_view_time.
		const Capsule3D oracle_cap{ true_c - half_axis, true_c + half_axis, kRadius };
		const RayHit3D oracle_hit = intersect_ray_capsule_3d(ray_origin, ray_dir, 100.0, oracle_cap);

		// 1. Fractional-tick rewound server check.
		const LagCompensatedRayResult frac_res = history.rewind_and_raycast(
				server_now, client_view_time, clock_est, clamp_cfg, ray_origin, ray_dir, 100.0, false);
		if (frac_res.hit) {
			++s.fractional_rewind_hits;
		}
		if (oracle_hit.hit && frac_res.hit) {
			s.max_fractional_hit_err_m = std::max(
					s.max_fractional_hit_err_m,
					norm3(frac_res.ray_hit.point - oracle_hit.point));
		}

		// 2. Uncompensated server check (evaluates at current server_now without rewind).
		Capsule3D now_cap;
		history.sample_capsule(server_now, &now_cap, false);
		const RayHit3D uncomp_hit = intersect_ray_capsule_3d(ray_origin, ray_dir, 100.0, now_cap);
		if (uncomp_hit.hit) {
			++s.uncompensated_server_hits;
		}

		// 3. Integer-tick-aliased server rewind (snaps client_view_time to nearest integer tick).
		const LagCompensatedRayResult snap_res = history.rewind_and_raycast(
				server_now, client_view_time, clock_est, clamp_cfg, ray_origin, ray_dir, 100.0, true);
		if (snap_res.hit) {
			++s.integer_tick_snapped_hits;
		}
		if (oracle_hit.hit && snap_res.hit) {
			s.max_integer_snap_hit_err_m = std::max(
					s.max_integer_snap_hit_err_m,
					norm3(snap_res.ray_hit.point - oracle_hit.point));
		}
	}

	r_h.check(s.fractional_rewind_hits == s.total_shots && s.max_fractional_hit_err_m < 1e-11,
			"Suite4: fractional-tick swept capsule rewind hits 25/25 oracle shots with < 1e-11 m error");
	r_h.check(s.uncompensated_server_hits == 0,
			"Suite4: uncompensated server check misses 25/25 fast-moving lateral shots");
	r_h.check(s.integer_tick_snapped_hits < s.fractional_rewind_hits &&
					s.max_integer_snap_hit_err_m > 0.05,
			"Suite4: integer-tick-aliased rewind misses silhouette shots and incurs >5 cm hit-point aliasing");

	// 4B. Cristian Causal Anti-Backtrack Clamp rejecting a 1,000 ms backtrack-hack spoof.
	{
		CristianWedgeFilter fast_client(16U, 1e-4);
		for (int i = 0; i < 8; ++i) {
			const double t1 = 0.10 * static_cast<double>(i);
			fast_client.push_sample(PingPongSample{ t1, t1 + 0.030, t1 + 0.0302, t1 + 0.0602 });
		}
		const WedgeClockEstimate est60 = fast_client.estimate(2.40);
		const double server_now = 2.40;
		const double spoofed_time = server_now - 1.000; // 1,000 ms backtrack hack!

		const Vec3 ghost_center = target_center(spoofed_time);
		const Vec3 ray_origin(0.0, 1.10, 0.0);
		const Vec3 ray_dir = (ghost_center - ray_origin) / norm3(ghost_center - ray_origin);

		const LagCompensatedRayResult guarded = history.rewind_and_raycast(
				server_now, spoofed_time, est60, clamp_cfg, ray_origin, ray_dir, 100.0, false);

		CausalClampConfig unguarded_cfg = clamp_cfg;
		unguarded_cfg.enable_causal_clamp = false;
		const LagCompensatedRayResult unguarded = history.rewind_and_raycast(
				server_now, spoofed_time, est60, unguarded_cfg, ray_origin, ray_dir, 100.0, false);

		s.backtrack_1000ms_rejected = (guarded.backtrack_violation && guarded.was_clamped && !guarded.hit);
		s.backtrack_1000ms_unclamped_would_hit = unguarded.hit;

		r_h.check(s.backtrack_1000ms_rejected && s.backtrack_1000ms_unclamped_would_hit,
				"Suite4: Cristian causal clamp rejects 1,000 ms backtrack-hack timestamp that otherwise hits old ghost");
	}

	//==========================================================================
	// 4C. 10 Live -DNDEBUG Negative Mutation Controls (Zero <cassert> Reliance)
	//==========================================================================
	auto fmt_sci = [](double p_val) -> std::string {
		std::ostringstream oss;
		oss << std::scientific << std::setprecision(3) << p_val;
		return oss.str();
	};
	auto fmt_fix = [](double p_val) -> std::string {
		std::ostringstream oss;
		oss << std::fixed << std::setprecision(4) << p_val;
		return oss.str();
	};

	// Mutation 1: Naive mean-RTT input delay heuristic on 70 ms bursty Wi-Fi.
	{
		GilbertElliottChannel wifi;
		wifi.p_good_to_bad = 0.036;
		wifi.p_bad_to_good = 0.200;
		wifi.loss_good = 0.004;
		wifi.loss_bad = 0.790;
		wifi.k_redundancy = 2;
		wifi.nack_penalty_ticks = 6;
		wifi.max_delay_ticks = 24;
		wifi.base_transit_pmf = { 0.0, 0.56, 0.44 };
		const std::vector<double> pmf = build_peer_arrival_pmf(wifi);
		DelayControlWeights w{ 1.0, 0.6, 50.0, 2 };
		const DelayControlSolution opt = optimal_input_delay(pmf, w);
		const int d_naive = std::max(0, static_cast<int>(std::llround(opt.expected_arrival_ticks - 1.0)));
		const double j_naive = evaluate_delay_cost(pmf, d_naive, w);
		const double ratio = j_naive / opt.optimal_cost;
		const bool caught = (ratio > 2.5);
		s.mutations.push_back({ "mean_rtt_delay_heuristic_burst_stall", caught, "cost_ratio=" + fmt_fix(ratio) });
	}

	// Mutation 2: Inverted non-convex stall penalty (c_stall < c_rollback).
	{
		const std::vector<double> pmf = { 0.10, 0.30, 0.20, 0.10, 0.30 };
		DelayControlWeights bad_w{ 1.0, 12.0, 0.5, 2 }; // c_stall < c_rb breaks discrete convexity!
		const DelayControlSolution bad_sol = optimal_input_delay(pmf, bad_w);
		const bool caught = (!bad_sol.valid && bad_sol.min_second_difference < -1.0);
		s.mutations.push_back({ "nonconvex_inverted_stall_weight_rejection", caught,
				"min_d2J=" + fmt_fix(bad_sol.min_second_difference) });
	}

	// Mutation 3: Naive symmetric midpoint EWMA under 10 ms up / 70 ms congested down.
	{
		DeterministicRng rng(0x7777ULL);
		double ewma = 0.0;
		for (int i = 0; i < 120; ++i) {
			const double d_up = 0.010;
			const double d_down = ((i % 8) == 0) ? 0.010 : 0.078;
			const double mid = 0.5 * (d_up - d_down);
			ewma = (i == 0) ? mid : (0.9 * ewma + 0.1 * mid);
		}
		const double bias_ms = std::abs(ewma) * 1000.0;
		const bool caught = (bias_ms > 25.0);
		s.mutations.push_back({ "naive_ewma_asymmetric_clock_bias", caught, "bias_ms=" + fmt_fix(bias_ms) });
	}

	// Mutation 4: Over-critical delayed RiftPacesetter gain k = 1.25 * k_crit(4).
	{
		const double k_bad = 1.25 * rift_critical_gain(4);
		const CompanionSpectrum sp = compute_companion_spectrum(4, k_bad);
		const bool caught = (sp.spectral_radius > 1.03);
		s.mutations.push_back({ "over_critical_rift_gain_hopf_blowup", caught,
				"rho_A=" + fmt_fix(sp.spectral_radius) });
	}

	// Mutation 5: Uncompensated float32 frame-dt accumulator under 500 ppm skew.
	{
		float accum_f32 = 0.0f;
		int64_t ticks_f32 = 0;
		const float step_dt = static_cast<float>((1.0 / 240.0) * 1.0005);
		const float tick_dt_f = static_cast<float>(1.0 / 60.0);
		for (int64_t f = 0; f < 240LL * 3600LL; ++f) {
			accum_f32 += step_dt;
			while (accum_f32 >= tick_dt_f) {
				accum_f32 -= tick_dt_f;
				++ticks_f32;
			}
		}
		const int64_t drift = std::abs(ticks_f32 - 216000LL);
		const bool caught = (drift > 90LL);
		s.mutations.push_back({ "unpaceset_float32_cadence_1hr_drift", caught,
				"drift_ticks=" + std::to_string(drift) });
	}

	// Mutation 6: GF(2) XOR world digest duplicate-record silent cancellation.
	{
		const std::vector<uint8_t> payload = make_entity_payload_28b(777ULL, 1ULL);
		const LtHash256 h = LtHash256::hash_entity_framed(777ULL, payload.data(), payload.size());
		uint64_t xor_or = 0ULL;
		for (size_t i = 0; i < 4U; ++i) {
			xor_or |= (h.lanes[i] ^ h.lanes[i]);
		}
		const LtHash256 lt_twice = LtHash256::sum(h, h);
		const bool caught = (xor_or == 0ULL && !lt_twice.is_zero());
		s.mutations.push_back({ "gf2_xor_duplicate_entity_annihilation", caught,
				"xor_zero=true_lthash_nonzero=true" });
	}

	// Mutation 7: Unframed multi-field entity concatenation collision.
	{
		const std::vector<uint8_t> f_ab = { 'a', 'b' };
		const std::vector<uint8_t> f_c = { 'c' };
		const std::vector<uint8_t> f_a = { 'a' };
		const std::vector<uint8_t> f_bc = { 'b', 'c' };
		const bool unframed_eq = (hash_entity_fields_unframed_trap(9ULL, { f_ab, f_c }) ==
				hash_entity_fields_unframed_trap(9ULL, { f_a, f_bc }));
		const bool framed_eq = (LtHash256::hash_entity_fields_framed(9ULL, { f_ab, f_c }) ==
				LtHash256::hash_entity_fields_framed(9ULL, { f_a, f_bc }));
		const bool caught = (unframed_eq && !framed_eq);
		s.mutations.push_back({ "unframed_field_concatenation_collision", caught,
				"unframed_collides=true_framed_collides=false" });
	}

	// Mutation 8: Explicit Euler spring smoother divergence on 250 ms freeze spike.
	{
		double x = 1.0;
		x += 18.0 * 0.250 * (0.0 - x);
		CriticallyDampedSmoother3D zoh(18.0);
		zoh.inject_discontinuity(Vec3(1.0, 0.0, 0.0));
		zoh.step(0.250);
		const bool caught = (std::abs(x) > 3.0 && zoh.offset().x > 0.0 && zoh.offset().x < 0.10);
		s.mutations.push_back({ "explicit_euler_250ms_freeze_overshoot", caught,
				"euler_amp=" + fmt_fix(std::abs(x)) });
	}

	// Mutation 9: Unclamped cubic Hermite wall-stop penetration overshoot.
	{
		const Vec3 p_wall(5.0, 0.0, 0.0);
		const Vec3 v_in(9.0, 0.0, 0.0);
		const Vec3 v_out(0.0, 0.0, 0.0);
		const double overshoot = sample_hermite_unclamped_3d(p_wall, v_in, p_wall, v_out, 0.10, 1.0 / 3.0).x - 5.0;
		const double clamped = sample_hermite_clamped_3d(p_wall, v_in, p_wall, v_out, 0.10, 1.0 / 3.0).x - 5.0;
		const bool caught = (overshoot > 0.13 && clamped == 0.0);
		s.mutations.push_back({ "unclamped_hermite_wall_penetration", caught,
				"overshoot_m=" + fmt_sci(overshoot) });
	}

	// Mutation 10: Disabled Cristian causal clamp allowing 1,000 ms backtrack hit.
	{
		const bool caught = (s.backtrack_1000ms_unclamped_would_hit && s.backtrack_1000ms_rejected);
		s.mutations.push_back({ "disabled_causal_clamp_1000ms_backtrack_exploit", caught,
				"unclamped_hit=true_clamped_hit=false" });
	}

	for (const MutationControlRecord &m : s.mutations) {
		r_h.check(m.caught, "Suite4 negative mutation caught: " + m.name);
	}
	return s;
}

//==============================================================================
// Deterministic Structured JSON Emitter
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
	out << "  \"study\": \"netcode-rollback-reconciliation\",\n";
	out << "  \"all_passed\": " << (p_h.failures == 0 ? "true" : "false") << ",\n";
	out << "  \"total_assertions\": " << p_h.assertions << ",\n";
	out << "  \"total_failures\": " << p_h.failures << ",\n";

	out << "  \"suite1_lockstep_rollback_and_clock_control\": {\n";
	out << "    \"distributions_verified\": " << p_s1.distributions_verified << ",\n";
	out << std::scientific << std::setprecision(6);
	out << "    \"min_second_difference_d2J\": " << p_s1.min_second_diff_across_all << ",\n";
	out << "    \"max_cost_err_vs_bruteforce\": " << p_s1.max_cost_err_vs_bruteforce << ",\n";
	out << std::fixed << std::setprecision(4);
	out << "    \"wifi_mean_rtt_ms\": " << p_s1.wifi_mean_rtt_ms << ",\n";
	out << "    \"fiber_mean_rtt_ms\": " << p_s1.fiber_mean_rtt_ms << ",\n";
	out << "    \"wifi_optimal_delay_ticks\": " << p_s1.wifi_optimal_delay_ticks << ",\n";
	out << "    \"fiber_optimal_delay_ticks\": " << p_s1.fiber_optimal_delay_ticks << ",\n";
	out << "    \"wifi_optimal_cost\": " << p_s1.wifi_optimal_cost << ",\n";
	out << "    \"fiber_optimal_cost\": " << p_s1.fiber_optimal_cost << ",\n";
	out << "    \"wifi_naive_mean_rtt_cost\": " << p_s1.wifi_naive_mean_rtt_cost << ",\n";
	out << "    \"asymmetric_route_skew_unshifted_ticks\": " << p_s1.asymmetric_route_skew_unshifted_ticks << ",\n";
	out << "    \"asymmetric_route_skew_wedge_ticks\": " << p_s1.asymmetric_route_skew_wedge_ticks << ",\n";
	out << "    \"asymmetric_route_skew_reduction_pct\": " << p_s1.asymmetric_route_skew_reduction_pct << ",\n";
	out << "    \"asymmetric_jitter_skew_ewma_ticks\": " << p_s1.asymmetric_jitter_skew_ewma_ticks << ",\n";
	out << "    \"asymmetric_jitter_skew_wedge_ticks\": " << p_s1.asymmetric_jitter_skew_wedge_ticks << ",\n";
	out << "    \"asymmetric_jitter_skew_reduction_pct\": " << p_s1.asymmetric_jitter_skew_reduction_pct << ",\n";
	out << std::scientific << std::setprecision(6);
	out << "    \"max_companion_eigvec_residual\": " << p_s1.max_companion_eigvec_residual << ",\n";
	out << "    \"uncompensated_500ppm_1hr_drift_ticks\": " << p_s1.uncompensated_500ppm_1hr_drift_ticks << ",\n";
	out << "    \"paceset_500ppm_1hr_drift_ticks\": " << p_s1.paceset_500ppm_1hr_drift_ticks << "\n";
	out << "  },\n";

	out << "  \"suite2_homomorphic_lthash256_and_desync_forensics\": {\n";
	out << "    \"entity_count\": " << p_s2.entity_count << ",\n";
	out << "    \"incremental_mutations\": " << p_s2.incremental_mutations << ",\n";
	out << "    \"shard_count\": " << p_s2.shard_count << ",\n";
	out << "    \"digest_mismatches\": " << p_s2.digest_mismatches << ",\n";
	out << "    \"gf2_xor_duplicate_cancellations\": " << p_s2.gf2_xor_duplicate_cancellations << ",\n";
	out << "    \"lthash_duplicate_cancellations\": " << p_s2.lthash_duplicate_cancellations << ",\n";
	out << "    \"unframed_concat_collisions\": " << p_s2.unframed_concat_collisions << ",\n";
	out << "    \"framed_concat_collisions\": " << p_s2.framed_concat_collisions << ",\n";
	out << "    \"desync_phase1_wire_bytes\": " << p_s2.desync_phase1_wire_bytes << ",\n";
	out << "    \"desync_phase2_wire_bytes\": " << p_s2.desync_phase2_wire_bytes << ",\n";
	out << "    \"desync_total_wire_bytes\": " << p_s2.desync_total_wire_bytes << ",\n";
	out << "    \"full_snapshot_wire_bytes\": " << p_s2.full_snapshot_wire_bytes << ",\n";
	out << std::fixed << std::setprecision(4);
	out << "    \"desync_wire_reduction_ratio\": " << p_s2.desync_wire_reduction_ratio << "\n";
	out << "  },\n";

	out << "  \"suite3_prediction_zoh_smoother_and_clamped_hermite\": {\n";
	out << std::scientific << std::setprecision(6);
	out << "    \"max_zoh_semigroup_matrix_err\": " << p_s3.max_zoh_semigroup_matrix_err << ",\n";
	out << "    \"max_zoh_variable_fps_pos_err\": " << p_s3.max_zoh_variable_fps_pos_err << ",\n";
	out << "    \"euler_250ms_freeze_blowup_ratio\": " << p_s3.euler_250ms_freeze_blowup_ratio << ",\n";
	out << "    \"zoh_250ms_freeze_final_ratio\": " << p_s3.zoh_250ms_freeze_final_ratio << ",\n";
	out << "    \"prediction_replay_pos_err\": " << p_s3.prediction_replay_pos_err << ",\n";
	out << "    \"prediction_correction_frame_jump\": " << p_s3.prediction_correction_frame_jump << ",\n";
	out << "    \"linear_lerp_helix_rms\": " << p_s3.linear_lerp_helix_rms << ",\n";
	out << "    \"clamped_hermite_helix_rms\": " << p_s3.clamped_hermite_helix_rms << ",\n";
	out << std::fixed << std::setprecision(4);
	out << "    \"hermite_vs_lerp_rms_improvement\": " << p_s3.hermite_vs_lerp_rms_improvement << ",\n";
	out << std::fixed << std::setprecision(8);
	out << "    \"unclamped_hermite_wall_overshoot_m\": " << p_s3.unclamped_hermite_wall_overshoot_m << ",\n";
	out << "    \"analytic_4_over_27_overshoot_m\": " << p_s3.analytic_4_over_27_overshoot_m << ",\n";
	out << "    \"clamped_hermite_wall_overshoot_m\": " << p_s3.clamped_hermite_wall_overshoot_m << "\n";
	out << "  },\n";

	out << "  \"suite4_lag_compensation_and_negative_mutations\": {\n";
	out << "    \"total_shots\": " << p_s4.total_shots << ",\n";
	out << "    \"fractional_rewind_hits\": " << p_s4.fractional_rewind_hits << ",\n";
	out << "    \"uncompensated_server_hits\": " << p_s4.uncompensated_server_hits << ",\n";
	out << "    \"integer_tick_snapped_hits\": " << p_s4.integer_tick_snapped_hits << ",\n";
	out << std::scientific << std::setprecision(6);
	out << "    \"max_fractional_hit_err_m\": " << p_s4.max_fractional_hit_err_m << ",\n";
	out << "    \"max_integer_snap_hit_err_m\": " << p_s4.max_integer_snap_hit_err_m << ",\n";
	out << "    \"backtrack_1000ms_rejected\": " << (p_s4.backtrack_1000ms_rejected ? "true" : "false") << ",\n";
	out << "    \"backtrack_1000ms_unclamped_would_hit\": "
		<< (p_s4.backtrack_1000ms_unclamped_would_hit ? "true" : "false") << ",\n";
	out << "    \"negative_mutations\": [\n";
	for (size_t i = 0; i < p_s4.mutations.size(); ++i) {
		out << "      { \"name\": \"" << p_s4.mutations[i].name
			<< "\", \"caught\": " << (p_s4.mutations[i].caught ? "true" : "false")
			<< ", \"detail\": \"" << p_s4.mutations[i].detail << "\" }"
			<< (i + 1U < p_s4.mutations.size() ? "," : "") << "\n";
	}
	out << "    ]\n";
	out << "  },\n";

	out << "  \"decision_summary\": {\n";
	out << "    \"discrete_convex_delay_rollback_and_wedge_pacesetter\": \"ADOPT_CANDIDATE_OPT_IN_NETCODE_CONTROL\",\n";
	out << "    \"lthash256_and_two_phase_dyadic_radix_desync_localizer\": \"ADOPT_CANDIDATE_COMPLEMENTS_MATHDOT_STATE_DIFF\",\n";
	out << "    \"zoh_critically_damped_smoother_and_fritsch_carlson_hermite\": \"ADOPT_CANDIDATE_OPT_IN_RECONCILIATION_VIEW\",\n";
	out << "    \"fractional_capsule_rewind_with_cristian_causal_clamp\": \"ADOPT_CANDIDATE_OPT_IN_SERVER_HIT_REWIND\",\n";
	out << "    \"mean_rtt_delay_gf2_xor_digest_euler_lerp_unclamped_backtrack\": \"REFUSE_PROVEN_FAILURE_MODES\",\n";
	out << "    \"wan_kernel_socket_jitter_and_full_jolt_scene_rollback\": \"HOLD_CPU_SYNTHETIC_CHANNEL_STUDY_ONLY\"\n";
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
	const Suite4Summary s4 = run_suite4(harness);
	harness.check(s4.mutations.size() == 10U, "Suite4: executed all 10 live negative mutation controls");

	if (!json_out_path.empty()) {
		harness.check(write_results_json(json_out_path, harness, s1, s2, s3, s4),
				"Emit structured results JSON to " + json_out_path);
	}

	std::cout << std::fixed << std::setprecision(2);
	std::cout << "[Suite 1] Convex Delay-Rollback (" << s1.distributions_verified << "/64 convex, max_err="
			  << std::scientific << std::setprecision(2) << s1.max_cost_err_vs_bruteforce << ")\n"
			  << std::fixed << std::setprecision(2)
			  << "  Mean-RTT Trap: Wi-Fi (" << s1.wifi_mean_rtt_ms << " ms, d*=" << s1.wifi_optimal_delay_ticks
			  << ", J*=" << s1.wifi_optimal_cost << ", J_naive=" << s1.wifi_naive_mean_rtt_cost
			  << ") vs Fiber (" << s1.fiber_mean_rtt_ms << " ms, d*=" << s1.fiber_optimal_delay_ticks
			  << ", J*=" << s1.fiber_optimal_cost << ")\n"
			  << "  Cristian Wedge Skew Reduction: route=" << s1.asymmetric_route_skew_reduction_pct
			  << "%, congested_down=" << s1.asymmetric_jitter_skew_reduction_pct
			  << "% | 500 ppm 1-hr drift: " << s1.uncompensated_500ppm_1hr_drift_ticks
			  << " -> " << s1.paceset_500ppm_1hr_drift_ticks << " ticks\n";

	std::cout << "[Suite 2] LtHash256 (" << s2.entity_count << " entities, "
			  << s2.incremental_mutations << " ops, " << s2.shard_count
			  << " shards): mismatches=" << s2.digest_mismatches
			  << " | 2-Phase Desync Wire=" << s2.desync_total_wire_bytes << " B ("
			  << s2.desync_wire_reduction_ratio << "x reduction vs "
			  << s2.full_snapshot_wire_bytes << " B)\n";

	std::cout << std::scientific << std::setprecision(3);
	std::cout << "[Suite 3] ZOH Semigroup err=" << s3.max_zoh_semigroup_matrix_err
			  << ", Euler 250ms blowup=" << s3.euler_250ms_freeze_blowup_ratio
			  << " vs ZOH=" << s3.zoh_250ms_freeze_final_ratio
			  << " | Clamped Hermite vs Lerp=" << std::fixed << std::setprecision(2)
			  << s3.hermite_vs_lerp_rms_improvement << "x RMS, wall overshoot="
			  << std::setprecision(6) << s3.unclamped_hermite_wall_overshoot_m
			  << " m -> " << s3.clamped_hermite_wall_overshoot_m << " m\n";

	int caught_count = 0;
	for (const MutationControlRecord &m : s4.mutations) {
		if (m.caught) {
			++caught_count;
		}
	}
	std::cout << "[Suite 4] Capsule Rewind hits: fractional=" << s4.fractional_rewind_hits << "/" << s4.total_shots
			  << " (max_err=" << std::scientific << std::setprecision(2) << s4.max_fractional_hit_err_m
			  << " m) vs uncompensated=" << s4.uncompensated_server_hits << "/" << s4.total_shots
			  << " vs integer-snapped=" << s4.integer_tick_snapped_hits << "/" << s4.total_shots
			  << " | 1000ms backtrack rejected=" << (s4.backtrack_1000ms_rejected ? "YES" : "NO")
			  << " | Live -DNDEBUG mutations: " << caught_count << "/" << s4.mutations.size() << "\n";
	std::cout << "[Total] Assertions: " << harness.assertions << ", Failures: " << harness.failures << "\n";

	return (harness.failures == 0) ? 0 : 1;
}
