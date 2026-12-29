/**************************************************************************/
/*  mathdot_sprt_audit.h                                                  */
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
#include <cmath>
#include <cstdint>
#include <vector>

// Exact 2D dynamic-programming operating-characteristic verifier for truncated
// Wald Sequential Probability Ratio Tests (SPRT), plus seed-free deterministic
// constrained pairwise covering arrays (AETG with exact multi-setting CSP
// backtracking) and pair/triple coverage auditing.
namespace MathdotSprtAudit {

constexpr int MAX_SPRT_TRIALS = 4096;
constexpr int MAX_FIXED_TRIALS = 8192;
constexpr int MAX_PAIRWISE_SETTINGS = 64;
constexpr int MAX_PAIRWISE_TOTAL = 512;
constexpr int MAX_TRIPLE_TOTAL = 128;

struct EarlyJudgeAudit {
	double accept_fine = 0.0;
	double accept_bad = 0.0;
	double undecided = 0.0;
	double expected_trials = 0.0;
	double lower_bound = 0.0;
	double upper_bound = 0.0;
	int fixed_trials = -1;
};

inline bool valid_sprt_inputs(double p_fine_rate, double p_bad_rate, double p_alpha, double p_beta, int p_max_trials, double p_true_rate) {
	if (!std::isfinite(p_fine_rate) || !std::isfinite(p_bad_rate) || !std::isfinite(p_alpha) || !std::isfinite(p_beta) || !std::isfinite(p_true_rate)) {
		return false;
	}
	if (!(p_fine_rate > 0.0 && p_fine_rate < 1.0) || !(p_bad_rate > 0.0 && p_bad_rate < 1.0) || p_fine_rate == p_bad_rate) {
		return false;
	}
	if (!(p_alpha > 0.0 && p_alpha < 0.5) || !(p_beta > 0.0 && p_beta < 0.5)) {
		return false;
	}
	if (p_max_trials < 1 || p_max_trials > MAX_SPRT_TRIALS) {
		return false;
	}
	if (!(p_true_rate >= 0.0 && p_true_rate <= 1.0)) {
		return false;
	}
	return true;
}

// Exact minimum single-stage Binomial sample size N in [1, MAX_FIXED_TRIALS]
// achieving Type-I error <= alpha at fine_rate and Type-II error <= beta at
// bad_rate, or -1 if > MAX_FIXED_TRIALS. Uses monotone critical-threshold
// tracking and direct small-tail ratio summation from log-factorials so neither
// underflow nor discrete power sawtoothing can miss the true minimum N.
inline int compute_fixed_trials(double p_fine_rate, double p_bad_rate, double p_alpha, double p_beta) {
	const double p0 = (p_bad_rate > p_fine_rate) ? p_fine_rate : (1.0 - p_fine_rate);
	const double p1 = (p_bad_rate > p_fine_rate) ? p_bad_rate : (1.0 - p_bad_rate);
	std::vector<double> log_fact(MAX_FIXED_TRIALS + 1, 0.0);
	for (int i = 1; i <= MAX_FIXED_TRIALS; ++i) {
		log_fact[i] = log_fact[i - 1] + std::log(static_cast<double>(i));
	}
	const double log_p0 = std::log(p0);
	const double log_q0 = std::log(1.0 - p0);
	const double log_p1 = std::log(p1);
	const double log_q1 = std::log(1.0 - p1);
	const double ratio0 = p0 / (1.0 - p0);
	const double inv_ratio1 = (1.0 - p1) / p1;

	auto upper_tail_p0 = [&](int p_n, int p_k) -> double {
		if (p_k <= 0) {
			return 1.0;
		}
		if (p_k > p_n) {
			return 0.0;
		}
		const double log_pmf = log_fact[p_n] - log_fact[p_k] - log_fact[p_n - p_k] + static_cast<double>(p_k) * log_p0 + static_cast<double>(p_n - p_k) * log_q0;
		double term = std::exp(log_pmf);
		if (term == 0.0) {
			return 0.0;
		}
		double sum = term;
		for (int j = p_k; j < p_n; ++j) {
			term *= (static_cast<double>(p_n - j) / static_cast<double>(j + 1)) * ratio0;
			sum += term;
			if (term <= sum * 1e-16) {
				break;
			}
		}
		return sum;
	};

	auto lower_tail_p1 = [&](int p_n, int p_k) -> double {
		if (p_k <= 0) {
			return 0.0;
		}
		if (p_k > p_n) {
			return 1.0;
		}
		const int last = p_k - 1;
		const double log_pmf = log_fact[p_n] - log_fact[last] - log_fact[p_n - last] + static_cast<double>(last) * log_p1 + static_cast<double>(p_n - last) * log_q1;
		double term = std::exp(log_pmf);
		if (term == 0.0) {
			return 0.0;
		}
		double sum = term;
		for (int j = last; j > 0; --j) {
			term *= (static_cast<double>(j) / static_cast<double>(p_n - j + 1)) * inv_ratio1;
			sum += term;
			if (term <= sum * 1e-16) {
				break;
			}
		}
		return sum;
	};

	int k = 1;
	for (int n = 1; n <= MAX_FIXED_TRIALS; ++n) {
		const int min_k = static_cast<int>(std::floor(static_cast<double>(n) * p0)) + 1;
		if (k < min_k) {
			k = min_k;
		}
		while (k <= n && upper_tail_p0(n, k) > p_alpha) {
			++k;
		}
		while (k > min_k && k <= n && upper_tail_p0(n, k - 1) <= p_alpha) {
			--k;
		}
		const int max_k = static_cast<int>(std::ceil(static_cast<double>(n) * p1));
		if (k <= n && k <= max_k && lower_tail_p1(n, k) <= p_beta) {
			return n;
		}
	}
	return -1;
}

inline bool audit_early_judge(double p_fine_rate, double p_bad_rate, double p_alpha, double p_beta, int p_max_trials, double p_true_rate, EarlyJudgeAudit &r_audit) {
	if (!valid_sprt_inputs(p_fine_rate, p_bad_rate, p_alpha, p_beta, p_max_trials, p_true_rate)) {
		return false;
	}
	const double step_win = std::log(p_bad_rate / p_fine_rate);
	const double step_loss = std::log((1.0 - p_bad_rate) / (1.0 - p_fine_rate));
	const double upper_bound = std::log((1.0 - p_beta) / p_alpha);
	const double lower_bound = std::log(p_beta / (1.0 - p_alpha));

	std::vector<double> prob(static_cast<size_t>(p_max_trials + 1), 0.0);
	std::vector<double> next_prob(static_cast<size_t>(p_max_trials + 1), 0.0);
	prob[0] = 1.0;

	double accept_fine = 0.0;
	double accept_bad = 0.0;
	double expected_trials = 0.0;

	for (int t = 1; t <= p_max_trials; ++t) {
		std::fill_n(next_prob.begin(), static_cast<size_t>(t + 1), 0.0);
		for (int w = 0; w < t; ++w) {
			const double mass = prob[static_cast<size_t>(w)];
			if (mass == 0.0) {
				continue;
			}
			next_prob[static_cast<size_t>(w + 1)] += mass * p_true_rate;
			next_prob[static_cast<size_t>(w)] += mass * (1.0 - p_true_rate);
		}
		for (int w = 0; w <= t; ++w) {
			const double mass = next_prob[static_cast<size_t>(w)];
			if (mass == 0.0) {
				prob[static_cast<size_t>(w)] = 0.0;
				continue;
			}
			const double score = static_cast<double>(w) * step_win + static_cast<double>(t - w) * step_loss;
			if (score >= upper_bound) {
				accept_bad += mass;
				expected_trials += static_cast<double>(t) * mass;
				prob[static_cast<size_t>(w)] = 0.0;
			} else if (score <= lower_bound) {
				accept_fine += mass;
				expected_trials += static_cast<double>(t) * mass;
				prob[static_cast<size_t>(w)] = 0.0;
			} else {
				prob[static_cast<size_t>(w)] = mass;
			}
		}
	}

	double undecided = 0.0;
	for (int w = 0; w <= p_max_trials; ++w) {
		undecided += prob[static_cast<size_t>(w)];
	}
	expected_trials += static_cast<double>(p_max_trials) * undecided;

	r_audit.accept_fine = accept_fine;
	r_audit.accept_bad = accept_bad;
	r_audit.undecided = undecided;
	r_audit.expected_trials = expected_trials;
	r_audit.lower_bound = lower_bound;
	r_audit.upper_bound = upper_bound;
	r_audit.fixed_trials = compute_fixed_trials(p_fine_rate, p_bad_rate, p_alpha, p_beta);
	return true;
}

// 512-bit domain mask over flattened setting-choice values (total <= 512).
struct Mask512 {
	std::array<uint64_t, 8> w = { { 0, 0, 0, 0, 0, 0, 0, 0 } };

