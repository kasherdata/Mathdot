/**************************************************************************/
/*  mathdot_local_diffusion_math.h                                      */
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
#include <cfenv>
#include <cmath>
#include <cstdint>
#include <deque>
#include <limits>
#include <utility>
#include <vector>

namespace mathdot_local_diffusion {

constexpr int MAX_N = 250000;
constexpr int MAX_E = 2000000;
constexpr int MAX_SUPPORT = 8;
constexpr int MAX_HOPS = 6;
constexpr double MAX_COUPLING = 0.98;
constexpr uint64_t PUSH_SWEEPS = 4;
constexpr int MAX_ITERATIONS = 4000;
constexpr uint64_t MAX_PCG_VISITS = 100000000;
constexpr double MIN_MAGNITUDE = 0x1p-200;
constexpr double MAX_MAGNITUDE = 0x1p200;
using Values = std::vector<double>;
using Indices = std::vector<int32_t>;

inline bool supported_number(double v) {
	return v == 0.0 || (std::isfinite(v) && std::abs(v) >= MIN_MAGNITUDE && std::abs(v) <= MAX_MAGNITUDE);
}

inline bool supported_arithmetic() {
#if defined(__FAST_MATH__)
	return false;
#else
	return std::numeric_limits<double>::is_iec559 && std::numeric_limits<double>::digits == 53 && std::fegetround() == FE_TONEAREST;
#endif
}

struct Result {
	bool ok = false;
	bool local = false;
	const char *route = "none";
	const char *reason = "";
	const char *error = "";
	Values solution;
	double residual = 0.0;
	double error_bound = 0.0;
	double rounding_allowance = 0.0;
	uint64_t edge_work = 0;
	uint64_t local_edge_work = 0;
	uint64_t local_updates = 0;
	int pcg_iterations = 0;
};

struct Audit {
	bool valid = false;
	double residual = 0.0;
	double bound = 0.0;
};

class Solver {
	Indices rows, col;
	Values mass, conductance, diag;
	double rho = 0.0;
	bool configured = false;

	int n() const { return int(mass.size()); }
	uint64_t e() const { return conductance.size(); }

	void ax(const Values &x, Values &a) const {
		for (int i = 0; i < n(); ++i) {
			double sum = mass[i] * x[i];
			for (int k = rows[i]; k < rows[i + 1]; ++k) {
				sum += conductance[k] * (x[i] - x[col[k]]);
			}
			a[i] = sum;
		}
	}

	double normalized(const Values &r) const {
		double largest = 0.0;
		for (int i = 0; i < n(); ++i) {
			double v = std::abs(r[i]) / mass[i];
			if (!std::isfinite(v)) {
				return std::numeric_limits<double>::infinity();
			}
			largest = std::max(largest, v);
		}
		return largest;
	}

	static double dot(const Values &a, const Values &b) {
		double sum = 0.0;
		for (size_t i = 0; i < a.size(); ++i) {
			sum += a[i] * b[i];
		}
		return sum;
	}

