/**************************************************************************/
/*  nedo_optimizer.h                                                      */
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

// Pure C++17 reference header for the Neural Deformable Optimizer (NeDO)
// incremental-potential study (Zhou, Zhou, Cao, Macklin & Chen,
// arXiv:2612.31513v2, 22 Dec 2026):
//   1. Implicit-Euler incremental potential G(X):
//        G(X) = 1/(2 h^2) ||X - Y||_M^2
//             + E_stretch(X)         (codimensional Stable Neo-Hookean)
//             + E_bend(X)            (discrete 3D hinge dihedral energy)
//             + E_cubic_contact(X)   (C^2 cubic penalty k_c max(r_c - d, 0)^3)
//      with exact analytic gradient grad_X G(X).
//   2. Vertex Block Descent (VBD, Chen et al. 2024) adaptive gravity
//      warm-start initialization.
//   3. Planar Divide-and-Truncate (DAT, Chen et al. 2026) penetration-free
//      sphere and half-space truncation operator T(Delta X).
//   4. SO(3)-equivariant vector-channel NeDO-v2 iterative optimizer
//      (k_his = 3, mesh-wide RMS(g^(k)) gradient window normalization,
//      post-DAT Delta x_applied / s^(k-1) history normalization, 1-hop
//      mesh-edge mean aggregation n = 1, multiplicative global scale
//      s^(k) = s^(k-1) exp(l^(k)), Section-5 secant preconditioning +
//      CG-momentum + 1-hop multi-band weights, and optional monotone
//      G-descent safeguard) plus controlled ablation flags reproducing
//      Table 2 and Appendix D Table 5 failure modes.

#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <limits>
#include <utility>
#include <vector>

namespace mathdot_nedo {

inline constexpr double kPi = 3.14159265358979323846264338327950288;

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

	Vec3 &operator*=(double p_s) {
		x *= p_s;
		y *= p_s;
		z *= p_s;
		return *this;
	}
};

inline Vec3 operator*(double p_s, const Vec3 &p_v) {
	return Vec3(p_s * p_v.x, p_s * p_v.y, p_s * p_v.z);
}

inline double dot(const Vec3 &p_a, const Vec3 &p_b) {
	return p_a.x * p_b.x + p_a.y * p_b.y + p_a.z * p_b.z;
}

inline Vec3 cross(const Vec3 &p_a, const Vec3 &p_b) {
	return Vec3(
			p_a.y * p_b.z - p_a.z * p_b.y,
			p_a.z * p_b.x - p_a.x * p_b.z,
			p_a.x * p_b.y - p_a.y * p_b.x);
}

inline double norm2(const Vec3 &p_v) {
	return dot(p_v, p_v);
}

inline double norm(const Vec3 &p_v) {
	return std::sqrt(norm2(p_v));
}

struct Mat3 {
	double m[3][3] = {
		{ 1.0, 0.0, 0.0 },
		{ 0.0, 1.0, 0.0 },
		{ 0.0, 0.0, 1.0 }
	};

	static Mat3 zero() {
		Mat3 r;
		for (int i = 0; i < 3; ++i) {
			for (int j = 0; j < 3; ++j) {
				r.m[i][j] = 0.0;
			}
		}
		return r;
	}

	static Mat3 identity() {
		return Mat3();
	}

	static Mat3 from_axis_angle(const Vec3 &p_axis, double p_angle_rad) {
		const double len = norm(p_axis);
		if (len < 1e-15) {
			return identity();
		}
		const Vec3 u = p_axis / len;
		const double c = std::cos(p_angle_rad);
		const double s = std::sin(p_angle_rad);
		const double t = 1.0 - c;
		Mat3 r;
		r.m[0][0] = t * u.x * u.x + c;
		r.m[0][1] = t * u.x * u.y - s * u.z;
		r.m[0][2] = t * u.x * u.z + s * u.y;
		r.m[1][0] = t * u.y * u.x + s * u.z;
		r.m[1][1] = t * u.y * u.y + c;
		r.m[1][2] = t * u.y * u.z - s * u.x;
		r.m[2][0] = t * u.z * u.x - s * u.y;
		r.m[2][1] = t * u.z * u.y + s * u.x;
		r.m[2][2] = t * u.z * u.z + c;
		return r;
	}

	Vec3 mul_vec(const Vec3 &p_v) const {
		return Vec3(
				m[0][0] * p_v.x + m[0][1] * p_v.y + m[0][2] * p_v.z,
				m[1][0] * p_v.x + m[1][1] * p_v.y + m[1][2] * p_v.z,
				m[2][0] * p_v.x + m[2][1] * p_v.y + m[2][2] * p_v.z);
	}

	double trace() const {
		return m[0][0] + m[1][1] + m[2][2];
	}
};

struct TriangleRestData {
	int i0 = 0;
	int i1 = 0;
	int i2 = 0;
	double rest_area = 0.0;
	// Inverse 2x2 rest edge matrix D_m^{-1}.
	double b00 = 0.0;
	double b01 = 0.0;
	double b10 = 0.0;
	double b11 = 0.0;
};

struct HingeRestData {
	// Shared interior edge (i0, i1) and opposite wing vertices (i2, i3)
	// oriented so n1 = (x1 - x0) x (x2 - x0) and n2 = (x3 - x0) x (x1 - x0)
	// align when flat.
	int i0 = 0;
	int i1 = 0;
	int i2 = 0;
	int i3 = 0;
	double rest_angle = 0.0;
	double geom_weight = 0.0; // 3 * L_0^2 / (A_1 + A_2)
};

struct SphereCollider {
	Vec3 center = Vec3(0.0, 0.0, 0.0);
	double radius = 0.0;
};

struct PlaneCollider {
	Vec3 normal = Vec3(0.0, 0.0, 1.0); // Unit outward normal: signed d(x) = dot(n, x) - offset.
	double offset = 0.0;
};

struct DeformableParams {
	double dt = 1.0 / 120.0;
	Vec3 gravity = Vec3(0.0, 0.0, -9.81);
	double mu = 20.0; // Membrane shear modulus.
	double lambda = 40.0; // Membrane Lame first parameter.
	double snh_delta = 1e-5; // Smoothness regularizer for J_delta = sqrt(||f1 x f2||^2 + delta^2).
	double k_bend = 0.02; // Discrete hinge bending stiffness.
	double k_contact = 2000.0; // Cubic contact weight k_c (Eq. 10).
	double r_contact = 0.015; // Cubic contact activation radius r_c (Eq. 10).
	double dat_relaxation = 0.98; // Planar-DAT clearance relaxation ratio gamma in (0, 1].
};

struct ClothMesh {
	int num_vertices = 0;
	std::vector<Vec3> rest_positions;
	std::vector<double> masses;
	std::vector<uint8_t> pinned;
	std::vector<std::array<int, 3>> triangles;
	std::vector<TriangleRestData> tri_rest;
	std::vector<HingeRestData> hinges;
	std::vector<std::pair<int, int>> edges;
	std::vector<std::vector<int>> neighbors;

	int free_vertex_count() const {
		int c = 0;
		for (int i = 0; i < num_vertices; ++i) {
			if (!pinned[static_cast<size_t>(i)]) {
				++c;
			}
		}
		return c;
	}
};

inline double compute_hinge_angle(
		const Vec3 &p_x0,
		const Vec3 &p_x1,
		const Vec3 &p_x2,
		const Vec3 &p_x3) {
	const Vec3 e0 = p_x1 - p_x0;
	const Vec3 e1 = p_x2 - p_x0;
	const Vec3 e2 = p_x3 - p_x0;
	const double e0_len = norm(e0);
	const Vec3 n1 = cross(e0, e1);
	const Vec3 n2 = cross(e2, e0);
	const double n1_len = norm(n1);
	const double n2_len = norm(n2);
	if (e0_len < 1e-14 || n1_len < 1e-14 || n2_len < 1e-14) {
		return 0.0;
	}
	const Vec3 n1_hat = n1 / n1_len;
	const Vec3 n2_hat = n2 / n2_len;
	const Vec3 e0_hat = e0 / e0_len;
	const double cos_t = dot(n1_hat, n2_hat);
	const double sin_t = dot(cross(n1_hat, n2_hat), e0_hat);
	return std::atan2(sin_t, cos_t);
}

