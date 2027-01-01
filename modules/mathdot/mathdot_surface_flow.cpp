/**************************************************************************/
/*  mathdot_surface_flow.cpp                                                      */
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


#include "mathdot_surface_flow.h"

#include "core/object/class_db.h"

using namespace MathdotSurfaceFlowMath;

static PackedFloat64Array pack_field(const Field &p_field) {
	PackedFloat64Array result;
	ERR_FAIL_COND_V(result.resize(p_field.size()) != OK, PackedFloat64Array());
	for (int i = 0; i < result.size(); ++i) {
		result.set(i, p_field[i]);
	}
	return result;
}

static Field unpack_field(const PackedFloat64Array &p_field) {
	Field result(p_field.size());
	for (int i = 0; i < p_field.size(); ++i) {
		result[i] = p_field[i];
	}
	return result;
}

bool MathdotSurfaceFlow::setup(const PackedVector3Array &p_vertices, const PackedInt32Array &p_triangles, const PackedFloat64Array &p_spin) {
	const int n = p_vertices.size();
	ERR_FAIL_COND_V_MSG(n < 4 || n > 20000 || p_spin.size() != n || p_triangles.size() != 3 * (2 * n - 4), false, "Expected a bounded, indexed genus-zero triangle mesh and one spin value per vertex.");
	std::vector<Vec3> vertices(n);
	std::vector<Tri> triangles(p_triangles.size() / 3);
	for (int i = 0; i < n; ++i) {
		const Vector3 v = p_vertices[i];
		vertices[i] = { v.x, v.y, v.z };
	}
	for (size_t i = 0; i < triangles.size(); ++i) {
		triangles[i] = { p_triangles[3 * i], p_triangles[3 * i + 1], p_triangles[3 * i + 2] };
	}
	Flow next;
	Field next_spin = unpack_field(p_spin), next_psi;
	ERR_FAIL_COND_V_MSG(!next.setup(vertices, triangles) || !next.project(next_spin) || !next.solve(next_spin, next_psi) || !std::isfinite(next.energy(next_spin, next_psi)) || !std::isfinite(next.enstrophy(next_spin)), false, "Invalid, ill-conditioned, or excessively complex surface or spin field.");
	flow = std::move(next);
	spin = std::move(next_spin);
	psi = std::move(next_psi);
	return true;
}

bool MathdotSurfaceFlow::set_spin(const PackedFloat64Array &p_spin) {
	ERR_FAIL_COND_V_MSG(spin.empty() || size_t(p_spin.size()) != spin.size(), false, "Set up the mesh before supplying one spin value per vertex.");
	Field next_spin = unpack_field(p_spin), next_psi;
	ERR_FAIL_COND_V_MSG(!flow.project(next_spin) || !flow.solve(next_spin, next_psi) || !std::isfinite(flow.energy(next_spin, next_psi)) || !std::isfinite(flow.enstrophy(next_spin)), false, "Invalid spin field.");
	spin = std::move(next_spin);
	psi = std::move(next_psi);
	return true;
}

bool MathdotSurfaceFlow::step(double p_dt, double p_anticipated_vorticity) {
	ERR_FAIL_COND_V_MSG(spin.empty(), false, "Set up the mesh before stepping.");
	Field next_spin, next_psi;
	if (!flow.step(spin, p_dt, p_anticipated_vorticity, next_spin, next_psi)) {
		return false;
	}
	spin = std::move(next_spin);
	psi = std::move(next_psi);
	return true;
}

PackedFloat64Array MathdotSurfaceFlow::get_spin() const {
	return pack_field(spin);
}

PackedFloat64Array MathdotSurfaceFlow::get_streamfunction() const {
	return pack_field(psi);
}

PackedVector3Array MathdotSurfaceFlow::get_face_velocities() const {
	PackedVector3Array result;
	if (spin.empty()) {
		return result;
	}
	const auto velocities = flow.velocities(psi);
	ERR_FAIL_COND_V(result.resize(velocities.size()) != OK, PackedVector3Array());
	for (int i = 0; i < result.size(); ++i) {
		const auto v = velocities[i];
		const Vector3 value(v.x, v.y, v.z);
		ERR_FAIL_COND_V(!value.is_finite(), PackedVector3Array());
		result.set(i, value);
	}
	return result;
}

double MathdotSurfaceFlow::get_energy() const {
	return spin.empty() ? 0 : flow.energy(spin, psi);
}

double MathdotSurfaceFlow::get_enstrophy() const {
	return spin.empty() ? 0 : flow.enstrophy(spin);
}

double MathdotSurfaceFlow::get_minimum_altitude() const {
	return spin.empty() ? 0 : flow.minimum_altitude();
}

void MathdotSurfaceFlow::_bind_methods() {
	ClassDB::bind_method(D_METHOD("setup", "vertices", "triangles", "spin"), &MathdotSurfaceFlow::setup);
	ClassDB::bind_method(D_METHOD("set_spin", "spin"), &MathdotSurfaceFlow::set_spin);
	ClassDB::bind_method(D_METHOD("step", "dt", "anticipated_vorticity"), &MathdotSurfaceFlow::step, DEFVAL(0.0));
	ClassDB::bind_method(D_METHOD("get_spin"), &MathdotSurfaceFlow::get_spin);
	ClassDB::bind_method(D_METHOD("get_streamfunction"), &MathdotSurfaceFlow::get_streamfunction);
	ClassDB::bind_method(D_METHOD("get_face_velocities"), &MathdotSurfaceFlow::get_face_velocities);
	ClassDB::bind_method(D_METHOD("get_energy"), &MathdotSurfaceFlow::get_energy);
	ClassDB::bind_method(D_METHOD("get_enstrophy"), &MathdotSurfaceFlow::get_enstrophy);
	ClassDB::bind_method(D_METHOD("get_minimum_altitude"), &MathdotSurfaceFlow::get_minimum_altitude);
}
