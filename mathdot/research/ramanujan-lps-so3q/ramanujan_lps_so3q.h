/**************************************************************************/
/*  ramanujan_lps_so3q.h                                                  */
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

// Pure-integer C++17 reference header for GL_2 Ramanujan-Petersson spectral
// geometry:
//   1. Jacobi-Lipschitz generator solver S_p for odd primes p == 1 (mod 4).
//   2. Homogeneous projective-line P^1(F_q) Lubotzky-Phillips-Sarnak (LPS)
//      Ramanujan Schreier multigraph builder Y^{p, q}.
//   3. Exact rational Lipschitz-quaternion 3D rotations RationalRotation3 in
//      SO(3, Q) (zero floats, zero libm) and non-backtracking Hecke trees.

#include <algorithm>
#include <array>
#include <cstdint>
#include <limits>
#include <utility>
#include <vector>

namespace mathdot_ramanujan {

inline constexpr int kMaxGeneratorPrime = 65537;
inline constexpr int kMaxProjectivePrime = 16384;

inline bool is_prime_i64(int64_t p_n) {
	if (p_n < 2) {
		return false;
	}
	if (p_n == 2 || p_n == 3) {
		return true;
	}
	if ((p_n % 2) == 0 || (p_n % 3) == 0) {
		return false;
	}
	for (int64_t d = 5; d <= p_n / d; d += 6) {
		if ((p_n % d) == 0 || (p_n % (d + 2)) == 0) {
			return false;
		}
	}
	return true;
}

inline bool is_odd_prime_1mod4(int64_t p_n) {
	return p_n >= 5 && (p_n % 4) == 1 && is_prime_i64(p_n);
}

inline int64_t isqrt_i64(int64_t p_n) {
	if (p_n <= 0) {
		return 0;
	}
	int64_t lo = 0;
	int64_t hi = std::min<int64_t>(p_n, 3037000499LL);
	while (lo < hi) {
		const int64_t mid = lo + (hi - lo + 1) / 2;
		if (mid <= p_n / mid) {
			lo = mid;
		} else {
			hi = mid - 1;
		}
	}
	return lo;
}

inline unsigned __int128 abs_u128(__int128 p_x) {
	if (p_x >= 0) {
		return static_cast<unsigned __int128>(p_x);
	}
	return static_cast<unsigned __int128>(-(p_x + 1)) + 1U;
}

inline unsigned __int128 gcd_u128(unsigned __int128 p_a, unsigned __int128 p_b) {
	while (p_b != 0) {
		const unsigned __int128 r = p_a % p_b;
		p_a = p_b;
		p_b = r;
	}
	return p_a;
}

inline int64_t mod_pos_i64(int64_t p_x, int64_t p_mod) {
	const int64_t r = p_x % p_mod;
	return (r < 0) ? (r + p_mod) : r;
}

inline bool mod_inv_i64(int64_t p_a, int64_t p_mod, int64_t &r_inv) {
	if (p_mod <= 1) {
		return false;
	}
	int64_t t = 0;
	int64_t new_t = 1;
	int64_t r = p_mod;
	int64_t new_r = mod_pos_i64(p_a, p_mod);
	while (new_r != 0) {
		const int64_t q = r / new_r;
		const int64_t next_t = t - q * new_t;
		t = new_t;
		new_t = next_t;
		const int64_t next_r = r - q * new_r;
		r = new_r;
		new_r = next_r;
	}
	if (r != 1) {
		return false;
	}
	if (t < 0) {
		t += p_mod;
	}
	r_inv = t;
	return ((mod_pos_i64(p_a, p_mod) * r_inv) % p_mod) == 1;
}

inline bool find_sqrt_minus_one_mod_q(int64_t p_q, int64_t &r_iota) {
	if (!is_odd_prime_1mod4(p_q) || p_q > kMaxGeneratorPrime) {
		return false;
	}
	for (int64_t cand = 1; cand <= (p_q - 1) / 2; ++cand) {
		if (((cand * cand) % p_q) == (p_q - 1)) {
			r_iota = cand;
			return true;
		}
	}
	return false;
}

struct LipschitzGen {
	int64_t a0 = 0;
	int64_t a1 = 0;
	int64_t a2 = 0;
	int64_t a3 = 0;
	int inv_idx = -1;

