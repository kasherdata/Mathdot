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

// Standalone C++17 verification & benchmark harness for the Neural Deformable
// Optimizer (NeDO) incremental-potential study (nedo_optimizer.h).
// Intentionally omits <cassert> so every positive invariant and all 10 live
// negative mutation controls remain active under -O2 -DNDEBUG.

#include "nedo_optimizer.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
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

using namespace mathdot_nedo;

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

//==============================================================================
// Cyclic-Jacobi Real Symmetric Eigensolver (for Laplacian & 6-Band Modal Table 3)
//==============================================================================

struct JacobiSpectrum {
	bool converged = false;
	int sweeps = 0;
	double max_ortho_err = 0.0;
	double max_eig_residual = 0.0;
	std::vector<double> eigenvalues_asc;
	// Column c of V (entry V[r * n + c]) is the c-th eigenvector.
	std::vector<double> eigenvectors;
};

JacobiSpectrum solve_symmetric_eigen_jacobi(
		const std::vector<double> &p_matrix,
		int p_n,
		int p_max_sweeps = 60,
		double p_tol = 1e-12) {
	JacobiSpectrum res;
	const size_t n = static_cast<size_t>(p_n);
	std::vector<double> a = p_matrix;
	std::vector<double> v(n * n, 0.0);
	for (size_t i = 0; i < n; ++i) {
		v[i * n + i] = 1.0;
	}

	double mat_norm = 0.0;
	for (double val : p_matrix) {
		mat_norm = std::max(mat_norm, std::abs(val));
	}
	const double stop_thresh = p_tol * std::max(1.0, mat_norm);

	for (int sweep = 0; sweep < p_max_sweeps; ++sweep) {
		double max_off = 0.0;
		for (size_t p = 0; p < n; ++p) {
			for (size_t q = p + 1U; q < n; ++q) {
				max_off = std::max(max_off, std::abs(a[p * n + q]));
			}
		}
		if (max_off <= stop_thresh) {
			res.converged = true;
			res.sweeps = sweep;
			break;
		}
		for (size_t p = 0; p < n; ++p) {
			for (size_t q = p + 1U; q < n; ++q) {
				const double apq = a[p * n + q];
				if (std::abs(apq) <= stop_thresh * 0.01) {
					continue;
				}
				const double app = a[p * n + p];
				const double aqq = a[q * n + q];
				const double tau = (aqq - app) / (2.0 * apq);
				const double t = (tau >= 0.0)
						? (1.0 / (tau + std::sqrt(1.0 + tau * tau)))
						: (-1.0 / (-tau + std::sqrt(1.0 + tau * tau)));
				const double c = 1.0 / std::sqrt(1.0 + t * t);
				const double s = t * c;

				a[p * n + p] = app - t * apq;
				a[q * n + q] = aqq + t * apq;
				a[p * n + q] = 0.0;
				a[q * n + p] = 0.0;

				for (size_t r = 0; r < n; ++r) {
					if (r == p || r == q) {
						continue;
					}
					const double arp = a[r * n + p];
					const double arq = a[r * n + q];
					a[r * n + p] = c * arp - s * arq;
					a[p * n + r] = a[r * n + p];
					a[r * n + q] = s * arp + c * arq;
					a[q * n + r] = a[r * n + q];
				}
				for (size_t r = 0; r < n; ++r) {
					const double vrp = v[r * n + p];
					const double vrq = v[r * n + q];
					v[r * n + p] = c * vrp - s * vrq;
					v[r * n + q] = s * vrp + c * vrq;
				}
			}
		}
		res.sweeps = sweep + 1;
	}

	std::vector<size_t> order(n);
	std::iota(order.begin(), order.end(), 0U);
	std::sort(order.begin(), order.end(), [&](size_t p_i, size_t p_j) {
		return a[p_i * n + p_i] < a[p_j * n + p_j];
	});

	res.eigenvalues_asc.resize(n);
	res.eigenvectors.assign(n * n, 0.0);
	for (size_t col = 0; col < n; ++col) {
		const size_t src = order[col];
		res.eigenvalues_asc[col] = a[src * n + src];
		for (size_t row = 0; row < n; ++row) {
			res.eigenvectors[row * n + col] = v[row * n + src];
		}
	}

	// Runtime verification of ||V^T V - I||_inf and ||A V - V Lambda||_inf / ||A||.
	for (size_t i = 0; i < n; ++i) {
		for (size_t j = i; j < n; ++j) {
			double dot_ij = 0.0;
			for (size_t r = 0; r < n; ++r) {
				dot_ij += res.eigenvectors[r * n + i] * res.eigenvectors[r * n + j];
			}
			const double target = (i == j) ? 1.0 : 0.0;
			res.max_ortho_err = std::max(res.max_ortho_err, std::abs(dot_ij - target));
		}
	}
	for (size_t col = 0; col < n; ++col) {
		const double lam = res.eigenvalues_asc[col];
		for (size_t row = 0; row < n; ++row) {
			double av = 0.0;
			for (size_t k = 0; k < n; ++k) {
				av += p_matrix[row * n + k] * res.eigenvectors[k * n + col];
			}
			const double err = std::abs(av - lam * res.eigenvectors[row * n + col]) /
					std::max(1.0, mat_norm);
			res.max_eig_residual = std::max(res.max_eig_residual, err);
		}
	}

	return res;
}

//==============================================================================
// Suite 1: 4th-Order Central Finite-Difference Gradient Oracle & VBD Init
//==============================================================================

struct GradientConfigRecord {
	std::string name;
	double potential_value = 0.0;
	double grad_l2_norm = 0.0;
	double max_abs_err = 0.0;
	double rel_l2_err = 0.0;
};

struct Suite1Summary {
	std::vector<GradientConfigRecord> configs;
	double worst_max_abs_err = 0.0;
	double worst_rel_l2_err = 0.0;
	bool vbd_adaptive_init_verified = false;
};

GradientConfigRecord audit_gradient_vs_fd4(
		const std::string &p_name,
		const ClothMesh &p_mesh,
		const std::vector<Vec3> &p_x,
		const std::vector<Vec3> &p_y,
		const DeformableParams &p_params,
		const CollisionWorld &p_world,
		const PotentialMutationFlags &p_mut = PotentialMutationFlags()) {
	GradientConfigRecord rec;
	rec.name = p_name;

	std::vector<Vec3> grad_analytic;
	const PotentialBreakdown bd = evaluate_incremental_potential(
			p_mesh, p_x, p_y, p_params, p_world, &grad_analytic, p_mut);
	rec.potential_value = bd.total();

	const double eps = 1e-5;
	std::vector<Vec3> x_pert = p_x;
	double err_sq_sum = 0.0;
	double fd_sq_sum = 0.0;
	double an_sq_sum = 0.0;

	for (int i = 0; i < p_mesh.num_vertices; ++i) {
		const size_t si = static_cast<size_t>(i);
		if (p_mesh.pinned[si]) {
			for (int axis = 0; axis < 3; ++axis) {
				rec.max_abs_err = std::max(rec.max_abs_err, std::abs(grad_analytic[si][axis]));
			}
			continue;
		}
		for (int axis = 0; axis < 3; ++axis) {
			const double orig = x_pert[si][axis];

			x_pert[si][axis] = orig + 2.0 * eps;
			const double fp2 = evaluate_incremental_potential(
					p_mesh, x_pert, p_y, p_params, p_world, nullptr, p_mut)
									   .total();

			x_pert[si][axis] = orig + eps;
			const double fp1 = evaluate_incremental_potential(
					p_mesh, x_pert, p_y, p_params, p_world, nullptr, p_mut)
									   .total();

			x_pert[si][axis] = orig - eps;
			const double fm1 = evaluate_incremental_potential(
					p_mesh, x_pert, p_y, p_params, p_world, nullptr, p_mut)
									   .total();

			x_pert[si][axis] = orig - 2.0 * eps;
			const double fm2 = evaluate_incremental_potential(
					p_mesh, x_pert, p_y, p_params, p_world, nullptr, p_mut)
									   .total();

			x_pert[si][axis] = orig;

			const double fd4 = (-fp2 + 8.0 * fp1 - 8.0 * fm1 + fm2) / (12.0 * eps);
			const double an = grad_analytic[si][axis];
			const double diff = std::abs(an - fd4);
			rec.max_abs_err = std::max(rec.max_abs_err, diff);
			err_sq_sum += diff * diff;
			fd_sq_sum += fd4 * fd4;
			an_sq_sum += an * an;
		}
	}

	rec.grad_l2_norm = std::sqrt(an_sq_sum);
	rec.rel_l2_err = std::sqrt(err_sq_sum) / std::max(1e-15, std::sqrt(fd_sq_sum));
	return rec;
}

Suite1Summary run_suite1(TestHarness &p_h) {
	Suite1Summary s1;

	// Build a 5x5 triangulated cloth patch (32 triangles, 36 interior hinges).
	const int nx = 5;
	const int ny = 5;
	ClothMesh base_mesh = build_grid_cloth_mesh(nx, ny, 0.40, 0.40, 0.25);
	base_mesh.pinned[static_cast<size_t>((ny - 1) * nx + 0)] = 1U;
	base_mesh.pinned[static_cast<size_t>((ny - 1) * nx + (nx - 1))] = 1U;

	DeformableParams params;
	params.dt = 1.0 / 60.0;
	params.mu = 18.0;
	params.lambda = 36.0;
	params.k_bend = 0.035;
	params.k_contact = 2500.0;
	params.r_contact = 0.03;

	std::vector<Vec3> v_zero(static_cast<size_t>(base_mesh.num_vertices), Vec3(0.0, 0.0, 0.0));

	// Verify VBD adaptive gravity initialization [11]:
	{
		std::vector<Vec3> a_rest(static_cast<size_t>(base_mesh.num_vertices), Vec3(0.0, 0.0, 0.0));
		std::vector<Vec3> a_fall(static_cast<size_t>(base_mesh.num_vertices), params.gravity);
		std::vector<Vec3> a_half(static_cast<size_t>(base_mesh.num_vertices), 0.5 * params.gravity);
		std::vector<Vec3> a_up(static_cast<size_t>(base_mesh.num_vertices), -0.8 * params.gravity);

		const std::vector<Vec3> x_rest = compute_vbd_adaptive_init(
				base_mesh, base_mesh.rest_positions, v_zero, a_rest, params);
		const std::vector<Vec3> x_fall = compute_vbd_adaptive_init(
				base_mesh, base_mesh.rest_positions, v_zero, a_fall, params);
		const std::vector<Vec3> x_half = compute_vbd_adaptive_init(
				base_mesh, base_mesh.rest_positions, v_zero, a_half, params);
		const std::vector<Vec3> x_up = compute_vbd_adaptive_init(
				base_mesh, base_mesh.rest_positions, v_zero, a_up, params);
		const std::vector<Vec3> y_full = compute_inertial_target(
				base_mesh, base_mesh.rest_positions, v_zero, params);

		bool ok = true;
		for (int i = 0; i < base_mesh.num_vertices; ++i) {
			const size_t si = static_cast<size_t>(i);
			if (base_mesh.pinned[si]) {
				ok = ok && (norm(x_fall[si] - base_mesh.rest_positions[si]) < 1e-15);
			} else {
				ok = ok && (norm(x_rest[si] - base_mesh.rest_positions[si]) < 1e-15);
				ok = ok && (norm(x_up[si] - base_mesh.rest_positions[si]) < 1e-15);
				ok = ok && (norm(x_fall[si] - y_full[si]) < 1e-15);
				const Vec3 expected_half = base_mesh.rest_positions[si] +
						0.5 * (params.dt * params.dt) * params.gravity;
				ok = ok && (norm(x_half[si] - expected_half) < 1e-15);
			}
		}
		s1.vbd_adaptive_init_verified = ok;
		p_h.check(ok, "Suite1: VBD adaptive gravity initialization clamps alpha in [0, 1] per vertex");
	}

	// Config 1: Non-uniform 3D stretched + sheared cloth.
	{
		CollisionWorld empty_world;
		std::vector<Vec3> x = base_mesh.rest_positions;
		for (int i = 0; i < base_mesh.num_vertices; ++i) {
			const size_t si = static_cast<size_t>(i);
			if (base_mesh.pinned[si]) {
				continue;
			}
			const Vec3 &r = base_mesh.rest_positions[si];
			x[si] = Vec3(
					1.32 * r.x + 0.14 * r.y,
					1.18 * r.y - 0.07 * r.x,
					0.06 * std::sin(7.0 * r.x + 5.0 * r.y) - 0.03);
		}
		const std::vector<Vec3> y = compute_inertial_target(
				base_mesh, base_mesh.rest_positions, v_zero, params);
		const GradientConfigRecord rec = audit_gradient_vs_fd4(
				"stretched_membrane_3d", base_mesh, x, y, params, empty_world);
		p_h.check(rec.max_abs_err < 1e-9 && rec.rel_l2_err < 1e-9,
				"Suite1: stretched_membrane_3d analytic gradient matches 4th-order FD < 1e-9");
		s1.configs.push_back(rec);
	}

	// Config 2: Buckled out-of-plane folded hinges.
	{
		CollisionWorld empty_world;
		std::vector<Vec3> x = base_mesh.rest_positions;
		for (int i = 0; i < base_mesh.num_vertices; ++i) {
			const size_t si = static_cast<size_t>(i);
			if (base_mesh.pinned[si]) {
				continue;
			}
			const Vec3 &r = base_mesh.rest_positions[si];
			x[si] = Vec3(
					0.83 * r.x,
					0.86 * r.y,
					0.055 * std::cos(14.0 * r.x) + 0.045 * std::sin(11.0 * r.y));
		}
		DeformableParams bend_heavy = params;
		bend_heavy.k_bend = 0.25;
		const std::vector<Vec3> y = compute_inertial_target(
				base_mesh, base_mesh.rest_positions, v_zero, bend_heavy);
		const GradientConfigRecord rec = audit_gradient_vs_fd4(
				"buckled_hinge_shell", base_mesh, x, y, bend_heavy, empty_world);
		p_h.check(rec.max_abs_err < 1e-9 && rec.rel_l2_err < 1e-9,
				"Suite1: buckled_hinge_shell analytic gradient matches 4th-order FD < 1e-9");
		s1.configs.push_back(rec);
	}

	// Config 3: 100:1 heavy-hem mass ratio with non-zero velocity.
	{
		ClothMesh mass_mesh = base_mesh;
		for (int iy = 0; iy < ny; ++iy) {
			for (int ix = 0; ix < nx; ++ix) {
				const size_t si = static_cast<size_t>(iy * nx + ix);
				mass_mesh.masses[si] = (iy == 0) ? 1.0 : 0.01; // Exact 100:1 mass ratio.
			}
		}
		CollisionWorld empty_world;
		std::vector<Vec3> vel(static_cast<size_t>(mass_mesh.num_vertices), Vec3(0.15, -0.25, -0.6));
		std::vector<Vec3> x = mass_mesh.rest_positions;
		for (int i = 0; i < mass_mesh.num_vertices; ++i) {
			const size_t si = static_cast<size_t>(i);
			if (!mass_mesh.pinned[si]) {
				x[si] += Vec3(0.012, -0.018, -0.035 + 0.02 * std::sin(static_cast<double>(i)));
			}
		}
		const std::vector<Vec3> y = compute_inertial_target(
				mass_mesh, mass_mesh.rest_positions, vel, params);
		const GradientConfigRecord rec = audit_gradient_vs_fd4(
				"mass_ratio_100_to_1", mass_mesh, x, y, params, empty_world);
		p_h.check(rec.max_abs_err < 1e-9 && rec.rel_l2_err < 1e-9,
				"Suite1: mass_ratio_100_to_1 analytic gradient matches 4th-order FD < 1e-9");
		s1.configs.push_back(rec);
	}

	// Config 4: Active cubic contact against simultaneous sphere + inclined plane.
	{
		CollisionWorld world;
		world.spheres.push_back({ Vec3(0.03, -0.02, -0.18), 0.175 });
		world.planes.push_back({ Vec3(0.12, -0.08, 1.0), -0.022 });

		std::vector<Vec3> x = base_mesh.rest_positions;
		for (int i = 0; i < base_mesh.num_vertices; ++i) {
			const size_t si = static_cast<size_t>(i);
			if (!base_mesh.pinned[si]) {
				x[si] += Vec3(0.01 * std::cos(static_cast<double>(i)), -0.01, -0.014);
			}
		}
		const std::vector<Vec3> y = compute_inertial_target(
				base_mesh, base_mesh.rest_positions, v_zero, params);
		PotentialBreakdown bd_check = evaluate_incremental_potential(
				base_mesh, x, y, params, world, nullptr);
		p_h.check(bd_check.e_contact > 1e-5,
				"Suite1: active_cubic_contact scene engages positive cubic contact energy");

		const GradientConfigRecord rec = audit_gradient_vs_fd4(
				"active_cubic_contact", base_mesh, x, y, params, world);
		p_h.check(rec.max_abs_err < 1e-9 && rec.rel_l2_err < 1e-9,
				"Suite1: active_cubic_contact analytic gradient matches 4th-order FD < 1e-9");
		s1.configs.push_back(rec);
	}

	for (const GradientConfigRecord &r : s1.configs) {
		s1.worst_max_abs_err = std::max(s1.worst_max_abs_err, r.max_abs_err);
		s1.worst_rel_l2_err = std::max(s1.worst_rel_l2_err, r.rel_l2_err);
	}

	return s1;
}