inline ClothMesh build_grid_cloth_mesh(
		int p_nx,
		int p_ny,
		double p_width,
		double p_height,
		double p_total_mass) {
	ClothMesh mesh;
	mesh.num_vertices = p_nx * p_ny;
	mesh.rest_positions.resize(static_cast<size_t>(mesh.num_vertices));
	mesh.masses.assign(static_cast<size_t>(mesh.num_vertices),
			p_total_mass / static_cast<double>(std::max(1, mesh.num_vertices)));
	mesh.pinned.assign(static_cast<size_t>(mesh.num_vertices), 0U);
	mesh.neighbors.resize(static_cast<size_t>(mesh.num_vertices));

	const double dx = (p_nx > 1) ? (p_width / static_cast<double>(p_nx - 1)) : 1.0;
	const double dy = (p_ny > 1) ? (p_height / static_cast<double>(p_ny - 1)) : 1.0;
	for (int iy = 0; iy < p_ny; ++iy) {
		for (int ix = 0; ix < p_nx; ++ix) {
			const int vid = iy * p_nx + ix;
			mesh.rest_positions[static_cast<size_t>(vid)] = Vec3(
					-0.5 * p_width + static_cast<double>(ix) * dx,
					-0.5 * p_height + static_cast<double>(iy) * dy,
					0.0);
		}
	}

	for (int iy = 0; iy + 1 < p_ny; ++iy) {
		for (int ix = 0; ix + 1 < p_nx; ++ix) {
			const int v00 = iy * p_nx + ix;
			const int v10 = iy * p_nx + (ix + 1);
			const int v01 = (iy + 1) * p_nx + ix;
			const int v11 = (iy + 1) * p_nx + (ix + 1);
			if (((ix + iy) & 1) == 0) {
				mesh.triangles.push_back({ v00, v10, v11 });
				mesh.triangles.push_back({ v00, v11, v01 });
			} else {
				mesh.triangles.push_back({ v00, v10, v01 });
				mesh.triangles.push_back({ v10, v11, v01 });
			}
		}
	}

	// Precompute TriangleRestData.
	mesh.tri_rest.reserve(mesh.triangles.size());
	for (const std::array<int, 3> &tri : mesh.triangles) {
		const Vec3 &x0 = mesh.rest_positions[static_cast<size_t>(tri[0])];
		const Vec3 &x1 = mesh.rest_positions[static_cast<size_t>(tri[1])];
		const Vec3 &x2 = mesh.rest_positions[static_cast<size_t>(tri[2])];
		const Vec3 dm1 = x1 - x0;
		const Vec3 dm2 = x2 - x0;
		const double l1 = norm(dm1);
		const Vec3 n_vec = cross(dm1, dm2);
		const double double_area = norm(n_vec);
		TriangleRestData tr;
		tr.i0 = tri[0];
		tr.i1 = tri[1];
		tr.i2 = tri[2];
		tr.rest_area = 0.5 * double_area;
		if (l1 > 1e-14 && double_area > 1e-14) {
			const Vec3 e1 = dm1 / l1;
			const Vec3 n_hat = n_vec / double_area;
			const Vec3 e2 = cross(n_hat, e1);
			const double d00 = dot(dm1, e1);
			const double d01 = dot(dm2, e1);
			const double d11 = dot(dm2, e2);
			const double inv_det = 1.0 / (d00 * d11);
			tr.b00 = d11 * inv_det;
			tr.b01 = -d01 * inv_det;
			tr.b10 = 0.0;
			tr.b11 = d00 * inv_det;
		}
		mesh.tri_rest.push_back(tr);
	}

	// Build unique undirected mesh edges, 1-ring adjacency, and interior hinges.
	struct HalfEdgeRecord {
		int u = 0;
		int v = 0;
		int opp = 0;
		int tri_idx = 0;
	};
	std::vector<HalfEdgeRecord> half_edges;
	half_edges.reserve(mesh.triangles.size() * 3U);
	for (size_t ti = 0; ti < mesh.triangles.size(); ++ti) {
		const std::array<int, 3> &t = mesh.triangles[ti];
		const int e_pairs[3][3] = {
			{ t[0], t[1], t[2] },
			{ t[1], t[2], t[0] },
			{ t[2], t[0], t[1] }
		};
		for (int k = 0; k < 3; ++k) {
			int a = e_pairs[k][0];
			int b = e_pairs[k][1];
			if (a > b) {
				std::swap(a, b);
			}
			half_edges.push_back({ a, b, e_pairs[k][2], static_cast<int>(ti) });
		}
	}
	std::sort(half_edges.begin(), half_edges.end(),
			[](const HalfEdgeRecord &p_a, const HalfEdgeRecord &p_b) {
				if (p_a.u != p_b.u) {
					return p_a.u < p_b.u;
				}
				if (p_a.v != p_b.v) {
					return p_a.v < p_b.v;
				}
				return p_a.tri_idx < p_b.tri_idx;
			});

	size_t idx = 0;
	while (idx < half_edges.size()) {
		size_t end = idx + 1;
		while (end < half_edges.size() &&
				half_edges[end].u == half_edges[idx].u &&
				half_edges[end].v == half_edges[idx].v) {
			++end;
		}
		const int u = half_edges[idx].u;
		const int v = half_edges[idx].v;
		mesh.edges.push_back({ u, v });
		mesh.neighbors[static_cast<size_t>(u)].push_back(v);
		mesh.neighbors[static_cast<size_t>(v)].push_back(u);

		if (end - idx == 2U) {
			const int w2 = half_edges[idx].opp;
			const int w3 = half_edges[idx + 1U].opp;
			const double a1 = mesh.tri_rest[static_cast<size_t>(half_edges[idx].tri_idx)].rest_area;
			const double a2 = mesh.tri_rest[static_cast<size_t>(half_edges[idx + 1U].tri_idx)].rest_area;
			const Vec3 &xu = mesh.rest_positions[static_cast<size_t>(u)];
			const Vec3 &xv = mesh.rest_positions[static_cast<size_t>(v)];
			const Vec3 &x2 = mesh.rest_positions[static_cast<size_t>(w2)];
			const Vec3 &x3 = mesh.rest_positions[static_cast<size_t>(w3)];

			// Orient (i0, i1) so rest normals n1 = (i1 - i0) x (w2 - i0) and
			// n2 = (w3 - i0) x (i1 - i0) point in the same hemisphere at rest.
			int i0 = u;
			int i1 = v;
			const Vec3 n1_test = cross(xv - xu, x2 - xu);
			const Vec3 n2_test = cross(x3 - xu, xv - xu);
			if (dot(n1_test, n2_test) < 0.0) {
				std::swap(i0, i1);
			}
			HingeRestData h;
			h.i0 = i0;
			h.i1 = i1;
			h.i2 = w2;
			h.i3 = w3;
			h.rest_angle = compute_hinge_angle(
					mesh.rest_positions[static_cast<size_t>(i0)],
					mesh.rest_positions[static_cast<size_t>(i1)],
					x2,
					x3);
			const double l0_sq = norm2(xv - xu);
			h.geom_weight = (a1 + a2 > 1e-14) ? (3.0 * l0_sq / (a1 + a2)) : 0.0;
			mesh.hinges.push_back(h);
		}
		idx = end;
	}

	return mesh;
}

struct CollisionWorld {
	std::vector<SphereCollider> spheres;
	std::vector<PlaneCollider> planes;
};

struct PotentialMutationFlags {
	bool omit_inertia_gradient = false;
	bool flip_cubic_contact_gradient_sign = false;
};

struct PotentialBreakdown {
	double e_inertia = 0.0;
	double e_stretch = 0.0;
	double e_bend = 0.0;
	double e_contact = 0.0;

	double total() const {
		return e_inertia + e_stretch + e_bend + e_contact;
	}
};

// Inertial target Y = X^t + h V^t + h^2 a_g (Eq. 1).
inline std::vector<Vec3> compute_inertial_target(
		const ClothMesh &p_mesh,
		const std::vector<Vec3> &p_x_t,
		const std::vector<Vec3> &p_v_t,
		const DeformableParams &p_params) {
	std::vector<Vec3> y(static_cast<size_t>(p_mesh.num_vertices));
	const double h = p_params.dt;
	const double h2 = h * h;
	for (int i = 0; i < p_mesh.num_vertices; ++i) {
		const size_t si = static_cast<size_t>(i);
		if (p_mesh.pinned[si]) {
			y[si] = p_x_t[si];
		} else {
			y[si] = p_x_t[si] + h * p_v_t[si] + h2 * p_params.gravity;
		}
	}
	return y;
}

// VBD adaptive gravity initialization (Chen et al. 2024 [11], Sec. 3.1):
// scales h^2 a_g per vertex by clamped acceleration along gravity in the
// previous step.
inline std::vector<Vec3> compute_vbd_adaptive_init(
		const ClothMesh &p_mesh,
		const std::vector<Vec3> &p_x_t,
		const std::vector<Vec3> &p_v_t,
		const std::vector<Vec3> &p_a_prev,
		const DeformableParams &p_params) {
	std::vector<Vec3> x0(static_cast<size_t>(p_mesh.num_vertices));
	const double h = p_params.dt;
	const double h2 = h * h;
	const double g_norm2 = norm2(p_params.gravity);
	for (int i = 0; i < p_mesh.num_vertices; ++i) {
		const size_t si = static_cast<size_t>(i);
		if (p_mesh.pinned[si]) {
			x0[si] = p_x_t[si];
			continue;
		}
		double alpha = 1.0;
		if (g_norm2 > 1e-16 && si < p_a_prev.size()) {
			const double raw = dot(p_a_prev[si], p_params.gravity) / g_norm2;
			alpha = std::clamp(raw, 0.0, 1.0);
		}
		x0[si] = p_x_t[si] + h * p_v_t[si] + (alpha * h2) * p_params.gravity;
	}
	return x0;
}