	bool operator<(const LipschitzGen &p_other) const {
		if (a0 != p_other.a0) {
			return a0 < p_other.a0;
		}
		if (a1 != p_other.a1) {
			return a1 < p_other.a1;
		}
		if (a2 != p_other.a2) {
			return a2 < p_other.a2;
		}
		return a3 < p_other.a3;
	}
};

// Solves the canonical LPS generator set S_p of size p + 1 for an odd prime
// p == 1 (mod 4): a0^2 + a1^2 + a2^2 + a3^2 == p with a0 > 0 odd and
// a1, a2, a3 even. Fails closed on composites, p <= 2, or p == 3 (mod 4).
inline bool solve_lps_generators(int p_prime, std::vector<LipschitzGen> &r_gens) {
	r_gens.clear();
	if (p_prime < 5 || p_prime > kMaxGeneratorPrime || !is_odd_prime_1mod4(p_prime)) {
		return false;
	}

	const int64_t p = static_cast<int64_t>(p_prime);
	r_gens.reserve(static_cast<size_t>(p_prime + 1));

	for (int64_t a0 = 1; a0 * a0 <= p; a0 += 2) {
		const int64_t rem1 = p - a0 * a0;
		int64_t m1 = isqrt_i64(rem1);
		if ((m1 & 1LL) != 0) {
			--m1;
		}
		for (int64_t a1 = -m1; a1 <= m1; a1 += 2) {
			const int64_t rem2 = rem1 - a1 * a1;
			int64_t m2 = isqrt_i64(rem2);
			if ((m2 & 1LL) != 0) {
				--m2;
			}
			for (int64_t a2 = -m2; a2 <= m2; a2 += 2) {
				const int64_t rem3 = rem2 - a2 * a2;
				const int64_t a3 = isqrt_i64(rem3);
				if (a3 * a3 == rem3 && (a3 % 2) == 0) {
					if (a3 == 0) {
						r_gens.push_back(LipschitzGen{ a0, a1, a2, 0, -1 });
					} else {
						r_gens.push_back(LipschitzGen{ a0, a1, a2, -a3, -1 });
						r_gens.push_back(LipschitzGen{ a0, a1, a2, a3, -1 });
					}
				}
			}
		}
	}

	if (static_cast<int>(r_gens.size()) != p_prime + 1) {
		r_gens.clear();
		return false;
	}

	std::sort(r_gens.begin(), r_gens.end());
	for (int idx = 0; idx < p_prime + 1; ++idx) {
		const LipschitzGen conj_key{
			r_gens[static_cast<size_t>(idx)].a0,
			-r_gens[static_cast<size_t>(idx)].a1,
			-r_gens[static_cast<size_t>(idx)].a2,
			-r_gens[static_cast<size_t>(idx)].a3,
			-1
		};
		const auto it = std::lower_bound(r_gens.begin(), r_gens.end(), conj_key);
		if (it == r_gens.end() ||
				it->a0 != conj_key.a0 ||
				it->a1 != conj_key.a1 ||
				it->a2 != conj_key.a2 ||
				it->a3 != conj_key.a3) {
			r_gens.clear();
			return false;
		}
		const int conj_idx = static_cast<int>(it - r_gens.begin());
		if (conj_idx == idx) {
			r_gens.clear();
			return false;
		}
		r_gens[static_cast<size_t>(idx)].inv_idx = conj_idx;
	}

	return true;
}

struct LpsProjectiveGraph {
	int p = 0;
	int q = 0;
	int64_t iota = 0;
	int num_vertices = 0; // N = q + 1: 0..(q-1) for [x:1], q for [1:0] = infinity.
	std::vector<LipschitzGen> generators;
	std::vector<int> dart_target; // Size (q + 1) * (p + 1).
	std::vector<std::pair<int, int>> edges; // Size (q + 1) * (p + 1) / 2, u <= v.
	std::vector<int> adj; // Dense symmetric adjacency matrix, size (q + 1)^2.

