/**************************************************************************/
/*  mathdot_local_diffusion.cpp                                         */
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


#include "mathdot_local_diffusion.h"

#include "core/object/class_db.h"

using namespace mathdot_local_diffusion;

void MathdotLocalDiffusion::_bind_methods() {
	ClassDB::bind_method(D_METHOD("configure", "rows", "neighbors", "weights", "masses", "tau"), &MathdotLocalDiffusion::configure);
	ClassDB::bind_method(D_METHOD("is_configured"), &MathdotLocalDiffusion::is_configured);
	ClassDB::bind_method(D_METHOD("solve", "rhs", "tolerance", "force_pcg"), &MathdotLocalDiffusion::solve, DEFVAL(1e-4), DEFVAL(false));
}

bool MathdotLocalDiffusion::configure(const PackedInt32Array &p_rows, const PackedInt32Array &p_neighbors, const PackedFloat64Array &p_weights, const PackedFloat64Array &p_masses, double p_tau) {
	if (p_masses.size() < 1 || p_masses.size() > MAX_N || p_neighbors.size() > MAX_E ||
			p_rows.size() != p_masses.size() + 1 || p_weights.size() != p_neighbors.size()) {
		// Even invalid lengths invalidate the previous configuration.
		return solver.configure({}, {}, {}, {}, 0.0);
	}
	Indices rows, neighbors;
	Values weights, masses;
	rows.reserve(p_rows.size());
	neighbors.reserve(p_neighbors.size());
	weights.reserve(p_weights.size());
	masses.reserve(p_masses.size());
	for (int32_t i : p_rows) {
		rows.push_back(i);
	}
	for (int32_t i : p_neighbors) {
		neighbors.push_back(i);
	}
	for (double w : p_weights) {
		weights.push_back(w);
	}
	for (double m : p_masses) {
		masses.push_back(m);
	}
	return solver.configure(std::move(rows), std::move(neighbors), std::move(weights), std::move(masses), p_tau);
}

bool MathdotLocalDiffusion::is_configured() const {
	return solver.is_configured();
}

Dictionary MathdotLocalDiffusion::solve(const PackedFloat64Array &p_rhs, double p_tolerance, bool p_force_pcg) const {
	Dictionary result;
	if (p_rhs.size() > MAX_N) {
		result["ok"] = false;
		result["error"] = "invalid_rhs_length";
		return result;
	}
	Values rhs;
	rhs.reserve(p_rhs.size());
	for (double v : p_rhs) {
		rhs.push_back(v);
	}
	const mathdot_local_diffusion::Result got = solver.solve(rhs, p_tolerance, p_force_pcg);
	result["ok"] = got.ok;
	result["route"] = String(got.route);
	result["used_local"] = got.local;
	result["fallback_reason"] = String(got.reason);
	result["edge_work"] = int64_t(got.edge_work);
	result["local_edge_work"] = int64_t(got.local_edge_work);
	result["local_updates"] = int64_t(got.local_updates);
	result["pcg_iterations"] = got.pcg_iterations;
	result["max_coupling"] = solver.get_coupling();
	if (!got.ok) {
		result["error"] = String(got.error);
		return result;
	}
	PackedFloat64Array solution;
	solution.resize(int(got.solution.size()));
	for (int i = 0; i < solution.size(); ++i) {
		solution.set(i, got.solution[i]);
	}
	result["solution"] = solution;
	result["residual"] = got.residual;
	result["error_bound"] = got.error_bound;
	result["rounding_allowance"] = got.rounding_allowance;
	return result;
}