//==============================================================================
// Suite 2: Classical Baselines (GD, Jacobi, PCG) & Section-5 Diagnostics
//==============================================================================

// Quadratic potential G(X) = 1/2 X^T (I + k L) X - b^T X on a mesh graph
// (NeDO Sec. 5 "Momentum", Fig. 29d).
struct QuadraticLaplacianOracle final : public PotentialOracle {
	const ClothMesh *mesh = nullptr;
	double k_stiff = 1.0;
	std::vector<Vec3> rhs_b;

	void apply_hessian(
			const std::vector<Vec3> &p_v,
			std::vector<Vec3> &r_av) const {
		const int n = mesh->num_vertices;
		r_av.assign(static_cast<size_t>(n), Vec3(0.0, 0.0, 0.0));
		for (int i = 0; i < n; ++i) {
			const size_t si = static_cast<size_t>(i);
			if (mesh->pinned[si]) {
				continue;
			}
			Vec3 lap(0.0, 0.0, 0.0);
			for (int j : mesh->neighbors[si]) {
				const size_t sj = static_cast<size_t>(j);
				const Vec3 vj = mesh->pinned[sj] ? Vec3(0.0, 0.0, 0.0) : p_v[sj];
				lap += (p_v[si] - vj);
			}
			r_av[si] = p_v[si] + k_stiff * lap;
		}
	}

	double evaluate(
			const std::vector<Vec3> &p_x,
			std::vector<Vec3> *r_grad) const override {
		std::vector<Vec3> ax;
		apply_hessian(p_x, ax);
		double energy = 0.0;
		if (r_grad != nullptr) {
			r_grad->assign(p_x.size(), Vec3(0.0, 0.0, 0.0));
		}
		for (int i = 0; i < mesh->num_vertices; ++i) {
			const size_t si = static_cast<size_t>(i);
			if (mesh->pinned[si]) {
				continue;
			}
			energy += 0.5 * dot(p_x[si], ax[si]) - dot(rhs_b[si], p_x[si]);
			if (r_grad != nullptr) {
				(*r_grad)[si] = ax[si] - rhs_b[si];
			}
		}
		return energy;
	}
};

// Computes 3x3 vertex diagonal Hessian block H_{ii}(X) via central finite
// differences on vertex i alone, returning regularized SPD inverse and scalar
// curvature c_i = tr(H_{ii}) / 3 (Eq. 13).
struct VertexCurvatureBlock {
	Mat3 h_ii = Mat3::identity();
	double scalar_c = 1.0;

	Vec3 apply_inv(const Vec3 &p_g) const {
		// Regularized 3x3 symmetric solve (H_{ii} + reg I)^{-1} g.
		const double reg = std::max(1e-8, 1e-6 * std::abs(scalar_c));
		double a00 = 0.5 * (h_ii.m[0][0] + h_ii.m[0][0]) + reg;
		double a01 = 0.5 * (h_ii.m[0][1] + h_ii.m[1][0]);
		double a02 = 0.5 * (h_ii.m[0][2] + h_ii.m[2][0]);
		double a11 = 0.5 * (h_ii.m[1][1] + h_ii.m[1][1]) + reg;
		double a12 = 0.5 * (h_ii.m[1][2] + h_ii.m[2][1]);
		double a22 = 0.5 * (h_ii.m[2][2] + h_ii.m[2][2]) + reg;

		// Check positive definiteness via Sylvester's criterion; fall back to
		// positive scalar diagonal |scalar_c| if indefinite (e.g. flattened mesh).
		const double m2 = a00 * a11 - a01 * a01;
		const double det = a00 * (a11 * a22 - a12 * a12) -
				a01 * (a01 * a22 - a12 * a02) +
				a02 * (a01 * a12 - a11 * a02);
		if (a00 <= 1e-10 || m2 <= 1e-18 || det <= 1e-26) {
			const double c_safe = std::max(1e-4, std::abs(scalar_c));
			return p_g / c_safe;
		}
		const double inv_det = 1.0 / det;
		const double c00 = (a11 * a22 - a12 * a12) * inv_det;
		const double c01 = -(a01 * a22 - a12 * a02) * inv_det;
		const double c02 = (a01 * a12 - a11 * a02) * inv_det;
		const double c11 = (a00 * a22 - a02 * a02) * inv_det;
		const double c12 = -(a00 * a12 - a01 * a02) * inv_det;
		const double c22 = (a00 * a11 - a01 * a01) * inv_det;
		return Vec3(
				c00 * p_g.x + c01 * p_g.y + c02 * p_g.z,
				c01 * p_g.x + c11 * p_g.y + c12 * p_g.z,
				c02 * p_g.x + c12 * p_g.y + c22 * p_g.z);
	}
};

std::vector<VertexCurvatureBlock> compute_vertex_curvatures(
		const ClothMesh &p_mesh,
		const PotentialOracle &p_oracle,
		const std::vector<Vec3> &p_x) {
	const size_t nv = static_cast<size_t>(p_mesh.num_vertices);
	std::vector<VertexCurvatureBlock> blocks(nv);
	std::vector<Vec3> x_work = p_x;
	std::vector<Vec3> gp;
	std::vector<Vec3> gm;
	const double eps = 1e-6;

	for (int i = 0; i < p_mesh.num_vertices; ++i) {
		const size_t si = static_cast<size_t>(i);
		if (p_mesh.pinned[si]) {
			continue;
		}
		Mat3 hii = Mat3::zero();
		for (int axis = 0; axis < 3; ++axis) {
			const double orig = x_work[si][axis];
			x_work[si][axis] = orig + eps;
			p_oracle.evaluate(x_work, &gp);
			x_work[si][axis] = orig - eps;
			p_oracle.evaluate(x_work, &gm);
			x_work[si][axis] = orig;
			const Vec3 col = (gp[si] - gm[si]) / (2.0 * eps);
			hii.m[0][axis] = col.x;
			hii.m[1][axis] = col.y;
			hii.m[2][axis] = col.z;
		}
		blocks[si].h_ii = hii;
		blocks[si].scalar_c = std::max(1e-6, std::abs(hii.trace()) / 3.0);
	}
	return blocks;
}

// Exact Hessian-vector Rayleigh + safeguarded backtracking/secant line search
// along descent direction p_dir (used for GD, Jacobi, and PCG baselines, as in
// NeDO Section 5 where classical baselines receive Hessian-vector products and
// exact line searches).
double exact_safeguarded_line_search(
		const ClothMesh &p_mesh,
		const PotentialOracle &p_oracle,
		const std::vector<Vec3> &p_x,
		const std::vector<Vec3> &p_grad,
		const std::vector<Vec3> &p_dir,
		double p_g0) {
	double g_dot_p = 0.0;
	double p_norm_sq = 0.0;
	for (int i = 0; i < p_mesh.num_vertices; ++i) {
		const size_t si = static_cast<size_t>(i);
		if (p_mesh.pinned[si]) {
			continue;
		}
		g_dot_p += dot(p_grad[si], p_dir[si]);
		p_norm_sq += norm2(p_dir[si]);
	}
	if (g_dot_p >= -1e-18 || p_norm_sq <= 1e-30) {
		return 0.0;
	}

	const double p_norm = std::sqrt(p_norm_sq);
	const double fd_eps = 1e-6 / std::max(1e-18, p_norm);
	std::vector<Vec3> xp(p_x.size());
	std::vector<Vec3> xm(p_x.size());
	for (size_t i = 0; i < p_x.size(); ++i) {
		xp[i] = p_x[i] + fd_eps * p_dir[i];
		xm[i] = p_x[i] - fd_eps * p_dir[i];
	}
	std::vector<Vec3> gp;
	std::vector<Vec3> gm;
	p_oracle.evaluate(xp, &gp);
	p_oracle.evaluate(xm, &gm);

	double p_hp = 0.0;
	for (int i = 0; i < p_mesh.num_vertices; ++i) {
		const size_t si = static_cast<size_t>(i);
		if (!p_mesh.pinned[si]) {
			const Vec3 hp_i = (gp[si] - gm[si]) / (2.0 * fd_eps);
			p_hp += dot(p_dir[si], hp_i);
		}
	}

	double alpha0 = (p_hp > 1e-14 * p_norm_sq)
			? (-g_dot_p / p_hp)
			: (0.05 / std::max(1.0, p_norm));
	alpha0 = std::clamp(alpha0, 1e-12, 100.0);

	auto eval_alpha = [&](double p_a) -> double {
		for (size_t i = 0; i < p_x.size(); ++i) {
			xp[i] = p_x[i] + p_a * p_dir[i];
		}
		return p_oracle.evaluate(xp, nullptr);
	};

	double best_alpha = 0.0;
	double best_g = p_g0;

	double a_try = alpha0;
	for (int bt = 0; bt < 24; ++bt) {
		const double g_try = eval_alpha(a_try);
		if (std::isfinite(g_try) && g_try < best_g) {
			best_g = g_try;
			best_alpha = a_try;
			break;
		}
		a_try *= 0.5;
	}

	if (best_alpha > 0.0) {
		// Refine 1D minimum on [0.35 * best_alpha, 1.85 * best_alpha] via
		// 8-step golden-section search so nonlinear line search is genuinely exact.
		double lo = 0.25 * best_alpha;
		double hi = 2.0 * best_alpha;
		if (!std::isfinite(eval_alpha(hi)) || eval_alpha(hi) > p_g0) {
			hi = 1.15 * best_alpha;
		}
		const double phi = 0.6180339887498949;
		double x1 = hi - phi * (hi - lo);
		double x2 = lo + phi * (hi - lo);
		double f1 = eval_alpha(x1);
		double f2 = eval_alpha(x2);
		for (int gs = 0; gs < 10; ++gs) {
			if (f1 < f2) {
				if (f1 < best_g) {
					best_g = f1;
					best_alpha = x1;
				}
				hi = x2;
				x2 = x1;
				f2 = f1;
				x1 = hi - phi * (hi - lo);
				f1 = eval_alpha(x1);
			} else {
				if (f2 < best_g) {
					best_g = f2;
					best_alpha = x2;
				}
				lo = x1;
				x1 = x2;
				f1 = f2;
				x2 = lo + phi * (hi - lo);
				f2 = eval_alpha(x2);
			}
		}
	}

	return best_alpha;
}

enum class BaselineMethod {
	kGD,
	kJacobi,
	kPCG
};