	int at(int p_u, int p_v) const {
		return adj[static_cast<size_t>(p_u) * static_cast<size_t>(num_vertices) + static_cast<size_t>(p_v)];
	}
};

inline int projective_mobius_step(
		int64_t p_m00,
		int64_t p_m01,
		int64_t p_m10,
		int64_t p_m11,
		int64_t p_q,
		int p_vertex) {
	if (p_vertex < 0 || p_vertex > static_cast<int>(p_q)) {
		return -1;
	}
	const int64_t u = (p_vertex < static_cast<int>(p_q)) ? static_cast<int64_t>(p_vertex) : 1LL;
	const int64_t w = (p_vertex < static_cast<int>(p_q)) ? 1LL : 0LL;

	const int64_t num = mod_pos_i64(p_m00 * u + p_m01 * w, p_q);
	const int64_t den = mod_pos_i64(p_m10 * u + p_m11 * w, p_q);
	if (num == 0 && den == 0) {
		return -1;
	}
	if (den == 0) {
		return static_cast<int>(p_q);
	}
	int64_t inv_den = 0;
	if (!mod_inv_i64(den, p_q, inv_den)) {
		return -1;
	}
	return static_cast<int>((num * inv_den) % p_q);
}

// Builds the (p + 1)-regular projective-line LPS Ramanujan Schreier multigraph
// Y^{p, q} on P^1(F_q) (N = q + 1 vertices). Fails closed if p == q, either
// input is composite, or either input fails == 1 (mod 4).
inline bool build_lps_projective_graph(int p_p, int p_q, LpsProjectiveGraph &r_graph) {
	r_graph = LpsProjectiveGraph{};
	if (p_p == p_q ||
			p_p < 5 || p_p > 4096 ||
			p_q < 5 || p_q > kMaxProjectivePrime ||
			!is_odd_prime_1mod4(p_p) ||
			!is_odd_prime_1mod4(p_q)) {
		return false;
	}

	std::vector<LipschitzGen> gens;
	if (!solve_lps_generators(p_p, gens)) {
		return false;
	}

	int64_t iota = 0;
	if (!find_sqrt_minus_one_mod_q(p_q, iota)) {
		return false;
	}

	const int64_t q64 = static_cast<int64_t>(p_q);
	const int degree = p_p + 1;
	const int n_verts = p_q + 1;

	struct Mat2Fq {
		int64_t m00 = 0;
		int64_t m01 = 0;
		int64_t m10 = 0;
		int64_t m11 = 0;
	};
	std::vector<Mat2Fq> mats(static_cast<size_t>(degree));
	for (int g_idx = 0; g_idx < degree; ++g_idx) {
		const LipschitzGen &g = gens[static_cast<size_t>(g_idx)];
		Mat2Fq m;
		m.m00 = mod_pos_i64(g.a0 + iota * g.a1, q64);
		m.m01 = mod_pos_i64(g.a2 + iota * g.a3, q64);
		m.m10 = mod_pos_i64(-g.a2 + iota * g.a3, q64);
		m.m11 = mod_pos_i64(g.a0 - iota * g.a1, q64);
		const int64_t det = mod_pos_i64(m.m00 * m.m11 - m.m01 * m.m10, q64);
		if (det == 0) {
			return false;
		}
		mats[static_cast<size_t>(g_idx)] = m;
	}

	std::vector<int> darts(static_cast<size_t>(n_verts) * static_cast<size_t>(degree), -1);
	for (int v = 0; v < n_verts; ++v) {
		for (int g_idx = 0; g_idx < degree; ++g_idx) {
			const Mat2Fq &m = mats[static_cast<size_t>(g_idx)];
			const int target = projective_mobius_step(m.m00, m.m01, m.m10, m.m11, q64, v);
			if (target < 0 || target >= n_verts) {
				return false;
			}
			darts[static_cast<size_t>(v) * static_cast<size_t>(degree) + static_cast<size_t>(g_idx)] = target;
		}
	}

	std::vector<std::pair<int, int>> edges;
	edges.reserve(static_cast<size_t>(n_verts) * static_cast<size_t>(degree) / 2U);
	std::vector<int> adj(static_cast<size_t>(n_verts) * static_cast<size_t>(n_verts), 0);

	for (int v = 0; v < n_verts; ++v) {
		for (int g_idx = 0; g_idx < degree; ++g_idx) {
			const int w = darts[static_cast<size_t>(v) * static_cast<size_t>(degree) + static_cast<size_t>(g_idx)];
			const int inv_idx = gens[static_cast<size_t>(g_idx)].inv_idx;
			const int back = darts[static_cast<size_t>(w) * static_cast<size_t>(degree) + static_cast<size_t>(inv_idx)];
			if (back != v) {
				return false;
			}
			if (std::make_pair(v, g_idx) < std::make_pair(w, inv_idx)) {
				const int u0 = std::min(v, w);
				const int u1 = std::max(v, w);
				edges.emplace_back(u0, u1);
				// Each undirected edge {u0, u1} adds +1 to adj[u0, u1] and +1 to
				// adj[u1, u0]; for an undirected self-loop u0 == u1 this adds +2 to
				// adj[u0, u0], matching the two distinct conjugate darts (u0, g) and
				// (u0, conj(g)) in S_p.
				adj[static_cast<size_t>(u0) * static_cast<size_t>(n_verts) + static_cast<size_t>(u1)] += 1;
				adj[static_cast<size_t>(u1) * static_cast<size_t>(n_verts) + static_cast<size_t>(u0)] += 1;
			}
		}
	}

	if (edges.size() != static_cast<size_t>(n_verts) * static_cast<size_t>(degree) / 2U) {
		return false;
	}

	r_graph.p = p_p;
	r_graph.q = p_q;
	r_graph.iota = iota;
	r_graph.num_vertices = n_verts;
	r_graph.generators = std::move(gens);
	r_graph.dart_target = std::move(darts);
	r_graph.edges = std::move(edges);
	r_graph.adj = std::move(adj);
	return true;
}

// Exact rational 3D rotation R = (1 / denom) * numer in SO(3, Q), stored in
// row-major order with zero floating-point operations.
struct RationalRotation3 {
	int64_t numer[9] = { 1, 0, 0, 0, 1, 0, 0, 0, 1 };
	int64_t denom = 1;

