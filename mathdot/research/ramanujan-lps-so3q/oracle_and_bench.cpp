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

// Standalone C++17 verification & benchmark harness for GL_2 Ramanujan-Petersson
// spectral geometry (ramanujan_lps_so3q.h).
// Intentionally omits <cassert> so every positive invariant and negative
// mutation control remains live under -O2 -DNDEBUG.

#include "ramanujan_lps_so3q.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <numeric>
#include <queue>
#include <sstream>
#include <string>
#include <utility>
#include <vector>

namespace {

using namespace mathdot_ramanujan;

constexpr double kPi = 3.14159265358979323846264338327950288;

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

// Cyclic-Jacobi real symmetric eigensolver with explicit runtime orthogonality
// and eigen-residual verification.
struct JacobiSpectrum {
	bool converged = false;
	int sweeps = 0;
	double max_ortho_err = 0.0;
	double max_eig_residual = 0.0;
	std::vector<double> eigenvalues_desc;
	std::vector<double> eigenvectors; // Column-major or row-major: V[r * n + c] is r-th entry of c-th eigenvector.
};

JacobiSpectrum solve_symmetric_jacobi(const std::vector<double> &p_matrix, int p_n, int p_max_sweeps = 60) {
	JacobiSpectrum res;
	if (p_n <= 0 || static_cast<int>(p_matrix.size()) != p_n * p_n) {
		return res;
	}

	std::vector<double> a = p_matrix;
	std::vector<double> v(static_cast<size_t>(p_n) * static_cast<size_t>(p_n), 0.0);
	for (int i = 0; i < p_n; ++i) {
		v[static_cast<size_t>(i) * static_cast<size_t>(p_n) + static_cast<size_t>(i)] = 1.0;
	}

	for (int sweep = 0; sweep < p_max_sweeps; ++sweep) {
		double max_off = 0.0;
		for (int p = 0; p < p_n; ++p) {
			for (int q = p + 1; q < p_n; ++q) {
				max_off = std::max(max_off, std::abs(a[static_cast<size_t>(p) * static_cast<size_t>(p_n) + static_cast<size_t>(q)]));
			}
		}
		if (max_off < 1e-13) {
			res.converged = true;
			res.sweeps = sweep;
			break;
		}

		for (int p = 0; p < p_n; ++p) {
			for (int q = p + 1; q < p_n; ++q) {
				const double apq = a[static_cast<size_t>(p) * static_cast<size_t>(p_n) + static_cast<size_t>(q)];
				if (std::abs(apq) < 1e-15) {
					continue;
				}
				const double app = a[static_cast<size_t>(p) * static_cast<size_t>(p_n) + static_cast<size_t>(p)];
				const double aqq = a[static_cast<size_t>(q) * static_cast<size_t>(p_n) + static_cast<size_t>(q)];
				const double tau = (aqq - app) / (2.0 * apq);
				const double t = (tau >= 0.0)
						? (1.0 / (tau + std::sqrt(1.0 + tau * tau)))
						: (-1.0 / (-tau + std::sqrt(1.0 + tau * tau)));
				const double c = 1.0 / std::sqrt(1.0 + t * t);
				const double s = t * c;

				a[static_cast<size_t>(p) * static_cast<size_t>(p_n) + static_cast<size_t>(p)] = app - t * apq;
				a[static_cast<size_t>(q) * static_cast<size_t>(p_n) + static_cast<size_t>(q)] = aqq + t * apq;
				a[static_cast<size_t>(p) * static_cast<size_t>(p_n) + static_cast<size_t>(q)] = 0.0;
				a[static_cast<size_t>(q) * static_cast<size_t>(p_n) + static_cast<size_t>(p)] = 0.0;

				for (int k = 0; k < p_n; ++k) {
					if (k == p || k == q) {
						continue;
					}
					const double akp = a[static_cast<size_t>(k) * static_cast<size_t>(p_n) + static_cast<size_t>(p)];
					const double akq = a[static_cast<size_t>(k) * static_cast<size_t>(p_n) + static_cast<size_t>(q)];
					const double new_kp = c * akp - s * akq;
					const double new_kq = s * akp + c * akq;
					a[static_cast<size_t>(k) * static_cast<size_t>(p_n) + static_cast<size_t>(p)] = new_kp;
					a[static_cast<size_t>(p) * static_cast<size_t>(p_n) + static_cast<size_t>(k)] = new_kp;
					a[static_cast<size_t>(k) * static_cast<size_t>(p_n) + static_cast<size_t>(q)] = new_kq;
					a[static_cast<size_t>(q) * static_cast<size_t>(p_n) + static_cast<size_t>(k)] = new_kq;
				}

				for (int k = 0; k < p_n; ++k) {
					const double vkp = v[static_cast<size_t>(k) * static_cast<size_t>(p_n) + static_cast<size_t>(p)];
					const double vkq = v[static_cast<size_t>(k) * static_cast<size_t>(p_n) + static_cast<size_t>(q)];
					v[static_cast<size_t>(k) * static_cast<size_t>(p_n) + static_cast<size_t>(p)] = c * vkp - s * vkq;
					v[static_cast<size_t>(k) * static_cast<size_t>(p_n) + static_cast<size_t>(q)] = s * vkp + c * vkq;
				}
			}
		}
	}

	std::vector<int> order(static_cast<size_t>(p_n));
	std::iota(order.begin(), order.end(), 0);
	std::sort(order.begin(), order.end(), [&](int i, int j) {
		return a[static_cast<size_t>(i) * static_cast<size_t>(p_n) + static_cast<size_t>(i)] >
				a[static_cast<size_t>(j) * static_cast<size_t>(p_n) + static_cast<size_t>(j)];
	});

	res.eigenvalues_desc.resize(static_cast<size_t>(p_n));
	res.eigenvectors.resize(static_cast<size_t>(p_n) * static_cast<size_t>(p_n));
	for (int col = 0; col < p_n; ++col) {
		const int src = order[static_cast<size_t>(col)];
		res.eigenvalues_desc[static_cast<size_t>(col)] =
				a[static_cast<size_t>(src) * static_cast<size_t>(p_n) + static_cast<size_t>(src)];
		for (int row = 0; row < p_n; ++row) {
			res.eigenvectors[static_cast<size_t>(row) * static_cast<size_t>(p_n) + static_cast<size_t>(col)] =
					v[static_cast<size_t>(row) * static_cast<size_t>(p_n) + static_cast<size_t>(src)];
		}
	}

	double max_ortho = 0.0;
	double max_resid = 0.0;
	for (int c0 = 0; c0 < p_n; ++c0) {
		for (int c1 = c0; c1 < p_n; ++c1) {
			double dot = 0.0;
			for (int r = 0; r < p_n; ++r) {
				dot += res.eigenvectors[static_cast<size_t>(r) * static_cast<size_t>(p_n) + static_cast<size_t>(c0)] *
						res.eigenvectors[static_cast<size_t>(r) * static_cast<size_t>(p_n) + static_cast<size_t>(c1)];
			}
			const double target = (c0 == c1) ? 1.0 : 0.0;
			max_ortho = std::max(max_ortho, std::abs(dot - target));
		}
		const double lam = res.eigenvalues_desc[static_cast<size_t>(c0)];
		for (int r = 0; r < p_n; ++r) {
			double av = 0.0;
			for (int k = 0; k < p_n; ++k) {
				av += p_matrix[static_cast<size_t>(r) * static_cast<size_t>(p_n) + static_cast<size_t>(k)] *
						res.eigenvectors[static_cast<size_t>(k) * static_cast<size_t>(p_n) + static_cast<size_t>(c0)];
			}
			const double lv = lam * res.eigenvectors[static_cast<size_t>(r) * static_cast<size_t>(p_n) + static_cast<size_t>(c0)];
			max_resid = std::max(max_resid, std::abs(av - lv));
		}
	}
	res.max_ortho_err = max_ortho;
	res.max_eig_residual = max_resid;
	return res;
}

int count_connected_components_adj(const std::vector<int> &p_adj, int p_n) {
	if (p_n <= 0) {
		return 0;
	}
	std::vector<uint8_t> seen(static_cast<size_t>(p_n), 0);
	int components = 0;
	std::queue<int> bfs;
	for (int s = 0; s < p_n; ++s) {
		if (seen[static_cast<size_t>(s)] != 0) {
			continue;
		}
		++components;
		seen[static_cast<size_t>(s)] = 1;
		bfs.push(s);
		while (!bfs.empty()) {
			const int u = bfs.front();
			bfs.pop();
			for (int w = 0; w < p_n; ++w) {
				if (p_adj[static_cast<size_t>(u) * static_cast<size_t>(p_n) + static_cast<size_t>(w)] > 0 &&
						seen[static_cast<size_t>(w)] == 0) {
					seen[static_cast<size_t>(w)] = 1;
					bfs.push(w);
				}
			}
		}
	}
	return components;
}

// Multigraph-aware Tarjan cut-edge (bridge) audit tracking explicit edge IDs
// so parallel edges and self-loops are handled accurately.
int count_multigraph_bridges_tarjan(int p_n, const std::vector<std::pair<int, int>> &p_edges) {
	if (p_n <= 0) {
		return 0;
	}
	std::vector<std::vector<std::pair<int, int>>> inc(static_cast<size_t>(p_n));
	for (int eid = 0; eid < static_cast<int>(p_edges.size()); ++eid) {
		const int u = p_edges[static_cast<size_t>(eid)].first;
		const int v = p_edges[static_cast<size_t>(eid)].second;
		if (u == v) {
			continue; // Self-loops never affect cut-edge connectivity.
		}
		inc[static_cast<size_t>(u)].emplace_back(v, eid);
		inc[static_cast<size_t>(v)].emplace_back(u, eid);
	}

	std::vector<int> disc(static_cast<size_t>(p_n), -1);
	std::vector<int> low(static_cast<size_t>(p_n), -1);
	int timer = 0;
	int bridges = 0;

	auto dfs = [&](auto &self, int u, int parent_eid) -> void {
		disc[static_cast<size_t>(u)] = timer;
		low[static_cast<size_t>(u)] = timer;
		++timer;
		for (const auto &nb : inc[static_cast<size_t>(u)]) {
			const int w = nb.first;
			const int eid = nb.second;
			if (eid == parent_eid) {
				continue;
			}
			if (disc[static_cast<size_t>(w)] == -1) {
				self(self, w, eid);
				low[static_cast<size_t>(u)] = std::min(low[static_cast<size_t>(u)], low[static_cast<size_t>(w)]);
				if (low[static_cast<size_t>(w)] > disc[static_cast<size_t>(u)]) {
					++bridges;
				}
			} else {
				low[static_cast<size_t>(u)] = std::min(low[static_cast<size_t>(u)], disc[static_cast<size_t>(w)]);
			}
		}
	};

	for (int s = 0; s < p_n; ++s) {
		if (disc[static_cast<size_t>(s)] == -1) {
			dfs(dfs, s, -1);
		}
	}
	return bridges;
}

int count_multigraph_bridges_bruteforce(int p_n, const std::vector<std::pair<int, int>> &p_edges) {
	std::vector<int> full_adj(static_cast<size_t>(p_n) * static_cast<size_t>(p_n), 0);
	for (const auto &e : p_edges) {
		full_adj[static_cast<size_t>(e.first) * static_cast<size_t>(p_n) + static_cast<size_t>(e.second)] += 1;
		full_adj[static_cast<size_t>(e.second) * static_cast<size_t>(p_n) + static_cast<size_t>(e.first)] += 1;
	}
	const int base_comp = count_connected_components_adj(full_adj, p_n);
	int bridges = 0;
	for (size_t drop = 0; drop < p_edges.size(); ++drop) {
		const int u = p_edges[drop].first;
		const int v = p_edges[drop].second;
		if (u == v) {
			continue;
		}
		full_adj[static_cast<size_t>(u) * static_cast<size_t>(p_n) + static_cast<size_t>(v)] -= 1;
		full_adj[static_cast<size_t>(v) * static_cast<size_t>(p_n) + static_cast<size_t>(u)] -= 1;
		if (count_connected_components_adj(full_adj, p_n) > base_comp) {
			++bridges;
		}
		full_adj[static_cast<size_t>(u) * static_cast<size_t>(p_n) + static_cast<size_t>(v)] += 1;
		full_adj[static_cast<size_t>(v) * static_cast<size_t>(p_n) + static_cast<size_t>(u)] += 1;
	}
	return bridges;
}

struct GraphAuditReport {
	bool symmetric = true;
	bool regular = true;
	int expected_degree = 0;
	int components = 0;
	int bridges = 0;
	bool jacobi_ok = false;
	double lambda_top = 0.0;
	double max_nontrivial_abs_lambda = 0.0;
	double ramanujan_bound = 0.0;
	bool is_ramanujan = false;
};

GraphAuditReport audit_regular_multigraph(
		int p_n,
		int p_expected_degree,
		const std::vector<int> &p_adj,
		const std::vector<std::pair<int, int>> &p_edges,
		double p_ramanujan_bound) {
	GraphAuditReport rep;
	rep.expected_degree = p_expected_degree;
	rep.ramanujan_bound = p_ramanujan_bound;
	if (p_n <= 0 || static_cast<int>(p_adj.size()) != p_n * p_n) {
		rep.symmetric = false;
		rep.regular = false;
		return rep;
	}

	for (int u = 0; u < p_n; ++u) {
		int row_sum = 0;
		for (int v = 0; v < p_n; ++v) {
			const int auv = p_adj[static_cast<size_t>(u) * static_cast<size_t>(p_n) + static_cast<size_t>(v)];
			const int avu = p_adj[static_cast<size_t>(v) * static_cast<size_t>(p_n) + static_cast<size_t>(u)];
			if (auv < 0 || auv != avu) {
				rep.symmetric = false;
			}
			row_sum += auv;
		}
		if (row_sum != p_expected_degree) {
			rep.regular = false;
		}
	}

	rep.components = count_connected_components_adj(p_adj, p_n);
	rep.bridges = count_multigraph_bridges_tarjan(p_n, p_edges);

	std::vector<double> mat_d(p_adj.size());
	for (size_t i = 0; i < p_adj.size(); ++i) {
		mat_d[i] = static_cast<double>(p_adj[i]);
	}
	const JacobiSpectrum spec = solve_symmetric_jacobi(mat_d, p_n);
	rep.jacobi_ok = spec.converged && spec.max_ortho_err < 1e-11 && spec.max_eig_residual < 1e-10;
	if (!spec.eigenvalues_desc.empty()) {
		rep.lambda_top = spec.eigenvalues_desc[0];
		double max_nt = 0.0;
		for (size_t i = 1; i < spec.eigenvalues_desc.size(); ++i) {
			max_nt = std::max(max_nt, std::abs(spec.eigenvalues_desc[i]));
		}
		rep.max_nontrivial_abs_lambda = max_nt;
		rep.is_ramanujan = rep.jacobi_ok &&
				std::abs(rep.lambda_top - static_cast<double>(p_expected_degree)) < 1e-10 &&
				(rep.max_nontrivial_abs_lambda <= p_ramanujan_bound + 1e-10);
	}
	return rep;
}

// Lazy gossip mixing: P_lazy = 0.5 * I + 0.5 * (A / degree).
struct MixingComparisonRow {
	std::string family;
	int n = 0;
	int degree = 0;
	int bridges = 0;
	double max_nontrivial_abs_lambda = 0.0;
	double walk_spectral_radius = 0.0;
	double lazy_l2_step16 = 0.0;
	int lazy_steps_to_1e3 = 0;
};

MixingComparisonRow evaluate_lazy_mixing(
		const std::string &p_family,
		int p_n,
		int p_degree,
		const std::vector<int> &p_adj,
		const std::vector<std::pair<int, int>> &p_edges) {
	MixingComparisonRow row;
	row.family = p_family;
	row.n = p_n;
	row.degree = p_degree;
	row.bridges = count_multigraph_bridges_tarjan(p_n, p_edges);

	std::vector<double> mat_d(p_adj.size());
	for (size_t i = 0; i < p_adj.size(); ++i) {
		mat_d[i] = static_cast<double>(p_adj[i]);
	}
	const JacobiSpectrum spec = solve_symmetric_jacobi(mat_d, p_n);
	double max_nt = 0.0;
	for (size_t i = 1; i < spec.eigenvalues_desc.size(); ++i) {
		max_nt = std::max(max_nt, std::abs(spec.eigenvalues_desc[i]));
	}
	row.max_nontrivial_abs_lambda = max_nt;
	row.walk_spectral_radius = max_nt / static_cast<double>(p_degree);

	// Propagate all starting delta distributions simultaneously via symmetric P_lazy.
	const double inv_2d = 0.5 / static_cast<double>(p_degree);
	const double unif = 1.0 / static_cast<double>(p_n);
	std::vector<double> dist(static_cast<size_t>(p_n) * static_cast<size_t>(p_n), 0.0);
	for (int s = 0; s < p_n; ++s) {
		dist[static_cast<size_t>(s) * static_cast<size_t>(p_n) + static_cast<size_t>(s)] = 1.0;
	}
	std::vector<double> next_dist(dist.size(), 0.0);

	const int max_steps = 4000;
	int hit_step = max_steps;
	bool reached = false;
	for (int step = 1; step <= max_steps; ++step) {
		for (int s = 0; s < p_n; ++s) {
			const size_t base_s = static_cast<size_t>(s) * static_cast<size_t>(p_n);
			for (int u = 0; u < p_n; ++u) {
				next_dist[base_s + static_cast<size_t>(u)] = 0.5 * dist[base_s + static_cast<size_t>(u)];
			}
			for (const auto &e : p_edges) {
				const size_t eu = static_cast<size_t>(e.first);
				const size_t ew = static_cast<size_t>(e.second);
				next_dist[base_s + eu] += inv_2d * dist[base_s + ew];
				next_dist[base_s + ew] += inv_2d * dist[base_s + eu];
			}
		}
		dist.swap(next_dist);

		double worst_l2 = 0.0;
		for (int s = 0; s < p_n; ++s) {
			const size_t base_s = static_cast<size_t>(s) * static_cast<size_t>(p_n);
			double sq = 0.0;
			for (int u = 0; u < p_n; ++u) {
				const double diff = dist[base_s + static_cast<size_t>(u)] - unif;
				sq += diff * diff;
			}
			worst_l2 = std::max(worst_l2, std::sqrt(sq));
		}
		if (step == 16) {
			row.lazy_l2_step16 = worst_l2;
		}
		if (!reached && worst_l2 <= 1e-3) {
			reached = true;
			hit_step = step;
			if (step >= 16) {
				break;
			}
		}
	}
	row.lazy_steps_to_1e3 = hit_step;
	return row;
}

void build_2d_torus_graph(
		int p_w,
		int p_h,
		std::vector<int> &r_adj,
		std::vector<std::pair<int, int>> &r_edges) {
	const int n = p_w * p_h;
	r_adj.assign(static_cast<size_t>(n) * static_cast<size_t>(n), 0);
	r_edges.clear();
	for (int y = 0; y < p_h; ++y) {
		for (int x = 0; x < p_w; ++x) {
			const int u = y * p_w + x;
			const int right = y * p_w + ((x + 1) % p_w);
			const int down = ((y + 1) % p_h) * p_w + x;
			for (const int v : { right, down }) {
				r_edges.emplace_back(std::min(u, v), std::max(u, v));
				r_adj[static_cast<size_t>(u) * static_cast<size_t>(n) + static_cast<size_t>(v)] += 1;
				r_adj[static_cast<size_t>(v) * static_cast<size_t>(n) + static_cast<size_t>(u)] += 1;
			}
		}
	}
}

void build_6reg_ring_chord_graph(
		int p_n,
		std::vector<int> &r_adj,
		std::vector<std::pair<int, int>> &r_edges) {
	r_adj.assign(static_cast<size_t>(p_n) * static_cast<size_t>(p_n), 0);
	r_edges.clear();
	for (int u = 0; u < p_n; ++u) {
		for (const int shift : { 1, 2, 3 }) {
			const int v = (u + shift) % p_n;
			r_edges.emplace_back(std::min(u, v), std::max(u, v));
			r_adj[static_cast<size_t>(u) * static_cast<size_t>(p_n) + static_cast<size_t>(v)] += 1;
			r_adj[static_cast<size_t>(v) * static_cast<size_t>(p_n) + static_cast<size_t>(u)] += 1;
		}
	}
}

uint64_t splitmix64_next(uint64_t &r_state) {
	r_state += 0x9E3779B97F4A7C15ULL;
	uint64_t z = r_state;
	z = (z ^ (z >> 30U)) * 0xBF58476D1CE4E5B9ULL;
	z = (z ^ (z >> 27U)) * 0x94D049BB133111EBULL;
	return z ^ (z >> 31U);
}

// Deterministic seeded random 6-regular multigraph via union of 3 random
// Hamiltonian cycles (guaranteed connected, 6-regular, 0 bridges).
void build_seeded_random_6reg_graph(
		int p_n,
		uint64_t p_seed,
		std::vector<int> &r_adj,
		std::vector<std::pair<int, int>> &r_edges) {
	r_adj.assign(static_cast<size_t>(p_n) * static_cast<size_t>(p_n), 0);
	r_edges.clear();
	uint64_t rng = p_seed;
	std::vector<int> perm(static_cast<size_t>(p_n));
	for (int c = 0; c < 3; ++c) {
		std::iota(perm.begin(), perm.end(), 0);
		for (int i = p_n - 1; i > 0; --i) {
			const int j = static_cast<int>(splitmix64_next(rng) % static_cast<uint64_t>(i + 1));
			std::swap(perm[static_cast<size_t>(i)], perm[static_cast<size_t>(j)]);
		}
		for (int i = 0; i < p_n; ++i) {
			const int u = perm[static_cast<size_t>(i)];
			const int v = perm[static_cast<size_t>((i + 1) % p_n)];
			r_edges.emplace_back(std::min(u, v), std::max(u, v));
			r_adj[static_cast<size_t>(u) * static_cast<size_t>(p_n) + static_cast<size_t>(v)] += 1;
			r_adj[static_cast<size_t>(v) * static_cast<size_t>(p_n) + static_cast<size_t>(u)] += 1;
		}
	}
}

// Probability-orthonormal real spherical harmonics Y_{l, m}(x, y, z) on S^2
// for l = 0..4 (25 modes total: index = l * l + l + m, so l=0..2 is indices
// 0..8 [SH9] and l=0..4 is indices 0..24 [SH25]).
void eval_real_sh25(double p_x, double p_y, double p_z, std::array<double, 25> &r_sh) {
	double c_m[5] = { 1.0, 0.0, 0.0, 0.0, 0.0 };
	double s_m[5] = { 0.0, 0.0, 0.0, 0.0, 0.0 };
	for (int m = 1; m <= 4; ++m) {
		c_m[m] = p_x * c_m[m - 1] - p_y * s_m[m - 1];
		s_m[m] = p_y * c_m[m - 1] + p_x * s_m[m - 1];
	}

	auto fact = [](int n) -> double {
		double f = 1.0;
		for (int k = 2; k <= n; ++k) {
			f *= static_cast<double>(k);
		}
		return f;
	};

	// Q_l^m(z) = d^m/dz^m P_l(z) via exact recurrence.
	double q_lm[5][5] = {};
	for (int m = 0; m <= 4; ++m) {
		double df = 1.0;
		for (int k = 1; k <= m; ++k) {
			df *= static_cast<double>(2 * k - 1);
		}
		q_lm[m][m] = df;
		if (m + 1 <= 4) {
			q_lm[m + 1][m] = static_cast<double>(2 * m + 1) * p_z * q_lm[m][m];
		}
		for (int l = m + 2; l <= 4; ++l) {
			q_lm[l][m] = (static_cast<double>(2 * l - 1) * p_z * q_lm[l - 1][m] -
								 static_cast<double>(l + m - 1) * q_lm[l - 2][m]) /
					static_cast<double>(l - m);
		}
	}

	for (int l = 0; l <= 4; ++l) {
		const int base = l * l + l;
		r_sh[static_cast<size_t>(base)] = std::sqrt(static_cast<double>(2 * l + 1)) * q_lm[l][0];
		for (int m = 1; m <= l; ++m) {
			const double norm = std::sqrt(2.0 * static_cast<double>(2 * l + 1) * fact(l - m) / fact(l + m));
			r_sh[static_cast<size_t>(base + m)] = norm * q_lm[l][m] * c_m[m];
			r_sh[static_cast<size_t>(base - m)] = norm * q_lm[l][m] * s_m[m];
		}
	}
}

struct SphereQuadNode {
	double x = 0.0;
	double y = 0.0;
	double z = 0.0;
	double weight = 0.0; // Probability weight summing to 1.
};

// Exact degree-31 spherical polynomial quadrature via 16-point Golub-Welsch
// Gauss-Legendre in z and 17-point uniform trapezoid rule in azimuth phi.
std::vector<SphereQuadNode> build_exact_sphere_quadrature() {
	constexpr int kNz = 16;
	constexpr int kNphi = 17;
	std::vector<double> jacobi_tridiag(static_cast<size_t>(kNz * kNz), 0.0);
	for (int k = 0; k < kNz - 1; ++k) {
		const double kp1 = static_cast<double>(k + 1);
		const double beta = kp1 / std::sqrt(4.0 * kp1 * kp1 - 1.0);
		jacobi_tridiag[static_cast<size_t>(k * kNz + (k + 1))] = beta;
		jacobi_tridiag[static_cast<size_t>((k + 1) * kNz + k)] = beta;
	}
	const JacobiSpectrum gl = solve_symmetric_jacobi(jacobi_tridiag, kNz);

	std::vector<SphereQuadNode> nodes;
	nodes.reserve(static_cast<size_t>(kNz * kNphi));
	for (int iz = 0; iz < kNz; ++iz) {
		const double z = gl.eigenvalues_desc[static_cast<size_t>(iz)];
		const double v0 = gl.eigenvectors[static_cast<size_t>(iz)]; // Row 0, col iz.
		const double wz_prob = v0 * v0; // (2 * v0^2) / 2 = v0^2 on [-1, 1].
		const double r_xy = std::sqrt(std::max(0.0, 1.0 - z * z));
		for (int ip = 0; ip < kNphi; ++ip) {
			const double phi = (2.0 * kPi * static_cast<double>(ip)) / static_cast<double>(kNphi);
			SphereQuadNode node;
			node.x = r_xy * std::cos(phi);
			node.y = r_xy * std::sin(phi);
			node.z = z;
			node.weight = wz_prob / static_cast<double>(kNphi);
			nodes.push_back(node);
		}
	}
	return nodes;
}

using Mat3d = std::array<double, 9>;

Mat3d rational_to_mat3d(const RationalRotation3 &p_r) {
	Mat3d m{};
	const double inv_d = 1.0 / static_cast<double>(p_r.denom);
	for (int i = 0; i < 9; ++i) {
		m[static_cast<size_t>(i)] = static_cast<double>(p_r.numer[i]) * inv_d;
	}
	return m;
}

std::array<double, 3> apply_mat3d(const Mat3d &p_m, const std::array<double, 3> &p_v) {
	return {
		p_m[0] * p_v[0] + p_m[1] * p_v[1] + p_m[2] * p_v[2],
		p_m[3] * p_v[0] + p_m[4] * p_v[1] + p_m[5] * p_v[2],
		p_m[6] * p_v[0] + p_m[7] * p_v[1] + p_m[8] * p_v[2]
	};
}

// Marc Alexa (CVPR 2022), "Super-Fibonacci Spirals: Fast, Low-Discrepancy
// Sampling of SO(3)", Algorithm 1.
std::vector<Mat3d> generate_super_fibonacci_so3(int p_n) {
	constexpr double kPhi = 1.4142135623730950488016887242097; // sqrt(2)
	constexpr double kPsi = 1.533751168755204288118041; // psi^4 == psi + 4
	std::vector<Mat3d> rots;
	rots.reserve(static_cast<size_t>(p_n));
	for (int i = 0; i < p_n; ++i) {
		const double s = static_cast<double>(i) + 0.5;
		const double t = s / static_cast<double>(p_n);
		const double d = 2.0 * kPi * s;
		const double r = std::sqrt(t);
		const double big_r = std::sqrt(1.0 - t);
		const double alpha = d / kPhi;
		const double beta = d / kPsi;

		const double w = r * std::sin(alpha);
		const double x = r * std::cos(alpha);
		const double y = big_r * std::sin(beta);
		const double z = big_r * std::cos(beta);

		Mat3d m = {
			w * w + x * x - y * y - z * z,
			2.0 * (x * y - w * z),
			2.0 * (x * z + w * y),
			2.0 * (x * y + w * z),
			w * w - x * x + y * y - z * z,
			2.0 * (y * z - w * x),
			2.0 * (x * z - w * y),
			2.0 * (y * z + w * x),
			w * w - x * x - y * y + z * z
		};
		rots.push_back(m);
	}
	return rots;
}

double so3_geodesic_angle_deg(const Mat3d &p_a, const Mat3d &p_b) {
	double tr = 0.0;
	for (int c = 0; c < 3; ++c) {
		for (int r = 0; r < 3; ++r) {
			tr += p_a[static_cast<size_t>(3 * r + c)] * p_b[static_cast<size_t>(3 * r + c)];
		}
	}
	const double cos_theta = std::max(-1.0, std::min(1.0, 0.5 * (tr - 1.0)));
	return std::acos(cos_theta) * (180.0 / kPi);
}

struct So3SampleMetrics {
	std::string method;
	int n = 0;
	bool exact_rational = false;
	double min_pairwise_angle_deg = 0.0;
	double mean_nearest_angle_deg = 0.0;
	double zh3_rmse_iso = 0.0;
	double sh9_rmse_iso = 0.0;
	double sh25_rmse_iso = 0.0;
	double sh9_rmse_rational_probe = 0.0;
	double sh25_rmse_rational_probe = 0.0;
};

So3SampleMetrics evaluate_so3_sample_set(
		const std::string &p_method,
		const std::vector<Mat3d> &p_rots,
		bool p_exact_rational) {
	So3SampleMetrics out;
	out.method = p_method;
	out.n = static_cast<int>(p_rots.size());
	out.exact_rational = p_exact_rational;
	if (p_rots.empty()) {
		return out;
	}

	double min_pair = 180.0;
	double sum_nearest = 0.0;
	for (size_t i = 0; i < p_rots.size(); ++i) {
		double nearest = 180.0;
		for (size_t j = 0; j < p_rots.size(); ++j) {
			if (i == j) {
				continue;
			}
			const double ang = so3_geodesic_angle_deg(p_rots[i], p_rots[j]);
			nearest = std::min(nearest, ang);
			if (j > i) {
				min_pair = std::min(min_pair, ang);
			}
		}
		sum_nearest += nearest;
	}
	out.min_pairwise_angle_deg = min_pair;
	out.mean_nearest_angle_deg = sum_nearest / static_cast<double>(p_rots.size());

	// 12 deterministic icosahedral probe directions on S^2 + 1 exact rational probe (12, 15, 16) / 25.
	const double gr = 0.5 * (1.0 + std::sqrt(5.0));
	const double inv_len = 1.0 / std::sqrt(1.0 + gr * gr);
	const std::vector<std::array<double, 3>> iso_probes = {
		{ 0.0, 1.0 * inv_len, gr * inv_len },
		{ 0.0, -1.0 * inv_len, gr * inv_len },
		{ 0.0, 1.0 * inv_len, -gr * inv_len },
		{ 0.0, -1.0 * inv_len, -gr * inv_len },
		{ 1.0 * inv_len, gr * inv_len, 0.0 },
		{ -1.0 * inv_len, gr * inv_len, 0.0 },
		{ 1.0 * inv_len, -gr * inv_len, 0.0 },
		{ -1.0 * inv_len, -gr * inv_len, 0.0 },
		{ gr * inv_len, 0.0, 1.0 * inv_len },
		{ -gr * inv_len, 0.0, 1.0 * inv_len },
		{ gr * inv_len, 0.0, -1.0 * inv_len },
		{ -gr * inv_len, 0.0, -1.0 * inv_len }
	};

	const double inv_n = 1.0 / static_cast<double>(p_rots.size());
	double zh3_sq_acc = 0.0;
	double sh9_sq_acc = 0.0;
	double sh25_sq_acc = 0.0;

	for (const auto &probe : iso_probes) {
		std::array<double, 25> mean_sh{};
		for (const Mat3d &rot : p_rots) {
			const auto pt = apply_mat3d(rot, probe);
			std::array<double, 25> sh{};
			eval_real_sh25(pt[0], pt[1], pt[2], sh);
			for (size_t k = 0; k < 25; ++k) {
				mean_sh[k] += sh[k] * inv_n;
			}
		}
		mean_sh[0] -= 1.0; // Exact integral of Y_{0,0} == 1; all l >= 1 integrate to 0.

		// ZH3 indices: (l=0,m=0)->0, (l=1,m=0)->2, (l=2,m=0)->6.
		zh3_sq_acc += (mean_sh[0] * mean_sh[0] + mean_sh[2] * mean_sh[2] + mean_sh[6] * mean_sh[6]) / 3.0;
		double s9 = 0.0;
		for (size_t k = 0; k < 9; ++k) {
			s9 += mean_sh[k] * mean_sh[k];
		}
		sh9_sq_acc += s9 / 9.0;
		double s25 = 0.0;
		for (size_t k = 0; k < 25; ++k) {
			s25 += mean_sh[k] * mean_sh[k];
		}
		sh25_sq_acc += s25 / 25.0;
	}
	out.zh3_rmse_iso = std::sqrt(zh3_sq_acc / static_cast<double>(iso_probes.size()));
	out.sh9_rmse_iso = std::sqrt(sh9_sq_acc / static_cast<double>(iso_probes.size()));
	out.sh25_rmse_iso = std::sqrt(sh25_sq_acc / static_cast<double>(iso_probes.size()));

	// Exact rational unit vector u0 = (12, 15, 16) / 25 (144 + 225 + 256 == 625).
	const std::array<double, 3> rat_probe = { 12.0 / 25.0, 15.0 / 25.0, 16.0 / 25.0 };
	std::array<double, 25> rat_mean{};
	for (const Mat3d &rot : p_rots) {
		const auto pt = apply_mat3d(rot, rat_probe);
		std::array<double, 25> sh{};
		eval_real_sh25(pt[0], pt[1], pt[2], sh);
		for (size_t k = 0; k < 25; ++k) {
			rat_mean[k] += sh[k] * inv_n;
		}
	}
	rat_mean[0] -= 1.0;
	double r9 = 0.0;
	for (size_t k = 0; k < 9; ++k) {
		r9 += rat_mean[k] * rat_mean[k];
	}
	double r25 = 0.0;
	for (size_t k = 0; k < 25; ++k) {
		r25 += rat_mean[k] * rat_mean[k];
	}
	out.sh9_rmse_rational_probe = std::sqrt(r9 / 9.0);
	out.sh25_rmse_rational_probe = std::sqrt(r25 / 25.0);
	return out;
}

double compute_hecke_operator_norm_on_degree(
		const std::vector<SphereQuadNode> &p_quad,
		const std::vector<Mat3d> &p_rots,
		int p_l,
		double &r_sym_err) {
	const int dim = 2 * p_l + 1;
	const int base = p_l * p_l;
	std::vector<double> t_mat(static_cast<size_t>(dim * dim), 0.0);
	const double inv_k = 1.0 / static_cast<double>(p_rots.size());

	for (const SphereQuadNode &q : p_quad) {
		std::array<double, 25> y_u{};
		eval_real_sh25(q.x, q.y, q.z, y_u);

		std::array<double, 25> avg_y_ru{};
		for (const Mat3d &rot : p_rots) {
			const auto ru = apply_mat3d(rot, { q.x, q.y, q.z });
			std::array<double, 25> y_ru{};
			eval_real_sh25(ru[0], ru[1], ru[2], y_ru);
			for (int m = 0; m < dim; ++m) {
				avg_y_ru[static_cast<size_t>(base + m)] += y_ru[static_cast<size_t>(base + m)] * inv_k;
			}
		}

		for (int r = 0; r < dim; ++r) {
			for (int c = 0; c < dim; ++c) {
				t_mat[static_cast<size_t>(r * dim + c)] +=
						q.weight * y_u[static_cast<size_t>(base + r)] * avg_y_ru[static_cast<size_t>(base + c)];
			}
		}
	}

	r_sym_err = 0.0;
	std::vector<double> sym_t(t_mat.size(), 0.0);
	for (int r = 0; r < dim; ++r) {
		for (int c = 0; c < dim; ++c) {
			const double a = t_mat[static_cast<size_t>(r * dim + c)];
			const double b = t_mat[static_cast<size_t>(c * dim + r)];
			r_sym_err = std::max(r_sym_err, std::abs(a - b));
			sym_t[static_cast<size_t>(r * dim + c)] = 0.5 * (a + b);
		}
	}

	const JacobiSpectrum spec = solve_symmetric_jacobi(sym_t, dim);
	double op_norm = 0.0;
	for (const double ev : spec.eigenvalues_desc) {
		op_norm = std::max(op_norm, std::abs(ev));
	}
	return op_norm;
}

struct Suite1Summary {
	int primes_1mod4_checked = 0;
	int primes_rejected_checked = 0;
	int composites_rejected_checked = 0;
};

Suite1Summary run_suite1(TestHarness &r_t) {
	Suite1Summary sum;
	for (int n = -4; n <= 197; ++n) {
		std::vector<LipschitzGen> gens;
		const bool ok = solve_lps_generators(n, gens);

		bool brute_prime = (n >= 2);
		for (int d = 2; d * d <= n; ++d) {
			if ((n % d) == 0) {
				brute_prime = false;
				break;
			}
		}

		if (brute_prime && n >= 5 && (n % 4) == 1) {
			++sum.primes_1mod4_checked;
			r_t.check(ok, "Suite1: solve_lps_generators accepted p=" + std::to_string(n));
			r_t.check(static_cast<int>(gens.size()) == n + 1, "Suite1: |S_p| == p + 1 for p=" + std::to_string(n));

			// Exhaustive brute-force four-square count check: r_4(p) == 8 * (p + 1).
			int rad = 0;
			while ((rad + 1) * (rad + 1) <= n) {
				++rad;
			}
			int total_4sq = 0;
			for (int x0 = -rad; x0 <= rad; ++x0) {
				const int r1 = n - x0 * x0;
				for (int x1 = -rad; x1 <= rad; ++x1) {
					const int r2 = r1 - x1 * x1;
					if (r2 < 0) {
						continue;
					}
					for (int x2 = -rad; x2 <= rad; ++x2) {
						const int r3 = r2 - x2 * x2;
						if (r3 < 0) {
							continue;
						}
						const int x3 = static_cast<int>(isqrt_i64(r3));
						if (x3 * x3 == r3) {
							total_4sq += (x3 == 0) ? 1 : 2;
						}
					}
				}
			}
			r_t.check(total_4sq == 8 * (n + 1), "Suite1: Jacobi r_4(p) == 8(p+1) for p=" + std::to_string(n));

			for (int idx = 0; idx < static_cast<int>(gens.size()); ++idx) {
				const LipschitzGen &g = gens[static_cast<size_t>(idx)];
				const int64_t norm = g.a0 * g.a0 + g.a1 * g.a1 + g.a2 * g.a2 + g.a3 * g.a3;
				r_t.check(norm == n, "Suite1: generator norm == p");
				r_t.check(g.a0 > 0 && (g.a0 % 2) == 1, "Suite1: a0 > 0 odd");
				r_t.check((g.a1 % 2) == 0 && (g.a2 % 2) == 0 && (g.a3 % 2) == 0, "Suite1: a1,a2,a3 even");
				if (idx > 0) {
					r_t.check(gens[static_cast<size_t>(idx - 1)] < g, "Suite1: generators strictly sorted");
				}
				r_t.check(g.inv_idx >= 0 && g.inv_idx < n + 1 && g.inv_idx != idx, "Suite1: distinct conjugate partner");
				const LipschitzGen &inv = gens[static_cast<size_t>(g.inv_idx)];
				r_t.check(inv.a0 == g.a0 && inv.a1 == -g.a1 && inv.a2 == -g.a2 && inv.a3 == -g.a3,
						"Suite1: inv_idx points to exact quaternion conjugate");
			}
		} else {
			if (brute_prime) {
				++sum.primes_rejected_checked;
			} else if (n >= 4) {
				++sum.composites_rejected_checked;
			}
			r_t.check(!ok && gens.empty(), "Suite1: fail-closed refusal for n=" + std::to_string(n));
		}
	}

	std::vector<LipschitzGen> overflow_gens;
	r_t.check(!solve_lps_generators(70001, overflow_gens) && overflow_gens.empty(),
			"Suite1: defensive cap refusal above kMaxGeneratorPrime");
	return sum;
}

struct Suite2Summary {
	int graphs_audited = 0;
	int zero_bridge_graphs = 0;
	int ramanujan_verified_graphs = 0;
	double worst_lambda_to_bound_ratio = 0.0;
	std::vector<MixingComparisonRow> mixing_rows;
};

Suite2Summary run_suite2(TestHarness &r_t) {
	Suite2Summary sum;
	std::vector<int> q_primes;
	for (int q = 5; q <= 197; ++q) {
		if (is_odd_prime_1mod4(q)) {
			q_primes.push_back(q);
		}
	}
	r_t.check(q_primes.size() == 21U, "Suite2: 21 primes q == 1 (mod 4) up to 197");

	// Audit 5 * 20 = 100 (> 80) projective-line LPS Ramanujan multigraphs across
	// p in {5, 13, 17, 29, 37} and all primes q == 1 (mod 4), q <= 197, q != p.
	const std::vector<int> p_primes = { 5, 13, 17, 29, 37 };
	for (const int p : p_primes) {
		const double bound = 2.0 * std::sqrt(static_cast<double>(p));
		for (const int q : q_primes) {
			if (p == q) {
				LpsProjectiveGraph refused;
				r_t.check(!build_lps_projective_graph(p, q, refused),
						"Suite2: refuse singular p == q == " + std::to_string(p));
				continue;
			}

			LpsProjectiveGraph g;
			const bool built = build_lps_projective_graph(p, q, g);
			r_t.check(built, "Suite2: built Y^{" + std::to_string(p) + "," + std::to_string(q) + "}");
			r_t.check(g.num_vertices == q + 1, "Suite2: N == q + 1");

			const GraphAuditReport rep = audit_regular_multigraph(g.num_vertices, p + 1, g.adj, g.edges, bound);
			++sum.graphs_audited;
			if (rep.bridges == 0) {
				++sum.zero_bridge_graphs;
			}
			if (rep.is_ramanujan) {
				++sum.ramanujan_verified_graphs;
			}
			sum.worst_lambda_to_bound_ratio = std::max(
					sum.worst_lambda_to_bound_ratio,
					rep.max_nontrivial_abs_lambda / bound);

			r_t.check(rep.symmetric, "Suite2: A == A^T for Y^{" + std::to_string(p) + "," + std::to_string(q) + "}");
			r_t.check(rep.regular, "Suite2: (p+1)-regular for Y^{" + std::to_string(p) + "," + std::to_string(q) + "}");
			r_t.check(rep.components == 1, "Suite2: 1 component for Y^{" + std::to_string(p) + "," + std::to_string(q) + "}");
			r_t.check(rep.bridges == 0, "Suite2: 0 bridges for Y^{" + std::to_string(p) + "," + std::to_string(q) + "}");
			r_t.check(rep.jacobi_ok, "Suite2: Jacobi residual < 1e-10");
			r_t.check(rep.is_ramanujan,
					"Suite2: Ramanujan bound |lambda_2| <= 2*sqrt(p) for Y^{" + std::to_string(p) + "," + std::to_string(q) + "}");

			if (q <= 41) {
				const int bf_bridges = count_multigraph_bridges_bruteforce(g.num_vertices, g.edges);
				r_t.check(bf_bridges == rep.bridges, "Suite2: Tarjan matches brute-force cut-edge audit");
			}
		}
	}
	r_t.check(sum.graphs_audited == 100 && sum.graphs_audited > 80, "Suite2: audited 100 (> 80) LPS graphs");

	// Fail-closed checks on non-(1 mod 4) and composite q.
	for (const int bad_q : { 2, 3, 7, 9, 11, 15, 19, 21, 25, 65 }) {
		LpsProjectiveGraph refused;
		r_t.check(!build_lps_projective_graph(5, bad_q, refused),
				"Suite2: refuse invalid q=" + std::to_string(bad_q));
	}

	// Equal-N random-walk / lazy-gossip L^2 mixing comparison at N in {42, 110, 150, 198}.
	struct GridSpec {
		int q = 0;
		int w = 0;
		int h = 0;
	};
	const std::vector<GridSpec> specs = {
		{ 41, 6, 7 },
		{ 109, 10, 11 },
		{ 149, 10, 15 },
		{ 197, 11, 18 }
	};
	for (const GridSpec &sp : specs) {
		const int n = sp.q + 1;
		LpsProjectiveGraph lps;
		r_t.check(build_lps_projective_graph(5, sp.q, lps), "Suite2: build mixing LPS graph");
		const MixingComparisonRow lps_row = evaluate_lazy_mixing("lps_y_5_q", n, 6, lps.adj, lps.edges);
		sum.mixing_rows.push_back(lps_row);

		std::vector<int> grid_adj;
		std::vector<std::pair<int, int>> grid_edges;
		build_2d_torus_graph(sp.w, sp.h, grid_adj, grid_edges);
		const MixingComparisonRow grid_row = evaluate_lazy_mixing("torus_2d_4reg", n, 4, grid_adj, grid_edges);
		sum.mixing_rows.push_back(grid_row);

		std::vector<int> ring_adj;
		std::vector<std::pair<int, int>> ring_edges;
		build_6reg_ring_chord_graph(n, ring_adj, ring_edges);
		const MixingComparisonRow ring_row = evaluate_lazy_mixing("ring_chord_6reg", n, 6, ring_adj, ring_edges);
		sum.mixing_rows.push_back(ring_row);

		// Average / worst across 5 deterministic seeded random 6-regular multigraphs.
		MixingComparisonRow rand_agg;
		rand_agg.family = "seeded_random_6reg_mean5";
		rand_agg.n = n;
		rand_agg.degree = 6;
		int any_exceeded_ramanujan = 0;
		for (uint64_t seed = 1; seed <= 5; ++seed) {
			std::vector<int> rand_adj;
			std::vector<std::pair<int, int>> rand_edges;
			build_seeded_random_6reg_graph(n, 0x517CC1B727220A95ULL + seed * 1009ULL + static_cast<uint64_t>(n), rand_adj, rand_edges);
			const MixingComparisonRow r = evaluate_lazy_mixing("seeded_random_6reg", n, 6, rand_adj, rand_edges);
			rand_agg.bridges = std::max(rand_agg.bridges, r.bridges);
			rand_agg.max_nontrivial_abs_lambda += r.max_nontrivial_abs_lambda / 5.0;
			rand_agg.walk_spectral_radius += r.walk_spectral_radius / 5.0;
			rand_agg.lazy_l2_step16 += r.lazy_l2_step16 / 5.0;
			rand_agg.lazy_steps_to_1e3 += r.lazy_steps_to_1e3;
			if (r.max_nontrivial_abs_lambda > 2.0 * std::sqrt(5.0)) {
				++any_exceeded_ramanujan;
			}
		}
		(void)any_exceeded_ramanujan;
		rand_agg.lazy_steps_to_1e3 = (rand_agg.lazy_steps_to_1e3 + 2) / 5;
		sum.mixing_rows.push_back(rand_agg);

		r_t.check(lps_row.lazy_steps_to_1e3 < grid_row.lazy_steps_to_1e3,
				"Suite2: LPS mixes faster than 2D torus at N=" + std::to_string(n));
		r_t.check(lps_row.lazy_steps_to_1e3 < ring_row.lazy_steps_to_1e3,
				"Suite2: LPS mixes faster than 6-reg ring-chord at N=" + std::to_string(n));
		r_t.check(lps_row.lazy_l2_step16 < ring_row.lazy_l2_step16,
				"Suite2: LPS 16-step L2 error strictly smaller than 6-reg ring-chord at N=" + std::to_string(n));
	}

	return sum;
}

struct HeckeNormEntry {
	int p = 0;
	int l = 0;
	double operator_norm = 0.0;
	double ramanujan_bound = 0.0;
};

struct Suite3Summary {
	int p5_total_rotations = 0;
	int p13_total_rotations = 0;
	double sh25_gram_max_err = 0.0;
	std::vector<HeckeNormEntry> hecke_norms;
	std::vector<So3SampleMetrics> sample_comparisons;
};

Suite3Summary run_suite3(TestHarness &r_t) {
	Suite3Summary sum;

	// 1. Exact rational orthogonality across 1 + 6 + 30 + 150 + 750 = 937 (p=5)
	//    and 1 + 14 + 182 = 197 (p=13) non-backtracking Hecke rotations.
	std::vector<std::vector<RationalRotation3>> shells5;
	r_t.check(generate_nonbacktracking_hecke_shells(5, 4, shells5), "Suite3: generate p=5 shells L=0..4");
	const std::array<size_t, 5> expected5 = { 1U, 6U, 30U, 150U, 750U };
	const std::array<int64_t, 5> denom5 = { 1LL, 5LL, 25LL, 125LL, 625LL };
	std::vector<RationalRotation3> all5;
	for (size_t d = 0; d < 5; ++d) {
		r_t.check(shells5[d].size() == expected5[d], "Suite3: p=5 shell size at depth " + std::to_string(d));
		for (const RationalRotation3 &rot : shells5[d]) {
			r_t.check(rot.is_exact_so3(), "Suite3: p=5 exact SO(3, Q)");
			r_t.check(rot.is_reduced(), "Suite3: p=5 GCD-reduced");
			r_t.check(rot.denom == denom5[d], "Suite3: p=5 non-backtracking denom == 5^L");
			RationalRotation3 prod;
			r_t.check(RationalRotation3::compose(rot, rot.inverse(), prod) && prod == RationalRotation3::identity(),
					"Suite3: p=5 exact R * R^T == I_3");
			all5.push_back(rot);
		}
	}
	sum.p5_total_rotations = static_cast<int>(all5.size());
	r_t.check(sum.p5_total_rotations == 937, "Suite3: 937 total p=5 rotations");
	std::sort(all5.begin(), all5.end());
	r_t.check(std::adjacent_find(all5.begin(), all5.end()) == all5.end(),
			"Suite3: all 937 p=5 non-backtracking rotations are pairwise distinct in SO(3, Q)");

	std::vector<std::vector<RationalRotation3>> shells13;
	r_t.check(generate_nonbacktracking_hecke_shells(13, 2, shells13), "Suite3: generate p=13 shells L=0..2");
	const std::array<size_t, 3> expected13 = { 1U, 14U, 182U };
	const std::array<int64_t, 3> denom13 = { 1LL, 13LL, 169LL };
	std::vector<RationalRotation3> all13;
	for (size_t d = 0; d < 3; ++d) {
		r_t.check(shells13[d].size() == expected13[d], "Suite3: p=13 shell size at depth " + std::to_string(d));
		for (const RationalRotation3 &rot : shells13[d]) {
			r_t.check(rot.is_exact_so3(), "Suite3: p=13 exact SO(3, Q)");
			r_t.check(rot.is_reduced(), "Suite3: p=13 GCD-reduced");
			r_t.check(rot.denom == denom13[d], "Suite3: p=13 non-backtracking denom == 13^L");
			all13.push_back(rot);
		}
	}
	sum.p13_total_rotations = static_cast<int>(all13.size());
	r_t.check(sum.p13_total_rotations == 197, "Suite3: 197 total p=13 rotations");
	std::sort(all13.begin(), all13.end());
	r_t.check(std::adjacent_find(all13.begin(), all13.end()) == all13.end(),
			"Suite3: all 197 p=13 non-backtracking rotations are pairwise distinct in SO(3, Q)");

	// 2. Quaternion multiplication homomorphism R(q1 * q2) == compose(R(q1), R(q2))
	//    and zero-float integer vector rounding check.
	for (const int p : { 5, 13 }) {
		std::vector<LipschitzGen> gens;
		r_t.check(solve_lps_generators(p, gens), "Suite3: generators for homomorphism test");
		for (size_t i = 0; i < gens.size(); ++i) {
			RationalRotation3 ri;
			r_t.check(RationalRotation3::from_quaternion_i64(gens[i].a0, gens[i].a1, gens[i].a2, gens[i].a3, ri),
					"Suite3: R(q_i)");
			for (size_t j = 0; j < gens.size(); ++j) {
				RationalRotation3 rj;
				r_t.check(RationalRotation3::from_quaternion_i64(gens[j].a0, gens[j].a1, gens[j].a2, gens[j].a3, rj),
						"Suite3: R(q_j)");
				const int64_t pw = gens[i].a0 * gens[j].a0 - gens[i].a1 * gens[j].a1 - gens[i].a2 * gens[j].a2 - gens[i].a3 * gens[j].a3;
				const int64_t px = gens[i].a0 * gens[j].a1 + gens[i].a1 * gens[j].a0 + gens[i].a2 * gens[j].a3 - gens[i].a3 * gens[j].a2;
				const int64_t py = gens[i].a0 * gens[j].a2 - gens[i].a1 * gens[j].a3 + gens[i].a2 * gens[j].a0 + gens[i].a3 * gens[j].a1;
				const int64_t pz = gens[i].a0 * gens[j].a3 + gens[i].a1 * gens[j].a2 - gens[i].a2 * gens[j].a1 + gens[i].a3 * gens[j].a0;
				RationalRotation3 r_quat;
				RationalRotation3 r_mat;
				r_t.check(RationalRotation3::from_quaternion_i64(pw, px, py, pz, r_quat), "Suite3: R(q_i * q_j)");
				r_t.check(RationalRotation3::compose(ri, rj, r_mat), "Suite3: compose(R(q_i), R(q_j))");
				r_t.check(r_quat == r_mat, "Suite3: exact homomorphism R(q1*q2) == R(q1)*R(q2)");
				if (static_cast<int>(j) == gens[i].inv_idx) {
					r_t.check(r_mat == RationalRotation3::identity(), "Suite3: conjugate product reduces to identity");
				}
			}
		}
	}

	const int64_t fixed_scale = 1000000LL;
	for (const RationalRotation3 &rot : shells5[3]) {
		std::array<int64_t, 3> out_v{};
		r_t.check(rot.rotate_i64_nearest(3 * fixed_scale, -4 * fixed_scale, 12 * fixed_scale, out_v),
				"Suite3: rotate_i64_nearest succeeded");
		const double orig_len = 13.0 * static_cast<double>(fixed_scale);
		const double new_len = std::sqrt(
				static_cast<double>(out_v[0]) * static_cast<double>(out_v[0]) +
				static_cast<double>(out_v[1]) * static_cast<double>(out_v[1]) +
				static_cast<double>(out_v[2]) * static_cast<double>(out_v[2]));
		r_t.check(std::abs(new_len - orig_len) <= 1.8, "Suite3: rotate_i64_nearest sub-2-LSB length accuracy");
	}

	// 3. Certify 25 real orthonormal spherical harmonics SH25 via 272-node
	//    Golub-Welsch Gauss-Legendre x Fourier quadrature.
	const std::vector<SphereQuadNode> quad = build_exact_sphere_quadrature();
	double max_gram_err = 0.0;
	for (int a = 0; a < 25; ++a) {
		for (int b = a; b < 25; ++b) {
			double ip = 0.0;
			for (const SphereQuadNode &q : quad) {
				std::array<double, 25> sh{};
				eval_real_sh25(q.x, q.y, q.z, sh);
				ip += q.weight * sh[static_cast<size_t>(a)] * sh[static_cast<size_t>(b)];
			}
			max_gram_err = std::max(max_gram_err, std::abs(ip - ((a == b) ? 1.0 : 0.0)));
		}
	}
	sum.sh25_gram_max_err = max_gram_err;
	r_t.check(max_gram_err < 1e-13, "Suite3: SH25 25x25 Gram matrix == I_25 within 1e-13");

	// 4. Empirical Hecke operator spectral norm ||T_p|| on H_l (l = 1..4) for p = 5 and p = 13.
	for (const int p : { 5, 13 }) {
		const std::vector<RationalRotation3> &gen_shell = (p == 5) ? shells5[1] : shells13[1];
		std::vector<Mat3d> mats;
		mats.reserve(gen_shell.size());
		for (const RationalRotation3 &r : gen_shell) {
			mats.push_back(rational_to_mat3d(r));
		}
		const double bound = (2.0 * std::sqrt(static_cast<double>(p))) / static_cast<double>(p + 1);
		for (int l = 1; l <= 4; ++l) {
			double sym_err = 0.0;
			const double op_norm = compute_hecke_operator_norm_on_degree(quad, mats, l, sym_err);
			r_t.check(sym_err < 1e-13, "Suite3: T_{p,l} symmetric");
			r_t.check(op_norm <= bound + 1e-12,
					"Suite3: ||T_{" + std::to_string(p) + "," + std::to_string(l) + "}|| <= 2*sqrt(p)/(p+1)");
			sum.hecke_norms.push_back(HeckeNormEntry{ p, l, op_norm, bound });
		}
	}
	// Exact analytic cross-check at l = 1: ||T_{5, 1}|| == 1/15 and ||T_{13, 1}|| == 11/91.
	r_t.check(std::abs(sum.hecke_norms[0].operator_norm - (1.0 / 15.0)) < 1e-13,
			"Suite3: ||T_{5,1}|| == 1/15");
	r_t.check(std::abs(sum.hecke_norms[4].operator_norm - (11.0 / 91.0)) < 1e-13,
			"Suite3: ||T_{13,1}|| == 11/91");

	// 5. Honest equal-N benchmark at N in {30, 150, 750}:
	//    LPS p=5 non-backtracking Hecke shells (L = 2, 3, 4) vs Marc Alexa (2022)
	//    continuous Super-Fibonacci SO(3) spiral.
	for (const size_t depth : { 2U, 3U, 4U }) {
		const int n = static_cast<int>(shells5[depth].size());
		std::vector<Mat3d> lps_mats;
		lps_mats.reserve(shells5[depth].size());
		for (const RationalRotation3 &r : shells5[depth]) {
			lps_mats.push_back(rational_to_mat3d(r));
		}
		const std::vector<Mat3d> sf_mats = generate_super_fibonacci_so3(n);

		const So3SampleMetrics lps_m = evaluate_so3_sample_set("lps_hecke_p5_shell", lps_mats, true);
		const So3SampleMetrics sf_m = evaluate_so3_sample_set("super_fibonacci_alexa2022", sf_mats, false);
		sum.sample_comparisons.push_back(lps_m);
		sum.sample_comparisons.push_back(sf_m);

		r_t.check(lps_m.min_pairwise_angle_deg > 0.0, "Suite3: LPS distinct rotations have positive geodesic separation");
		r_t.check(sf_m.sh9_rmse_iso < lps_m.sh9_rmse_iso,
				"Suite3: Super-Fibonacci wins SH9 quadrature RMSE at N=" + std::to_string(n));
		if (n == 30) {
			r_t.check(lps_m.min_pairwise_angle_deg > sf_m.min_pairwise_angle_deg,
					"Suite3: octahedral L=2 LPS shell slightly leads min-angle at N=30");
		} else {
			r_t.check(sf_m.min_pairwise_angle_deg > lps_m.min_pairwise_angle_deg,
					"Suite3: Super-Fibonacci wins minimum pairwise SO(3) spacing at N=" + std::to_string(n));
			r_t.check(sf_m.sh25_rmse_iso < lps_m.sh25_rmse_iso,
					"Suite3: Super-Fibonacci wins SH25 quadrature RMSE at N=" + std::to_string(n));
		}
	}

	return sum;
}

struct MutationControlRecord {
	std::string name;
	bool caught = false;
	std::string detail;
};

std::vector<MutationControlRecord> run_suite4(TestHarness &r_t) {
	std::vector<MutationControlRecord> records;
	const double bound5 = 2.0 * std::sqrt(5.0);
	const double bound13 = 2.0 * std::sqrt(13.0);

	// Control 1: Missing conjugate symmetry (drop one reverse dart entry in A).
	{
		LpsProjectiveGraph g;
		build_lps_projective_graph(5, 13, g);
		std::vector<int> mut_adj = g.adj;
		bool broken = false;
		for (int u = 0; u < g.num_vertices && !broken; ++u) {
			for (int v = u + 1; v < g.num_vertices; ++v) {
				if (mut_adj[static_cast<size_t>(u * g.num_vertices + v)] > 0) {
					mut_adj[static_cast<size_t>(u * g.num_vertices + v)] -= 1;
					broken = true;
					break;
				}
			}
		}
		const GraphAuditReport rep = audit_regular_multigraph(g.num_vertices, 6, mut_adj, g.edges, bound5);
		const bool caught = broken && (!rep.symmetric || !rep.regular);
		r_t.check(caught, "Suite4[1]: catch missing conjugate symmetry");
		records.push_back({ "missing_conjugate_symmetry", caught, "Asymmetric dart perturbation rejected (A != A^T)" });
	}

	// Control 2: p == q singularity (det(phi_q(alpha)) == p == 0 mod q -> singular [0:0]).
	{
		LpsProjectiveGraph refused;
		const bool builder_refused = !build_lps_projective_graph(5, 5, refused);
		std::vector<LipschitzGen> gens5;
		solve_lps_generators(5, gens5);
		int64_t iota5 = 0;
		find_sqrt_minus_one_mod_q(5, iota5);
		bool hit_singular_zero_zero = false;
		for (const LipschitzGen &g : gens5) {
			const int64_t m00 = mod_pos_i64(g.a0 + iota5 * g.a1, 5);
			const int64_t m01 = mod_pos_i64(g.a2 + iota5 * g.a3, 5);
			const int64_t m10 = mod_pos_i64(-g.a2 + iota5 * g.a3, 5);
			const int64_t m11 = mod_pos_i64(g.a0 - iota5 * g.a1, 5);
			for (int v = 0; v <= 5; ++v) {
				if (projective_mobius_step(m00, m01, m10, m11, 5, v) == -1) {
					hit_singular_zero_zero = true;
				}
			}
		}
		const bool caught = builder_refused && hit_singular_zero_zero;
		r_t.check(caught, "Suite4[2]: catch p == q projective singularity");
		records.push_back({ "p_equals_q_singularity", caught, "Builder refused p==q==5 and projective step caught [0:0]" });
	}

	// Control 3: Projective infinity-pole off-by-one (map den==0 to vertex 0 instead of vertex q).
	{
		LpsProjectiveGraph g;
		build_lps_projective_graph(5, 13, g);
		const int n = g.num_vertices;
		std::vector<int> mut_adj(static_cast<size_t>(n * n), 0);
		std::vector<std::pair<int, int>> mut_edges;
		for (int v = 0; v < n; ++v) {
			for (int k = 0; k < 6; ++k) {
				int w = g.dart_target[static_cast<size_t>(v * 6 + k)];
				if (w == g.q) {
					w = 0; // Off-by-one pole collapse: send infinity to 0.
				}
				mut_adj[static_cast<size_t>(v * n + w)] += 1;
				mut_edges.emplace_back(std::min(v, w), std::max(v, w));
			}
		}
		const GraphAuditReport rep = audit_regular_multigraph(n, 6, mut_adj, mut_edges, bound5);
		const bool caught = !rep.symmetric || !rep.regular || rep.components != 1;
		r_t.check(caught, "Suite4[3]: catch infinity-pole off-by-one");
		records.push_back({ "infinity_pole_off_by_one", caught, "Pole collapse infinity->0 caught by symmetry/degree/component audit" });
	}

	// Control 4: Self-loop +2 degree bug (add +2 per directed self-loop dart or +1 per undirected loop).
	{
		LpsProjectiveGraph g;
		build_lps_projective_graph(13, 5, g); // Y^{13, 5} has genuine self-loops at 0 and infinity.
		std::vector<int> mut_adj(g.adj.size(), 0);
		int self_loops_seen = 0;
		for (const auto &e : g.edges) {
			if (e.first == e.second) {
				++self_loops_seen;
				// Bug: add +1 instead of +2 for an undirected self-loop edge.
				mut_adj[static_cast<size_t>(e.first * g.num_vertices + e.second)] += 1;
			} else {
				mut_adj[static_cast<size_t>(e.first * g.num_vertices + e.second)] += 1;
				mut_adj[static_cast<size_t>(e.second * g.num_vertices + e.first)] += 1;
			}
		}
		const GraphAuditReport rep = audit_regular_multigraph(g.num_vertices, 14, mut_adj, g.edges, bound13);
		const bool caught = (self_loops_seen > 0) && !rep.regular;
		r_t.check(caught, "Suite4[4]: catch self-loop +2 degree bug");
		records.push_back({ "self_loop_plus2_degree_bug", caught, "Misweighted self-loop on Y^{13,5} broke 14-regularity" });
	}

	// Control 5: Backtracking identity collapse in Hecke tree (allow g * conj(g) == p -> I_3).
	{
		std::vector<std::vector<RationalRotation3>> shells5;
		generate_nonbacktracking_hecke_shells(5, 1, shells5);
		int collapsed_to_identity = 0;
		std::vector<RationalRotation3> unfiltered_l2;
		for (const RationalRotation3 &r1 : shells5[1]) {
			for (const RationalRotation3 &r2 : shells5[1]) {
				RationalRotation3 prod;
				RationalRotation3::compose(r1, r2, prod);
				unfiltered_l2.push_back(prod);
				if (prod.denom != 25 || prod == RationalRotation3::identity()) {
					++collapsed_to_identity;
				}
			}
		}
		const bool caught = (unfiltered_l2.size() == 36U) && (collapsed_to_identity == 6);
		r_t.check(caught, "Suite4[5]: catch backtracking identity collapse");
		records.push_back({ "backtracking_identity_collapse", caught, "Unfiltered L=2 shell collapsed 6/36 words to denom=1 identity" });
	}

	// Control 6: Non-homomorphic SO(3, Q) matrix sign flip (flip off-diagonal sign / improper det = -d^3).
	{
		RationalRotation3 r1;
		RationalRotation3 r2;
		RationalRotation3::from_quaternion_i64(1, 2, 0, 0, r1);
		RationalRotation3::from_quaternion_i64(1, 0, 2, 0, r2);

		RationalRotation3 bad_skew = r1;
		bad_skew.numer[5] = -bad_skew.numer[5]; // Flip sign of M[1,2] without M[2,1] -> breaks M^T M == d^2 I_3.
		const bool skew_rejected = !bad_skew.is_exact_so3();

		RationalRotation3 bad_refl = r1;
		bad_refl.numer[6] = -bad_refl.numer[6];
		bad_refl.numer[7] = -bad_refl.numer[7];
		bad_refl.numer[8] = -bad_refl.numer[8]; // Negate row 2 -> M^T M == d^2 I_3, but det == -d^3!
		const bool refl_rejected = !bad_refl.is_exact_so3();

		// Transpose R(q) (using q^{-1} v q instead of q v q^{-1}) passes SO(3) but reverses composition order!
		RationalRotation3 r1_t = r1.inverse();
		RationalRotation3 r2_t = r2.inverse();
		RationalRotation3 prod_t;
		RationalRotation3::compose(r1_t, r2_t, prod_t);
		// (1 + 2i)(1 + 2j) = 1 + 2i + 2j + 4k -> inverse is (1 - 2i - 2j - 4k).
		RationalRotation3 r12;
		RationalRotation3::from_quaternion_i64(1, 2, 2, 4, r12);
		const bool hom_mismatch = !(prod_t == r12.inverse());

		const bool caught = skew_rejected && refl_rejected && hom_mismatch;
		r_t.check(caught, "Suite4[6]: catch non-homomorphic matrix sign flip and improper reflection");
		records.push_back({ "non_homomorphic_matrix_sign_flip", caught, "Caught M^T M skew, det=-d^3 reflection, and anti-homomorphism transpose" });
	}

	// Control 7: p == 3 (mod 4) acceptance trap (p = 7 has 0 solutions with one odd a0 and three even).
	{
		std::vector<LipschitzGen> refused;
		const bool solver_refused = !solve_lps_generators(7, refused);
		int odd_a0_even_xyz_for_7 = 0;
		for (int a0 = 1; a0 * a0 <= 7; a0 += 2) {
			for (int a1 = -2; a1 <= 2; a1 += 2) {
				for (int a2 = -2; a2 <= 2; a2 += 2) {
					for (int a3 = -2; a3 <= 2; a3 += 2) {
						if (a0 * a0 + a1 * a1 + a2 * a2 + a3 * a3 == 7) {
							++odd_a0_even_xyz_for_7;
						}
					}
				}
			}
		}
		const bool caught = solver_refused && (odd_a0_even_xyz_for_7 == 0);
		r_t.check(caught, "Suite4[7]: catch p == 3 (mod 4) parity trap");
		records.push_back({ "p_3mod4_acceptance_trap", caught, "p=7 refused and verified 0 odd-a0/even-imag solutions (vs p+1=8)" });
	}

	// Control 8: Non-Ramanujan 6-regular ring-chord eigenvalue escape on N = 198.
	{
		std::vector<int> ring_adj;
		std::vector<std::pair<int, int>> ring_edges;
		build_6reg_ring_chord_graph(198, ring_adj, ring_edges);
		const GraphAuditReport rep = audit_regular_multigraph(198, 6, ring_adj, ring_edges, bound5);
		const bool caught = rep.symmetric && rep.regular && rep.components == 1 &&
				rep.bridges == 0 && !rep.is_ramanujan && (rep.max_nontrivial_abs_lambda > bound5 + 1.0);
		r_t.check(caught, "Suite4[8]: catch non-Ramanujan 6-regular ring eigenvalue escape");
		records.push_back({ "non_ramanujan_ring_eigenvalue_escape", caught, "6-reg N=198 ring passed regularity/0-bridges, rejected by lambda_2 > 2*sqrt(5)" });
	}

	// Control 9: Composite n == 1 (mod 4) trap (n = 9 yields self-conjugate (3,0,0,0) and zero-divisor mod 9).
	{
		std::vector<LipschitzGen> refused_gens;
		LpsProjectiveGraph refused_graph;
		const bool gen_refused = !solve_lps_generators(9, refused_gens);
		const bool graph_refused = !build_lps_projective_graph(5, 9, refused_graph);
		int64_t dummy_inv = 0;
		const bool zero_div_caught = !mod_inv_i64(3, 9, dummy_inv);
		const bool caught = gen_refused && graph_refused && zero_div_caught;
		r_t.check(caught, "Suite4[9]: catch composite 1 (mod 4) generator & zero-divisor trap");
		records.push_back({ "composite_1mod4_trap", caught, "Composite 9 == 1 (mod 4) refused by generator solver, graph builder, and mod_inv" });
	}

	// Control 10: Connected symmetric 5-regular 14-vertex dumbbell graph with 1 cut-edge bridge.
	{
		const int n = 14;
		std::vector<int> adj(static_cast<size_t>(n * n), 0);
		std::vector<std::pair<int, int>> edges;
		auto add_e = [&](int u, int v) {
			edges.emplace_back(std::min(u, v), std::max(u, v));
			adj[static_cast<size_t>(u * n + v)] += 1;
			adj[static_cast<size_t>(v * n + u)] += 1;
		};
		for (const int base : { 0, 7 }) {
			for (int i = 0; i < 6; ++i) {
				for (int j = i + 1; j < 6; ++j) {
					if ((i == 0 && j == 1) || (i == 2 && j == 3)) {
						continue;
					}
					add_e(base + i, base + j);
				}
			}
			for (const int i : { 0, 1, 2, 3 }) {
				add_e(base + i, base + 6);
			}
		}
		add_e(6, 13); // Single cut-edge bridge between the two 7-vertex halves.

		const GraphAuditReport rep = audit_regular_multigraph(n, 5, adj, edges, 2.0 * std::sqrt(4.0));
		const int bf_bridges = count_multigraph_bridges_bruteforce(n, edges);
		const bool caught = rep.symmetric && rep.regular && rep.components == 1 &&
				rep.bridges == 1 && bf_bridges == 1;
		r_t.check(caught, "Suite4[10]: catch single-bridge regular dumbbell graph");
		records.push_back({ "single_bridge_regular_dumbbell_trap", caught, "Connected 5-regular 14-node dumbbell caught with bridges == 1" });
	}

	return records;
}

bool write_results_json(
		const std::string &p_path,
		const TestHarness &p_t,
		const Suite1Summary &p_s1,
		const Suite2Summary &p_s2,
		const Suite3Summary &p_s3,
		const std::vector<MutationControlRecord> &p_s4) {
	std::ofstream out(p_path, std::ios::out | std::ios::trunc);
	if (!out.is_open()) {
		return false;
	}
	out << std::fixed << std::setprecision(8);
	out << "{\n";
	out << "  \"study\": \"ramanujan-lps-so3q\",\n";
	out << "  \"all_passed\": " << (p_t.failures == 0 ? "true" : "false") << ",\n";
	out << "  \"total_assertions\": " << p_t.assertions << ",\n";
	out << "  \"total_failures\": " << p_t.failures << ",\n";
	out << "  \"suite1_jacobi_generators\": {\n";
	out << "    \"primes_1mod4_verified\": " << p_s1.primes_1mod4_checked << ",\n";
	out << "    \"primes_non_1mod4_refused\": " << p_s1.primes_rejected_checked << ",\n";
	out << "    \"composites_refused\": " << p_s1.composites_rejected_checked << "\n";
	out << "  },\n";
	out << "  \"suite2_lps_projective_graphs\": {\n";
	out << "    \"graphs_audited\": " << p_s2.graphs_audited << ",\n";
	out << "    \"zero_bridge_graphs\": " << p_s2.zero_bridge_graphs << ",\n";
	out << "    \"ramanujan_verified_graphs\": " << p_s2.ramanujan_verified_graphs << ",\n";
	out << "    \"worst_nontrivial_lambda_to_2sqrtp_ratio\": " << p_s2.worst_lambda_to_bound_ratio << ",\n";
	out << "    \"lazy_gossip_mixing_comparison\": [\n";
	for (size_t i = 0; i < p_s2.mixing_rows.size(); ++i) {
		const MixingComparisonRow &r = p_s2.mixing_rows[i];
		out << "      {\n";
		out << "        \"family\": \"" << r.family << "\",\n";
		out << "        \"vertices\": " << r.n << ",\n";
		out << "        \"degree\": " << r.degree << ",\n";
		out << "        \"bridges\": " << r.bridges << ",\n";
		out << "        \"max_nontrivial_abs_lambda\": " << r.max_nontrivial_abs_lambda << ",\n";
		out << "        \"walk_spectral_radius\": " << r.walk_spectral_radius << ",\n";
		out << "        \"lazy_l2_error_step16\": " << r.lazy_l2_step16 << ",\n";
		out << "        \"lazy_steps_to_l2_1e3\": " << r.lazy_steps_to_1e3 << "\n";
		out << "      }" << (i + 1 < p_s2.mixing_rows.size() ? "," : "") << "\n";
	}
	out << "    ]\n";
	out << "  },\n";
	out << "  \"suite3_so3q_vs_super_fibonacci\": {\n";
	out << "    \"p5_reduced_rotations_verified\": " << p_s3.p5_total_rotations << ",\n";
	out << "    \"p13_reduced_rotations_verified\": " << p_s3.p13_total_rotations << ",\n";
	out << "    \"sh25_orthonormality_max_gram_err\": " << std::scientific << p_s3.sh25_gram_max_err << std::fixed << ",\n";
	out << "    \"hecke_operator_spectral_norms\": [\n";
	for (size_t i = 0; i < p_s3.hecke_norms.size(); ++i) {
		const HeckeNormEntry &h = p_s3.hecke_norms[i];
		out << "      { \"p\": " << h.p << ", \"harmonic_degree_l\": " << h.l
			<< ", \"operator_norm\": " << h.operator_norm
			<< ", \"ramanujan_bound\": " << h.ramanujan_bound << " }"
			<< (i + 1 < p_s3.hecke_norms.size() ? "," : "") << "\n";
	}
	out << "    ],\n";
	out << "    \"equal_n_so3_benchmarks\": [\n";
	for (size_t i = 0; i < p_s3.sample_comparisons.size(); ++i) {
		const So3SampleMetrics &m = p_s3.sample_comparisons[i];
		out << "      {\n";
		out << "        \"method\": \"" << m.method << "\",\n";
		out << "        \"n\": " << m.n << ",\n";
		out << "        \"exact_rational_zero_float\": " << (m.exact_rational ? "true" : "false") << ",\n";
		out << "        \"min_pairwise_so3_angle_deg\": " << m.min_pairwise_angle_deg << ",\n";
		out << "        \"mean_nearest_so3_angle_deg\": " << m.mean_nearest_angle_deg << ",\n";
		out << "        \"zh3_quadrature_rmse_iso\": " << m.zh3_rmse_iso << ",\n";
		out << "        \"sh9_quadrature_rmse_iso\": " << m.sh9_rmse_iso << ",\n";
		out << "        \"sh25_quadrature_rmse_iso\": " << m.sh25_rmse_iso << ",\n";
		out << "        \"sh9_quadrature_rmse_rational_probe\": " << m.sh9_rmse_rational_probe << ",\n";
		out << "        \"sh25_quadrature_rmse_rational_probe\": " << m.sh25_rmse_rational_probe << "\n";
		out << "      }" << (i + 1 < p_s3.sample_comparisons.size() ? "," : "") << "\n";
	}
	out << "    ]\n";
	out << "  },\n";
	out << "  \"suite4_negative_mutation_controls\": [\n";
	for (size_t i = 0; i < p_s4.size(); ++i) {
		out << "    { \"name\": \"" << p_s4[i].name << "\", \"caught\": "
			<< (p_s4[i].caught ? "true" : "false")
			<< ", \"detail\": \"" << p_s4[i].detail << "\" }"
			<< (i + 1 < p_s4.size() ? "," : "") << "\n";
	}
	out << "  ],\n";
	out << "  \"decision_summary\": {\n";
	out << "    \"projective_lps_expander_graphs\": \"ADOPT_CANDIDATE\",\n";
	out << "    \"exact_rational_so3q_and_markov_probe_transitions\": \"ADOPT_CANDIDATE\",\n";
	out << "    \"static_arbitrary_n_float_so3_minimum_spacing\": \"HOLD_KEEP_SUPER_FIBONACCI\"\n";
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
	const std::vector<MutationControlRecord> s4 = run_suite4(harness);
	harness.check(s4.size() == 10U, "Suite4: executed all 10 live negative mutation controls");

	if (!json_out_path.empty()) {
		harness.check(write_results_json(json_out_path, harness, s1, s2, s3, s4),
				"Emit structured results JSON to " + json_out_path);
	}

	std::cout << std::fixed << std::setprecision(6);
	std::cout << "[Suite 1] Primes 1(mod 4) verified: " << s1.primes_1mod4_checked
			  << ", non-1(mod 4) primes refused: " << s1.primes_rejected_checked
			  << ", composites refused: " << s1.composites_rejected_checked << "\n";
	std::cout << "[Suite 2] LPS Y^{p,q} graphs audited: " << s2.graphs_audited
			  << ", zero-bridge: " << s2.zero_bridge_graphs
			  << ", Ramanujan-verified: " << s2.ramanujan_verified_graphs
			  << ", max |lambda_2|/(2*sqrt(p)): " << s2.worst_lambda_to_bound_ratio << "\n";
	std::cout << "[Suite 3] Exact SO(3,Q) rotations verified: p=5 -> " << s3.p5_total_rotations
			  << ", p=13 -> " << s3.p13_total_rotations
			  << ", SH25 Gram err: " << std::scientific << s3.sh25_gram_max_err << std::fixed << "\n";
	for (const So3SampleMetrics &m : s3.sample_comparisons) {
		std::cout << "  N=" << std::setw(3) << m.n << " | " << std::setw(26) << std::left << m.method << std::right
				  << " | minAngle=" << std::setw(7) << std::setprecision(3) << m.min_pairwise_angle_deg << " deg"
				  << " | SH9_RMSE=" << std::setprecision(6) << m.sh9_rmse_iso
				  << " | SH25_RMSE=" << m.sh25_rmse_iso << "\n";
	}
	int caught_count = 0;
	for (const MutationControlRecord &rec : s4) {
		if (rec.caught) {
			++caught_count;
		}
	}
	std::cout << "[Suite 4] Live -DNDEBUG negative mutations caught: " << caught_count << "/" << s4.size() << "\n";
	std::cout << "[Total] Assertions: " << harness.assertions << ", Failures: " << harness.failures << "\n";

	return (harness.failures == 0) ? 0 : 1;
}