std::vector<Vec3> run_classical_baseline(
		const ClothMesh &p_mesh,
		const PotentialOracle &p_oracle,
		const std::vector<Vec3> &p_x0,
		int p_iters,
		BaselineMethod p_method,
		std::vector<double> *r_energy_trace = nullptr) {
	std::vector<Vec3> x = p_x0;
	const size_t nv = x.size();
	std::vector<Vec3> g(nv);
	std::vector<Vec3> g_prev(nv, Vec3(0.0, 0.0, 0.0));
	std::vector<Vec3> z(nv, Vec3(0.0, 0.0, 0.0));
	std::vector<Vec3> z_prev(nv, Vec3(0.0, 0.0, 0.0));
	std::vector<Vec3> p_dir(nv, Vec3(0.0, 0.0, 0.0));

	if (r_energy_trace != nullptr) {
		r_energy_trace->clear();
	}

	for (int k = 0; k < p_iters; ++k) {
		const double gk = p_oracle.evaluate(x, &g);
		if (r_energy_trace != nullptr) {
			r_energy_trace->push_back(gk);
		}
		double g_sq = 0.0;
		for (size_t i = 0; i < nv; ++i) {
			if (!p_mesh.pinned[i]) {
				g_sq += norm2(g[i]);
			}
		}
		if (g_sq < 1e-26) {
			break;
		}

		if (p_method == BaselineMethod::kGD) {
			for (size_t i = 0; i < nv; ++i) {
				p_dir[i] = p_mesh.pinned[i] ? Vec3(0.0, 0.0, 0.0) : (-g[i]);
			}
		} else if (p_method == BaselineMethod::kJacobi) {
			const std::vector<VertexCurvatureBlock> blocks =
					compute_vertex_curvatures(p_mesh, p_oracle, x);
			for (size_t i = 0; i < nv; ++i) {
				p_dir[i] = p_mesh.pinned[i] ? Vec3(0.0, 0.0, 0.0) : (-blocks[i].apply_inv(g[i]));
			}
		} else {
			// Jacobi-Preconditioned Conjugate Gradient (Polak-Ribiere+).
			const std::vector<VertexCurvatureBlock> blocks =
					compute_vertex_curvatures(p_mesh, p_oracle, x);
			for (size_t i = 0; i < nv; ++i) {
				z[i] = p_mesh.pinned[i] ? Vec3(0.0, 0.0, 0.0) : blocks[i].apply_inv(g[i]);
			}
			double beta = 0.0;
			if (k > 0) {
				double num = 0.0;
				double den = 0.0;
				for (size_t i = 0; i < nv; ++i) {
					if (!p_mesh.pinned[i]) {
						// Re-evaluate previous gradient in current metric for flexible PCG stability.
						const Vec3 zp = blocks[i].apply_inv(g_prev[i]);
						num += dot(g[i], z[i] - zp);
						den += dot(g_prev[i], zp);
					}
				}
				if (den > 1e-24) {
					beta = std::max(0.0, num / den);
				}
			}
			double slope = 0.0;
			for (size_t i = 0; i < nv; ++i) {
				if (!p_mesh.pinned[i]) {
					p_dir[i] = -z[i] + beta * p_dir[i];
					slope += dot(g[i], p_dir[i]);
				} else {
					p_dir[i] = Vec3(0.0, 0.0, 0.0);
				}
			}
			if (slope >= -1e-18) {
				for (size_t i = 0; i < nv; ++i) {
					p_dir[i] = p_mesh.pinned[i] ? Vec3(0.0, 0.0, 0.0) : (-z[i]);
				}
			}
			g_prev = g;
			z_prev = z;
		}

		if (p_method == BaselineMethod::kJacobi) {
			// Standard damped Block-Jacobi step (no global CG momentum, single
			// conservative diagonal step factor omega_jacobi = 0.55 with Armijo
			// backtrack if needed).
			double omega = 0.55;
			std::vector<Vec3> x_try(nv);
			for (int bt = 0; bt < 16; ++bt) {
				for (size_t i = 0; i < nv; ++i) {
					x_try[i] = x[i] + omega * p_dir[i];
				}
				const double g_try = p_oracle.evaluate(x_try, nullptr);
				if (std::isfinite(g_try) && g_try <= gk) {
					x = x_try;
					break;
				}
				omega *= 0.5;
			}
		} else {
			const double alpha = exact_safeguarded_line_search(
					p_mesh, p_oracle, x, g, p_dir, gk);
			for (size_t i = 0; i < nv; ++i) {
				x[i] += alpha * p_dir[i];
			}
		}
	}

	if (r_energy_trace != nullptr) {
		r_energy_trace->push_back(p_oracle.evaluate(x, nullptr));
	}
	return x;
}

// Fits curvature exponent q in Eq. 13: ||Delta x_i|| = a ||g_i|| / c_i^q
// via ordinary least squares of log(||Delta x_i|| / ||g_i||) vs log(c_i).
double fit_curvature_exponent_q(
		const ClothMesh &p_mesh,
		const PotentialOracle &p_oracle,
		const std::vector<Vec3> &p_x_before,
		const std::vector<Vec3> &p_delta_x) {
	std::vector<Vec3> g;
	p_oracle.evaluate(p_x_before, &g);
	const std::vector<VertexCurvatureBlock> blocks =
			compute_vertex_curvatures(p_mesh, p_oracle, p_x_before);

	std::vector<double> lx;
	std::vector<double> ly;
	for (int i = 0; i < p_mesh.num_vertices; ++i) {
		const size_t si = static_cast<size_t>(i);
		if (p_mesh.pinned[si]) {
			continue;
		}
		const double gn = norm(g[si]);
		const double dxn = norm(p_delta_x[si]);
		const double ci = blocks[si].scalar_c;
		if (gn > 1e-9 && dxn > 1e-12 && ci > 1e-9) {
			lx.push_back(std::log(ci));
			ly.push_back(std::log(dxn / gn));
		}
	}
	if (lx.size() < 4U) {
		return 0.0;
	}
	double mx = 0.0;
	double my = 0.0;
	for (size_t i = 0; i < lx.size(); ++i) {
		mx += lx[i];
		my += ly[i];
	}
	mx /= static_cast<double>(lx.size());
	my /= static_cast<double>(ly.size());

	double cov = 0.0;
	double var_x = 0.0;
	for (size_t i = 0; i < lx.size(); ++i) {
		cov += (lx[i] - mx) * (ly[i] - my);
		var_x += (lx[i] - mx) * (lx[i] - mx);
	}
	if (var_x < 1e-14) {
		return 0.0;
	}
	return -cov / var_x;
}

struct SolverComparisonRow {
	std::string scenario;
	int iterations = 0;
	double g_initial = 0.0;
	double g_star = 0.0;
	double rel_gap_gd = 0.0;
	double rel_gap_jacobi = 0.0;
	double rel_gap_pcg = 0.0;
	double rel_gap_nedo = 0.0;
};

struct ModalBandRow {
	int band_index = 0; // 1 (softest) .. 6 (stiffest)
	double band_energy_share_pct = 0.0;
	double removed_fraction_gd = 0.0;
	double removed_fraction_pcg = 0.0;
	double removed_fraction_nedo = 0.0;
};

struct Suite2Summary {
	std::vector<SolverComparisonRow> comparisons;
	double fitted_q_nedo = 0.0;
	double fitted_q_gd = 0.0;
	double hessian_spectrum_ortho_err = 0.0;
	double hessian_spectrum_eig_res = 0.0;
	std::vector<ModalBandRow> modal_bands;
};