	// The audit certifies the exact-real operator formed by the supplied binary64 inputs,
	// not just the rounded conductances used during the iteration. See research README.
	// A finite supported x is canonicalized before audit so tiny solver-roundoff tails
	// cannot defeat the finite normal-arithmetic domain of the error estimate.
	Audit audit(const Values &b, Values &x, Values &r) const {
		Audit out;
		for (double &v : x) {
			if (!std::isfinite(v) || std::abs(v) > MAX_MAGNITUDE) {
				return out;
			}
			if (std::abs(v) < MIN_MAGNITUDE) {
				v = 0.0;
			}
		}
		constexpr double u = std::numeric_limits<double>::epsilon() * 0.5;
		for (int i = 0; i < n(); ++i) {
			double sum = mass[i] * x[i];
			double scale = std::abs(b[i]) + mass[i] * std::abs(x[i]);
			for (int k = rows[i]; k < rows[i + 1]; ++k) {
				const double c = conductance[k];
				const double xj = x[col[k]];
				sum += c * (x[i] - xj);
				scale += c * (std::abs(x[i]) + std::abs(xj));
			}
			r[i] = b[i] - sum;
			const double measured = std::abs(r[i]) / mass[i];
			const double degree = double(rows[i + 1] - rows[i]);
			// Encloses coefficient rounding, subtraction, multiplication and all row
			// summations, with spare margin for the positive scale estimate itself.
			const double allowance = 32.0 * (degree + 2.0) * u * scale;
			// Final addition, division and outward inflation are explicitly included.
			double bound = (std::abs(r[i]) + allowance) / mass[i];
			if (bound > 0.0) {
				bound = std::nextafter(bound * (1.0 + 16.0 * u), std::numeric_limits<double>::infinity());
			}
			if (!std::isfinite(sum) || !std::isfinite(scale) || !std::isfinite(measured) || !std::isfinite(bound)) {
				return out;
			}
			out.residual = std::max(out.residual, measured);
			out.bound = std::max(out.bound, std::max(bound, measured));
		}
		out.valid = true;
		return out;
	}

	static void accept(Result &out, Values &x, const Audit &a, const char *route) {
		out.ok = true;
		out.route = route;
		out.solution = std::move(x);
		out.residual = a.residual;
		out.error_bound = a.bound;
		out.rounding_allowance = std::max(0.0, a.bound - a.residual);
	}

	Result pcg(const Values &b, double tol) const {
		Result out;
		Values x(n(), 0.0), r = b, z(n()), p(n()), a(n());
		for (int i = 0; i < n(); ++i) {
			z[i] = p[i] = r[i] / diag[i];
		}
		double rz = dot(r, z);
		int restarts = 0;
		uint64_t charged = 0;
		// Count vertex work too so the cap remains meaningful for sparse/isolated graphs.
		const uint64_t sweep = uint64_t(n()) + e();
		auto charge = [&]() {
			if (charged + sweep > MAX_PCG_VISITS) {
				return false;
			}
			charged += sweep;
			out.edge_work += e();
			return true;
		};
		while (out.pcg_iterations < MAX_ITERATIONS) {
			if (normalized(r) <= tol * 0.98) {
				if (!charge()) {
					out.error = "pcg_work_limit";
					return out;
				}
				Audit check = audit(b, x, a);
				if (!check.valid) {
					out.error = "audit_unsupported";
					return out;
				}
				if (check.bound <= tol) {
					accept(out, x, check, "pcg");
					return out;
				}
				if (++restarts > 4) {
					out.error = "audit_tolerance_unresolved";
					return out;
				}
				r = a;
				for (int i = 0; i < n(); ++i) {
					z[i] = p[i] = r[i] / diag[i];
				}
				rz = dot(r, z);
			}
			if (!charge()) {
				out.error = "pcg_work_limit";
				return out;
			}
			ax(p, a);
			const double pa = dot(p, a);
			if (!(pa > 0.0) || !(rz > 0.0) || !std::isfinite(pa) || !std::isfinite(rz)) {
				out.error = "pcg_breakdown";
				return out;
			}
			const double alpha = rz / pa;
			if (!std::isfinite(alpha)) {
				out.error = "pcg_breakdown";
				return out;
			}
			for (int i = 0; i < n(); ++i) {
				x[i] += alpha * p[i];
				r[i] -= alpha * a[i];
				z[i] = r[i] / diag[i];
			}
			const double next_rz = dot(r, z);
			if (!std::isfinite(next_rz) || next_rz < 0.0) {
				out.error = "pcg_breakdown";
				return out;
			}
			const double beta = next_rz / rz;
			if (!std::isfinite(beta)) {
				out.error = "pcg_breakdown";
				return out;
			}
			for (int i = 0; i < n(); ++i) {
				p[i] = z[i] + beta * p[i];
			}
			rz = next_rz;
			++out.pcg_iterations;
		}
		out.error = "pcg_iteration_limit";
		return out;
	}