// Planar Divide-and-Truncate (DAT, Chen et al. 2026 [9], Eq. 11 & Alg. 1):
// truncates candidate nodal displacements against supporting half-spaces of
// all sphere and plane colliders so X^(k+1) = X^(k) + T(Delta X^(k)) remains
// strictly penetration-free while preserving tangential sliding.
inline std::vector<Vec3> apply_planar_dat_truncation(
		const ClothMesh &p_mesh,
		const std::vector<Vec3> &p_x_curr,
		const std::vector<Vec3> &p_delta_x,
		const CollisionWorld &p_world,
		double p_relaxation_gamma = 0.98) {
	const double gamma = std::clamp(p_relaxation_gamma, 0.0, 1.0);
	const double safety_eps = 1e-12;
	std::vector<Vec3> truncated = p_delta_x;

	for (int i = 0; i < p_mesh.num_vertices; ++i) {
		const size_t si = static_cast<size_t>(i);
		if (p_mesh.pinned[si]) {
			truncated[si] = Vec3(0.0, 0.0, 0.0);
			continue;
		}
		const Vec3 xi = p_x_curr[si];
		Vec3 dxi = truncated[si];

		// Dykstra / alternating projection across active supporting planes
		// (2 sweeps handle simultaneous sphere + floor intersections cleanly).
		for (int sweep = 0; sweep < 2; ++sweep) {
			for (const PlaneCollider &pl : p_world.planes) {
				const double n_len = norm(pl.normal);
				if (n_len < 1e-15) {
					continue;
				}
				const Vec3 n_hat = pl.normal / n_len;
				const double clearance = std::max(0.0, dot(n_hat, xi) - pl.offset);
				const double min_dn = -gamma * clearance + safety_eps;
				const double dn = dot(n_hat, dxi);
				if (dn < min_dn) {
					dxi += (min_dn - dn) * n_hat;
				}
			}

			for (const SphereCollider &sp : p_world.spheres) {
				const Vec3 rel = xi - sp.center;
				const double r = norm(rel);
				Vec3 n_hat(0.0, 0.0, 1.0);
				if (r > 1e-15) {
					n_hat = rel / r;
				}
				// Supporting tangent plane at closest sphere point p = c + R * n_hat:
				// dot(n_hat, (xi + dxi) - c) >= R + (1 - gamma) * clearance + eps
				// guarantees ||(xi + dxi) - c||_2 >= R strictly by Cauchy-Schwarz.
				const double clearance = std::max(0.0, r - sp.radius);
				const double target_proj = sp.radius + (1.0 - gamma) * clearance + safety_eps;
				const double proj = dot(n_hat, rel + dxi);
				if (proj < target_proj) {
					dxi += (target_proj - proj) * n_hat;
				}
			}
		}

		truncated[si] = dxi;
	}
	return truncated;
}

// Conservative ray/CCD truncation T_ray(Delta X): scales each vertex's full
// displacement vector by tau_i in [0, 1] where the linear segment hits a
// supporting collider plane (used for the Figure 3 One-Shot + Post-DAT
// locking baseline).
inline std::vector<Vec3> apply_ray_dat_truncation(
		const ClothMesh &p_mesh,
		const std::vector<Vec3> &p_x_curr,
		const std::vector<Vec3> &p_delta_x,
		const CollisionWorld &p_world,
		double p_relaxation_gamma = 0.98) {
	const double gamma = std::clamp(p_relaxation_gamma, 0.0, 1.0);
	std::vector<Vec3> out = p_delta_x;
	for (int i = 0; i < p_mesh.num_vertices; ++i) {
		const size_t si = static_cast<size_t>(i);
		if (p_mesh.pinned[si]) {
			out[si] = Vec3(0.0, 0.0, 0.0);
			continue;
		}
		const Vec3 xi = p_x_curr[si];
		const Vec3 dxi = p_delta_x[si];
		double tau = 1.0;

		for (const PlaneCollider &pl : p_world.planes) {
			const double n_len = norm(pl.normal);
			if (n_len < 1e-15) {
				continue;
			}
			const Vec3 n_hat = pl.normal / n_len;
			const double clearance = std::max(0.0, dot(n_hat, xi) - pl.offset);
			const double dn = dot(n_hat, dxi);
			if (dn < -gamma * clearance && dn < -1e-15) {
				tau = std::min(tau, std::max(0.0, (gamma * clearance) / (-dn)));
			}
		}

		for (const SphereCollider &sp : p_world.spheres) {
			const Vec3 rel = xi - sp.center;
			const double r = norm(rel);
			const Vec3 n_hat = (r > 1e-15) ? (rel / r) : Vec3(0.0, 0.0, 1.0);
			const double clearance = std::max(0.0, r - sp.radius);
			const double dn = dot(n_hat, dxi);
			if (dn < -gamma * clearance && dn < -1e-15) {
				tau = std::min(tau, std::max(0.0, (gamma * clearance) / (-dn)));
			}
			// Exact sphere ray intersection check as well so curved surface entry
			// away from current normal never penetrates.
			const double a = norm2(dxi);
			if (a > 1e-20) {
				const double b = 2.0 * dot(rel, dxi);
				const double c = r * r - sp.radius * sp.radius;
				const double disc = b * b - 4.0 * a * c;
				if (disc >= 0.0 && b < 0.0) {
					const double t_hit = (-b - std::sqrt(disc)) / (2.0 * a);
					if (t_hit >= 0.0 && t_hit < 1.0) {
						tau = std::min(tau, gamma * t_hit);
					}
				}
			}
		}

		out[si] = tau * dxi;
	}
	return out;
}

inline double compute_max_penetration(
		const ClothMesh &p_mesh,
		const std::vector<Vec3> &p_x,
		const CollisionWorld &p_world) {
	double max_pen = 0.0;
	for (int i = 0; i < p_mesh.num_vertices; ++i) {
		const Vec3 &xi = p_x[static_cast<size_t>(i)];
		for (const PlaneCollider &pl : p_world.planes) {
			const double n_len = norm(pl.normal);
			if (n_len < 1e-15) {
				continue;
			}
			const Vec3 n_hat = pl.normal / n_len;
			const double signed_d = dot(n_hat, xi) - pl.offset;
			if (signed_d < 0.0) {
				max_pen = std::max(max_pen, -signed_d);
			}
		}
		for (const SphereCollider &sp : p_world.spheres) {
			const double r = norm(xi - sp.center);
			if (r < sp.radius) {
				max_pen = std::max(max_pen, sp.radius - r);
			}
		}
	}
	return max_pen;
}