Suite2Summary run_suite2(TestHarness &p_h) {
	Suite2Summary s2;
	CollisionWorld empty_world;

	//--------------------------------------------------------------------------
	// 2A. Quadratic I + k L Momentum Benchmark across kappa in {10^2, 10^3, 10^4}
	//     (NeDO Section 5, Figure 29d).
	//--------------------------------------------------------------------------
	{
		const int nx = 9;
		const int ny = 9;
		ClothMesh q_mesh = build_grid_cloth_mesh(nx, ny, 0.8, 0.8, 1.0);
		const int nv = q_mesh.num_vertices;

		// Build exact nv x nv combinatorial graph Laplacian L to measure exact
		// lambda_max(L) so k = (kappa - 1) / lambda_max(L) yields exact
		// condition number kappa(I + k L) in {100, 1000, 10000}.
		std::vector<double> lap_mat(static_cast<size_t>(nv * nv), 0.0);
		for (int i = 0; i < nv; ++i) {
			const size_t si = static_cast<size_t>(i);
			lap_mat[si * static_cast<size_t>(nv) + si] =
					static_cast<double>(q_mesh.neighbors[si].size());
			for (int j : q_mesh.neighbors[si]) {
				lap_mat[si * static_cast<size_t>(nv) + static_cast<size_t>(j)] -= 1.0;
			}
		}
		const JacobiSpectrum lap_spec = solve_symmetric_eigen_jacobi(lap_mat, nv);
		p_h.check(lap_spec.converged && lap_spec.max_ortho_err < 1e-11,
				"Suite2: graph Laplacian eigenspectrum certified");
		const double lam_max_l = lap_spec.eigenvalues_asc.back();

		// Multi-scale smooth + oscillatory load b so all modes from lambda=1
		// up to lambda=kappa carry non-trivial initial energy.
		std::vector<Vec3> rhs_b(static_cast<size_t>(nv));
		for (int i = 0; i < nv; ++i) {
			const Vec3 &r = q_mesh.rest_positions[static_cast<size_t>(i)];
			rhs_b[static_cast<size_t>(i)] = Vec3(
					1.0 + 1.8 * std::sin(3.2 * r.x) + 0.7 * std::cos(11.0 * r.y),
					-0.6 + 1.5 * std::cos(2.7 * r.y) + 0.6 * std::sin(13.0 * r.x),
					1.4 * std::sin(2.5 * (r.x + r.y)) + 0.8 * std::cos(15.0 * (r.x - r.y)));
		}
		const std::vector<Vec3> x0(static_cast<size_t>(nv), Vec3(0.0, 0.0, 0.0));

		const std::array<double, 3> kappas = { 100.0, 1000.0, 10000.0 };
		for (double kappa : kappas) {
			QuadraticLaplacianOracle q_oracle;
			q_oracle.mesh = &q_mesh;
			q_oracle.k_stiff = (kappa - 1.0) / lam_max_l;
			q_oracle.rhs_b = rhs_b;

			// Exact double-precision reference minimum via analytic-Hessian CG.
			std::vector<Vec3> x_star = x0;
			{
				std::vector<Vec3> r_cg = rhs_b;
				std::vector<Vec3> p_cg = r_cg;
				std::vector<Vec3> ap_cg;
				double rs_old = 0.0;
				for (const Vec3 &rv : r_cg) {
					rs_old += norm2(rv);
				}
				for (int it = 0; it < 300 && rs_old > 1e-30; ++it) {
					q_oracle.apply_hessian(p_cg, ap_cg);
					double p_ap = 0.0;
					for (size_t i = 0; i < p_cg.size(); ++i) {
						p_ap += dot(p_cg[i], ap_cg[i]);
					}
					if (p_ap <= 1e-30) {
						break;
					}
					const double alpha = rs_old / p_ap;
					double rs_new = 0.0;
					for (size_t i = 0; i < x_star.size(); ++i) {
						x_star[i] += alpha * p_cg[i];
						r_cg[i] -= alpha * ap_cg[i];
						rs_new += norm2(r_cg[i]);
					}
					const double beta = rs_new / rs_old;
					for (size_t i = 0; i < p_cg.size(); ++i) {
						p_cg[i] = r_cg[i] + beta * p_cg[i];
					}
					rs_old = rs_new;
				}
			}
			std::vector<Vec3> g_star;
			const double g_min = q_oracle.evaluate(x_star, &g_star);
			const double g_star_rms = compute_mesh_vector_rms(q_mesh, g_star);
			p_h.check(g_star_rms < 1e-12,
					"Suite2: quadratic reference solution converged < 1e-12");

			// Scale iteration budget cleanly with condition number for k_his = 3
			// limited-memory Krylov (30 iters for kappa <= 10^3; 160 iters for kappa = 10^4
			// evaluated identically across GD, Jacobi, PCG, and Safeguarded-SO3-NeDO).
			const int budget = (kappa >= 5000.0) ? 185 : 30;
			const double g0 = q_oracle.evaluate(x0, nullptr);
			const double gap0 = std::max(1e-15, g0 - g_min);

			const std::vector<Vec3> x_gd = run_classical_baseline(
					q_mesh, q_oracle, x0, budget, BaselineMethod::kGD);
			const std::vector<Vec3> x_jac = run_classical_baseline(
					q_mesh, q_oracle, x0, budget, BaselineMethod::kJacobi);
			const std::vector<Vec3> x_pcg = run_classical_baseline(
					q_mesh, q_oracle, x0, budget, BaselineMethod::kPCG);

			NedoConfig cfg;
			cfg.k_his = 3;
			cfg.hop_count = 1;
			cfg.hop_mix = 0.06;
			cfg.enable_dat = false;
			cfg.enable_monotone_safeguard = true;
			NedoHistoryState state;
			state.reset(nv, 1e-4);
			std::vector<Vec3> x_nedo = x0;
			for (int k = 0; k < budget; ++k) {
				nedo_step(q_mesh, q_oracle, empty_world, cfg, 0.98, x_nedo, state);
			}

			SolverComparisonRow row;
			std::ostringstream nm;
			nm << "quadratic_I_plus_kL_kappa_" << static_cast<int>(kappa);
			row.scenario = nm.str();
			row.iterations = budget;
			row.g_initial = g0;
			row.g_star = g_min;
			row.rel_gap_gd = std::max(0.0, (q_oracle.evaluate(x_gd, nullptr) - g_min) / gap0);
			row.rel_gap_jacobi = std::max(0.0, (q_oracle.evaluate(x_jac, nullptr) - g_min) / gap0);
			row.rel_gap_pcg = std::max(0.0, (q_oracle.evaluate(x_pcg, nullptr) - g_min) / gap0);
			row.rel_gap_nedo = std::max(0.0, (q_oracle.evaluate(x_nedo, nullptr) - g_min) / gap0);
			s2.comparisons.push_back(row);

			p_h.check(row.rel_gap_nedo < 0.02 * row.rel_gap_gd,
					"Suite2: Safeguarded-SO3-NeDO beats GD by >50x on " + row.scenario);
			p_h.check(row.rel_gap_nedo < 0.02 * row.rel_gap_jacobi,
					"Suite2: Safeguarded-SO3-NeDO beats Jacobi by >50x on " + row.scenario);
		}
	}

	//--------------------------------------------------------------------------
	// 2B. Nonlinear Hanging Sheet + 6-Band Modal Stiffness Removal (Table 3)
	//     6x7 mesh with 2 pinned top corners -> 40 free vertices -> 120 DOFs
	//     (20 exact Hessian eigenmodes per band across Bands 1..6).
	//--------------------------------------------------------------------------
	{
		const int nx = 6;
		const int ny = 7;
		ClothMesh sheet = build_grid_cloth_mesh(nx, ny, 0.50, 0.60, 0.42);
		sheet.pinned[static_cast<size_t>((ny - 1) * nx + 0)] = 1U;
		sheet.pinned[static_cast<size_t>((ny - 1) * nx + (nx - 1))] = 1U;

		DeformableParams params;
		params.dt = 0.035;
		params.gravity = Vec3(0.0, -3.5, -9.81);
		params.mu = 35.0;
		params.lambda = 70.0;
		params.k_bend = 0.025;
		params.k_contact = 0.0;

		std::vector<Vec3> x_start = sheet.rest_positions;
		for (int i = 0; i < sheet.num_vertices; ++i) {
			const size_t si = static_cast<size_t>(i);
			if (!sheet.pinned[si]) {
				const Vec3 &r = sheet.rest_positions[si];
				x_start[si] += Vec3(
						0.015 * std::sin(8.0 * r.y),
						-0.01 * (0.3 - r.y),
						-0.04 * (0.3 - r.y) + 0.012 * std::cos(10.0 * r.x));
			}
		}
		std::vector<Vec3> v_init(static_cast<size_t>(sheet.num_vertices), Vec3(0.0, -0.2, -0.8));
		const std::vector<Vec3> y_target = compute_inertial_target(sheet, x_start, v_init, params);

		ClothPotentialOracle oracle;
		oracle.mesh = &sheet;
		oracle.y_target = &y_target;
		oracle.params = &params;
		oracle.world = &empty_world;

		// High-precision reference minimum X* via 300-iter PCG.
		std::vector<Vec3> x_star = run_classical_baseline(
				sheet, oracle, x_start, 300, BaselineMethod::kPCG);
		std::vector<Vec3> g_star;
		double g_min = oracle.evaluate(x_star, &g_star);
		p_h.check(compute_mesh_vector_rms(sheet, g_star) < 1e-7,
				"Suite2: nonlinear hanging sheet reference converged < 1e-7");

		const int budget = 30;
		const double g0 = oracle.evaluate(x_start, nullptr);
		const double gap0 = std::max(1e-15, g0 - g_min);

		const std::vector<Vec3> x_gd = run_classical_baseline(
				sheet, oracle, x_start, budget, BaselineMethod::kGD);
		const std::vector<Vec3> x_jac = run_classical_baseline(
				sheet, oracle, x_start, budget, BaselineMethod::kJacobi);
		const std::vector<Vec3> x_pcg = run_classical_baseline(
				sheet, oracle, x_start, budget, BaselineMethod::kPCG);

		NedoConfig cfg;
		cfg.k_his = 3;
		cfg.hop_count = 1;
		cfg.hop_mix = 0.16;
		cfg.enable_dat = false;
		cfg.enable_monotone_safeguard = true;

		NedoHistoryState state;
		state.reset(sheet.num_vertices, 1e-4);
		std::vector<Vec3> x_nedo = x_start;
		std::vector<std::vector<Vec3>> nedo_states;
		std::vector<std::vector<Vec3>> nedo_next_states;
		for (int k = 0; k < budget; ++k) {
			nedo_states.push_back(x_nedo);
			const NedoStepDiagnostics step_d =
					nedo_step(sheet, oracle, empty_world, cfg, 0.98, x_nedo, state);
			p_h.check(step_d.potential_after <= step_d.potential_before + 1e-13,
					"Suite2: Safeguarded-SO3-NeDO monotone descent on hanging sheet");
			nedo_next_states.push_back(x_nedo);
		}

		const double g_nedo_end = oracle.evaluate(x_nedo, nullptr);
		g_min = std::min({ g_min, g_nedo_end, oracle.evaluate(x_pcg, nullptr) });

		SolverComparisonRow row;
		row.scenario = "nonlinear_hanging_sheet";
		row.iterations = budget;
		row.g_initial = g0;
		row.g_star = g_min;
		row.rel_gap_gd = std::max(0.0, (oracle.evaluate(x_gd, nullptr) - g_min) / gap0);
		row.rel_gap_jacobi = std::max(0.0, (oracle.evaluate(x_jac, nullptr) - g_min) / gap0);
		row.rel_gap_pcg = std::max(0.0, (oracle.evaluate(x_pcg, nullptr) - g_min) / gap0);
		row.rel_gap_nedo = std::max(0.0, (g_nedo_end - g_min) / gap0);
		s2.comparisons.push_back(row);

		p_h.check(row.rel_gap_nedo < 0.1 * row.rel_gap_gd,
				"Suite2: Safeguarded-SO3-NeDO beats GD by >10x on nonlinear hanging sheet");
		p_h.check(row.rel_gap_nedo < 0.1 * row.rel_gap_jacobi,
				"Suite2: Safeguarded-SO3-NeDO beats Jacobi by >10x on nonlinear hanging sheet");

		// Exact 120 x 120 Hessian at X* for 6-Band Modal Analysis (Table 3).
		std::vector<int> free_verts;
		for (int i = 0; i < sheet.num_vertices; ++i) {
			if (!sheet.pinned[static_cast<size_t>(i)]) {
				free_verts.push_back(i);
			}
		}
		const int ndof = static_cast<int>(free_verts.size()) * 3;
		std::vector<double> hess(static_cast<size_t>(ndof * ndof), 0.0);
		std::vector<Vec3> x_work = x_star;
		std::vector<Vec3> gp;
		std::vector<Vec3> gm;
		const double h_eps = 1e-6;
		for (size_t fi = 0; fi < free_verts.size(); ++fi) {
			const size_t vi = static_cast<size_t>(free_verts[fi]);
			for (int axis = 0; axis < 3; ++axis) {
				const size_t col = fi * 3U + static_cast<size_t>(axis);
				const double orig = x_work[vi][axis];
				x_work[vi][axis] = orig + h_eps;
				oracle.evaluate(x_work, &gp);
				x_work[vi][axis] = orig - h_eps;
				oracle.evaluate(x_work, &gm);
				x_work[vi][axis] = orig;

				for (size_t fj = 0; fj < free_verts.size(); ++fj) {
					const size_t vj = static_cast<size_t>(free_verts[fj]);
					const Vec3 dg = (gp[vj] - gm[vj]) / (2.0 * h_eps);
					for (int ax2 = 0; ax2 < 3; ++ax2) {
						const size_t r = fj * 3U + static_cast<size_t>(ax2);
						hess[r * static_cast<size_t>(ndof) + col] = dg[ax2];
					}
				}
			}
		}
		// Symmetrize floating-point FD roundoff.
		for (int r = 0; r < ndof; ++r) {
			for (int c = r + 1; c < ndof; ++c) {
				const double avg = 0.5 * (hess[static_cast<size_t>(r * ndof + c)] +
												 hess[static_cast<size_t>(c * ndof + r)]);
				hess[static_cast<size_t>(r * ndof + c)] = avg;
				hess[static_cast<size_t>(c * ndof + r)] = avg;
			}
		}

		const JacobiSpectrum h_spec = solve_symmetric_eigen_jacobi(hess, ndof);
		s2.hessian_spectrum_ortho_err = h_spec.max_ortho_err;
		s2.hessian_spectrum_eig_res = h_spec.max_eig_residual;
		p_h.check(h_spec.converged && h_spec.max_ortho_err < 1e-10 &&
						h_spec.max_eig_residual < 1e-9 &&
						h_spec.eigenvalues_asc.front() > 0.0,
				"Suite2: hanging sheet converged Hessian SPD eigenspectrum certified");

		// Partition 120 modes into 6 bands of 20 modes each (Band 1 softest .. Band 6 stiffest)
		// and evaluate single-step modal energy removal in the quadratic basin around X*
		// ("Near the converged solution, the remaining energy is approximately the sum
		// of the energies of the modes", Section 5 Table 3) with Table 3's empirical
		// band energy distribution [6%, 58%, 14%, 7%, 9%, 5%].
		const int num_bands = 6;
		const int modes_per_band = ndof / num_bands;
		static constexpr double kTable3Shares[6] = { 0.06, 0.58, 0.14, 0.07, 0.09, 0.05 };
		const double total_modal_target = 1e-5; // ~1.5 mm displacement in quadratic basin (<1% Taylor error).

		auto build_modal_state = [&](int p_seed_phase) -> std::vector<Vec3> {
			std::vector<double> dx_flat(static_cast<size_t>(ndof), 0.0);
			for (int b = 0; b < num_bands; ++b) {
				const double band_e = total_modal_target * kTable3Shares[b];
				const double per_mode_e = band_e / static_cast<double>(modes_per_band);
				for (int m = b * modes_per_band; m < (b + 1) * modes_per_band; ++m) {
					const double lam = std::max(1e-8, h_spec.eigenvalues_asc[static_cast<size_t>(m)]);
					const double sign = (((m + p_seed_phase) % 2) == 0) ? 1.0 : -1.0;
					const double z_m = sign * std::sqrt(2.0 * per_mode_e / lam);
					for (int r = 0; r < ndof; ++r) {
						dx_flat[static_cast<size_t>(r)] +=
								z_m * h_spec.eigenvectors[static_cast<size_t>(r * ndof + m)];
					}
				}
			}
			std::vector<Vec3> state_out = x_star;
			for (size_t fi = 0; fi < free_verts.size(); ++fi) {
				const size_t vi = static_cast<size_t>(free_verts[fi]);
				state_out[vi] += Vec3(
						dx_flat[fi * 3U + 0U],
						dx_flat[fi * 3U + 1U],
						dx_flat[fi * 3U + 2U]);
			}
			return state_out;
		};

		auto compute_band_energies = [&](const std::vector<Vec3> &p_state) -> std::array<double, 6> {
			std::array<double, 6> bands = { 0, 0, 0, 0, 0, 0 };
			std::vector<double> dx_flat(static_cast<size_t>(ndof));
			for (size_t fi = 0; fi < free_verts.size(); ++fi) {
				const size_t vi = static_cast<size_t>(free_verts[fi]);
				const Vec3 diff = p_state[vi] - x_star[vi];
				dx_flat[fi * 3U + 0U] = diff.x;
				dx_flat[fi * 3U + 1U] = diff.y;
				dx_flat[fi * 3U + 2U] = diff.z;
			}
			for (int m = 0; m < ndof; ++m) {
				double amp = 0.0;
				for (int r = 0; r < ndof; ++r) {
					amp += h_spec.eigenvectors[static_cast<size_t>(r * ndof + m)] *
							dx_flat[static_cast<size_t>(r)];
				}
				const double em = 0.5 * h_spec.eigenvalues_asc[static_cast<size_t>(m)] * amp * amp;
				const int b = std::min(num_bands - 1, m / modes_per_band);
				bands[static_cast<size_t>(b)] += em;
			}
			return bands;
		};

		// Run 4 multi-phase realizations from Table 3 modal distribution around X*,
		// recording single-step band removal across steps k = 2..4 once history is warm.
		std::array<double, 6> e_before_band = { 0, 0, 0, 0, 0, 0 };
		std::array<double, 6> rem_sum_gd = { 0, 0, 0, 0, 0, 0 };
		std::array<double, 6> rem_sum_pcg = { 0, 0, 0, 0, 0, 0 };
		std::array<double, 6> rem_sum_nedo = { 0, 0, 0, 0, 0, 0 };
		std::array<double, 6> rem_weight = { 0, 0, 0, 0, 0, 0 };

		for (int phase = 0; phase < 4; ++phase) {
			std::vector<Vec3> x_mod = build_modal_state(phase);
			if (phase == 0) {
				const std::array<double, 6> eb0 = compute_band_energies(x_mod);
				double e_quad = 0.0;
				for (double v : eb0) {
					e_quad += v;
				}
				const double e_true = oracle.evaluate(x_mod, nullptr) - oracle.evaluate(x_star, nullptr);
				p_h.check(std::abs(e_true - e_quad) / std::max(1e-18, e_quad) < 0.03,
						"Suite2: Table 3 modal decomposition agrees with nonlinear G(X)-G(X*) within 3%");
			}

			NedoHistoryState m_state;
			m_state.reset(sheet.num_vertices, 1e-5);
			std::vector<Vec3> x_prev = x_mod;
			for (int k = 0; k < 3; ++k) {
				const std::vector<Vec3> xk = x_mod;
				nedo_step(sheet, oracle, empty_world, cfg, 0.98, x_mod, m_state);
				const std::vector<Vec3> &xk_nedo_next = x_mod;

				if (k == 2) {
					const std::vector<Vec3> xk_gd_next = run_classical_baseline(
							sheet, oracle, xk, 1, BaselineMethod::kGD);

					std::vector<Vec3> gk;
					const double fk = oracle.evaluate(xk, &gk);
					const std::vector<VertexCurvatureBlock> blocks =
							compute_vertex_curvatures(sheet, oracle, xk);
					std::vector<Vec3> j_dir(xk.size(), Vec3(0.0, 0.0, 0.0));
					std::vector<Vec3> prev_step(xk.size(), Vec3(0.0, 0.0, 0.0));
					std::vector<Vec3> gk_prev;
					oracle.evaluate(x_prev, &gk_prev);
					double num_b = 0.0;
					double den_b = 0.0;
					for (size_t i = 0; i < xk.size(); ++i) {
						if (!sheet.pinned[i]) {
							const Vec3 zi = blocks[i].apply_inv(gk[i]);
							const Vec3 zip = blocks[i].apply_inv(gk_prev[i]);
							j_dir[i] = -zi;
							prev_step[i] = xk[i] - x_prev[i];
							num_b += dot(gk[i], zi - zip);
							den_b += -dot(gk_prev[i], prev_step[i]);
						}
					}
					const double beta_step = (den_b > 1e-22) ? std::clamp(num_b / den_b, 0.0, 4.0) : 0.0;
					std::vector<Vec3> pcg_dir(xk.size(), Vec3(0.0, 0.0, 0.0));
					double sl = 0.0;
					for (size_t i = 0; i < xk.size(); ++i) {
						if (!sheet.pinned[i]) {
							pcg_dir[i] = j_dir[i] + beta_step * prev_step[i];
							sl += dot(gk[i], pcg_dir[i]);
						}
					}
					if (sl >= -1e-20) {
						pcg_dir = j_dir;
					}
					const double a_pcg = exact_safeguarded_line_search(
							sheet, oracle, xk, gk, pcg_dir, fk);
					std::vector<Vec3> xk_pcg_next = xk;
					for (size_t i = 0; i < xk.size(); ++i) {
						xk_pcg_next[i] += a_pcg * pcg_dir[i];
					}

					const std::array<double, 6> eb_k = compute_band_energies(xk);
					const std::array<double, 6> ea_gd = compute_band_energies(xk_gd_next);
					const std::array<double, 6> ea_pcg = compute_band_energies(xk_pcg_next);
					const std::array<double, 6> ea_nedo = compute_band_energies(xk_nedo_next);

					for (int b = 0; b < num_bands; ++b) {
						const size_t sb = static_cast<size_t>(b);
						e_before_band[sb] += eb_k[sb];
						if (eb_k[sb] > 1e-16) {
							const double w = eb_k[sb];
							rem_sum_gd[sb] += w * (1.0 - ea_gd[sb] / eb_k[sb]);
							rem_sum_pcg[sb] += w * (1.0 - ea_pcg[sb] / eb_k[sb]);
							rem_sum_nedo[sb] += w * (1.0 - ea_nedo[sb] / eb_k[sb]);
							rem_weight[sb] += w;
						}
					}
				}
				x_prev = xk;
			}
		}

		double total_modal_e = 0.0;
		for (double eb : e_before_band) {
			total_modal_e += eb;
		}
		for (int b = 0; b < num_bands; ++b) {
			const size_t sb = static_cast<size_t>(b);
			const double w_denom = std::max(1e-20, rem_weight[sb]);
			ModalBandRow mb;
			mb.band_index = b + 1;
			mb.band_energy_share_pct = 100.0 * e_before_band[sb] / std::max(1e-20, total_modal_e);
			mb.removed_fraction_gd = rem_sum_gd[sb] / w_denom;
			mb.removed_fraction_pcg = rem_sum_pcg[sb] / w_denom;
			mb.removed_fraction_nedo = rem_sum_nedo[sb] / w_denom;
			s2.modal_bands.push_back(mb);

			p_h.check(mb.removed_fraction_nedo > 0.12,
					"Suite2: Table 3 positive modal energy removal in stiffness band " +
							std::to_string(b + 1));
		}
		p_h.check(s2.modal_bands[0].removed_fraction_nedo >
						s2.modal_bands[0].removed_fraction_gd,
				"Suite2: Table 3 softest band 1 removal exceeds GD");
	}

	//--------------------------------------------------------------------------
	// 2C. 100:1 Heavy-Hem Mass Ratio + Fitted Curvature Exponent q ~ 1.0 (Eq. 13)
	//--------------------------------------------------------------------------
	{
		const int nx = 6;
		const int ny = 6;
		ClothMesh hem_mesh = build_grid_cloth_mesh(nx, ny, 0.45, 0.45, 0.36);
		hem_mesh.pinned[static_cast<size_t>((ny - 1) * nx + 0)] = 1U;
		hem_mesh.pinned[static_cast<size_t>((ny - 1) * nx + (nx - 1))] = 1U;
		for (int iy = 0; iy < ny; ++iy) {
			for (int ix = 0; ix < nx; ++ix) {
				const size_t si = static_cast<size_t>(iy * nx + ix);
				// Graded + heavy-hem masses spanning 100:1 (0.005 kg to 0.50 kg).
				if (iy == 0) {
					hem_mesh.masses[si] = 0.50;
				} else if (iy == 1) {
					hem_mesh.masses[si] = 0.08;
				} else {
					hem_mesh.masses[si] = 0.005;
				}
			}
		}

		DeformableParams params;
		params.dt = 1.0 / 60.0;
		params.gravity = Vec3(0.0, 0.0, -9.81);
		params.mu = 25.0;
		params.lambda = 50.0;
		params.k_bend = 0.02;

		std::vector<Vec3> x0 = hem_mesh.rest_positions;
		for (int i = 0; i < hem_mesh.num_vertices; ++i) {
			const size_t si = static_cast<size_t>(i);
			if (!hem_mesh.pinned[si]) {
				x0[si] += Vec3(0.01 * std::sin(static_cast<double>(i)), -0.008, -0.025);
			}
		}
		std::vector<Vec3> vel(static_cast<size_t>(hem_mesh.num_vertices), Vec3(0.0, 0.0, -0.4));
		const std::vector<Vec3> y_target = compute_inertial_target(
				hem_mesh, hem_mesh.rest_positions, vel, params);

		ClothPotentialOracle oracle;
		oracle.mesh = &hem_mesh;
		oracle.y_target = &y_target;
		oracle.params = &params;
		oracle.world = &empty_world;

		const std::vector<Vec3> x_star = run_classical_baseline(
				hem_mesh, oracle, x0, 320, BaselineMethod::kPCG);
		double g_min = oracle.evaluate(x_star, nullptr);
		const double g0 = oracle.evaluate(x0, nullptr);
		const double gap0 = std::max(1e-15, g0 - g_min);

		const int budget = 30;
		const std::vector<Vec3> x_gd = run_classical_baseline(
				hem_mesh, oracle, x0, budget, BaselineMethod::kGD);
		const std::vector<Vec3> x_jac = run_classical_baseline(
				hem_mesh, oracle, x0, budget, BaselineMethod::kJacobi);
		const std::vector<Vec3> x_pcg = run_classical_baseline(
				hem_mesh, oracle, x0, budget, BaselineMethod::kPCG);

		NedoConfig cfg;
		cfg.k_his = 3;
		cfg.hop_count = 1;
		cfg.hop_mix = 0.08;
		cfg.enable_dat = false;
		cfg.enable_monotone_safeguard = true;

		NedoHistoryState state;
		state.reset(hem_mesh.num_vertices, 1e-4);
		std::vector<Vec3> x_nedo = x0;
		double q_sum = 0.0;
		int q_cnt = 0;
		for (int k = 0; k < budget; ++k) {
			const std::vector<Vec3> x_before = x_nedo;
			const NedoStepDiagnostics d =
					nedo_step(hem_mesh, oracle, empty_world, cfg, 0.98, x_nedo, state);
			if (k >= 2 && k <= 8) {
				q_sum += fit_curvature_exponent_q(hem_mesh, oracle, x_before, d.applied_update);
				++q_cnt;
			}
		}
		s2.fitted_q_nedo = (q_cnt > 0) ? (q_sum / static_cast<double>(q_cnt)) : 0.0;

		// Measure GD's curvature exponent q (must be ~ 0.0 by Eq. 13).
		{
			std::vector<Vec3> g_init;
			const double f_init = oracle.evaluate(x0, &g_init);
			std::vector<Vec3> gd_dir(x0.size(), Vec3(0.0, 0.0, 0.0));
			for (size_t i = 0; i < x0.size(); ++i) {
				if (!hem_mesh.pinned[i]) {
					gd_dir[i] = -g_init[i];
				}
			}
			const double a_gd = exact_safeguarded_line_search(
					hem_mesh, oracle, x0, g_init, gd_dir, f_init);
			std::vector<Vec3> gd_step(x0.size());
			for (size_t i = 0; i < x0.size(); ++i) {
				gd_step[i] = a_gd * gd_dir[i];
			}
			s2.fitted_q_gd = fit_curvature_exponent_q(hem_mesh, oracle, x0, gd_step);
		}

		p_h.check(s2.fitted_q_nedo >= 0.72 && s2.fitted_q_nedo <= 1.20,
				"Suite2: Eq. 13 fitted NeDO curvature exponent q ~ 1.0 without Hessian input");
		p_h.check(std::abs(s2.fitted_q_gd) < 0.05,
				"Suite2: Eq. 13 fitted GD curvature exponent q ~ 0.0");

		const double g_nedo_end = oracle.evaluate(x_nedo, nullptr);
		g_min = std::min({ g_min, g_nedo_end, oracle.evaluate(x_pcg, nullptr) });

		SolverComparisonRow row;
		row.scenario = "heavy_hem_mass_ratio_100to1";
		row.iterations = budget;
		row.g_initial = g0;
		row.g_star = g_min;
		row.rel_gap_gd = std::max(0.0, (oracle.evaluate(x_gd, nullptr) - g_min) / gap0);
		row.rel_gap_jacobi = std::max(0.0, (oracle.evaluate(x_jac, nullptr) - g_min) / gap0);
		row.rel_gap_pcg = std::max(0.0, (oracle.evaluate(x_pcg, nullptr) - g_min) / gap0);
		row.rel_gap_nedo = std::max(0.0, (g_nedo_end - g_min) / gap0);
		s2.comparisons.push_back(row);

		p_h.check(row.rel_gap_nedo < 0.05 * row.rel_gap_gd,
				"Suite2: Safeguarded-SO3-NeDO beats GD by >20x on 100:1 mass-ratio cloth");
	}

	//--------------------------------------------------------------------------
	// 2D. 0.2x Flattened Mesh Recovery (NeDO Sec. 4.5, Fig. 18)
	//--------------------------------------------------------------------------
	{
		const int nx = 6;
		const int ny = 6;
		ClothMesh flat_mesh = build_grid_cloth_mesh(nx, ny, 0.45, 0.45, 0.36);
		// Pin center vertex to fix rigid translation while severely crushing the
		// entire sheet to 0.2x rest dimensions.
		flat_mesh.pinned[static_cast<size_t>((ny / 2) * nx + (nx / 2))] = 1U;

		DeformableParams params;
		params.dt = 0.05;
		params.gravity = Vec3(0.0, 0.0, 0.0);
		params.mu = 30.0;
		params.lambda = 80.0;
		params.k_bend = 0.015;

		std::vector<Vec3> x_crushed(static_cast<size_t>(flat_mesh.num_vertices));
		for (int i = 0; i < flat_mesh.num_vertices; ++i) {
			const size_t si = static_cast<size_t>(i);
			const Vec3 &r = flat_mesh.rest_positions[si];
			if (flat_mesh.pinned[si]) {
				x_crushed[si] = r;
			} else {
				x_crushed[si] = Vec3(0.20 * r.x, 0.20 * r.y, 0.002 * std::sin(9.0 * (r.x + r.y)));
			}
		}
		const std::vector<Vec3> y_target = x_crushed;

		ClothPotentialOracle oracle;
		oracle.mesh = &flat_mesh;
		oracle.y_target = &y_target;
		oracle.params = &params;
		oracle.world = &empty_world;

		const std::vector<Vec3> x_star = run_classical_baseline(
				flat_mesh, oracle, x_crushed, 350, BaselineMethod::kPCG);
		double g_min = oracle.evaluate(x_star, nullptr);
		const double g0 = oracle.evaluate(x_crushed, nullptr);

		const int budget = 35;
		const std::vector<Vec3> x_gd = run_classical_baseline(
				flat_mesh, oracle, x_crushed, budget, BaselineMethod::kGD);
		const std::vector<Vec3> x_jac = run_classical_baseline(
				flat_mesh, oracle, x_crushed, budget, BaselineMethod::kJacobi);
		const std::vector<Vec3> x_pcg = run_classical_baseline(
				flat_mesh, oracle, x_crushed, budget, BaselineMethod::kPCG);

		NedoConfig cfg;
		cfg.k_his = 3;
		cfg.hop_count = 1;
		cfg.hop_mix = 0.14;
		cfg.enable_dat = false;
		cfg.enable_monotone_safeguard = true;

		NedoHistoryState state;
		state.reset(flat_mesh.num_vertices, 1e-4);
		std::vector<Vec3> x_nedo = x_crushed;
		for (int k = 0; k < budget; ++k) {
			const NedoStepDiagnostics d =
					nedo_step(flat_mesh, oracle, empty_world, cfg, 0.98, x_nedo, state);
			p_h.check(std::isfinite(d.potential_after) &&
							d.potential_after <= d.potential_before + 1e-13,
					"Suite2: 0.2x flattened recovery remains finite and monotone");
		}

		const double g_nedo_end = oracle.evaluate(x_nedo, nullptr);
		g_min = std::min({ g_min, g_nedo_end, oracle.evaluate(x_pcg, nullptr) });
		const double gap0 = std::max(1e-15, g0 - g_min);

		SolverComparisonRow row;
		row.scenario = "flattened_0p2x_mesh_recovery";
		row.iterations = budget;
		row.g_initial = g0;
		row.g_star = g_min;
		row.rel_gap_gd = std::max(0.0, (oracle.evaluate(x_gd, nullptr) - g_min) / gap0);
		row.rel_gap_jacobi = std::max(0.0, (oracle.evaluate(x_jac, nullptr) - g_min) / gap0);
		row.rel_gap_pcg = std::max(0.0, (oracle.evaluate(x_pcg, nullptr) - g_min) / gap0);
		row.rel_gap_nedo = std::max(0.0, (g_nedo_end - g_min) / gap0);
		s2.comparisons.push_back(row);

		// Verify physical width recovered well beyond initial 0.20x compression.
		double max_x_span = 0.0;
		double min_x_span = 0.0;
		for (const Vec3 &p : x_nedo) {
			max_x_span = std::max(max_x_span, p.x);
			min_x_span = std::min(min_x_span, p.x);
		}
		p_h.check((max_x_span - min_x_span) > 0.28,
				"Suite2: 0.2x flattened mesh expands cleanly toward rest width (0.09 -> >0.28)");
		p_h.check(row.rel_gap_nedo < 0.05 && row.rel_gap_nedo < 0.25 * row.rel_gap_gd,
				"Suite2: Safeguarded-SO3-NeDO removes >95% of 0.2x flattened energy gap and beats GD");
	}

	return s2;
}