	static RationalRotation3 identity() {
		return RationalRotation3{};
	}

	bool operator==(const RationalRotation3 &p_other) const {
		if (denom != p_other.denom) {
			return false;
		}
		for (int i = 0; i < 9; ++i) {
			if (numer[i] != p_other.numer[i]) {
				return false;
			}
		}
		return true;
	}

	bool operator<(const RationalRotation3 &p_other) const {
		if (denom != p_other.denom) {
			return denom < p_other.denom;
		}
		for (int i = 0; i < 9; ++i) {
			if (numer[i] != p_other.numer[i]) {
				return numer[i] < p_other.numer[i];
			}
		}
		return false;
	}

	RationalRotation3 inverse() const {
		RationalRotation3 inv;
		inv.denom = denom;
		for (int r = 0; r < 3; ++r) {
			for (int c = 0; c < 3; ++c) {
				inv.numer[3 * r + c] = numer[3 * c + r];
			}
		}
		return inv;
	}

	bool is_reduced() const {
		if (denom <= 0) {
			return false;
		}
		unsigned __int128 g = static_cast<unsigned __int128>(denom);
		for (int i = 0; i < 9; ++i) {
			g = gcd_u128(g, abs_u128(static_cast<__int128>(numer[i])));
		}
		return g == 1U;
	}