	Result push(const Values &b, const Indices &support, double tol) const {
		Result out;
		const uint64_t cap = PUSH_SWEEPS * e();
		auto charge = [&](uint64_t count, bool final = false) {
			if (out.edge_work + count + (final ? 0 : e()) > cap) {
				out.reason = "budget";
				return false;
			}
			out.edge_work += count;
			out.local_edge_work += count;
			return true;
		};
		if (rho > MAX_COUPLING) {
			out.reason = "coupling";
			return out;
		}
		if (support.size() > size_t(std::min(n() / 8, MAX_SUPPORT))) {
			out.reason = "support";
			return out;
		}
		if (support.size() > 1) {
			std::vector<uint8_t> depth(n(), 255), pending(n(), 0);
			for (int i : support) {
				pending[i] = 1;
			}
			int first = support.front();
			pending[first] = 0;
			depth[first] = 0;
			size_t left = support.size() - 1;
			std::deque<int> q{ first };
			while (!q.empty() && left) {
				int i = q.front();
				q.pop_front();
				if (depth[i] == MAX_HOPS) {
					continue;
				}
				if (!charge(rows[i + 1] - rows[i])) {
					return out;
				}
				for (int k = rows[i]; k < rows[i + 1]; ++k) {
					int j = col[k];
					if (conductance[k] > 0.0 && depth[j] == 255) {
						depth[j] = depth[i] + 1;
						if (pending[j]) {
							pending[j] = 0;
							--left;
						}
						q.push_back(j);
					}
				}
			}
			if (left) {
				out.reason = "locality";
				return out;
			}
		}
		Values x(n(), 0.0), r = b;
		std::vector<uint8_t> queued(n(), 0);
		std::deque<int> q;
		const double threshold = 0.95 * tol;
		auto enqueue = [&](int i) {
			if (!queued[i] && std::abs(r[i]) / mass[i] > threshold) {
				queued[i] = 1;
				q.push_back(i);
			}
		};
		for (int i : support) {
			enqueue(i);
		}
		while (!q.empty()) {
			const int i = q.front();
			q.pop_front();
			queued[i] = 0;
			if (std::abs(r[i]) / mass[i] <= threshold) {
				continue;
			}
			if (!charge(rows[i + 1] - rows[i])) {
				return out;
			}
			const double delta = r[i] / diag[i];
			if (!std::isfinite(delta)) {
				out.reason = "arithmetic";
				return out;
			}
			x[i] += delta;
			r[i] = 0.0;
			++out.local_updates;
			for (int k = rows[i]; k < rows[i + 1]; ++k) {
				int j = col[k];
				r[j] += conductance[k] * delta;
				enqueue(j);
			}
		}
		Values a(n());
		if (!charge(e(), true)) {
			return out;
		}
		Audit check = audit(b, x, a);
		if (!check.valid || check.bound > tol) {
			out.reason = "audit";
			return out;
		}
		accept(out, x, check, "local");
		out.local = true;
		out.reason = "accepted";
		return out;
	}

public:
	bool is_configured() const { return configured; }
	double get_coupling() const { return configured ? rho : 0.0; }