	void set_bit(int p_idx) {
		w[static_cast<size_t>(p_idx >> 6)] |= (uint64_t(1) << (p_idx & 63));
	}

	void clear_bit(int p_idx) {
		w[static_cast<size_t>(p_idx >> 6)] &= ~(uint64_t(1) << (p_idx & 63));
	}

	bool test_bit(int p_idx) const {
		return ((w[static_cast<size_t>(p_idx >> 6)] >> (p_idx & 63)) & uint64_t(1)) != 0;
	}

	void intersect_with(const Mask512 &p_other, int p_words) {
		for (int i = 0; i < p_words; ++i) {
			w[static_cast<size_t>(i)] &= p_other.w[static_cast<size_t>(i)];
		}
	}
};

inline int popcount64(uint64_t p_val) {
#if defined(__GNUC__) || defined(__clang__)
	return p_val == 0 ? 0 : __builtin_popcountll(p_val);
#else
	p_val = p_val - ((p_val >> 1) & 0x5555555555555555ULL);
	p_val = (p_val & 0x3333333333333333ULL) + ((p_val >> 2) & 0x3333333333333333ULL);
	return static_cast<int>((((p_val + (p_val >> 4)) & 0x0F0F0F0F0F0F0F0FULL) * 0x0101010101010101ULL) >> 56);
#endif
}

inline int ctz64(uint64_t p_val) {
#if defined(__GNUC__) || defined(__clang__)
	return __builtin_ctzll(p_val);
#else
	int idx = 0;
	while ((p_val & 1ULL) == 0ULL) {
		p_val >>= 1;
		++idx;
	}
	return idx;
#endif
}

struct PairwiseSchema {
	int settings = 0;
	int total = 0;
	int words = 0;
	bool has_constraints = false;
	std::vector<int> choices;
	std::vector<int> offsets;
	std::vector<int> setting_of;
	std::vector<uint8_t> unary_forbidden;
	std::vector<uint8_t> explicit_pair_forbidden;
	std::vector<Mask512> setting_mask;
	std::vector<Mask512> compat;
	Mask512 base_dom;
	bool globally_satisfiable = true;
};

inline bool parse_pairwise_schema(const int32_t *p_choices, int p_setting_count, const int32_t *p_impossible, int p_impossible_count, PairwiseSchema &r_schema) {
	if (p_choices == nullptr || p_setting_count < 1 || p_setting_count > MAX_PAIRWISE_SETTINGS) {
		return false;
	}
	if (p_impossible_count < 0 || (p_impossible_count % 4) != 0 || (p_impossible_count > 0 && p_impossible == nullptr)) {
		return false;
	}
	r_schema = PairwiseSchema();
	r_schema.settings = p_setting_count;
	r_schema.choices.resize(static_cast<size_t>(p_setting_count));
	r_schema.offsets.resize(static_cast<size_t>(p_setting_count));

	int total = 0;
	for (int s = 0; s < p_setting_count; ++s) {
		const int c = p_choices[s];
		if (c < 1 || c > MAX_PAIRWISE_TOTAL || total + c > MAX_PAIRWISE_TOTAL) {
			return false;
		}
		r_schema.choices[static_cast<size_t>(s)] = c;
		r_schema.offsets[static_cast<size_t>(s)] = total;
		total += c;
	}
	r_schema.total = total;
	r_schema.words = (total + 63) / 64;
	r_schema.setting_of.resize(static_cast<size_t>(total));
	for (int s = 0; s < p_setting_count; ++s) {
		for (int c = 0; c < r_schema.choices[static_cast<size_t>(s)]; ++c) {
			r_schema.setting_of[static_cast<size_t>(r_schema.offsets[static_cast<size_t>(s)] + c)] = s;
		}
	}
	r_schema.unary_forbidden.assign(static_cast<size_t>(total), 0);
	r_schema.explicit_pair_forbidden.assign(static_cast<size_t>(total * total), 0);

	for (int i = 0; i < p_impossible_count; i += 4) {
		const int s1 = p_impossible[i];
		const int c1 = p_impossible[i + 1];
		const int s2 = p_impossible[i + 2];
		const int c2 = p_impossible[i + 3];
		if (s1 < 0 || s1 >= p_setting_count || s2 < 0 || s2 >= p_setting_count) {
			return false;
		}
		if (c1 < 0 || c1 >= r_schema.choices[static_cast<size_t>(s1)] || c2 < 0 || c2 >= r_schema.choices[static_cast<size_t>(s2)]) {
			return false;
		}
		if (s1 == s2) {
			if (c1 != c2) {
				// Reject same-setting distinct-choice nonsense cleanly.
				return false;
			}
			r_schema.unary_forbidden[static_cast<size_t>(r_schema.offsets[static_cast<size_t>(s1)] + c1)] = 1;
			r_schema.has_constraints = true;
		} else {
			const int u = r_schema.offsets[static_cast<size_t>(s1)] + c1;
			const int v = r_schema.offsets[static_cast<size_t>(s2)] + c2;
			r_schema.explicit_pair_forbidden[static_cast<size_t>(u * total + v)] = 1;
			r_schema.explicit_pair_forbidden[static_cast<size_t>(v * total + u)] = 1;
			r_schema.has_constraints = true;
		}
	}

	r_schema.setting_mask.assign(static_cast<size_t>(p_setting_count), Mask512());
	for (int s = 0; s < p_setting_count; ++s) {
		const int base = r_schema.offsets[static_cast<size_t>(s)];
		bool any_valid = false;
		for (int c = 0; c < r_schema.choices[static_cast<size_t>(s)]; ++c) {
			const int u = base + c;
			if (!r_schema.unary_forbidden[static_cast<size_t>(u)]) {
				r_schema.setting_mask[static_cast<size_t>(s)].set_bit(u);
				r_schema.base_dom.set_bit(u);
				any_valid = true;
			}
		}
		if (!any_valid) {
			r_schema.globally_satisfiable = false;
		}
	}

	r_schema.compat.assign(static_cast<size_t>(total), Mask512());
	for (int u = 0; u < total; ++u) {
		if (r_schema.unary_forbidden[static_cast<size_t>(u)]) {
			continue;
		}
		const int su = r_schema.setting_of[static_cast<size_t>(u)];
		for (int v = 0; v < total; ++v) {
			if (r_schema.unary_forbidden[static_cast<size_t>(v)]) {
				continue;
			}
			const int sv = r_schema.setting_of[static_cast<size_t>(v)];
			if (su == sv) {
				if (u == v) {
					r_schema.compat[static_cast<size_t>(u)].set_bit(v);
				}
			} else if (!r_schema.explicit_pair_forbidden[static_cast<size_t>(u * total + v)]) {
				r_schema.compat[static_cast<size_t>(u)].set_bit(v);
			}
		}
	}
	return true;
}

inline int setting_domain_count(const PairwiseSchema &p_schema, const Mask512 &p_dom, int p_setting, int &r_first_value) {
	const Mask512 &sm = p_schema.setting_mask[static_cast<size_t>(p_setting)];
	int count = 0;
	r_first_value = -1;
	for (int i = 0; i < p_schema.words; ++i) {
		const uint64_t bits = p_dom.w[static_cast<size_t>(i)] & sm.w[static_cast<size_t>(i)];
		if (bits != 0) {
			if (r_first_value < 0) {
				r_first_value = (i << 6) + ctz64(bits);
			}
			count += popcount64(bits);
		}
	}
	return count;
}

inline bool setting_has_support(const PairwiseSchema &p_schema, const Mask512 &p_dom, const Mask512 &p_compat_u, int p_other_setting) {
	const Mask512 &sm = p_schema.setting_mask[static_cast<size_t>(p_other_setting)];
	for (int i = 0; i < p_schema.words; ++i) {
		if ((p_dom.w[static_cast<size_t>(i)] & p_compat_u.w[static_cast<size_t>(i)] & sm.w[static_cast<size_t>(i)]) != 0) {
			return true;
		}
	}
	return false;
}

// Maintaining Arc Consistency (MAC / AC-3) propagation over 512-bit domains.
inline bool propagate_ac3(const PairwiseSchema &p_schema, Mask512 &r_dom) {
	bool changed = true;
	while (changed) {
		changed = false;
		for (int s = 0; s < p_schema.settings; ++s) {
			int first_u = -1;
			const int count = setting_domain_count(p_schema, r_dom, s, first_u);
			if (count == 0) {
				return false;
			}
			if (count == 1) {
				const Mask512 &cu = p_schema.compat[static_cast<size_t>(first_u)];
				for (int i = 0; i < p_schema.words; ++i) {
					const uint64_t next = r_dom.w[static_cast<size_t>(i)] & cu.w[static_cast<size_t>(i)];
					if (next != r_dom.w[static_cast<size_t>(i)]) {
						r_dom.w[static_cast<size_t>(i)] = next;
						changed = true;
					}
				}
				continue;
			}
			const int base = p_schema.offsets[static_cast<size_t>(s)];
			const int lim = base + p_schema.choices[static_cast<size_t>(s)];
			for (int u = base; u < lim; ++u) {
				if (!r_dom.test_bit(u)) {
					continue;
				}
				const Mask512 &cu = p_schema.compat[static_cast<size_t>(u)];
				bool supported = true;
				for (int t = 0; t < p_schema.settings; ++t) {
					if (t != s && !setting_has_support(p_schema, r_dom, cu, t)) {
						supported = false;
						break;
					}
				}
				if (!supported) {
					r_dom.clear_bit(u);
					changed = true;
					int dummy = -1;
					if (setting_domain_count(p_schema, r_dom, s, dummy) == 0) {
						return false;
					}
				}
			}
		}
	}
	return true;
}

enum PairState : uint8_t {
	PAIR_IMPOSSIBLE = 0,
	PAIR_OPEN = 1,
	PAIR_COVERED = 2,
};

// Exact multi-setting CSP backtracking with MAC + MRV variable ordering.
// When p_pair_state != nullptr, orders domain values by open-pair coverage gain
// (with canonical ascending choice tie-break) so backtracking dead-end recovery
// produces a high-coverage valid row.
inline bool solve_csp(const PairwiseSchema &p_schema, Mask512 p_dom, const uint8_t *p_pair_state, const int *p_open_deg, std::vector<int> &r_global_row) {
	if (!propagate_ac3(p_schema, p_dom)) {
		return false;
	}
	int mrv_setting = -1;
	int mrv_count = MAX_PAIRWISE_TOTAL + 1;
	std::array<int, MAX_PAIRWISE_SETTINGS> fixed_vals;
	int fixed_count = 0;

	for (int s = 0; s < p_schema.settings; ++s) {
		int first_u = -1;
		const int cnt = setting_domain_count(p_schema, p_dom, s, first_u);
		if (cnt == 0) {
			return false;
		}
		if (cnt == 1) {
			fixed_vals[static_cast<size_t>(fixed_count++)] = first_u;
		} else if (cnt < mrv_count) {
			mrv_count = cnt;
			mrv_setting = s;
		}
	}

	if (mrv_setting < 0) {
		r_global_row.resize(static_cast<size_t>(p_schema.settings));
		for (int s = 0; s < p_schema.settings; ++s) {
			int first_u = -1;
			setting_domain_count(p_schema, p_dom, s, first_u);
			r_global_row[static_cast<size_t>(s)] = first_u;
		}
		return true;
	}

	struct CandidateVal {
		int u = 0;
		int fresh = 0;
		int deg = 0;
	};
	std::vector<CandidateVal> cands;
	cands.reserve(static_cast<size_t>(mrv_count));
	const int base = p_schema.offsets[static_cast<size_t>(mrv_setting)];
	const int lim = base + p_schema.choices[static_cast<size_t>(mrv_setting)];
	for (int u = base; u < lim; ++u) {
		if (!p_dom.test_bit(u)) {
			continue;
		}
		int fresh = 0;
		int deg = 0;
		if (p_pair_state != nullptr) {
			for (int i = 0; i < fixed_count; ++i) {
				fresh += (p_pair_state[u * p_schema.total + fixed_vals[static_cast<size_t>(i)]] == PAIR_OPEN) ? 1 : 0;
			}
			if (p_open_deg != nullptr) {
				deg = p_open_deg[u];
			}
		}
		cands.push_back({ u, fresh, deg });
	}

	if (p_pair_state != nullptr) {
		std::sort(cands.begin(), cands.end(), [](const CandidateVal &p_a, const CandidateVal &p_b) {
			if (p_a.fresh != p_b.fresh) {
				return p_a.fresh > p_b.fresh;
			}
			if (p_a.deg != p_b.deg) {
				return p_a.deg > p_b.deg;
			}
			return p_a.u < p_b.u;
		});
	}

	for (const CandidateVal &cand : cands) {
		Mask512 next_dom = p_dom;
		next_dom.intersect_with(p_schema.compat[static_cast<size_t>(cand.u)], p_schema.words);
		if (solve_csp(p_schema, next_dom, p_pair_state, p_open_deg, r_global_row)) {
			return true;
		}
	}
	return false;
}

// Pre-filters all 2-way pairs for global CSP feasibility (caching witness rows
// so each CSP solution certifies all C(settings, 2) of its pairs at once).
inline int build_feasible_pair_table(PairwiseSchema &r_schema, std::vector<uint8_t> &r_pair_state) {
	const int total = r_schema.total;
	r_pair_state.assign(static_cast<size_t>(total * total), PAIR_IMPOSSIBLE);
	if (r_schema.settings < 2 || !r_schema.globally_satisfiable) {
		return 0;
	}
	if (!r_schema.has_constraints) {
		int feasible = 0;
		for (int a = 0; a < r_schema.settings; ++a) {
			for (int b = a + 1; b < r_schema.settings; ++b) {
				for (int ca = 0; ca < r_schema.choices[static_cast<size_t>(a)]; ++ca) {
					const int u = r_schema.offsets[static_cast<size_t>(a)] + ca;
					for (int cb = 0; cb < r_schema.choices[static_cast<size_t>(b)]; ++cb) {
						const int v = r_schema.offsets[static_cast<size_t>(b)] + cb;
						r_pair_state[static_cast<size_t>(u * total + v)] = PAIR_OPEN;
						r_pair_state[static_cast<size_t>(v * total + u)] = PAIR_OPEN;
						++feasible;
					}
				}
			}
		}
		return feasible;
	}

	if (!propagate_ac3(r_schema, r_schema.base_dom)) {
		r_schema.globally_satisfiable = false;
		return 0;
	}
	std::vector<int> witness;
	if (!solve_csp(r_schema, r_schema.base_dom, nullptr, nullptr, witness)) {
		r_schema.globally_satisfiable = false;
		return 0;
	}

	int feasible = 0;
	auto record_witness = [&](const std::vector<int> &p_row) {
		for (int a = 0; a < r_schema.settings; ++a) {
			const int u = p_row[static_cast<size_t>(a)];
			for (int b = a + 1; b < r_schema.settings; ++b) {
				const int v = p_row[static_cast<size_t>(b)];
				if (r_pair_state[static_cast<size_t>(u * total + v)] == PAIR_IMPOSSIBLE) {
					r_pair_state[static_cast<size_t>(u * total + v)] = PAIR_OPEN;
					r_pair_state[static_cast<size_t>(v * total + u)] = PAIR_OPEN;
					++feasible;
				}
			}
		}
	};
	record_witness(witness);

	for (int a = 0; a < r_schema.settings; ++a) {
		for (int b = a + 1; b < r_schema.settings; ++b) {
			for (int ca = 0; ca < r_schema.choices[static_cast<size_t>(a)]; ++ca) {
				const int u = r_schema.offsets[static_cast<size_t>(a)] + ca;
				if (!r_schema.base_dom.test_bit(u)) {
					continue;
				}
				for (int cb = 0; cb < r_schema.choices[static_cast<size_t>(b)]; ++cb) {
					const int v = r_schema.offsets[static_cast<size_t>(b)] + cb;
					if (!r_schema.base_dom.test_bit(v) || !r_schema.compat[static_cast<size_t>(u)].test_bit(v)) {
						continue;
					}
					if (r_pair_state[static_cast<size_t>(u * total + v)] == PAIR_OPEN) {
						continue;
					}
					Mask512 dom = r_schema.base_dom;
					dom.intersect_with(r_schema.compat[static_cast<size_t>(u)], r_schema.words);
					dom.intersect_with(r_schema.compat[static_cast<size_t>(v)], r_schema.words);
					if (solve_csp(r_schema, dom, nullptr, nullptr, witness)) {
						record_witness(witness);
					}
				}
			}
		}
	}
	return feasible;
}

// Seed-free deterministic AETG pairwise covering array with canonical
// lexicographic tie-breaking and exact CSP backtracking dead-end recovery.
inline bool cover_pairs_deterministic(const int32_t *p_choices, int p_setting_count, const int32_t *p_impossible, int p_impossible_count, std::vector<std::vector<int32_t>> &r_runs) {
	r_runs.clear();
	PairwiseSchema schema;
	if (!parse_pairwise_schema(p_choices, p_setting_count, p_impossible, p_impossible_count, schema)) {
		return false;
	}
	if (!schema.globally_satisfiable) {
		return true;
	}
	if (schema.settings == 1) {
		for (int c = 0; c < schema.choices[0]; ++c) {
			if (!schema.unary_forbidden[static_cast<size_t>(c)]) {
				r_runs.push_back({ static_cast<int32_t>(c) });
			}
		}
		return true;
	}

	std::vector<uint8_t> pair_state;
	int open_pairs = build_feasible_pair_table(schema, pair_state);
	if (!schema.globally_satisfiable || open_pairs == 0) {
		return true;
	}

	const int settings = schema.settings;
	const int total = schema.total;
	std::vector<int> open_deg(static_cast<size_t>(total), 0);
	std::vector<int> setting_deg(static_cast<size_t>(settings), 0);
	std::vector<int> sorted_settings(static_cast<size_t>(settings), 0);
	std::vector<int> order(static_cast<size_t>(settings), 0);
	std::vector<int> run(static_cast<size_t>(settings), -1);

	struct SeedPair {
		int u = 0;
		int v = 0;
		int score = 0;
	};

	static constexpr int NUM_CANDIDATES = 32;
	static constexpr int MAX_SEEDS = 8;
	static constexpr int STRIDES[4] = { 1, 3, 5, 7 };

	while (open_pairs > 0) {
		std::fill(open_deg.begin(), open_deg.end(), 0);
		std::fill(setting_deg.begin(), setting_deg.end(), 0);
		for (int u = 0; u < total; ++u) {
			int deg = 0;
			const size_t row_off = static_cast<size_t>(u * total);
			for (int v = 0; v < total; ++v) {
				deg += (pair_state[row_off + static_cast<size_t>(v)] == PAIR_OPEN) ? 1 : 0;
			}
			open_deg[static_cast<size_t>(u)] = deg;
			setting_deg[static_cast<size_t>(schema.setting_of[static_cast<size_t>(u)])] += deg;
		}

		for (int s = 0; s < settings; ++s) {
			sorted_settings[static_cast<size_t>(s)] = s;
		}
		std::sort(sorted_settings.begin(), sorted_settings.end(), [&](int p_a, int p_b) {
			if (setting_deg[static_cast<size_t>(p_a)] != setting_deg[static_cast<size_t>(p_b)]) {
				return setting_deg[static_cast<size_t>(p_a)] > setting_deg[static_cast<size_t>(p_b)];
			}
			return p_a < p_b;
		});

		std::vector<SeedPair> top_seeds;
		top_seeds.reserve(MAX_SEEDS + 1);
		for (int u = 0; u < total; ++u) {
			if (open_deg[static_cast<size_t>(u)] == 0) {
				continue;
			}
			const int su = schema.setting_of[static_cast<size_t>(u)];
			for (int v = u + 1; v < total; ++v) {
				if (schema.setting_of[static_cast<size_t>(v)] == su) {
					continue;
				}
				if (pair_state[static_cast<size_t>(u * total + v)] != PAIR_OPEN) {
					continue;
				}
				const SeedPair sp = { u, v, open_deg[static_cast<size_t>(u)] + open_deg[static_cast<size_t>(v)] };
				auto pos = std::lower_bound(top_seeds.begin(), top_seeds.end(), sp, [](const SeedPair &p_a, const SeedPair &p_b) {
					if (p_a.score != p_b.score) {
						return p_a.score > p_b.score;
					}
					return p_a.u != p_b.u ? p_a.u < p_b.u : p_a.v < p_b.v;
				});
				if (pos != top_seeds.end() || top_seeds.size() < MAX_SEEDS) {
					top_seeds.insert(pos, sp);
					if (top_seeds.size() > MAX_SEEDS) {
						top_seeds.pop_back();
					}
				}
			}
		}

		std::vector<int> best_global_row;
		int best_covered = -1;

		const int seed_count = static_cast<int>(top_seeds.size());
		for (int cand = 0; cand < NUM_CANDIDATES; ++cand) {
			const SeedPair &seed = top_seeds[static_cast<size_t>(cand % seed_count)];
			const int variant = cand / seed_count;
			int stride = STRIDES[variant & 3];
			// Find a coprime step with settings so every setting is visited once.
			auto gcd_int = [](int p_x, int p_y) {
				while (p_y != 0) {
					const int t = p_x % p_y;
					p_x = p_y;
					p_y = t;
				}
				return p_x;
			};
			while (gcd_int(stride, settings) != 1) {
				++stride;
			}
			const int start_idx = (cand * 3 + variant) % settings;
			for (int i = 0; i < settings; ++i) {
				order[static_cast<size_t>(i)] = sorted_settings[static_cast<size_t>((start_idx + i * stride) % settings)];
			}

			std::fill(run.begin(), run.end(), -1);
			const int su = schema.setting_of[static_cast<size_t>(seed.u)];
			const int sv = schema.setting_of[static_cast<size_t>(seed.v)];
			run[static_cast<size_t>(su)] = seed.u;
			run[static_cast<size_t>(sv)] = seed.v;

			bool greedy_ok = true;
			for (int idx = 0; idx < settings; ++idx) {
				const int s = order[static_cast<size_t>(idx)];
				if (run[static_cast<size_t>(s)] >= 0) {
					continue;
				}
				int best_place = -1;
				int best_fresh = -1;
				int best_rem_deg = -1;
				const int base = schema.offsets[static_cast<size_t>(s)];
				const int count = schema.choices[static_cast<size_t>(s)];
				for (int c = 0; c < count; ++c) {
					const int place = base + c;
					if (!schema.base_dom.test_bit(place)) {
						continue;
					}
					int fresh = 0;
					bool compatible = true;
					for (int other_s = 0; other_s < settings; ++other_s) {
						const int other_place = run[static_cast<size_t>(other_s)];
						if (other_place < 0) {
							continue;
						}
						const uint8_t st = pair_state[static_cast<size_t>(place * total + other_place)];
						if (st == PAIR_IMPOSSIBLE) {
							compatible = false;
							break;
						}
						fresh += (st == PAIR_OPEN) ? 1 : 0;
					}
					if (!compatible) {
						continue;
					}
					const int rem_deg = open_deg[static_cast<size_t>(place)];
					if (fresh > best_fresh || (fresh == best_fresh && rem_deg > best_rem_deg)) {
						best_fresh = fresh;
						best_rem_deg = rem_deg;
						best_place = place;
					}
				}
				if (best_place < 0) {
					greedy_ok = false;
					break;
				}
				run[static_cast<size_t>(s)] = best_place;
			}

			if (!greedy_ok) {
				// Greedy hit a multi-setting CSP dead end; recover a valid full
				// row covering the feasible seed pair via exact CSP backtracking.
				Mask512 seed_dom = schema.base_dom;
				seed_dom.intersect_with(schema.compat[static_cast<size_t>(seed.u)], schema.words);
				seed_dom.intersect_with(schema.compat[static_cast<size_t>(seed.v)], schema.words);
				if (!solve_csp(schema, seed_dom, pair_state.data(), open_deg.data(), run)) {
					continue;
				}
			}

			int covered_now = 0;
			for (int a = 0; a < settings; ++a) {
				const int ua = run[static_cast<size_t>(a)];
				for (int b = a + 1; b < settings; ++b) {
					const int ub = run[static_cast<size_t>(b)];
					covered_now += (pair_state[static_cast<size_t>(ua * total + ub)] == PAIR_OPEN) ? 1 : 0;
				}
			}
			if (covered_now > best_covered || (covered_now == best_covered && run < best_global_row)) {
				best_covered = covered_now;
				best_global_row = run;
			}
		}

		if (best_covered <= 0 || best_global_row.empty()) {
			break;
		}

		std::vector<int32_t> out_row(static_cast<size_t>(settings));
		for (int s = 0; s < settings; ++s) {
			out_row[static_cast<size_t>(s)] = static_cast<int32_t>(best_global_row[static_cast<size_t>(s)] - schema.offsets[static_cast<size_t>(s)]);
			for (int t = s + 1; t < settings; ++t) {
				const int u = best_global_row[static_cast<size_t>(s)];
				const int v = best_global_row[static_cast<size_t>(t)];
				if (pair_state[static_cast<size_t>(u * total + v)] == PAIR_OPEN) {
					pair_state[static_cast<size_t>(u * total + v)] = PAIR_COVERED;
					pair_state[static_cast<size_t>(v * total + u)] = PAIR_COVERED;
					--open_pairs;
				}
			}
		}
		r_runs.push_back(out_row);
	}

	return true;
}

struct PairCoverageAudit {
	bool valid_runs = true;
	int run_count = 0;
	int forbidden_hits = 0;
	int feasible_pairs = 0;
	int covered_pairs = 0;
	double pair_ratio = 0.0;
	bool has_triples = false;
	int total_triples = 0;
	int covered_triples = 0;
	double triple_ratio = 0.0;
};

inline bool audit_pair_coverage(const std::vector<std::vector<int32_t>> &p_runs, const int32_t *p_choices, int p_setting_count, const int32_t *p_impossible, int p_impossible_count, bool p_check_triples, PairCoverageAudit &r_audit) {
	r_audit = PairCoverageAudit();
	PairwiseSchema schema;
	if (!parse_pairwise_schema(p_choices, p_setting_count, p_impossible, p_impossible_count, schema)) {
		return false;
	}

	r_audit.run_count = static_cast<int>(p_runs.size());
	std::vector<uint8_t> pair_state;
	r_audit.feasible_pairs = build_feasible_pair_table(schema, pair_state);

	const int settings = schema.settings;
	const int total = schema.total;
	std::vector<std::vector<int>> clean_global_runs;
	clean_global_runs.reserve(p_runs.size());

	for (const std::vector<int32_t> &run : p_runs) {
		if (static_cast<int>(run.size()) != settings) {
			r_audit.valid_runs = false;
			continue;
		}
		bool range_ok = true;
		std::vector<int> global_row(static_cast<size_t>(settings));
		for (int s = 0; s < settings; ++s) {
			const int c = run[static_cast<size_t>(s)];
			if (c < 0 || c >= schema.choices[static_cast<size_t>(s)]) {
				range_ok = false;
				break;
			}
			global_row[static_cast<size_t>(s)] = schema.offsets[static_cast<size_t>(s)] + c;
		}
		if (!range_ok) {
			r_audit.valid_runs = false;
			continue;
		}

		int row_violations = 0;
		for (int s = 0; s < settings; ++s) {
			if (schema.unary_forbidden[static_cast<size_t>(global_row[static_cast<size_t>(s)])]) {
				++row_violations;
			}
		}
		for (int a = 0; a < settings; ++a) {
			const int u = global_row[static_cast<size_t>(a)];
			for (int b = a + 1; b < settings; ++b) {
				const int v = global_row[static_cast<size_t>(b)];
				if (schema.explicit_pair_forbidden[static_cast<size_t>(u * total + v)]) {
					++row_violations;
				}
			}
		}
		if (row_violations > 0) {
			r_audit.forbidden_hits += row_violations;
			r_audit.valid_runs = false;
			continue;
		}
		clean_global_runs.push_back(global_row);
	}

	if (settings >= 2) {
		for (const std::vector<int> &grow : clean_global_runs) {
			for (int a = 0; a < settings; ++a) {
				const int u = grow[static_cast<size_t>(a)];
				for (int b = a + 1; b < settings; ++b) {
					const int v = grow[static_cast<size_t>(b)];
					if (pair_state[static_cast<size_t>(u * total + v)] == PAIR_OPEN) {
						pair_state[static_cast<size_t>(u * total + v)] = PAIR_COVERED;
						pair_state[static_cast<size_t>(v * total + u)] = PAIR_COVERED;
						++r_audit.covered_pairs;
					}
				}
			}
		}
	}
	r_audit.pair_ratio = (r_audit.feasible_pairs > 0) ? (static_cast<double>(r_audit.covered_pairs) / static_cast<double>(r_audit.feasible_pairs)) : 0.0;

	if (p_check_triples && settings >= 3 && total <= MAX_TRIPLE_TOTAL) {
		r_audit.has_triples = true;
		if (schema.globally_satisfiable) {
			// 0 = infeasible, 1 = feasible open, 2 = feasible covered.
			std::vector<uint8_t> triple_state(static_cast<size_t>(total * total * total), 0);
			auto mark_witness_triples = [&](const std::vector<int> &p_row) {
				for (int a = 0; a < settings; ++a) {
					const int u = p_row[static_cast<size_t>(a)];
					for (int b = a + 1; b < settings; ++b) {
						const int v = p_row[static_cast<size_t>(b)];
						for (int c = b + 1; c < settings; ++c) {
							const int w = p_row[static_cast<size_t>(c)];
							uint8_t &st = triple_state[static_cast<size_t>((u * total + v) * total + w)];
							if (st == 0) {
								st = 1;
								++r_audit.total_triples;
							}
						}
					}
				}
			};

			if (!schema.has_constraints) {
				for (int a = 0; a < settings; ++a) {
					for (int b = a + 1; b < settings; ++b) {
						for (int c = b + 1; c < settings; ++c) {
							for (int ca = 0; ca < schema.choices[static_cast<size_t>(a)]; ++ca) {
								const int u = schema.offsets[static_cast<size_t>(a)] + ca;
								for (int cb = 0; cb < schema.choices[static_cast<size_t>(b)]; ++cb) {
									const int v = schema.offsets[static_cast<size_t>(b)] + cb;
									for (int cc = 0; cc < schema.choices[static_cast<size_t>(c)]; ++cc) {
										const int w = schema.offsets[static_cast<size_t>(c)] + cc;
										triple_state[static_cast<size_t>((u * total + v) * total + w)] = 1;
										++r_audit.total_triples;
									}
								}
							}
						}
					}
				}
			} else {
				for (const std::vector<int> &grow : clean_global_runs) {
					mark_witness_triples(grow);
				}
				std::vector<int> witness;
				for (int a = 0; a < settings; ++a) {
					for (int b = a + 1; b < settings; ++b) {
						for (int c = b + 1; c < settings; ++c) {
							for (int ca = 0; ca < schema.choices[static_cast<size_t>(a)]; ++ca) {
								const int u = schema.offsets[static_cast<size_t>(a)] + ca;
								if (!schema.base_dom.test_bit(u)) {
									continue;
								}
								for (int cb = 0; cb < schema.choices[static_cast<size_t>(b)]; ++cb) {
									const int v = schema.offsets[static_cast<size_t>(b)] + cb;
									if (pair_state[static_cast<size_t>(u * total + v)] == PAIR_IMPOSSIBLE) {
										continue;
									}
									for (int cc = 0; cc < schema.choices[static_cast<size_t>(c)]; ++cc) {
										const int w = schema.offsets[static_cast<size_t>(c)] + cc;
										if (pair_state[static_cast<size_t>(u * total + w)] == PAIR_IMPOSSIBLE || pair_state[static_cast<size_t>(v * total + w)] == PAIR_IMPOSSIBLE) {
											continue;
										}
										const size_t idx = static_cast<size_t>((u * total + v) * total + w);
										if (triple_state[idx] != 0) {
											continue;
										}
										if (settings == 3) {
											triple_state[idx] = 1;
											++r_audit.total_triples;
										} else {
											Mask512 dom = schema.base_dom;
											dom.intersect_with(schema.compat[static_cast<size_t>(u)], schema.words);
											dom.intersect_with(schema.compat[static_cast<size_t>(v)], schema.words);
											dom.intersect_with(schema.compat[static_cast<size_t>(w)], schema.words);
											if (solve_csp(schema, dom, nullptr, nullptr, witness)) {
												mark_witness_triples(witness);
											}
										}
									}
								}
							}
						}
					}
				}
			}

			for (const std::vector<int> &grow : clean_global_runs) {
				for (int a = 0; a < settings; ++a) {
					const int u = grow[static_cast<size_t>(a)];
					for (int b = a + 1; b < settings; ++b) {
						const int v = grow[static_cast<size_t>(b)];
						for (int c = b + 1; c < settings; ++c) {
							const int w = grow[static_cast<size_t>(c)];
							uint8_t &st = triple_state[static_cast<size_t>((u * total + v) * total + w)];
							if (st == 1) {
								st = 2;
								++r_audit.covered_triples;
							}
						}
					}
				}
			}
		}
		r_audit.triple_ratio = (r_audit.total_triples > 0) ? (static_cast<double>(r_audit.covered_triples) / static_cast<double>(r_audit.total_triples)) : 0.0;
	}

	return true;
}

} // namespace MathdotSprtAudit