	// Exact integer verification of M^T M == denom^2 I_3 and det(M) == denom^3
	// using overflow-safe 128-bit unsigned/signed arithmetic across all valid
	// positive int64_t denominators.
	bool is_exact_so3() const {
		if (denom <= 0) {
			return false;
		}
		const __int128 d = static_cast<__int128>(denom);
		for (int i = 0; i < 9; ++i) {
			const __int128 v = static_cast<__int128>(numer[i]);
			if (v < -d || v > d) {
				return false;
			}
		}

		const unsigned __int128 du = static_cast<unsigned __int128>(denom);
		const unsigned __int128 d2 = du * du;

		// Verify M^T M == d^2 I_3 without signed 128-bit overflow (3 * d^2 < 2^128).
		for (int c0 = 0; c0 < 3; ++c0) {
			for (int c1 = c0; c1 < 3; ++c1) {
				unsigned __int128 pos_sum = 0;
				unsigned __int128 neg_sum = 0;
				for (int r = 0; r < 3; ++r) {
					const __int128 a = static_cast<__int128>(numer[3 * r + c0]);
					const __int128 b = static_cast<__int128>(numer[3 * r + c1]);
					const __int128 prod = a * b;
					if (prod >= 0) {
						pos_sum += static_cast<unsigned __int128>(prod);
					} else {
						neg_sum += abs_u128(prod);
					}
				}
				if (c0 == c1) {
					if (neg_sum != 0 || pos_sum != d2) {
						return false;
					}
				} else {
					if (pos_sum != neg_sum) {
						return false;
					}
				}
			}
		}

		// For any M with M^T M == d^2 I_3, det(M) == +d^3 iff row_0 x row_1 == d * row_2.
		const int cross_idx[3][2] = { { 1, 2 }, { 2, 0 }, { 0, 1 } };
		for (int k = 0; k < 3; ++k) {
			const int i = cross_idx[k][0];
			const int j = cross_idx[k][1];
			const __int128 p1 = static_cast<__int128>(numer[i]) * static_cast<__int128>(numer[3 + j]);
			const __int128 p2 = -static_cast<__int128>(numer[j]) * static_cast<__int128>(numer[3 + i]);
			const __int128 rhs = d * static_cast<__int128>(numer[6 + k]);

			unsigned __int128 lhs_pos = 0;
			unsigned __int128 lhs_neg = 0;
			if (p1 >= 0) {
				lhs_pos += static_cast<unsigned __int128>(p1);
			} else {
				lhs_neg += abs_u128(p1);
			}
			if (p2 >= 0) {
				lhs_pos += static_cast<unsigned __int128>(p2);
			} else {
				lhs_neg += abs_u128(p2);
			}
			if (rhs >= 0) {
				lhs_neg += static_cast<unsigned __int128>(rhs);
			} else {
				lhs_pos += abs_u128(rhs);
			}
			if (lhs_pos != lhs_neg) {
				return false;
			}
		}

		// Direct cubic Sarrus determinant cross-check whenever 6 * d^3 < 2^127.
		if (denom <= 3000000000000LL) {
			const __int128 m00 = numer[0];
			const __int128 m01 = numer[1];
			const __int128 m02 = numer[2];
			const __int128 m10 = numer[3];
			const __int128 m11 = numer[4];
			const __int128 m12 = numer[5];
			const __int128 m20 = numer[6];
			const __int128 m21 = numer[7];
			const __int128 m22 = numer[8];
			const __int128 det =
					m00 * (m11 * m22 - m12 * m21) -
					m01 * (m10 * m22 - m12 * m20) +
					m02 * (m10 * m21 - m11 * m20);
			if (det != d * d * d) {
				return false;
			}
		}

		return true;
	}

	static bool reduce_from_i128(const __int128 p_num[9], __int128 p_den, RationalRotation3 &r_out) {
		if (p_den <= 0) {
			return false;
		}
		unsigned __int128 g = static_cast<unsigned __int128>(p_den);
		for (int i = 0; i < 9; ++i) {
			g = gcd_u128(g, abs_u128(p_num[i]));
		}
		if (g == 0) {
			return false;
		}
		const __int128 sg = static_cast<__int128>(g);
		const __int128 red_den = p_den / sg;
		const __int128 max_i64 = static_cast<__int128>(std::numeric_limits<int64_t>::max());
		if (red_den <= 0 || red_den > max_i64) {
			return false;
		}
		RationalRotation3 tmp;
		tmp.denom = static_cast<int64_t>(red_den);
		for (int i = 0; i < 9; ++i) {
			const __int128 red_n = p_num[i] / sg;
			if (red_n < -max_i64 || red_n > max_i64) {
				return false;
			}
			tmp.numer[i] = static_cast<int64_t>(red_n);
		}
		r_out = tmp;
		return true;
	}