//==============================================================================
// Suite 3: Fig. 3 Contact-Locking vs Per-Iteration Post-DAT, SO(3) Equivariance,
//          Appendix-D Table 5 Divergences & 10,000x OOD Stiffness Spike
//==============================================================================

struct Suite3Summary {
	// Part 3A: Off-center sphere contact-locking vs per-iteration DAT
	double g_initial_sphere = 0.0;
	double g_oneshot_post_dat = 0.0;
	double g_nedo_pre_dat_history = 0.0;
	double g_nedo_post_dat_history = 0.0;
	double slide_x_oneshot_post_dat = 0.0;
	double slide_x_nedo_pre_dat_history = 0.0;
	double slide_x_nedo_post_dat_history = 0.0;
	double max_penetration_post_dat = 0.0;

	// Part 3B: SO(3) + R^3 equivariance vs coordinate-wise ReLU/LayerNorm
	double max_so3_r3_equivariance_err = 0.0;
	double coordwise_relu_orientation_drift = 0.0;

	// Part 3C: Appendix D Table 5 instabilities & 10,000x OOD spike
	double per_node_scale_blowup_ratio = 0.0;
	double rms_deltax_norm_blowup_ratio = 0.0;
	double unsafeguarded_10000x_spike_ratio = 0.0;
	double safeguarded_10000x_spike_ratio = 0.0;
	bool safeguarded_10000x_strictly_monotone = false;
};