// Evaluates full implicit-Euler incremental potential G(X) and optionally
// its exact analytic gradient grad_X G(X) (with pinned vertices zeroed).
inline PotentialBreakdown evaluate_incremental_potential(
		const ClothMesh &p_mesh,
		const std::vector<Vec3> &p_x,
		const std::vector<Vec3> &p_y,
		const DeformableParams &p_params,
		const CollisionWorld &p_world,
		std::vector<Vec3> *r_grad = nullptr,
		const PotentialMutationFlags &p_mut = PotentialMutationFlags()) {
	PotentialBreakdown bd;
	if (r_grad != nullptr) {
		r_grad->assign(static_cast<size_t>(p_mesh.num_vertices), Vec3(0.0, 0.0, 0.0));
	}

	const double inv_h2 = 1.0 / (p_params.dt * p_params.dt);

	// 1. Inertia term: 1/(2 h^2) sum_{i free} m_i ||x_i - y_i||^2.
	for (int i = 0; i < p_mesh.num_vertices; ++i) {
		const size_t si = static_cast<size_t>(i);
		if (p_mesh.pinned[si]) {
			continue;
		}
		const Vec3 diff = p_x[si] - p_y[si];
		const double w = p_mesh.masses[si] * inv_h2;
		bd.e_inertia += 0.5 * w * norm2(diff);
		if (r_grad != nullptr && !p_mut.omit_inertia_gradient) {
			(*r_grad)[si] += w * diff;
		}
	}

	// 2. Stretch term: codimensional Stable Neo-Hookean without log term
	// (Smith, de Goes & Kim 2018 [50], NeDO Sec. 3).
	if (p_params.mu > 0.0 || p_params.lambda > 0.0) {
		const double delta = std::max(1e-9, p_params.snh_delta);
		const double j_rest = std::sqrt(1.0 + delta * delta);
		const double alpha_snh = (p_params.lambda > 1e-14)
				? (j_rest * (1.0 + p_params.mu / p_params.lambda))
				: j_rest;
		const double rest_offset = (p_params.lambda > 1e-14)
				? (0.5 * p_params.lambda * (j_rest - alpha_snh) * (j_rest - alpha_snh))
				: 0.0;

		for (const TriangleRestData &tr : p_mesh.tri_rest) {
			if (tr.rest_area <= 0.0) {
				continue;
			}
			const Vec3 &x0 = p_x[static_cast<size_t>(tr.i0)];
			const Vec3 &x1 = p_x[static_cast<size_t>(tr.i1)];
			const Vec3 &x2 = p_x[static_cast<size_t>(tr.i2)];
			const Vec3 ds1 = x1 - x0;
			const Vec3 ds2 = x2 - x0;
			const Vec3 f1 = tr.b00 * ds1 + tr.b10 * ds2;
			const Vec3 f2 = tr.b01 * ds1 + tr.b11 * ds2;
			const double ic = norm2(f1) + norm2(f2);
			const Vec3 c_vec = cross(f1, f2);
			const double j_delta = std::sqrt(norm2(c_vec) + delta * delta);

			const double psi_shear = 0.5 * p_params.mu * (ic - 2.0);
			const double psi_area = (p_params.lambda > 1e-14)
					? (0.5 * p_params.lambda * (j_delta - alpha_snh) * (j_delta - alpha_snh) - rest_offset)
					: 0.0;
			bd.e_stretch += tr.rest_area * (psi_shear + psi_area);

			if (r_grad != nullptr) {
				const double area_coeff = (p_params.lambda > 1e-14)
						? (p_params.lambda * (j_delta - alpha_snh) / j_delta)
						: 0.0;
				const Vec3 p1 = tr.rest_area * (p_params.mu * f1 + area_coeff * cross(f2, c_vec));
				const Vec3 p2 = tr.rest_area * (p_params.mu * f2 + area_coeff * cross(c_vec, f1));
				const Vec3 g1 = tr.b00 * p1 + tr.b01 * p2;
				const Vec3 g2 = tr.b10 * p1 + tr.b11 * p2;
				const Vec3 g0 = -(g1 + g2);
				(*r_grad)[static_cast<size_t>(tr.i0)] += g0;
				(*r_grad)[static_cast<size_t>(tr.i1)] += g1;
				(*r_grad)[static_cast<size_t>(tr.i2)] += g2;
			}
		}
	}

	// 3. Hinge dihedral bending energy E_bend(X).
	if (p_params.k_bend > 0.0) {
		for (const HingeRestData &h : p_mesh.hinges) {
			if (h.geom_weight <= 0.0) {
				continue;
			}
			const Vec3 &x0 = p_x[static_cast<size_t>(h.i0)];
			const Vec3 &x1 = p_x[static_cast<size_t>(h.i1)];
			const Vec3 &x2 = p_x[static_cast<size_t>(h.i2)];
			const Vec3 &x3 = p_x[static_cast<size_t>(h.i3)];

			const Vec3 e0 = x1 - x0;
			const Vec3 e1 = x2 - x0;
			const Vec3 e2 = x3 - x0;
			const double e0_len2 = norm2(e0);
			const double e0_len = std::sqrt(e0_len2);
			const Vec3 n1 = cross(e0, e1);
			const Vec3 n2 = cross(e2, e0);
			const double n1_len2 = norm2(n1);
			const double n2_len2 = norm2(n2);
			if (e0_len < 1e-12 || n1_len2 < 1e-24 || n2_len2 < 1e-24) {
				continue;
			}
			const double n1_len = std::sqrt(n1_len2);
			const double n2_len = std::sqrt(n2_len2);
			const Vec3 n1_hat = n1 / n1_len;
			const Vec3 n2_hat = n2 / n2_len;
			const Vec3 e0_hat = e0 / e0_len;
			const double cos_t = dot(n1_hat, n2_hat);
			const double sin_t = dot(cross(n1_hat, n2_hat), e0_hat);
			const double theta = std::atan2(sin_t, cos_t);
			const double dtheta = std::atan2(
					std::sin(theta - h.rest_angle),
					std::cos(theta - h.rest_angle));

			const double stiffness = p_params.k_bend * h.geom_weight;
			bd.e_bend += 0.5 * stiffness * dtheta * dtheta;

			if (r_grad != nullptr) {
				const double dedtheta = stiffness * dtheta;
				const Vec3 dtheta_dx2 = (-e0_len / n1_len2) * n1;
				const Vec3 dtheta_dx3 = (-e0_len / n2_len2) * n2;
				const double c01 = dot(x1 - x2, e0) / e0_len2;
				const double c02 = dot(x1 - x3, e0) / e0_len2;
				const double c11 = dot(x2 - x0, e0) / e0_len2;
				const double c12 = dot(x3 - x0, e0) / e0_len2;
				const Vec3 dtheta_dx0 = -c01 * dtheta_dx2 - c02 * dtheta_dx3;
				const Vec3 dtheta_dx1 = -c11 * dtheta_dx2 - c12 * dtheta_dx3;

				(*r_grad)[static_cast<size_t>(h.i0)] += dedtheta * dtheta_dx0;
				(*r_grad)[static_cast<size_t>(h.i1)] += dedtheta * dtheta_dx1;
				(*r_grad)[static_cast<size_t>(h.i2)] += dedtheta * dtheta_dx2;
				(*r_grad)[static_cast<size_t>(h.i3)] += dedtheta * dtheta_dx3;
			}
		}
	}

	// 4. Cubic contact potential E_cubic_contact(X) = sum_p k_c max(r_c - d_p, 0)^3 (Eq. 10).
	if (p_params.k_contact > 0.0 && p_params.r_contact > 0.0) {
		const double sign_mult = p_mut.flip_cubic_contact_gradient_sign ? -1.0 : 1.0;
		for (int i = 0; i < p_mesh.num_vertices; ++i) {
			const size_t si = static_cast<size_t>(i);
			if (p_mesh.pinned[si]) {
				continue;
			}
			const Vec3 &xi = p_x[si];

			for (const PlaneCollider &pl : p_world.planes) {
				const double n_len = norm(pl.normal);
				if (n_len < 1e-15) {
					continue;
				}
				const Vec3 n_hat = pl.normal / n_len;
				const double d_p = dot(n_hat, xi) - pl.offset;
				const double pen = p_params.r_contact - d_p;
				if (pen > 0.0) {
					bd.e_contact += p_params.k_contact * pen * pen * pen;
					if (r_grad != nullptr) {
						(*r_grad)[si] += (sign_mult * (-3.0 * p_params.k_contact * pen * pen)) * n_hat;
					}
				}
			}

			for (const SphereCollider &sp : p_world.spheres) {
				const Vec3 rel = xi - sp.center;
				const double r = norm(rel);
				if (r < 1e-15) {
					continue;
				}
				const double d_p = r - sp.radius;
				const double pen = p_params.r_contact - d_p;
				if (pen > 0.0) {
					bd.e_contact += p_params.k_contact * pen * pen * pen;
					if (r_grad != nullptr) {
						const Vec3 n_hat = rel / r;
						(*r_grad)[si] += (sign_mult * (-3.0 * p_params.k_contact * pen * pen)) * n_hat;
					}
				}
			}
		}
	}

	// Enforce Dirichlet boundary condition grad_i = 0 on pinned vertices.
	if (r_grad != nullptr) {
		for (int i = 0; i < p_mesh.num_vertices; ++i) {
			if (p_mesh.pinned[static_cast<size_t>(i)]) {
				(*r_grad)[static_cast<size_t>(i)] = Vec3(0.0, 0.0, 0.0);
			}
		}
	}

	return bd;
}

//==============================================================================
// SO(3)-Equivariant Vector-Channel NeDO-v2 Iterative Optimizer
//==============================================================================

struct NedoConfig {
	int k_his = 3; // History window length (Sec. 3.1.1 & Sec. 4.6: k_his = 3).
	int hop_count = 1; // 1-hop mesh-edge mean aggregation n = 1 (Eq. 5).
	double initial_scale = 1e-4; // Initial s^(0, -1) = 1e-4 (Sec. 3.1.1).
	double hop_mix = 0.16; // 1-hop multi-band soft-mode boost weight.
	bool enable_dat = true; // Apply Planar-DAT truncation T(Delta X) after every step.
	bool enable_monotone_safeguard = true; // Optional monotone G-descent safeguard.

	// Controlled ablation & negative-mutation switches (Tables 2 & 5):
	bool record_pre_dat_history = false; // Record untruncated pre-DAT Delta X instead of post-DAT delta X.
	bool use_coordwise_relu_layernorm = false; // Break SO(3) equivariance with coordinate-wise ReLU + LayerNorm.
	bool use_per_node_multiplicative_scale = false; // Table 2 & 5 diverging per-node multiplicative scale.
	bool use_rms_delta_x_normalization = false; // Table 5 diverging RMS(Delta x) update normalization.
	bool use_old_rms_gradient_normalization = false; // Normalize past gradients by old RMS(g^(k-j)) instead of current RMS(g^(k)).
	bool ignore_pinned_mask = false; // Mutation control: leak updates onto pinned vertices.
};

struct NedoHistoryState {
	double prev_scale = 1e-4;
	std::vector<double> per_node_scales;
	// Circular/front-newest history up to k_his entries:
	// grad_history[0] = g^(k-1), grad_history[1] = g^(k-2), ...
	std::vector<std::vector<Vec3>> grad_history;
	std::vector<double> grad_rms_history;
	// update_history[0] = delta_x^(k-1), update_history[1] = delta_x^(k-2), ...
	std::vector<std::vector<Vec3>> update_history;

	void reset(int p_num_vertices, double p_initial_scale = 1e-4) {
		prev_scale = p_initial_scale;
		per_node_scales.assign(static_cast<size_t>(std::max(0, p_num_vertices)), p_initial_scale);
		grad_history.clear();
		grad_rms_history.clear();
		update_history.clear();
	}
};

struct NedoStepDiagnostics {
	double grad_rms = 0.0;
	double predicted_scale = 0.0;
	double accepted_scale = 0.0;
	double potential_before = 0.0;
	double potential_after = 0.0;
	double max_penetration = 0.0;
	bool safeguard_triggered = false;
	std::vector<Vec3> raw_proposal;
	std::vector<Vec3> applied_update;
};