	// Builds the exact rational rotation v -> q v q^{-1} from a nonzero integer
	// quaternion q = (w, x, y, z).
	static bool from_quaternion_i64(int64_t p_w, int64_t p_x, int64_t p_y, int64_t p_z, RationalRotation3 &r_out) {
		const __int128 max_in = 1000000000000000000LL; // 1e18 -> 4 * max_in^2 < 2^127.
		const __int128 w = static_cast<__int128>(p_w);
		const __int128 x = static_cast<__int128>(p_x);
		const __int128 y = static_cast<__int128>(p_y);
		const __int128 z = static_cast<__int128>(p_z);
		if (w < -max_in || w > max_in ||
				x < -max_in || x > max_in ||
				y < -max_in || y > max_in ||
				z < -max_in || z > max_in) {
			return false;
		}
		const __int128 ww = w * w;
		const __int128 xx = x * x;
		const __int128 yy = y * y;
		const __int128 zz = z * z;
		const __int128 den = ww + xx + yy + zz;
		if (den <= 0) {
			return false;
		}
		const __int128 num[9] = {
			ww + xx - yy - zz,
			2 * (x * y - w * z),
			2 * (x * z + w * y),
			2 * (x * y + w * z),
			ww - xx + yy - zz,
			2 * (y * z - w * x),
			2 * (x * z - w * y),
			2 * (y * z + w * x),
			ww - xx - yy + zz
		};
		return reduce_from_i128(num, den, r_out);
	}

	static bool compose(const RationalRotation3 &p_a, const RationalRotation3 &p_b, RationalRotation3 &r_out) {
		if (p_a.denom <= 0 || p_b.denom <= 0) {
			return false;
		}
		unsigned __int128 max_a = static_cast<unsigned __int128>(p_a.denom);
		unsigned __int128 max_b = static_cast<unsigned __int128>(p_b.denom);
		for (int i = 0; i < 9; ++i) {
			max_a = std::max(max_a, abs_u128(static_cast<__int128>(p_a.numer[i])));
			max_b = std::max(max_b, abs_u128(static_cast<__int128>(p_b.numer[i])));
		}
		const unsigned __int128 safe_limit = (static_cast<unsigned __int128>(1) << 126) / 4U;
		if (max_b > 0 && max_a > safe_limit / max_b) {
			return false;
		}

		__int128 prod_num[9] = {};
		for (int r = 0; r < 3; ++r) {
			for (int c = 0; c < 3; ++c) {
				__int128 acc = 0;
				for (int k = 0; k < 3; ++k) {
					acc += static_cast<__int128>(p_a.numer[3 * r + k]) *
							static_cast<__int128>(p_b.numer[3 * k + c]);
				}
				prod_num[3 * r + c] = acc;
			}
		}
		const __int128 prod_den = static_cast<__int128>(p_a.denom) * static_cast<__int128>(p_b.denom);
		return reduce_from_i128(prod_num, prod_den, r_out);
	}