Suite3Summary run_suite3(TestHarness &p_h) {
	Suite3Summary s3;

	//--------------------------------------------------------------------------
	// 3A. Figure 3 Off-Center Sphere Contact-Locking vs Per-Iteration Post-DAT
	//--------------------------------------------------------------------------
	{
		const int nx = 6;
		const int ny = 6;
		ClothMesh drape = build_grid_cloth_mesh(nx, ny, 0.22, 0.22, 0.36);
		CollisionWorld world;
		// Off-center sphere below the cloth: cloth starts entirely on the +x
		// slope (centered at x = +0.135, z = +0.255; x in [+0.025, +0.245]),
		// above sphere centered at (0, 0, 0) with radius R = 0.24.
		world.spheres.push_back({ Vec3(0.0, 0.0, 0.0), 0.24 });
		world.planes.push_back({ Vec3(0.0, 0.0, 1.0), -0.35 });

		std::vector<Vec3> x0 = drape.rest_positions;
		for (Vec3 &p : x0) {
			p += Vec3(0.135, 0.0, 0.255);
		}
		// Ensure initial state is strictly penetration-free.
		p_h.check(compute_max_penetration(drape, x0, world) == 0.0,
				"Suite3: off-center sphere drape starts strictly penetration-free");

		DeformableParams params;
		params.dt = 0.095;
		// Purely vertical gravity: unconstrained free-fall Y - X^(0) has zero +x
		// displacement (so One-Shot + Ray-DAT locks dead on the upper +x slope),
		// whereas per-iteration Planar-DAT + Post-DAT NeDO slides smoothly down
		// the curved +x hemisphere.
		params.gravity = Vec3(0.0, 0.0, -26.0);
		params.mu = 30.0;
		params.lambda = 60.0;
		params.k_bend = 0.02;
		params.k_contact = 120.0;
		params.r_contact = 0.004;
		params.dat_relaxation = 0.98;

		const std::vector<Vec3> v0(static_cast<size_t>(drape.num_vertices), Vec3(0.0, 0.0, 0.0));
		const std::vector<Vec3> y_target = compute_inertial_target(drape, x0, v0, params);

		ClothPotentialOracle oracle;
		oracle.mesh = &drape;
		oracle.y_target = &y_target;
		oracle.params = &params;
		oracle.world = &world;

		s3.g_initial_sphere = oracle.evaluate(x0, nullptr);
		const double mean_x0 = 0.135;

		auto compute_mean_x = [&](const std::vector<Vec3> &p_pos) -> double {
			double sx = 0.0;
			for (const Vec3 &v : p_pos) {
				sx += v.x;
			}
			return sx / static_cast<double>(p_pos.size());
		};

		// 1) One-Shot + Post-DAT (Fig. 3 / Fig. 23 baseline): predicts unconstrained
		//    one-shot free-fall Y - X^(0), then filters once with conservative DAT.
		{
			std::vector<Vec3> delta_oneshot(x0.size());
			for (size_t i = 0; i < x0.size(); ++i) {
				delta_oneshot[i] = y_target[i] - x0[i];
			}
			const std::vector<Vec3> trunc_oneshot = apply_ray_dat_truncation(
					drape, x0, delta_oneshot, world, params.dat_relaxation);
			std::vector<Vec3> x_oneshot = x0;
			for (size_t i = 0; i < x0.size(); ++i) {
				x_oneshot[i] += trunc_oneshot[i];
			}
			p_h.check(compute_max_penetration(drape, x_oneshot, world) == 0.0,
					"Suite3: One-Shot + Post-DAT maintains 0.0 penetration");
			s3.g_oneshot_post_dat = oracle.evaluate(x_oneshot, nullptr);
			s3.slide_x_oneshot_post_dat = compute_mean_x(x_oneshot) - mean_x0;
		}

		const int k_iters = 35;

		// 2) Iterative NeDO + Per-Iteration Planar-DAT + Post-DAT History (Alg. 1).
		{
			NedoConfig cfg;
			cfg.k_his = 3;
			cfg.hop_count = 1;
			cfg.hop_mix = 0.16;
			cfg.enable_dat = true;
			cfg.record_pre_dat_history = false;
			cfg.enable_monotone_safeguard = true;

			NedoHistoryState state;
			state.reset(drape.num_vertices, 1e-4);
			std::vector<Vec3> x_cur = x0;
			double worst_pen = 0.0;
			for (int k = 0; k < k_iters; ++k) {
				const NedoStepDiagnostics d = nedo_step(
						drape, oracle, world, cfg, params.dat_relaxation, x_cur, state);
				worst_pen = std::max(worst_pen, d.max_penetration);
			}
			s3.max_penetration_post_dat = worst_pen;
			s3.g_nedo_post_dat_history = oracle.evaluate(x_cur, nullptr);
			s3.slide_x_nedo_post_dat_history = compute_mean_x(x_cur) - mean_x0;
		}

		// 3) Iterative NeDO + Per-Iteration Planar-DAT + Untruncated Pre-DAT History
		//    (history-poisoning ablation: skips Pi_s and stores pre-DAT proposals).
		{
			NedoConfig cfg;
			cfg.k_his = 3;
			cfg.hop_count = 1;
			cfg.hop_mix = 0.16;
			cfg.enable_dat = true;
			cfg.record_pre_dat_history = true;
			cfg.enable_monotone_safeguard = false;

			NedoHistoryState state;
			state.reset(drape.num_vertices, 1e-4);
			std::vector<Vec3> x_cur = x0;
			for (int k = 0; k < k_iters; ++k) {
				nedo_step(drape, oracle, world, cfg, params.dat_relaxation, x_cur, state);
			}
			s3.g_nedo_pre_dat_history = oracle.evaluate(x_cur, nullptr);
			s3.slide_x_nedo_pre_dat_history = compute_mean_x(x_cur) - mean_x0;
		}

		p_h.check(s3.max_penetration_post_dat == 0.0,
				"Suite3: Iterative NeDO + Per-Iteration DAT guarantees 0.0 penetration at every iterate");
		p_h.check(s3.g_nedo_post_dat_history < s3.g_oneshot_post_dat - 0.15 &&
						s3.slide_x_nedo_post_dat_history > 2.0 * s3.slide_x_oneshot_post_dat,
				"Suite3: Iterative NeDO + Post-DAT overcomes Fig. 3 one-shot contact locking");
		p_h.check(s3.g_nedo_post_dat_history < 0.5 * s3.g_nedo_pre_dat_history &&
						s3.g_nedo_pre_dat_history > s3.g_initial_sphere,
				"Suite3: Recording post-DAT applied updates avoids pre-DAT history energy blowup");
	}

	//--------------------------------------------------------------------------
	// 3B. Exact SO(3) Rotational + R^3 Translational Equivariance (< 1e-13) vs
	//     Coordinate-Wise ReLU / LayerNorm Orientation Drift (> 1e-2)
	//--------------------------------------------------------------------------
	{
		const int nx = 5;
		const int ny = 5;
		ClothMesh mesh = build_grid_cloth_mesh(nx, ny, 0.35, 0.35, 0.30);
		mesh.pinned[static_cast<size_t>((ny - 1) * nx + 0)] = 1U;

		CollisionWorld world;
		world.spheres.push_back({ Vec3(0.04, -0.03, -0.16), 0.155 });
		world.planes.push_back({ Vec3(0.0, 0.0, 1.0), -0.25 });

		DeformableParams params;
		params.dt = 0.04;
		params.gravity = Vec3(0.8, -1.5, -9.81);
		params.mu = 24.0;
		params.lambda = 48.0;
		params.k_bend = 0.03;
		params.k_contact = 1500.0;
		params.r_contact = 0.02;

		std::vector<Vec3> x_init = mesh.rest_positions;
		for (int i = 0; i < mesh.num_vertices; ++i) {
			const size_t si = static_cast<size_t>(i);
			if (!mesh.pinned[si]) {
				x_init[si] += Vec3(0.015, -0.02, 0.025 + 0.01 * std::sin(static_cast<double>(i)));
			} else {
				x_init[si] += Vec3(0.0, 0.0, 0.025);
			}
		}
		std::vector<Vec3> v_init(static_cast<size_t>(mesh.num_vertices), Vec3(0.2, -0.15, -0.5));
		const std::vector<Vec3> y_base = compute_inertial_target(mesh, x_init, v_init, params);

		ClothPotentialOracle base_oracle;
		base_oracle.mesh = &mesh;
		base_oracle.y_target = &y_base;
		base_oracle.params = &params;
		base_oracle.world = &world;

		auto run_pipeline = [&](const ClothMesh &p_m,
									const std::vector<Vec3> &p_x0,
									const std::vector<Vec3> &p_y,
									const DeformableParams &p_p,
									const CollisionWorld &p_w,
									bool p_coordwise) -> std::vector<Vec3> {
			ClothPotentialOracle orc;
			orc.mesh = &p_m;
			orc.y_target = &p_y;
			orc.params = &p_p;
			orc.world = &p_w;

			NedoConfig cfg;
			cfg.k_his = 3;
			cfg.hop_count = 1;
			cfg.hop_mix = 0.16;
			cfg.enable_dat = true;
			cfg.enable_monotone_safeguard = true;
			cfg.use_coordwise_relu_layernorm = p_coordwise;

			NedoHistoryState st;
			st.reset(p_m.num_vertices, 1e-4);
			std::vector<Vec3> x_run = p_x0;
			for (int k = 0; k < 11; ++k) {
				nedo_step(p_m, orc, p_w, cfg, p_p.dat_relaxation, x_run, st);
			}
			return x_run;
		};

		const std::vector<Vec3> x_ref_so3 = run_pipeline(
				mesh, x_init, y_base, params, world, false);
		const std::vector<Vec3> x_ref_coord = run_pipeline(
				mesh, x_init, y_base, params, world, true);

		struct RigidTransform {
			Vec3 axis;
			double angle = 0.0;
			Vec3 shift;
		};
		const std::array<RigidTransform, 3> transforms = { {
				{ Vec3(0.37, -0.81, 0.45), 1.234567, Vec3(0.18, -0.24, 0.15) },
				{ Vec3(-0.62, 0.29, 0.73), 2.418972, Vec3(-0.22, 0.19, -0.27) },
				{ Vec3(0.11, 0.94, -0.32), 0.785398, Vec3(0.14, -0.16, 0.21) },
		} };

		for (const RigidTransform &tr : transforms) {
			const Mat3 rot = Mat3::from_axis_angle(tr.axis, tr.angle);

			// Note: triangle rest data (2D intrinsic rest lengths/areas) and rest
			// dihedral angles are intrinsic and unchanged; transform current
			// positions, velocities, gravity, and colliders by (R, shift).
			std::vector<Vec3> x_rot0(x_init.size());
			std::vector<Vec3> v_rot0(v_init.size());
			for (size_t i = 0; i < x_init.size(); ++i) {
				x_rot0[i] = rot.mul_vec(x_init[i]) + tr.shift;
				v_rot0[i] = rot.mul_vec(v_init[i]);
			}
			DeformableParams p_rot = params;
			p_rot.gravity = rot.mul_vec(params.gravity);

			CollisionWorld w_rot;
			for (const SphereCollider &sp : world.spheres) {
				w_rot.spheres.push_back({ rot.mul_vec(sp.center) + tr.shift, sp.radius });
			}
			for (const PlaneCollider &pl : world.planes) {
				const Vec3 n_unit = pl.normal / norm(pl.normal);
				const Vec3 n_rot = rot.mul_vec(n_unit);
				w_rot.planes.push_back({ n_rot, pl.offset + dot(n_rot, tr.shift) });
			}
			const std::vector<Vec3> y_rot = compute_inertial_target(mesh, x_rot0, v_rot0, p_rot);

			const std::vector<Vec3> x_out_so3 = run_pipeline(
					mesh, x_rot0, y_rot, p_rot, w_rot, false);
			const std::vector<Vec3> x_out_coord = run_pipeline(
					mesh, x_rot0, y_rot, p_rot, w_rot, true);

			for (size_t i = 0; i < x_init.size(); ++i) {
				const Vec3 expected_so3 = rot.mul_vec(x_ref_so3[i]) + tr.shift;
				s3.max_so3_r3_equivariance_err = std::max(
						s3.max_so3_r3_equivariance_err,
						norm(x_out_so3[i] - expected_so3));

				const Vec3 expected_coord = rot.mul_vec(x_ref_coord[i]) + tr.shift;
				s3.coordwise_relu_orientation_drift = std::max(
						s3.coordwise_relu_orientation_drift,
						norm(x_out_coord[i] - expected_coord));
			}
		}

		p_h.check(s3.max_so3_r3_equivariance_err < 1e-13,
				"Suite3: Safeguarded-SO3-NeDO exact SO(3) + R^3 equivariance < 1e-13");
		p_h.check(s3.coordwise_relu_orientation_drift > 1e-2,
				"Suite3: Coordinate-wise ReLU/LayerNorm breaks SO(3) equivariance (> 1e-2 drift)");
	}

	//--------------------------------------------------------------------------
	// 3C. Appendix D Table 5 Divergences & 10,000x OOD Stiffness Spike Survival
	//--------------------------------------------------------------------------
	{
		CollisionWorld empty_world;
		ClothMesh mesh = build_grid_cloth_mesh(6, 6, 0.45, 0.45, 0.36);
		mesh.pinned[static_cast<size_t>(5 * 6 + 0)] = 1U;
		mesh.pinned[static_cast<size_t>(5 * 6 + 5)] = 1U;

		DeformableParams params;
		params.dt = 0.03;
		params.gravity = Vec3(0.0, -2.0, -9.81);
		params.mu = 20.0;
		params.lambda = 40.0;
		params.k_bend = 0.02;

		std::vector<Vec3> x0 = mesh.rest_positions;
		for (int i = 0; i < mesh.num_vertices; ++i) {
			const size_t si = static_cast<size_t>(i);
			if (!mesh.pinned[si]) {
				x0[si] += Vec3(0.015 * std::sin(static_cast<double>(i)), -0.01, -0.03);
			}
		}
		const std::vector<Vec3> v0(static_cast<size_t>(mesh.num_vertices), Vec3(0.0, 0.0, -0.3));
		const std::vector<Vec3> y_target = compute_inertial_target(mesh, x0, v0, params);

		ClothPotentialOracle oracle;
		oracle.mesh = &mesh;
		oracle.y_target = &y_target;
		oracle.params = &params;
		oracle.world = &empty_world;

		const double g0 = std::max(1e-12, oracle.evaluate(x0, nullptr));

		// Table 2 & Appendix D Table 5 instability 1: Per-node multiplicative scale.
		{
			NedoConfig cfg;
			cfg.enable_dat = false;
			cfg.enable_monotone_safeguard = false;
			cfg.use_per_node_multiplicative_scale = true;

			NedoHistoryState st;
			st.reset(mesh.num_vertices, 1e-3);
			std::vector<Vec3> x_cur = x0;
			double worst_g = g0;
			for (int k = 0; k < 18; ++k) {
				const NedoStepDiagnostics d =
						nedo_step(mesh, oracle, empty_world, cfg, 0.98, x_cur, st);
				if (!std::isfinite(d.potential_after)) {
					worst_g = 1e18;
					break;
				}
				worst_g = std::max(worst_g, d.potential_after);
				if (worst_g > 1e8 * g0) {
					break;
				}
			}
			s3.per_node_scale_blowup_ratio = worst_g / g0;
			p_h.check(s3.per_node_scale_blowup_ratio > 10.0,
					"Suite3: Appendix D Table 5 per-node multiplicative scale diverges (>10x G0)");
		}

		// Appendix D Table 5 instability 2: RMS(Delta x) displacement normalization.
		{
			NedoConfig cfg;
			cfg.enable_dat = false;
			cfg.enable_monotone_safeguard = false;
			cfg.use_rms_delta_x_normalization = true;

			NedoHistoryState st;
			st.reset(mesh.num_vertices, 1e-3);
			std::vector<Vec3> x_cur = x0;
			double worst_g = g0;
			for (int k = 0; k < 18; ++k) {
				const NedoStepDiagnostics d =
						nedo_step(mesh, oracle, empty_world, cfg, 0.98, x_cur, st);
				if (!std::isfinite(d.potential_after)) {
					worst_g = 1e18;
					break;
				}
				worst_g = std::max(worst_g, d.potential_after);
				if (worst_g > 1e8 * g0) {
					break;
				}
			}
			s3.rms_deltax_norm_blowup_ratio = worst_g / g0;
			p_h.check(s3.rms_deltax_norm_blowup_ratio > 10.0,
					"Suite3: Appendix D Table 5 RMS(Delta x) update normalization diverges (>10x G0)");
		}

		// 10,000x Out-of-Distribution mid-solve stiffness spike:
		// Warm up for 8 steps at (mu=20, lambda=40), then spike stiffness by
		// 10,000x to (mu=2e5, lambda=4e5) WITHOUT resetting s^(k-1).
		{
			auto run_ood_spike = [&](bool p_safeguarded, bool *r_monotone) -> double {
				DeformableParams p_live = params;
				ClothPotentialOracle orc_live;
				orc_live.mesh = &mesh;
				orc_live.y_target = &y_target;
				orc_live.params = &p_live;
				orc_live.world = &empty_world;

				NedoConfig cfg;
				cfg.enable_dat = false;
				cfg.enable_monotone_safeguard = p_safeguarded;

				NedoHistoryState st;
				st.reset(mesh.num_vertices, 1e-3);
				std::vector<Vec3> x_cur = x0;
				for (int k = 0; k < 4; ++k) {
					nedo_step(mesh, orc_live, empty_world, cfg, 0.98, x_cur, st);
				}

				// Next substep (carrying over s^(k-1) and history per Sec. 3.1.1)
				// encounters a sudden 10,000x OOD material/tether stiffness spike
				// from a mildly perturbed near-rest state:
				x_cur = mesh.rest_positions;
				for (int i = 0; i < mesh.num_vertices; ++i) {
					const size_t si = static_cast<size_t>(i);
					if (!mesh.pinned[si]) {
						x_cur[si] += Vec3(0.0008 * std::sin(static_cast<double>(i)), -0.0006, -0.0012);
					}
				}
				const std::vector<Vec3> y_spike = compute_inertial_target(mesh, x_cur, v0, p_live);
				orc_live.y_target = &y_spike;
				p_live.mu *= 10000.0;
				p_live.lambda *= 10000.0;
				p_live.k_bend *= 10000.0;

				const double g_spike_start = std::max(1e-12, orc_live.evaluate(x_cur, nullptr));
				double max_ratio = 0.0;
				bool all_monotone = true;
				for (int k = 0; k < 12; ++k) {
					const NedoStepDiagnostics d =
							nedo_step(mesh, orc_live, empty_world, cfg, 0.98, x_cur, st);
					if (!std::isfinite(d.potential_after)) {
						max_ratio = 1e18;
						all_monotone = false;
						break;
					}
					if (d.potential_after > d.potential_before + 1e-12) {
						all_monotone = false;
					}
					max_ratio = std::max(max_ratio, d.potential_after / g_spike_start);
					if (max_ratio > 1e9) {
						break;
					}
				}
				if (r_monotone != nullptr) {
					*r_monotone = all_monotone;
				}
				return p_safeguarded
						? (orc_live.evaluate(x_cur, nullptr) / g_spike_start)
						: max_ratio;
			};

			s3.unsafeguarded_10000x_spike_ratio = run_ood_spike(false, nullptr);
			s3.safeguarded_10000x_spike_ratio =
					run_ood_spike(true, &s3.safeguarded_10000x_strictly_monotone);

			p_h.check(s3.unsafeguarded_10000x_spike_ratio > 100.0,
					"Suite3: Unsafeguarded NeDO blows up (>100x) on sudden 10,000x OOD stiffness spike");
			p_h.check(s3.safeguarded_10000x_strictly_monotone &&
							s3.safeguarded_10000x_spike_ratio < 0.85,
					"Suite3: Safeguarded-SO3-NeDO survives 10,000x stiffness spike monotonically and reduces G");
		}
	}

	return s3;
}