	bool configure(Indices p_rows, Indices p_col, Values p_weights, Values p_mass, double tau) {
		// Fail closed on reconfiguration: a failed configuration cannot be queried.
		configured = false;
		rows.clear();
		col.clear();
		mass.clear();
		conductance.clear();
		diag.clear();
		rho = 0.0;
		if (!supported_arithmetic() || p_mass.empty() || p_mass.size() > MAX_N || p_col.size() > MAX_E ||
				p_rows.size() != p_mass.size() + 1 || p_col.size() != p_weights.size() ||
				p_rows.front() != 0 || p_rows.back() != int32_t(p_col.size()) || !supported_number(tau) || tau < 0.0) {
			return false;
		}
		const int count = int(p_mass.size());
		std::vector<std::pair<int32_t, double>> temp;
		for (int i = 0; i < count; ++i) {
			if (!(p_mass[i] > 0.0) || !supported_number(p_mass[i]) ||
					p_rows[i] < 0 || p_rows[i] > p_rows[i + 1] || p_rows[i + 1] > int32_t(p_col.size())) {
				return false;
			}
			temp.clear();
			for (int k = p_rows[i]; k < p_rows[i + 1]; ++k) {
				if (p_col[k] < 0 || p_col[k] >= count || p_col[k] == i || p_weights[k] < 0.0 || !supported_number(p_weights[k])) {
					return false;
				}
				temp.emplace_back(p_col[k], p_weights[k]);
			}
			std::sort(temp.begin(), temp.end());
			for (size_t k = 0; k < temp.size(); ++k) {
				if (k > 0 && temp[k - 1].first == temp[k].first) {
					return false;
				}
				p_col[p_rows[i] + k] = temp[k].first;
				p_weights[p_rows[i] + k] = temp[k].second;
			}
		}
		// Match exactly the caller's unscaled weights, not rounded products.
		for (int i = 0; i < count; ++i) {
			for (int k = p_rows[i]; k < p_rows[i + 1]; ++k) {
				int j = p_col[k];
				auto end = p_col.begin() + p_rows[j + 1];
				auto rev = std::lower_bound(p_col.begin() + p_rows[j], end, i);
				if (rev == end || *rev != i || p_weights[rev - p_col.begin()] != p_weights[k]) {
					return false;
				}
			}
		}
		Values d(count);
		double max_rho = 0.0;
		for (double &w : p_weights) {
			w *= tau;
			if (!std::isfinite(w)) {
				return false;
			}
		}
		for (int i = 0; i < count; ++i) {
			double sum = 0.0;
			for (int k = p_rows[i]; k < p_rows[i + 1]; ++k) {
				sum += p_weights[k];
			}
			d[i] = p_mass[i] + sum;
			if (!(d[i] > 0.0) || !std::isfinite(d[i])) {
				return false;
			}
			max_rho = std::max(max_rho, sum / d[i]);
		}
		rows = std::move(p_rows);
		col = std::move(p_col);
		conductance = std::move(p_weights);
		mass = std::move(p_mass);
		diag = std::move(d);
		rho = max_rho;
		configured = true;
		return true;
	}

	Result solve(const Values &b, double tol, bool force_pcg = false) const {
		Result out;
		if (!configured) {
			out.error = "configuration_required";
			return out;
		}
		if (!supported_arithmetic() || !(tol > 0.0) || !supported_number(tol)) {
			out.error = "unsupported_tolerance_or_arithmetic";
			return out;
		}
		if (b.size() != mass.size()) {
			out.error = "invalid_rhs_length";
			return out;
		}
		Indices support;
		support.reserve(MAX_SUPPORT + 1);
		for (int i = 0; i < n(); ++i) {
			if (!supported_number(b[i])) {
				out.error = "unsupported_rhs";
				return out;
			}
			// Only the precheck needs to know that support exceeded the bound.
			if (b[i] != 0.0 && support.size() <= MAX_SUPPORT) {
				support.push_back(i);
			}
		}
		if (support.empty()) {
			out.ok = true;
			out.route = "zero";
			out.solution.assign(n(), 0.0);
			return out;
		}
		if (!force_pcg) {
			out = push(b, support, tol);
			if (out.ok) {
				return out;
			}
		} else {
			out.reason = "forced";
		}
		Result global = pcg(b, tol);
		global.edge_work += out.edge_work;
		global.local_edge_work = out.local_edge_work;
		global.local_updates = out.local_updates;
		global.reason = out.reason;
		return global;
	}
};

} // namespace mathdot_local_diffusion