inline double compute_mesh_vector_rms(
		const ClothMesh &p_mesh,
		const std::vector<Vec3> &p_vec,
		bool p_ignore_pinned = false) {
	double sum_sq = 0.0;
	int count = 0;
	for (int i = 0; i < p_mesh.num_vertices; ++i) {
		const size_t si = static_cast<size_t>(i);
		if (!p_ignore_pinned && p_mesh.pinned[si]) {
			continue;
		}
		sum_sq += norm2(p_vec[si]);
		++count;
	}
	if (count == 0) {
		return 0.0;
	}
	return std::sqrt(sum_sq / (3.0 * static_cast<double>(count)));
}

inline std::vector<Vec3> aggregate_1hop_mean(
		const ClothMesh &p_mesh,
		const std::vector<Vec3> &p_field,
		int p_hops) {
	std::vector<Vec3> cur = p_field;
	std::vector<Vec3> next(p_field.size(), Vec3(0.0, 0.0, 0.0));
	for (int h = 0; h < p_hops; ++h) {
		for (int i = 0; i < p_mesh.num_vertices; ++i) {
			const size_t si = static_cast<size_t>(i);
			const std::vector<int> &nbrs = p_mesh.neighbors[si];
			if (nbrs.empty()) {
				next[si] = cur[si];
				continue;
			}
			Vec3 acc(0.0, 0.0, 0.0);
			for (int j : nbrs) {
				acc += cur[static_cast<size_t>(j)];
			}
			next[si] = acc / static_cast<double>(nbrs.size());
		}
		cur.swap(next);
	}
	return cur;
}

// Non-negative 2x2 weighted linear least squares:
//   min_{theta0 >= 0, theta1 >= 0} sum_j w_j (theta0 * x0_j + theta1 * x1_j - y_j)^2
inline std::pair<double, double> fit_2param_secant_stiffness(
		const double *p_x0,
		const double *p_x1,
		const double *p_y,
		const double *p_w,
		int p_n) {
	double a00 = 0.0;
	double a01 = 0.0;
	double a11 = 0.0;
	double b0 = 0.0;
	double b1 = 0.0;
	for (int j = 0; j < p_n; ++j) {
		const double w = p_w[j];
		a00 += w * p_x0[j] * p_x0[j];
		a01 += w * p_x0[j] * p_x1[j];
		a11 += w * p_x1[j] * p_x1[j];
		b0 += w * p_x0[j] * p_y[j];
		b1 += w * p_x1[j] * p_y[j];
	}
	const double ridge = 1e-11 * (a00 + a11 + 1e-14);
	const double r00 = a00 + ridge;
	const double r11 = a11 + ridge;
	const double det = r00 * r11 - a01 * a01;
	if (det > 1e-28) {
		const double t0 = (r11 * b0 - a01 * b1) / det;
		const double t1 = (r00 * b1 - a01 * b0) / det;
		if (t0 >= 0.0 && t1 >= 0.0) {
			return { t0, t1 };
		}
	}
	// Active-set boundary checks (theta0 = 0 or theta1 = 0).
	const double t0_only = (a00 > 1e-24) ? std::max(0.0, b0 / a00) : 0.0;
	const double t1_only = (a11 > 1e-24) ? std::max(0.0, b1 / a11) : 0.0;
	double err0 = 0.0;
	double err1 = 0.0;
	for (int j = 0; j < p_n; ++j) {
		const double r0 = t0_only * p_x0[j] - p_y[j];
		const double r1 = t1_only * p_x1[j] - p_y[j];
		err0 += p_w[j] * r0 * r0;
		err1 += p_w[j] * r1 * r1;
	}
	if (err0 <= err1 && t0_only > 0.0) {
		return { t0_only, 0.0 };
	}
	return { 0.0, t1_only };
}

// General objective callback interface so the exact same NeDO-v2 network
// runs unchanged on arbitrary incremental potentials (full 3D cloth G(X),
// quadratic I + k L spectral testbeds, unseen stiffnesses, etc.), reading
// ONLY vertex gradients and 1-hop mesh edges.
struct PotentialOracle {
	// Evaluates G(X) and optionally grad_X G(X).
	virtual double evaluate(
			const std::vector<Vec3> &p_x,
			std::vector<Vec3> *r_grad) const = 0;
	virtual ~PotentialOracle() = default;
};

struct ClothPotentialOracle final : public PotentialOracle {
	const ClothMesh *mesh = nullptr;
	const std::vector<Vec3> *y_target = nullptr;
	const DeformableParams *params = nullptr;
	const CollisionWorld *world = nullptr;
	PotentialMutationFlags mut;

	double evaluate(
			const std::vector<Vec3> &p_x,
			std::vector<Vec3> *r_grad) const override {
		return evaluate_incremental_potential(
				*mesh,
				p_x,
				*y_target,
				*params,
				*world,
				r_grad,
				mut)
				.total();
	}
};