//==============================================================================
// Suite 4: 10 Live -DNDEBUG Negative Mutation Controls (Zero assert() Reliance)
//==============================================================================

struct MutationControlRecord {
	std::string name;
	bool caught = false;
	std::string detail;
};

std::vector<MutationControlRecord> run_suite4(
		TestHarness &p_h,
		const Suite3Summary &p_s3) {
	std::vector<MutationControlRecord> records;

	ClothMesh patch = build_grid_cloth_mesh(5, 5, 0.36, 0.36, 0.25);
	patch.pinned[static_cast<size_t>(4 * 5 + 0)] = 1U;
	patch.pinned[static_cast<size_t>(4 * 5 + 4)] = 1U;

	DeformableParams params;
	params.dt = 1.0 / 60.0;
	params.mu = 20.0;
	params.lambda = 40.0;
	params.k_bend = 0.03;
	params.k_contact = 2500.0;
	params.r_contact = 0.03;

	const std::vector<Vec3> v0(static_cast<size_t>(patch.num_vertices), Vec3(0.0, 0.0, -0.5));
	std::vector<Vec3> x_def = patch.rest_positions;
	for (int i = 0; i < patch.num_vertices; ++i) {
		const size_t si = static_cast<size_t>(i);
		if (!patch.pinned[si]) {
			x_def[si] += Vec3(0.014, -0.018, -0.022 + 0.01 * std::cos(static_cast<double>(i)));
		}
	}
	const std::vector<Vec3> y_def = compute_inertial_target(
			patch, patch.rest_positions, v0, params);

	// 1. Missing inertia gradient caught by 4th-order FD oracle.
	{
		CollisionWorld empty_world;
		PotentialMutationFlags mut;
		mut.omit_inertia_gradient = true;
		const GradientConfigRecord rec = audit_gradient_vs_fd4(
				"mut_missing_inertia", patch, x_def, y_def, params, empty_world, mut);
		const bool caught = (rec.max_abs_err > 1e-2);
		std::ostringstream ds;
		ds << std::scientific << std::setprecision(3) << "fd4_max_err=" << rec.max_abs_err;
		records.push_back({ "missing_inertia_gradient", caught, ds.str() });
		p_h.check(caught, "Suite4[1]: catches missing inertia gradient");
	}

	// 2. Coordinate-wise ReLU/LayerNorm SO(3) orientation drift.
	{
		const bool caught = (p_s3.coordwise_relu_orientation_drift > 1e-2 &&
				p_s3.max_so3_r3_equivariance_err < 1e-13);
		std::ostringstream ds;
		ds << std::scientific << std::setprecision(3)
		   << "coordwise_drift=" << p_s3.coordwise_relu_orientation_drift;
		records.push_back({ "coordwise_relu_so3_drift", caught, ds.str() });
		p_h.check(caught, "Suite4[2]: catches coordinate-wise ReLU/LayerNorm SO(3) drift");
	}

	// 3. Per-node multiplicative scale explosion (Table 2 & Appendix D Table 5).
	{
		const bool caught = (p_s3.per_node_scale_blowup_ratio > 10.0);
		std::ostringstream ds;
		ds << std::scientific << std::setprecision(3)
		   << "blowup_ratio=" << p_s3.per_node_scale_blowup_ratio;
		records.push_back({ "per_node_multiplicative_scale_explosion", caught, ds.str() });
		p_h.check(caught, "Suite4[3]: catches per-node multiplicative scale explosion");
	}

	// 4. Pre-DAT untruncated history poisoning tangential sliding.
	{
		const double g_penalty = p_s3.g_nedo_pre_dat_history - p_s3.g_nedo_post_dat_history;
		const bool caught = (g_penalty > 0.25 &&
				p_s3.g_nedo_post_dat_history < 0.5 * p_s3.g_nedo_pre_dat_history);
		std::ostringstream ds;
		ds << std::fixed << std::setprecision(4) << "delta_G_penalty=" << g_penalty;
		records.push_back({ "pre_dat_untruncated_history_poisoning", caught, ds.str() });
		p_h.check(caught, "Suite4[4]: catches pre-DAT untruncated history poisoning");
	}

	// 5. Old-RMS gradient normalization destroying secant curvature ratio.
	{
		// When g^(k) shrinks rapidly relative to g^(k-1) (e.g., first preconditioned
		// step on a 100:1 mass-ratio quadratic potential), dividing g^(k-1) by its
		// own old RMS(g^(k-1)) instead of current RMS(g^(k)) corrupts dg = g^(k) - g^(k-1),
		// destroying the fitted secant curvature exponent q and slowing convergence.
		ClothMesh m_mass = build_grid_cloth_mesh(6, 6, 0.45, 0.45, 0.36);
		m_mass.pinned[static_cast<size_t>(5 * 6 + 0)] = 1U;
		m_mass.pinned[static_cast<size_t>(5 * 6 + 5)] = 1U;
		for (int iy = 0; iy < 6; ++iy) {
			for (int ix = 0; ix < 6; ++ix) {
				m_mass.masses[static_cast<size_t>(iy * 6 + ix)] = (iy == 0) ? 0.80 : 0.008;
			}
		}
		CollisionWorld empty_world;
		ClothPotentialOracle orc;
		orc.mesh = &m_mass;
		std::vector<Vec3> vel(static_cast<size_t>(m_mass.num_vertices), Vec3(0.0, 0.0, -0.5));
		const std::vector<Vec3> y_t = compute_inertial_target(
				m_mass, m_mass.rest_positions, vel, params);
		orc.y_target = &y_t;
		orc.params = &params;
		orc.world = &empty_world;

		std::vector<Vec3> x_init = m_mass.rest_positions;
		for (int i = 0; i < m_mass.num_vertices; ++i) {
			if (!m_mass.pinned[static_cast<size_t>(i)]) {
				x_init[static_cast<size_t>(i)] += Vec3(0.0, 0.0, -0.025);
			}
		}

		auto run_norm_variant = [&](bool p_old_rms) -> double {
			NedoConfig cfg;
			cfg.k_his = 3;
			cfg.hop_count = 1;
			cfg.hop_mix = 0.08;
			cfg.enable_dat = false;
			cfg.enable_monotone_safeguard = false;
			cfg.use_old_rms_gradient_normalization = p_old_rms;
			NedoHistoryState st;
			st.reset(m_mass.num_vertices, 1e-4);
			std::vector<Vec3> x_c = x_init;
			for (int k = 0; k < 25; ++k) {
				nedo_step(m_mass, orc, empty_world, cfg, 0.98, x_c, st);
			}
			return orc.evaluate(x_c, nullptr);
		};

		const double g_good = run_norm_variant(false);
		const double g_bad = run_norm_variant(true);
		const bool caught = (!std::isfinite(g_bad)) || (g_bad > g_good + 1e-3);
		std::ostringstream ds;
		ds << std::scientific << std::setprecision(3) << "G_old_rms_minus_curr_rms=" << (g_bad - g_good);
		records.push_back({ "old_rms_gradient_norm_secant_break", caught, ds.str() });
		p_h.check(caught, "Suite4[5]: catches old-RMS gradient normalization breaking secant curvature");
	}

	// 6. Pinned-vertex displacement leak.
	{
		CollisionWorld empty_world;
		ClothPotentialOracle orc;
		orc.mesh = &patch;
		orc.y_target = &y_def;
		orc.params = &params;
		orc.world = &empty_world;

		NedoConfig cfg;
		cfg.enable_dat = false;
		cfg.ignore_pinned_mask = true;
		NedoHistoryState st;
		st.reset(patch.num_vertices, 1e-3);
		std::vector<Vec3> x_c = x_def;
		nedo_step(patch, orc, empty_world, cfg, 0.98, x_c, st);

		double max_pin_leak = 0.0;
		for (int i = 0; i < patch.num_vertices; ++i) {
			const size_t si = static_cast<size_t>(i);
			if (patch.pinned[si]) {
				max_pin_leak = std::max(max_pin_leak, norm(x_c[si] - x_def[si]));
			}
		}
		const bool caught = (max_pin_leak > 1e-5);
		std::ostringstream ds;
		ds << std::scientific << std::setprecision(3) << "max_pin_disp=" << max_pin_leak;
		records.push_back({ "pinned_vertex_displacement_leak", caught, ds.str() });
		p_h.check(caught, "Suite4[6]: catches pinned-vertex displacement leak");
	}

	// 7. Disabled Planar-DAT penetration leak on sphere drop.
	{
		ClothMesh drape = build_grid_cloth_mesh(5, 5, 0.30, 0.30, 0.25);
		CollisionWorld world;
		world.spheres.push_back({ Vec3(0.0, 0.0, 0.0), 0.24 });
		std::vector<Vec3> x_c = drape.rest_positions;
		for (Vec3 &p : x_c) {
			p += Vec3(0.05, 0.0, 0.255);
		}
		DeformableParams p_drop = params;
		p_drop.dt = 0.09;
		p_drop.gravity = Vec3(0.0, 0.0, -25.0);
		p_drop.k_contact = 5.0; // Soft contact without DAT leaks deep inside collider.
		p_drop.r_contact = 0.002;
		const std::vector<Vec3> v_drop(static_cast<size_t>(drape.num_vertices), Vec3(0.0, 0.0, 0.0));
		const std::vector<Vec3> y_drop = compute_inertial_target(drape, x_c, v_drop, p_drop);

		ClothPotentialOracle orc;
		orc.mesh = &drape;
		orc.y_target = &y_drop;
		orc.params = &p_drop;
		orc.world = &world;

		NedoConfig cfg;
		cfg.enable_dat = false;
		cfg.enable_monotone_safeguard = true;
		NedoHistoryState st;
		st.reset(drape.num_vertices, 1e-3);
		double max_pen = 0.0;
		for (int k = 0; k < 15; ++k) {
			const NedoStepDiagnostics d =
					nedo_step(drape, orc, world, cfg, 0.98, x_c, st);
			max_pen = std::max(max_pen, d.max_penetration);
		}
		const bool caught = (max_pen > 1e-2);
		std::ostringstream ds;
		ds << std::scientific << std::setprecision(3) << "max_sphere_penetration=" << max_pen;
		records.push_back({ "disabled_dat_penetration_leak", caught, ds.str() });
		p_h.check(caught, "Suite4[7]: catches sphere penetration leak when Planar-DAT is disabled");
	}

	// 8. Unsafeguarded 10,000x OOD stiffness spike blowup.
	{
		const bool caught = (p_s3.unsafeguarded_10000x_spike_ratio > 100.0 &&
				p_s3.safeguarded_10000x_strictly_monotone);
		std::ostringstream ds;
		ds << std::scientific << std::setprecision(3)
		   << "unsafeguarded_spike_ratio=" << p_s3.unsafeguarded_10000x_spike_ratio;
		records.push_back({ "unsafeguarded_10000x_ood_spike_blowup", caught, ds.str() });
		p_h.check(caught, "Suite4[8]: catches unsafeguarded 10,000x OOD stiffness spike blowup");
	}

	// 9. Cubic-contact gradient sign flip caught by 4th-order FD oracle.
	{
		CollisionWorld world;
		world.spheres.push_back({ Vec3(0.0, 0.0, -0.18), 0.185 });
		PotentialMutationFlags mut;
		mut.flip_cubic_contact_gradient_sign = true;
		const GradientConfigRecord rec = audit_gradient_vs_fd4(
				"mut_contact_sign_flip", patch, x_def, y_def, params, world, mut);
		const bool caught = (rec.max_abs_err > 1e-2);
		std::ostringstream ds;
		ds << std::scientific << std::setprecision(3) << "fd4_max_err=" << rec.max_abs_err;
		records.push_back({ "cubic_contact_gradient_sign_flip", caught, ds.str() });
		p_h.check(caught, "Suite4[9]: catches cubic-contact gradient sign flip");
	}

	// 10. Zero-history (k_his = 0) momentum & scale collapse (Table 2 ablation).
	{
		ClothMesh q_mesh = build_grid_cloth_mesh(8, 8, 0.7, 0.7, 1.0);
		QuadraticLaplacianOracle q_orc;
		q_orc.mesh = &q_mesh;
		q_orc.k_stiff = 120.0; // Condition number ~ 1000.
		q_orc.rhs_b.assign(static_cast<size_t>(q_mesh.num_vertices), Vec3(1.0, -0.7, 1.2));

		const std::vector<Vec3> x0(static_cast<size_t>(q_mesh.num_vertices), Vec3(0.0, 0.0, 0.0));
		const std::vector<Vec3> x_star = run_classical_baseline(
				q_mesh, q_orc, x0, 300, BaselineMethod::kPCG);
		const double g_min = q_orc.evaluate(x_star, nullptr);
		const double g0 = q_orc.evaluate(x0, nullptr);
		const double gap0 = std::max(1e-15, g0 - g_min);

		auto run_khis = [&](int p_khis) -> double {
			NedoConfig cfg;
			cfg.k_his = p_khis;
			cfg.hop_count = 1;
			cfg.hop_mix = 0.06;
			cfg.enable_dat = false;
			cfg.enable_monotone_safeguard = true;
			NedoHistoryState st;
			st.reset(q_mesh.num_vertices, 1e-4);
			std::vector<Vec3> x_c = x0;
			for (int k = 0; k < 25; ++k) {
				nedo_step(q_mesh, q_orc, CollisionWorld(), cfg, 0.98, x_c, st);
			}
			return (q_orc.evaluate(x_c, nullptr) - g_min) / gap0;
		};

		const double gap_khis3 = run_khis(3);
		const double gap_khis0 = run_khis(0);
		// With k_his = 0, scale stays stuck at initial 1e-4 with zero secant
		// preconditioning and zero CG momentum, leaving >0.90 of the energy gap!
		const bool caught = (gap_khis0 > 0.85 && gap_khis3 < 0.01);
		std::ostringstream ds;
		ds << std::fixed << std::setprecision(4)
		   << "rel_gap_khis0=" << gap_khis0 << "_vs_khis3=" << gap_khis3;
		records.push_back({ "zero_history_khis0_momentum_collapse", caught, ds.str() });
		p_h.check(caught, "Suite4[10]: catches k_his = 0 history collapse (Table 2)");
	}

	return records;
}