	// Deterministic nearest-integer Euclidean rounding (half-away-from-zero) of
	// (1 / denom) * numer * v with zero floating-point operations.
	bool rotate_i64_nearest(int64_t p_vx, int64_t p_vy, int64_t p_vz, std::array<int64_t, 3> &r_out) const {
		if (denom <= 0) {
			return false;
		}
		const __int128 d = static_cast<__int128>(denom);
		unsigned __int128 max_m = static_cast<unsigned __int128>(denom);
		for (int i = 0; i < 9; ++i) {
			max_m = std::max(max_m, abs_u128(static_cast<__int128>(numer[i])));
		}
		const unsigned __int128 max_v = std::max({
				abs_u128(static_cast<__int128>(p_vx)),
				abs_u128(static_cast<__int128>(p_vy)),
				abs_u128(static_cast<__int128>(p_vz)) });
		const unsigned __int128 safe_limit = (static_cast<unsigned __int128>(1) << 126) / 4U;
		if (max_v > 0 && max_m > safe_limit / max_v) {
			return false;
		}

		const __int128 v[3] = { p_vx, p_vy, p_vz };
		const __int128 max_i64 = static_cast<__int128>(std::numeric_limits<int64_t>::max());
		for (int r = 0; r < 3; ++r) {
			const __int128 num =
					static_cast<__int128>(numer[3 * r + 0]) * v[0] +
					static_cast<__int128>(numer[3 * r + 1]) * v[1] +
					static_cast<__int128>(numer[3 * r + 2]) * v[2];
			__int128 q = num / d;
			const __int128 rem = num % d;
			if (rem >= 0) {
				if (rem >= d - rem) {
					++q;
				}
			} else {
				const __int128 pos_rem = -rem;
				if (pos_rem >= d - pos_rem) {
					--q;
				}
			}
			if (q < -max_i64 || q > max_i64) {
				return false;
			}
			r_out[static_cast<size_t>(r)] = static_cast<int64_t>(q);
		}
		return true;
	}
};

// Generates non-backtracking Hecke shells 0..p_max_depth in SO(3, Q) for an
// odd prime p == 1 (mod 4):
//   |shell[0]| = 1, |shell[L]| = (p + 1) * p^(L - 1) for L >= 1.
inline bool generate_nonbacktracking_hecke_shells(
		int p_prime,
		int p_max_depth,
		std::vector<std::vector<RationalRotation3>> &r_shells) {
	r_shells.clear();
	if (p_max_depth < 0 || p_max_depth > 16) {
		return false;
	}
	std::vector<LipschitzGen> gens;
	if (!solve_lps_generators(p_prime, gens)) {
		return false;
	}
	const int degree = p_prime + 1;
	std::vector<RationalRotation3> gen_rots(static_cast<size_t>(degree));
	for (int g_idx = 0; g_idx < degree; ++g_idx) {
		const LipschitzGen &g = gens[static_cast<size_t>(g_idx)];
		if (!RationalRotation3::from_quaternion_i64(g.a0, g.a1, g.a2, g.a3, gen_rots[static_cast<size_t>(g_idx)])) {
			return false;
		}
	}

	r_shells.resize(static_cast<size_t>(p_max_depth + 1));
	r_shells[0].push_back(RationalRotation3::identity());
	if (p_max_depth == 0) {
		return true;
	}

	struct FrontierEntry {
		RationalRotation3 rot;
		int last_gen = -1;
	};
	std::vector<FrontierEntry> frontier;
	frontier.reserve(static_cast<size_t>(degree));
	r_shells[1].reserve(static_cast<size_t>(degree));
	for (int g_idx = 0; g_idx < degree; ++g_idx) {
		r_shells[1].push_back(gen_rots[static_cast<size_t>(g_idx)]);
		frontier.push_back(FrontierEntry{ gen_rots[static_cast<size_t>(g_idx)], g_idx });
	}

	for (int depth = 2; depth <= p_max_depth; ++depth) {
		if (frontier.size() > 200000U / static_cast<size_t>(p_prime)) {
			r_shells.clear();
			return false;
		}
		const size_t next_count = frontier.size() * static_cast<size_t>(p_prime);
		std::vector<FrontierEntry> next_frontier;
		next_frontier.reserve(next_count);
		r_shells[static_cast<size_t>(depth)].reserve(next_count);

		for (const FrontierEntry &node : frontier) {
			const int forbidden_idx = gens[static_cast<size_t>(node.last_gen)].inv_idx;
			for (int g_idx = 0; g_idx < degree; ++g_idx) {
				if (g_idx == forbidden_idx) {
					continue;
				}
				RationalRotation3 child;
				if (!RationalRotation3::compose(node.rot, gen_rots[static_cast<size_t>(g_idx)], child)) {
					r_shells.clear();
					return false;
				}
				r_shells[static_cast<size_t>(depth)].push_back(child);
				next_frontier.push_back(FrontierEntry{ child, g_idx });
			}
		}
		frontier = std::move(next_frontier);
	}

	return true;
}

} // namespace mathdot_ramanujan