// Executes one iteration k of the SO(3)-equivariant vector-channel NeDO-v2
// optimizer on state p_x, updating p_x and p_state in place.
inline NedoStepDiagnostics nedo_step(
		const ClothMesh &p_mesh,
		const PotentialOracle &p_oracle,
		const CollisionWorld &p_world,
		const NedoConfig &p_cfg,
		double p_dat_relaxation,
		std::vector<Vec3> &p_x,
		NedoHistoryState &p_state) {
	NedoStepDiagnostics diag;
	const int n_verts = p_mesh.num_vertices;
	const size_t nv = static_cast<size_t>(n_verts);
	if (p_state.per_node_scales.size() != nv) {
		p_state.per_node_scales.assign(nv, p_state.prev_scale);
	}

	std::vector<Vec3> g_curr(nv, Vec3(0.0, 0.0, 0.0));
	diag.potential_before = p_oracle.evaluate(p_x, &g_curr);

	if (p_cfg.ignore_pinned_mask) {
		// Negative mutation control: synthesize non-zero reaction gradient on
		// pinned vertices from 1-ring displacement difference so an unmasked
		// optimizer leaks movement onto Dirichlet pins.
		for (int i = 0; i < n_verts; ++i) {
			const size_t si = static_cast<size_t>(i);
			if (p_mesh.pinned[si] && !p_mesh.neighbors[si].empty()) {
				Vec3 acc(0.0, 0.0, 0.0);
				for (int j : p_mesh.neighbors[si]) {
					acc += (p_x[si] - p_x[static_cast<size_t>(j)]);
				}
				g_curr[si] = 10.0 * acc;
			}
		}
	}

	const double grad_rms = compute_mesh_vector_rms(p_mesh, g_curr, p_cfg.ignore_pinned_mask);
	diag.grad_rms = grad_rms;
	if (grad_rms < 1e-16) {
		diag.predicted_scale = p_state.prev_scale;
		diag.accepted_scale = p_state.prev_scale;
		diag.potential_after = diag.potential_before;
		diag.raw_proposal.assign(nv, Vec3(0.0, 0.0, 0.0));
		diag.applied_update.assign(nv, Vec3(0.0, 0.0, 0.0));
		diag.max_penetration = compute_max_penetration(p_mesh, p_x, p_world);
		return diag;
	}

	const int k_avail = std::min({
			std::max(0, p_cfg.k_his),
			static_cast<int>(p_state.grad_history.size()),
			static_cast<int>(p_state.update_history.size()) });

	// 1. Build normalized input vector channels (Fig. 4 & Eq. 3):
	//    g_tilde^(k-j) = g^(k-j) / RMS(g^(k))
	//    p_tilde^(j)   = delta_x^(k-j) / s^(k-1)
	std::vector<std::vector<Vec3>> g_tilde(
			static_cast<size_t>(k_avail + 1),
			std::vector<Vec3>(nv, Vec3(0.0, 0.0, 0.0)));
	for (int i = 0; i < n_verts; ++i) {
		const size_t si = static_cast<size_t>(i);
		if (!p_cfg.ignore_pinned_mask && p_mesh.pinned[si]) {
			continue;
		}
		g_tilde[0][si] = g_curr[si] / grad_rms;
	}
	for (int j = 1; j <= k_avail; ++j) {
		const size_t hj = static_cast<size_t>(j - 1);
		const double denom_rms = p_cfg.use_old_rms_gradient_normalization
				? std::max(1e-16, p_state.grad_rms_history[hj])
				: grad_rms;
		for (int i = 0; i < n_verts; ++i) {
			const size_t si = static_cast<size_t>(i);
			if (!p_cfg.ignore_pinned_mask && p_mesh.pinned[si]) {
				continue;
			}
			g_tilde[static_cast<size_t>(j)][si] = p_state.grad_history[hj][si] / denom_rms;
		}
	}

	std::vector<std::vector<Vec3>> p_tilde(
			static_cast<size_t>(k_avail),
			std::vector<Vec3>(nv, Vec3(0.0, 0.0, 0.0)));
	for (int j = 0; j < k_avail; ++j) {
		const size_t sj = static_cast<size_t>(j);
		double p_norm_denom = std::max(1e-16, p_state.prev_scale);
		if (p_cfg.use_rms_delta_x_normalization) {
			// Appendix D Table 5 diverging ablation: divide by RMS(Delta x)
			// instead of previous scale s^(k-1).
			p_norm_denom = std::max(1e-16,
					compute_mesh_vector_rms(p_mesh, p_state.update_history[sj], p_cfg.ignore_pinned_mask));
		}
		for (int i = 0; i < n_verts; ++i) {
			const size_t si = static_cast<size_t>(i);
			if (!p_cfg.ignore_pinned_mask && p_mesh.pinned[si]) {
				continue;
			}
			p_tilde[sj][si] = p_state.update_history[sj][si] / p_norm_denom;
		}
	}

	// 2. Node encoder MLP_{f -> v} (Eq. 4) + 1-hop displacement differential
	//    (Eq. 5) + global mean-pooled 2-parameter secant baseline:
	//    First estimate mesh-wide 1-hop elastic strain stiffness theta1_base
	//    from pooled invariants (||p||^2, <p, L p>), then strip 1-hop neighbor
	//    coupling theta1_base * |N(i)| * (p_i - mean_nbr(p_i)) from dg_i to
	//    isolate pure 0-hop vertex mass/contact curvature c_{i,0}.
	static constexpr double kLagWeights[3] = { 1.0, 0.70, 0.45 };
	const int n_free = std::max(1, p_mesh.free_vertex_count());
	const double inv_nfree = 1.0 / static_cast<double>(n_free);

	std::vector<std::vector<Vec3>> p_tilde_nbr(static_cast<size_t>(k_avail));
	for (int j = 0; j < k_avail; ++j) {
		p_tilde_nbr[static_cast<size_t>(j)] =
				aggregate_1hop_mean(p_mesh, p_tilde[static_cast<size_t>(j)], 1);
	}

	double theta0_base = 1.0;
	double theta1_base = 0.0;
	if (k_avail >= 1) {
		double bx0[3] = { 0.0, 0.0, 0.0 };
		double bx1[3] = { 0.0, 0.0, 0.0 };
		double by[3] = { 0.0, 0.0, 0.0 };
		double bw[3] = { 0.0, 0.0, 0.0 };
		int nb = 0;
		for (int j = 0; j < std::min(3, k_avail); ++j) {
			const size_t sj = static_cast<size_t>(j);
			double s0_u = 0.0;
			double s1_u = 0.0;
			double y_u = 0.0;
			double fb_u = 0.0;
			for (int i = 0; i < n_verts; ++i) {
				const size_t si = static_cast<size_t>(i);
				if (!p_cfg.ignore_pinned_mask && p_mesh.pinned[si]) {
					continue;
				}
				const Vec3 &pv = p_tilde[sj][si];
				const Vec3 dg = g_tilde[sj][si] - g_tilde[sj + 1U][si];
				s0_u += norm2(pv);
				const double deg = static_cast<double>(p_mesh.neighbors[si].size());
				if (deg > 0.0) {
					s1_u += deg * dot(pv, pv - p_tilde_nbr[sj][si]);
				}
				y_u += dot(dg, pv);
				fb_u += 0.25 * norm(dg) * norm(pv);
			}
			s0_u *= inv_nfree;
			s1_u = std::max(0.0, s1_u * inv_nfree);
			const double eff_y = std::max(y_u * inv_nfree, fb_u * inv_nfree);
			const double rscale = s0_u + s1_u;
			if (rscale > 1e-22 && eff_y > 1e-22) {
				bx0[nb] = s0_u / rscale;
				bx1[nb] = s1_u / rscale;
				by[nb] = eff_y / rscale;
				bw[nb] = kLagWeights[j];
				++nb;
			}
		}
		if (nb >= 2) {
			const auto [t0, t1] = fit_2param_secant_stiffness(bx0, bx1, by, bw, nb);
			theta0_base = std::max(1e-12, t0);
			theta1_base = std::max(0.0, t1);
		} else if (nb == 1) {
			theta0_base = std::max(1e-12, by[0] / std::max(1e-12, bx0[0] + 0.25 * bx1[0]));
			theta1_base = 0.25 * theta0_base;
		}
	}

	auto smooth_pos = [](double p_val) -> double {
		return 0.5 * (p_val + std::sqrt(p_val * p_val + 1e-24));
	};

	std::vector<double> c_hat(nv, 1.0);
	std::vector<double> c0_hat(nv, 1.0);
	std::vector<uint8_t> has_c_hat(nv, 0U);
	double log_c_sum = 0.0;
	double log_c0_sum = 0.0;
	int log_c_count = 0;

	if (k_avail >= 1) {
		for (int i = 0; i < n_verts; ++i) {
			const size_t si = static_cast<size_t>(i);
			if (!p_cfg.ignore_pinned_mask && p_mesh.pinned[si]) {
				continue;
			}
			const double deg = static_cast<double>(p_mesh.neighbors[si].size());
			double num0 = 0.0;
			double den0 = 0.0;
			for (int j = 0; j < std::min(3, k_avail); ++j) {
				const size_t sj = static_cast<size_t>(j);
				const Vec3 dg = g_tilde[sj][si] - g_tilde[sj + 1U][si];
				const Vec3 &pv = p_tilde[sj][si];
				const Vec3 elastic_lap = (theta1_base * deg) * (pv - p_tilde_nbr[sj][si]);
				const Vec3 r_0hop = dg - elastic_lap;
				const double p2 = norm2(pv);
				if (p2 > 1e-22) {
					const double w = kLagWeights[j];
					const double proj = dot(r_0hop, pv) / p2;
					const double floor_mag = 0.15 * norm(r_0hop) / std::sqrt(p2);
					const double c0_j = smooth_pos(proj - floor_mag) + floor_mag;
					num0 += w * c0_j;
					den0 += w;
				}
			}
			const double c0_i = (den0 > 0.0) ? std::max(1e-12, num0 / den0) : theta0_base;
			const double ci_total = std::max(1e-12, c0_i + theta1_base * deg);
			c0_hat[si] = c0_i;
			c_hat[si] = ci_total;
			has_c_hat[si] = 1U;
			log_c_sum += std::log(ci_total);
			log_c0_sum += std::log(c0_i);
			++log_c_count;
		}
	}

	const double c_ref = (log_c_count > 0)
			? std::exp(log_c_sum / static_cast<double>(log_c_count))
			: 1.0;
	const double c0_ref = (log_c_count > 0)
			? std::exp(log_c0_sum / static_cast<double>(log_c_count))
			: 1.0;

	// Dimensionless per-node inverse-curvature weight pi_i = c_ref / c_hat_i
	// (Sec. 5 Eq. 13: ||Delta x_i|| ~ a ||g_i|| / c_i^q with q ~ 1.0), and
	// 0-hop mass/contact ratio omega_i = c0_hat_i / c0_ref for S_0(v).
	std::vector<double> pi_weight(nv, 1.0);
	std::vector<double> omega_weight(nv, 1.0);
	for (int i = 0; i < n_verts; ++i) {
		const size_t si = static_cast<size_t>(i);
		if (!p_cfg.ignore_pinned_mask && p_mesh.pinned[si]) {
			pi_weight[si] = 0.0;
			omega_weight[si] = 1.0;
			continue;
		}
		const double ci = has_c_hat[si] ? c_hat[si] : c_ref;
		const double c0i = has_c_hat[si] ? c0_hat[si] : c0_ref;
		pi_weight[si] = std::clamp(c_ref / std::max(1e-15, ci), 1e-3, 1e3);
		omega_weight[si] = std::clamp(c0i / std::max(1e-15, c0_ref), 1e-3, 1e3);
	}

	// 3. 1-hop mesh-edge mean aggregation MLP_{N -> v} (n = 1, Eq. 5):
	//    symmetric degree-aware 1-hop multi-band smoothing on preconditioned
	//    gradient channels so soft modes (Bands 1-3) accelerate without
	//    breaking SPD preconditioner symmetry on irregular/boundary degrees.
	std::vector<Vec3> z_curr(nv, Vec3(0.0, 0.0, 0.0));
	std::vector<Vec3> z_prev(nv, Vec3(0.0, 0.0, 0.0));
	for (int i = 0; i < n_verts; ++i) {
		const size_t si = static_cast<size_t>(i);
		z_curr[si] = pi_weight[si] * g_tilde[0][si];
		if (k_avail >= 1) {
			z_prev[si] = pi_weight[si] * g_tilde[1][si];
		}
	}

	const int hops = std::max(0, p_cfg.hop_count);
	const double eta_hop = (hops > 0) ? std::clamp(p_cfg.hop_mix, 0.0, 0.45) : 0.0;
	auto apply_sym_1hop = [&](const std::vector<Vec3> &p_in) -> std::vector<Vec3> {
		if (hops <= 0 || eta_hop <= 0.0) {
			return p_in;
		}
		// Symmetric graph smoothing: u_i = z_i - (eta_hop / 6) * sum_{j in N(i)} (z_i - z_j)
		// expressed via 1-hop neighbor mean mean_N(z)_i:
		// sum_{j in N(i)} (z_i - z_j) = |N(i)| * (z_i - mean_N(z)_i).
		std::vector<Vec3> cur = p_in;
		for (int h = 0; h < hops; ++h) {
			const std::vector<Vec3> nbr_mean = aggregate_1hop_mean(p_mesh, cur, 1);
			for (int i = 0; i < n_verts; ++i) {
				const size_t si = static_cast<size_t>(i);
				if (!p_cfg.ignore_pinned_mask && p_mesh.pinned[si]) {
					cur[si] = Vec3(0.0, 0.0, 0.0);
					continue;
				}
				const double deg_scale = std::min(1.0,
						static_cast<double>(p_mesh.neighbors[si].size()) / 6.0);
				cur[si] = cur[si] - (eta_hop * deg_scale) * (cur[si] - nbr_mean[si]);
			}
		}
		return cur;
	};

	const std::vector<Vec3> u_curr = apply_sym_1hop(z_curr);
	const std::vector<Vec3> u_prev = (k_avail >= 1)
			? apply_sym_1hop(z_prev)
			: std::vector<Vec3>(nv, Vec3(0.0, 0.0, 0.0));

	// 4. Multi-step Secant-Conjugate CG Momentum across k_his = 3 (Sec. 5):
	//    Hestenes-Stiefel / secant Gram-Schmidt orthogonalization against
	//    observed dg^(j) = g_tilde^(j) - g_tilde^(j+1) ~ A * p_tilde^(j) across
	//    lags j = 0..k_avail-1, automatically restarting when secant curvature
	//    is non-convex (e.g., early 0.2x flattened shell expansion).
	std::vector<Vec3> d_raw(nv, Vec3(0.0, 0.0, 0.0));
	for (int i = 0; i < n_verts; ++i) {
		const size_t si = static_cast<size_t>(i);
		if (!p_cfg.ignore_pinned_mask && p_mesh.pinned[si]) {
			continue;
		}
		d_raw[si] = -u_curr[si];
	}

	if (k_avail >= 1) {
		double dg0_p0 = 0.0;
		double dg0_norm2 = 0.0;
		double p0_norm2 = 0.0;
		for (int i = 0; i < n_verts; ++i) {
			const size_t si = static_cast<size_t>(i);
			if (!p_cfg.ignore_pinned_mask && p_mesh.pinned[si]) {
				continue;
			}
			const Vec3 dg0 = g_tilde[0][si] - g_tilde[1][si];
			dg0_p0 += dot(dg0, p_tilde[0][si]);
			dg0_norm2 += norm2(dg0);
			p0_norm2 += norm2(p_tilde[0][si]);
		}
		const double cos_sec = (dg0_norm2 > 1e-24 && p0_norm2 > 1e-24)
				? (dg0_p0 / std::sqrt(dg0_norm2 * p0_norm2))
				: 0.0;

		// Only engage multi-step Krylov momentum when the local basin has
		// positive secant curvature (cos_sec > 0.05); restart cleanly in
		// indefinite buckling/crushed regimes.
		if (cos_sec > 0.05 && dg0_p0 > 1e-16) {
			// Project sequentially onto A-orthogonal complement of lags
			// oldest -> newest so newest conjugacy holds with highest accuracy.
			const int max_lags = std::min(3, k_avail);
			for (int j = max_lags - 1; j >= 0; --j) {
				const size_t sj = static_cast<size_t>(j);
				double d_dot_dg = 0.0;
				double p_dot_dg = 0.0;
				for (int i = 0; i < n_verts; ++i) {
					const size_t si = static_cast<size_t>(i);
					if (!p_cfg.ignore_pinned_mask && p_mesh.pinned[si]) {
						continue;
					}
					const Vec3 dgj = g_tilde[sj][si] - g_tilde[sj + 1U][si];
					d_dot_dg += dot(d_raw[si], dgj);
					p_dot_dg += dot(p_tilde[sj][si], dgj);
				}
				if (p_dot_dg > 1e-16) {
					const double max_g = (j == 0) ? 48.0 : 24.0;
					const double gamma_j = std::clamp(-d_dot_dg / p_dot_dg, -max_g, max_g);
					// Only apply positive forward momentum on lag 0 (Polak-Ribiere+
					// sign convention) while allowing 2nd/3rd lag conjugacy trim.
					if (j > 0 || gamma_j > 0.0) {
						for (int i = 0; i < n_verts; ++i) {
							const size_t si = static_cast<size_t>(i);
							if (!p_cfg.ignore_pinned_mask && p_mesh.pinned[si]) {
								continue;
							}
							d_raw[si] += gamma_j * p_tilde[sj][si];
						}
					}
				}
			}
		}
	}

	// 5. Direction head MLP_{v -> d}(LayerNorm(v_i^(k))) (Eq. 7):
	double desc_dot = 0.0;
	double g_norm_sq = 0.0;
	double d_norm_sq = 0.0;
	for (int i = 0; i < n_verts; ++i) {
		const size_t si = static_cast<size_t>(i);
		if (!p_cfg.ignore_pinned_mask && p_mesh.pinned[si]) {
			continue;
		}
		Vec3 di = d_raw[si];
		if (p_cfg.use_coordwise_relu_layernorm) {
			// Negative control breaking SO(3) rotational equivariance:
			// coordinate-wise asymmetric leaky-ReLU + per-vertex 3-coord
			// mean/std LayerNorm in the global Cartesian (x, y, z) basis.
			Vec3 act(
					(di.x >= 0.0) ? (1.15 * di.x) : (0.55 * di.x),
					(di.y >= 0.0) ? (0.95 * di.y) : (0.70 * di.y),
					(di.z >= 0.0) ? (1.05 * di.z) : (0.60 * di.z));
			const double mean_c = (act.x + act.y + act.z) / 3.0;
			const double var_c = ((act.x - mean_c) * (act.x - mean_c) +
										 (act.y - mean_c) * (act.y - mean_c) +
										 (act.z - mean_c) * (act.z - mean_c)) /
					3.0;
			const double inv_std = 1.0 / std::sqrt(var_c + 1e-6);
			const double mag = norm(di);
			di = mag * Vec3(
							   0.7 * act.x + 0.3 * (act.x - mean_c) * inv_std,
							   0.7 * act.y + 0.3 * (act.y - mean_c) * inv_std,
							   0.7 * act.z + 0.3 * (act.z - mean_c) * inv_std);
		}
		d_raw[si] = di;
		desc_dot += dot(g_tilde[0][si], di);
		g_norm_sq += norm2(g_tilde[0][si]);
		d_norm_sq += norm2(di);
	}

	// Ensure direction maintains a strict downhill angle with -g^(k).
	const double min_descent = -1e-4 * std::sqrt(std::max(0.0, g_norm_sq * d_norm_sq));
	if (desc_dot >= min_descent) {
		for (int i = 0; i < n_verts; ++i) {
			const size_t si = static_cast<size_t>(i);
			if (!p_cfg.ignore_pinned_mask && p_mesh.pinned[si]) {
				continue;
			}
			d_raw[si] = -u_curr[si];
		}
	}

	// SO(3)-equivariant Vector-RMS LayerNorm across active vertices.
	const double d_rms = std::max(1e-16,
			compute_mesh_vector_rms(p_mesh, d_raw, p_cfg.ignore_pinned_mask));
	std::vector<Vec3> d_dir(nv, Vec3(0.0, 0.0, 0.0));
	for (int i = 0; i < n_verts; ++i) {
		const size_t si = static_cast<size_t>(i);
		if (!p_cfg.ignore_pinned_mask && p_mesh.pinned[si]) {
			continue;
		}
		d_dir[si] = d_raw[si] / d_rms;
	}

	// 6. Scale head MLP_{v -> l}(mean_i v_i^(k)) and s^(k) = s^(k-1) exp(l^(k))
	//    (Eq. 8): fit 0-hop inertia/contact + 1-hop graph-Laplacian secant
	//    curvature invariants over the k_his = 3 history window.
	auto eval_s0_s1 = [&](const std::vector<Vec3> &p_v) -> std::pair<double, double> {
		const std::vector<Vec3> v_nbr = aggregate_1hop_mean(p_mesh, p_v, 1);
		double s0 = 0.0;
		double s1 = 0.0;
		for (int i = 0; i < n_verts; ++i) {
			const size_t si = static_cast<size_t>(i);
			if (!p_cfg.ignore_pinned_mask && p_mesh.pinned[si]) {
				continue;
			}
			s0 += omega_weight[si] * norm2(p_v[si]);
			const double deg = static_cast<double>(p_mesh.neighbors[si].size());
			if (deg > 0.0) {
				s1 += deg * dot(p_v[si], p_v[si] - v_nbr[si]);
			}
		}
		return { s0 * inv_nfree, std::max(0.0, s1 * inv_nfree) };
	};

	double l_scale = 0.0;
	if (k_avail == 0) {
		l_scale = 0.0;
	} else {
		double x0_arr[3] = { 0.0, 0.0, 0.0 };
		double x1_arr[3] = { 0.0, 0.0, 0.0 };
		double y_arr[3] = { 0.0, 0.0, 0.0 };
		double w_arr[3] = { 0.0, 0.0, 0.0 };
		int n_obs = 0;

		for (int j = 0; j < std::min(3, k_avail); ++j) {
			const size_t sj = static_cast<size_t>(j);
			const auto [s0_j, s1_j] = eval_s0_s1(p_tilde[sj]);
			double y_j = 0.0;
			double fallback_mag = 0.0;
			for (int i = 0; i < n_verts; ++i) {
				const size_t si = static_cast<size_t>(i);
				if (!p_cfg.ignore_pinned_mask && p_mesh.pinned[si]) {
					continue;
				}
				const Vec3 dg = g_tilde[sj][si] - g_tilde[sj + 1U][si];
				y_j += dot(dg, p_tilde[sj][si]);
				fallback_mag += 0.25 * norm(dg) * norm(p_tilde[sj][si]);
			}
			y_j *= inv_nfree;
			fallback_mag *= inv_nfree;
			const double eff_y = std::max(y_j, fallback_mag);
			const double row_scale = s0_j + s1_j;
			if (row_scale > 1e-20 && eff_y > 1e-20) {
				x0_arr[n_obs] = s0_j / row_scale;
				x1_arr[n_obs] = s1_j / row_scale;
				y_arr[n_obs] = eff_y / row_scale;
				w_arr[n_obs] = kLagWeights[j];
				++n_obs;
			}
		}

		const auto [d_s0, d_s1] = eval_s0_s1(d_dir);
		double g_dot_d = 0.0;
		for (int i = 0; i < n_verts; ++i) {
			const size_t si = static_cast<size_t>(i);
			if (!p_cfg.ignore_pinned_mask && p_mesh.pinned[si]) {
				continue;
			}
			g_dot_d += -dot(g_tilde[0][si], d_dir[si]);
		}
		g_dot_d *= inv_nfree;

		double kappa_pred = 0.0;
		if (n_obs >= 2) {
			const auto [theta0, theta1] = fit_2param_secant_stiffness(
					x0_arr, x1_arr, y_arr, w_arr, n_obs);
			kappa_pred = theta0 * d_s0 + theta1 * d_s1;
		}
		if (kappa_pred <= 1e-18 && n_obs >= 1) {
			const double denom_ref = std::max(1e-20, x0_arr[0] + 0.25 * x1_arr[0]);
			kappa_pred = y_arr[0] * ((d_s0 + 0.25 * d_s1) / denom_ref);
		}

		if (kappa_pred > 1e-18 && g_dot_d > 1e-18) {
			const double ratio = g_dot_d / kappa_pred;
			if (p_cfg.use_rms_delta_x_normalization) {
				// Without s^(k-1) in p_tilde normalization, the scale head sees
				// unit-RMS p_tilde regardless of s^(k-1) and compounds log-ratio
				// drift across iterations (Appendix D Table 5 divergence).
				l_scale = std::clamp(std::log(ratio) + 0.95, -8.0, 8.0);
			} else {
				l_scale = std::clamp(std::log(ratio), -12.0, 10.0);
			}
		}
	}

	const double s_pred = p_state.prev_scale * std::exp(l_scale);
	diag.predicted_scale = s_pred;

	// 7. Candidate proposal Delta X^(k) = s^(k) * d^(k) (or diverging per-node
	//    multiplicative scale s_i^(k) = s_i^(k-1) exp(l_i^(k)) for Table 2/5).
	std::vector<Vec3> delta_x_cand(nv, Vec3(0.0, 0.0, 0.0));
	if (p_cfg.use_per_node_multiplicative_scale) {
		for (int i = 0; i < n_verts; ++i) {
			const size_t si = static_cast<size_t>(i);
			if (!p_cfg.ignore_pinned_mask && p_mesh.pinned[si]) {
				continue;
			}
			double li = 0.65;
			if (k_avail >= 1) {
				const Vec3 dg = g_tilde[0][si] - g_tilde[1][si];
				const Vec3 dp = p_state.update_history[0][si] /
						std::max(1e-16, p_state.per_node_scales[si]);
				const double denom = dot(dg, dp);
				const double numer = -dot(g_tilde[0][si], d_dir[si]);
				// Unpooled per-node secant curvature turns indefinite/tiny when
				// neighbor coupling opposes local motion, compounding exp(l_i).
				if (denom <= 1e-6) {
					li = 1.85;
				} else {
					li = std::clamp(std::log(std::max(1e-4, numer / denom)), -2.0, 2.5);
				}
			}
			p_state.per_node_scales[si] *= std::exp(li);
			delta_x_cand[si] = p_state.per_node_scales[si] * d_dir[si];
		}
	} else {
		for (int i = 0; i < n_verts; ++i) {
			const size_t si = static_cast<size_t>(i);
			if (!p_cfg.ignore_pinned_mask && p_mesh.pinned[si]) {
				continue;
			}
			delta_x_cand[si] = s_pred * d_dir[si];
		}
	}
	diag.raw_proposal = delta_x_cand;

	auto apply_trunc = [&](const std::vector<Vec3> &p_prop) -> std::vector<Vec3> {
		if (!p_cfg.enable_dat) {
			return p_prop;
		}
		return apply_planar_dat_truncation(p_mesh, p_x, p_prop, p_world, p_dat_relaxation);
	};

	std::vector<Vec3> delta_applied = apply_trunc(delta_x_cand);
	double s_accepted = s_pred;

	// 8. Optional non-intrusive monotone G-descent safeguard:
	//    Leaves NeDO's iterate completely untouched whenever G_cand <= G_curr,
	//    and only backtracks/resets momentum if an out-of-distribution spike
	//    (e.g., 10,000x mid-solve stiffness jump) would increase G.
	std::vector<Vec3> x_next(nv);
	for (size_t i = 0; i < nv; ++i) {
		x_next[i] = p_x[i] + delta_applied[i];
	}
	double g_after = p_oracle.evaluate(x_next, nullptr);

	const double sg_tol = 1e-10 * (1.0 + std::abs(diag.potential_before));
	if (p_cfg.enable_monotone_safeguard && g_after > diag.potential_before + sg_tol) {
		diag.safeguard_triggered = true;
		// Check whether truncated momentum direction is still downhill; if not,
		// fall back to pure preconditioned descent -u_curr.
		double slope = 0.0;
		for (size_t i = 0; i < nv; ++i) {
			slope += dot(g_curr[i], delta_applied[i]);
		}
		std::vector<Vec3> safe_dir = d_dir;
		if (slope >= -1e-14) {
			const double u_rms = std::max(1e-16,
					compute_mesh_vector_rms(p_mesh, u_curr, p_cfg.ignore_pinned_mask));
			for (int i = 0; i < n_verts; ++i) {
				const size_t si = static_cast<size_t>(i);
				if (!p_cfg.ignore_pinned_mask && p_mesh.pinned[si]) {
					safe_dir[si] = Vec3(0.0, 0.0, 0.0);
				} else {
					safe_dir[si] = -u_curr[si] / u_rms;
				}
			}
		}

		double s_try = s_pred;
		bool accepted = false;
		for (int bt = 0; bt < 32; ++bt) {
			s_try *= 0.25;
			std::vector<Vec3> prop_try(nv, Vec3(0.0, 0.0, 0.0));
			for (int i = 0; i < n_verts; ++i) {
				const size_t si = static_cast<size_t>(i);
				if (!p_cfg.ignore_pinned_mask && p_mesh.pinned[si]) {
					continue;
				}
				prop_try[si] = s_try * safe_dir[si];
			}
			std::vector<Vec3> trunc_try = apply_trunc(prop_try);
			std::vector<Vec3> x_try(nv);
			for (size_t i = 0; i < nv; ++i) {
				x_try[i] = p_x[i] + trunc_try[i];
			}
			const double g_try = p_oracle.evaluate(x_try, nullptr);
			if (g_try <= diag.potential_before + sg_tol) {
				x_next = std::move(x_try);
				delta_x_cand = std::move(prop_try);
				delta_applied = std::move(trunc_try);
				g_after = g_try;
				s_accepted = s_try;
				accepted = true;
				break;
			}
		}

		if (!accepted) {
			x_next = p_x;
			delta_applied.assign(nv, Vec3(0.0, 0.0, 0.0));
			g_after = diag.potential_before;
			s_accepted = std::max(1e-12, s_pred * 1e-6);
		}
	}

	// 9. Post-DAT scale correction Pi_s and history update (Algorithm 1, lines 19-21).
	if (p_cfg.enable_dat && !p_cfg.record_pre_dat_history) {
		const double raw_rms = compute_mesh_vector_rms(p_mesh, delta_x_cand, p_cfg.ignore_pinned_mask);
		const double app_rms = compute_mesh_vector_rms(p_mesh, delta_applied, p_cfg.ignore_pinned_mask);
		if (raw_rms > 1e-16) {
			const double trunc_ratio = std::clamp(app_rms / raw_rms, 0.05, 1.0);
			s_accepted *= trunc_ratio;
		}
	}

	p_x = std::move(x_next);
	diag.accepted_scale = s_accepted;
	diag.potential_after = g_after;
	diag.applied_update = delta_applied;
	diag.max_penetration = compute_max_penetration(p_mesh, p_x, p_world);

	p_state.prev_scale = std::max(1e-15, s_accepted);
	if (p_cfg.k_his > 0) {
		const std::vector<Vec3> &hist_disp = p_cfg.record_pre_dat_history
				? diag.raw_proposal
				: diag.applied_update;
		p_state.grad_history.insert(p_state.grad_history.begin(), g_curr);
		p_state.grad_rms_history.insert(p_state.grad_rms_history.begin(), grad_rms);
		p_state.update_history.insert(p_state.update_history.begin(), hist_disp);
		const size_t max_h = static_cast<size_t>(p_cfg.k_his);
		if (p_state.grad_history.size() > max_h) {
			p_state.grad_history.resize(max_h);
			p_state.grad_rms_history.resize(max_h);
			p_state.update_history.resize(max_h);
		}
	} else {
		p_state.grad_history.clear();
		p_state.grad_rms_history.clear();
		p_state.update_history.clear();
	}

	return diag;
}

} // namespace mathdot_nedo