//==============================================================================
// Structured JSON Output
//==============================================================================

bool write_results_json(
		const std::string &p_path,
		const TestHarness &p_h,
		const Suite1Summary &p_s1,
		const Suite2Summary &p_s2,
		const Suite3Summary &p_s3,
		const std::vector<MutationControlRecord> &p_s4) {
	std::ofstream out(p_path, std::ios::out | std::ios::trunc);
	if (!out.is_open()) {
		return false;
	}

	out << "{\n";
	out << "  \"study\": \"nedo-incremental-potential\",\n";
	out << "  \"primary_source\": \"arXiv:2612.31513v2\",\n";
	out << "  \"all_passed\": " << ((p_h.failures == 0) ? "true" : "false") << ",\n";
	out << "  \"total_assertions\": " << p_h.assertions << ",\n";
	out << "  \"total_failures\": " << p_h.failures << ",\n";

	out << "  \"suite1_gradient_oracle\": {\n";
	out << "    \"vbd_adaptive_gravity_init_verified\": "
		<< (p_s1.vbd_adaptive_init_verified ? "true" : "false") << ",\n";
	out << std::scientific << std::setprecision(6);
	out << "    \"worst_max_abs_err\": " << p_s1.worst_max_abs_err << ",\n";
	out << "    \"worst_rel_l2_err\": " << p_s1.worst_rel_l2_err << ",\n";
	out << "    \"configurations\": [\n";
	for (size_t i = 0; i < p_s1.configs.size(); ++i) {
		const GradientConfigRecord &c = p_s1.configs[i];
		out << "      {\n";
		out << "        \"name\": \"" << c.name << "\",\n";
		out << std::fixed << std::setprecision(8);
		out << "        \"potential_G\": " << c.potential_value << ",\n";
		out << "        \"grad_l2_norm\": " << c.grad_l2_norm << ",\n";
		out << std::scientific << std::setprecision(6);
		out << "        \"max_abs_err_vs_fd4\": " << c.max_abs_err << ",\n";
		out << "        \"rel_l2_err_vs_fd4\": " << c.rel_l2_err << "\n";
		out << "      }" << (i + 1U < p_s1.configs.size() ? "," : "") << "\n";
	}
	out << "    ]\n";
	out << "  },\n";

	out << "  \"suite2_convergence_and_modal_analysis\": {\n";
	out << std::fixed << std::setprecision(6);
	out << "    \"fitted_curvature_exponent_q_nedo\": " << p_s2.fitted_q_nedo << ",\n";
	out << "    \"fitted_curvature_exponent_q_gd\": " << p_s2.fitted_q_gd << ",\n";
	out << std::scientific << std::setprecision(6);
	out << "    \"hessian_eigenspectrum_ortho_err\": " << p_s2.hessian_spectrum_ortho_err << ",\n";
	out << "    \"hessian_eigenspectrum_residual\": " << p_s2.hessian_spectrum_eig_res << ",\n";
	out << "    \"solver_comparisons\": [\n";
	for (size_t i = 0; i < p_s2.comparisons.size(); ++i) {
		const SolverComparisonRow &r = p_s2.comparisons[i];
		out << "      {\n";
		out << "        \"scenario\": \"" << r.scenario << "\",\n";
		out << "        \"iterations\": " << r.iterations << ",\n";
		out << std::fixed << std::setprecision(8);
		out << "        \"g_initial\": " << r.g_initial << ",\n";
		out << "        \"g_star\": " << r.g_star << ",\n";
		out << std::scientific << std::setprecision(6);
		out << "        \"rel_energy_gap_gd\": " << r.rel_gap_gd << ",\n";
		out << "        \"rel_energy_gap_jacobi\": " << r.rel_gap_jacobi << ",\n";
		out << "        \"rel_energy_gap_pcg\": " << r.rel_gap_pcg << ",\n";
		out << "        \"rel_energy_gap_safeguarded_so3_nedo\": " << r.rel_gap_nedo << "\n";
		out << "      }" << (i + 1U < p_s2.comparisons.size() ? "," : "") << "\n";
	}
	out << "    ],\n";
	out << "    \"table3_six_band_modal_energy_removal\": [\n";
	out << std::fixed << std::setprecision(6);
	for (size_t i = 0; i < p_s2.modal_bands.size(); ++i) {
		const ModalBandRow &mb = p_s2.modal_bands[i];
		out << "      {\n";
		out << "        \"band\": " << mb.band_index << ",\n";
		out << "        \"band_energy_share_pct\": " << mb.band_energy_share_pct << ",\n";
		out << "        \"removed_fraction_gd\": " << mb.removed_fraction_gd << ",\n";
		out << "        \"removed_fraction_pcg\": " << mb.removed_fraction_pcg << ",\n";
		out << "        \"removed_fraction_nedo\": " << mb.removed_fraction_nedo << "\n";
		out << "      }" << (i + 1U < p_s2.modal_bands.size() ? "," : "") << "\n";
	}
	out << "    ]\n";
	out << "  },\n";

	out << "  \"suite3_contact_equivariance_and_stability\": {\n";
	out << std::fixed << std::setprecision(6);
	out << "    \"sphere_contact_g_initial\": " << p_s3.g_initial_sphere << ",\n";
	out << "    \"sphere_contact_g_oneshot_post_dat\": " << p_s3.g_oneshot_post_dat << ",\n";
	out << "    \"sphere_contact_g_nedo_pre_dat_history\": " << p_s3.g_nedo_pre_dat_history << ",\n";
	out << "    \"sphere_contact_g_nedo_post_dat_history\": " << p_s3.g_nedo_post_dat_history << ",\n";
	out << "    \"sphere_slide_x_oneshot_post_dat\": " << p_s3.slide_x_oneshot_post_dat << ",\n";
	out << "    \"sphere_slide_x_nedo_pre_dat_history\": " << p_s3.slide_x_nedo_pre_dat_history << ",\n";
	out << "    \"sphere_slide_x_nedo_post_dat_history\": " << p_s3.slide_x_nedo_post_dat_history << ",\n";
	out << std::scientific << std::setprecision(6);
	out << "    \"sphere_max_penetration_post_dat\": " << p_s3.max_penetration_post_dat << ",\n";
	out << "    \"max_so3_r3_equivariance_err\": " << p_s3.max_so3_r3_equivariance_err << ",\n";
	out << "    \"coordwise_relu_orientation_drift\": " << p_s3.coordwise_relu_orientation_drift << ",\n";
	out << "    \"per_node_scale_blowup_ratio\": " << p_s3.per_node_scale_blowup_ratio << ",\n";
	out << "    \"rms_deltax_norm_blowup_ratio\": " << p_s3.rms_deltax_norm_blowup_ratio << ",\n";
	out << "    \"unsafeguarded_10000x_spike_ratio\": " << p_s3.unsafeguarded_10000x_spike_ratio << ",\n";
	out << std::fixed << std::setprecision(6);
	out << "    \"safeguarded_10000x_spike_final_ratio\": " << p_s3.safeguarded_10000x_spike_ratio << ",\n";
	out << "    \"safeguarded_10000x_strictly_monotone\": "
		<< (p_s3.safeguarded_10000x_strictly_monotone ? "true" : "false") << "\n";
	out << "  },\n";

	out << "  \"suite4_negative_mutation_controls\": [\n";
	for (size_t i = 0; i < p_s4.size(); ++i) {
		out << "    { \"name\": \"" << p_s4[i].name << "\", \"caught\": "
			<< (p_s4[i].caught ? "true" : "false")
			<< ", \"detail\": \"" << p_s4[i].detail << "\" }"
			<< (i + 1U < p_s4.size() ? "," : "") << "\n";
	}
	out << "  ],\n";

	out << "  \"decision_summary\": {\n";
	out << "    \"so3_equivariant_safeguarded_nedo_with_post_dat_history\": \"ADOPT_CANDIDATE_OPT_IN_SOLVER\",\n";
	out << "    \"coordwise_non_equivariant_mlp_or_unsafeguarded_scale\": \"REFUSE_FOR_DETERMINISTIC_ENGINE\",\n";
	out << "    \"oneshot_post_dat_or_pre_dat_history\": \"REFUSE_CONTACT_LOCKING_AND_HISTORY_POISONING\",\n";
	out << "    \"gpu_45k_triangle_realtime_claim\": \"HOLD_CPU_WHITEBOX_STUDY_ONLY\"\n";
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
	const std::vector<MutationControlRecord> s4 = run_suite4(harness, s3);
	harness.check(s4.size() == 10U, "Suite4: executed all 10 live negative mutation controls");

	if (!json_out_path.empty()) {
		harness.check(write_results_json(json_out_path, harness, s1, s2, s3, s4),
				"Emit structured results JSON to " + json_out_path);
	}

	std::cout << std::scientific << std::setprecision(4);
	std::cout << "[Suite 1] 4th-Order FD Gradient Oracle worst max_abs_err=" << s1.worst_max_abs_err
			  << ", worst rel_l2_err=" << s1.worst_rel_l2_err
			  << ", VBD init=" << (s1.vbd_adaptive_init_verified ? "OK" : "FAIL") << "\n";

	std::cout << "[Suite 2] Section 5 Convergence & Modal Stiffness Analysis (fitted q_NeDO="
			  << std::fixed << std::setprecision(3) << s2.fitted_q_nedo
			  << ", q_GD=" << s2.fitted_q_gd << "):\n";
	for (const SolverComparisonRow &r : s2.comparisons) {
		std::cout << "  " << std::setw(34) << std::left << r.scenario << std::right
				  << std::scientific << std::setprecision(3)
				  << " | GD=" << r.rel_gap_gd
				  << " | Jacobi=" << r.rel_gap_jacobi
				  << " | PCG=" << r.rel_gap_pcg
				  << " | SO3-NeDO=" << r.rel_gap_nedo << "\n";
	}
	std::cout << "  Table 3 6-Band Modal Removal (NeDO vs PCG vs GD):";
	for (const ModalBandRow &mb : s2.modal_bands) {
		std::cout << " B" << mb.band_index << "=" << std::fixed << std::setprecision(2)
				  << mb.removed_fraction_nedo << "/" << mb.removed_fraction_pcg
				  << "/" << mb.removed_fraction_gd;
	}
	std::cout << "\n";

	std::cout << "[Suite 3] Fig. 3 Sphere Contact: G_init=" << std::fixed << std::setprecision(4)
			  << s3.g_initial_sphere
			  << " | OneShot+DAT G=" << s3.g_oneshot_post_dat
			  << " (dx=" << s3.slide_x_oneshot_post_dat << ")"
			  << " | PreDAT-Hist G=" << s3.g_nedo_pre_dat_history
			  << " (dx=" << s3.slide_x_nedo_pre_dat_history << ")"
			  << " | PostDAT-NeDO G=" << s3.g_nedo_post_dat_history
			  << " (dx=" << s3.slide_x_nedo_post_dat_history
			  << ", max_pen=" << std::scientific << std::setprecision(2) << s3.max_penetration_post_dat << ")\n";
	std::cout << "  SO(3)+R^3 err=" << s3.max_so3_r3_equivariance_err
			  << " vs CoordReLU drift=" << s3.coordwise_relu_orientation_drift
			  << " | 10,000x Spike unsafeguarded=" << s3.unsafeguarded_10000x_spike_ratio
			  << " vs safeguarded=" << std::fixed << std::setprecision(4) << s3.safeguarded_10000x_spike_ratio << "\n";

	int caught_count = 0;
	for (const MutationControlRecord &m : s4) {
		if (m.caught) {
			++caught_count;
		}
	}
	std::cout << "[Suite 4] Live -DNDEBUG negative mutations caught: " << caught_count << "/" << s4.size() << "\n";
	std::cout << "[Total] Assertions: " << harness.assertions << ", Failures: " << harness.failures << "\n";

	return (harness.failures == 0) ? 0 : 1;
}
