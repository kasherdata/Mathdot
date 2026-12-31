/**************************************************************************/
/*  mathdot_groom.cpp                                                    */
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


#include "mathdot_groom.h"

#include "core/object/class_db.h"
#include "core/templates/hash_map.h"
#include "core/templates/local_vector.h"

#include <complex>

namespace {
using Complex = std::complex<double>;
struct Half {
	int next = -1;
	double corner = 0.0;
	double angle = 0.0;
	double weight = 0.0;
};
struct Edge {
	int a, b;
	double weight;
	Complex turn;
};
uint64_t key(int a, int b) {
	return (uint64_t(uint32_t(a)) << 32) | uint32_t(b);
}
Dictionary failure(const String &message) {
	Dictionary d;
	d["ok"] = false;
	d["error"] = message;
	return d;
}
double dot(const LocalVector<Complex> &a, const LocalVector<Complex> &b) {
	double sum = 0.0;
	for (uint32_t i = 0; i < a.size(); i++) {
		sum += std::real(std::conj(a[i]) * b[i]);
	}
	return sum;
}
} // namespace

Dictionary MathdotGroom::solve(const PackedVector3Array &p_vertices, const PackedInt32Array &p_triangles, const PackedInt32Array &p_strokes, const PackedVector3Array &p_directions) {
	const int n = p_vertices.size();
	if (n < 4 || n > 100000 || p_triangles.size() < 12 || p_triangles.size() % 3 || p_triangles.size() > 600000 || p_strokes.is_empty() || p_strokes.size() != p_directions.size()) {
		return failure("Expected a bounded indexed closed triangle mesh and matching nonempty strokes.");
	}
	HashMap<uint64_t, Half> halves;
	LocalVector<int> first, degree;
	LocalVector<Vector3> normal, axis, tangent;
	first.resize(n);
	degree.resize(n);
	normal.resize(n);
	axis.resize(n);
	tangent.resize(n);
	for (int i = 0; i < n; i++) {
		if (!p_vertices[i].is_finite()) {
			return failure("Nonfinite vertex.");
		}
		first[i] = -1;
		degree[i] = 0;
		normal[i] = Vector3();
	}
	for (int i = 0; i < p_triangles.size(); i += 3) {
		int v[3] = { p_triangles[i], p_triangles[i + 1], p_triangles[i + 2] };
		for (int j = 0; j < 3; j++) {
			if (v[j] < 0 || v[j] >= n || v[j] == v[(j + 1) % 3]) {
				return failure("Invalid triangle index.");
			}
		}
		Vector3 u = p_vertices[v[1]] - p_vertices[v[0]];
		Vector3 w = p_vertices[v[2]] - p_vertices[v[0]];
		Vector3 cross = u.cross(w);
		double area = cross.length();
		double length2 = MAX(u.length_squared(), MAX(w.length_squared(), (u - w).length_squared()));
		if (!Math::is_finite(area) || !(area > length2 * 1e-7)) {
			return failure("Degenerate triangle.");
		}
		for (int j = 0; j < 3; j++) {
			int a = v[j], b = v[(j + 1) % 3], c = v[(j + 2) % 3];
			uint64_t k = key(a, b);
			if (halves.has(k)) {
				return failure("Nonmanifold edge or inconsistent winding.");
			}
			Vector3 ab = p_vertices[b] - p_vertices[a], ac = p_vertices[c] - p_vertices[a];
			Half h;
			h.next = c;
			h.corner = Math::atan2(double(ab.cross(ac).length()), double(ab.dot(ac)));
			// Each directed edge gets half the cotangent at its opposite vertex.
			h.weight = 0.5 * double((p_vertices[a] - p_vertices[c]).dot(p_vertices[b] - p_vertices[c])) / area;
			halves.insert(k, h);
			if (first[a] < 0 || b < first[a]) {
				first[a] = b;
			}
			degree[a]++;
			normal[a] += cross;
		}
	}
	for (const KeyValue<uint64_t, Half> &entry : halves) {
		int a = int(entry.key >> 32), b = int(uint32_t(entry.key));
		if (!halves.has(key(b, a))) {
			return failure("Mesh has a boundary or an inconsistent edge.");
		}
	}
	for (int a = 0; a < n; a++) {
		if (degree[a] < 3 || normal[a].length_squared() <= 0.0 || !normal[a].is_finite()) {
			return failure("Invalid vertex fan or normal.");
		}
		normal[a].normalize();
		axis[a] = p_vertices[first[a]] - p_vertices[a];
		axis[a] -= normal[a] * axis[a].dot(normal[a]);
		if (axis[a].length_squared() <= 0.0) {
			return failure("Tangent frame is undefined.");
		}
		axis[a].normalize();
		tangent[a] = normal[a].cross(axis[a]);
		double sum = 0.0;
		int b = first[a];
		for (int j = 0; j < degree[a]; j++) {
			Half *h = halves.getptr(key(a, b));
			if (!h || (j > 0 && b == first[a])) {
				return failure("Disconnected vertex fan.");
			}
			h->angle = sum;
			sum += h->corner;
			b = h->next;
		}
		if (b != first[a] || !(sum > 0.0)) {
			return failure("Invalid closed vertex fan.");
		}
		b = first[a];
		for (int j = 0; j < degree[a]; j++) {
			Half &h = halves[key(a, b)];
			h.angle *= Math::TAU / sum;
			b = h.next;
		}
	}
	LocalVector<Edge> edges;
	LocalVector<double> diagonal;
	LocalVector<int> parent;
	diagonal.resize(n);
	parent.resize(n);
	for (int i = 0; i < n; i++) {
		diagonal[i] = 0.0;
		parent[i] = i;
	}
	auto root = [&parent](int i) {
		while (parent[i] != i) {
			parent[i] = parent[parent[i]];
			i = parent[i];
		}
		return i;
	};
	int clamped = 0;
	for (const KeyValue<uint64_t, Half> &entry : halves) {
		int a = int(entry.key >> 32), b = int(uint32_t(entry.key));
		if (a >= b) {
			continue;
		}
		const Half &reverse = halves[key(b, a)];
		double weight = entry.value.weight + reverse.weight;
		// Positive edge weights keep the restricted connection system SPD,
		// including obtuse/non-Delaunay triangles. Report this approximation.
		if (weight < 1e-8) {
			weight = 1e-8;
			clamped++;
		}
		Complex rotation = std::polar(1.0, reverse.angle + Math::PI - entry.value.angle);
		edges.push_back({ a, b, weight, rotation });
		diagonal[a] += weight;
		diagonal[b] += weight;
		parent[root(a)] = root(b);
	}
	for (int i = 1; i < n; i++) {
		if (root(i) != root(0)) {
			return failure("Mesh must be connected.");
		}
	}
	LocalVector<bool> fixed;
	LocalVector<Complex> x, rhs, r, z, p, ap;
	fixed.resize(n);
	x.resize(n);
	rhs.resize(n);
	r.resize(n);
	z.resize(n);
	p.resize(n);
	ap.resize(n);
	for (int i = 0; i < n; i++) {
		fixed[i] = false;
		x[i] = rhs[i] = Complex();
	}
	for (int i = 0; i < p_strokes.size(); i++) {
		int a = p_strokes[i];
		if (a < 0 || a >= n || fixed[a] || !p_directions[i].is_finite()) {
			return failure("Invalid or duplicate stroke.");
		}
		Complex d(p_directions[i].dot(axis[a]), p_directions[i].dot(tangent[a]));
		if (!(std::abs(d) > 1e-7 * p_directions[i].length())) {
			return failure("Stroke has no tangent direction.");
		}
		fixed[a] = true;
		x[a] = d / std::abs(d);
	}
	for (const Edge &e : edges) {
		if (fixed[e.a] && !fixed[e.b]) {
			rhs[e.b] += e.weight * e.turn * x[e.a];
		} else if (fixed[e.b] && !fixed[e.a]) {
			rhs[e.a] += e.weight * std::conj(e.turn) * x[e.b];
		}
	}
	auto multiply = [&](const LocalVector<Complex> &v, LocalVector<Complex> &out) {
		for (int i = 0; i < n; i++) {
			out[i] = fixed[i] ? Complex() : diagonal[i] * v[i];
		}
		for (const Edge &e : edges) {
			if (!fixed[e.a] && !fixed[e.b]) {
				out[e.b] -= e.weight * e.turn * v[e.a];
				out[e.a] -= e.weight * std::conj(e.turn) * v[e.b];
			}
		}
	};
	for (int i = 0; i < n; i++) {
		r[i] = rhs[i];
		z[i] = p[i] = r[i] / diagonal[i];
	}
	double rz = dot(r, z);
	double target = MAX(1e-30, dot(rhs, rhs) * 1e-18);
	int iterations = 0;
	while (dot(r, r) > target && iterations < 10000) {
		multiply(p, ap);
		double denom = dot(p, ap);
		if (!(denom > 0.0) || !Math::is_finite(denom)) {
			return failure("Connection solve lost positive definiteness.");
		}
		double alpha = rz / denom;
		for (int i = 0; i < n; i++) {
			if (!fixed[i]) {
				x[i] += alpha * p[i];
				r[i] -= alpha * ap[i];
				z[i] = r[i] / diagonal[i];
			}
		}
		double next = dot(r, z);
		double beta = next / rz;
		for (int i = 0; i < n; i++) {
			p[i] = z[i] + beta * p[i];
		}
		rz = next;
		iterations++;
	}
	if (!(dot(r, r) <= target)) {
		return failure("Connection solve did not converge.");
	}
	PackedVector3Array result;
	result.resize(n);
	int zeros = 0;
	for (int i = 0; i < n; i++) {
		double magnitude = std::abs(x[i]);
		if (!(magnitude > 1e-10) || !Math::is_finite(magnitude)) {
			result.set(i, Vector3());
			x[i] = Complex();
			zeros++;
		} else {
			x[i] /= magnitude;
			result.set(i, axis[i] * x[i].real() + tangent[i] * x[i].imag());
		}
	}
	double energy = 0.0;
	for (const Edge &e : edges) {
		energy += e.weight * std::norm(x[e.b] - e.turn * x[e.a]);
	}
	int index_sum = 0, ambiguous = 0;
	for (int i = 0; i < p_triangles.size(); i += 3) {
		double turn_sum = 0.0;
		Complex holonomy(1.0, 0.0);
		bool bad = false;
		for (int j = 0; j < 3; j++) {
			int a = p_triangles[i + j], b = p_triangles[i + (j + 1) % 3];
			Complex rotation = std::polar(1.0, halves[key(b, a)].angle + Math::PI - halves[key(a, b)].angle);
			double delta = std::arg(x[b] * std::conj(rotation * x[a]));
			bad |= std::abs(x[a]) < 1e-10 || std::abs(x[b]) < 1e-10 || Math::abs(Math::abs(delta) - Math::PI) < 1e-8;
			turn_sum += delta;
			holonomy *= rotation;
		}
		if (bad) {
			ambiguous++;
		} else {
			index_sum += int(std::round((turn_sum + std::arg(holonomy)) / Math::TAU));
		}
	}
	Dictionary output;
	output["index_sum"] = index_sum;
	output["ambiguous_faces"] = ambiguous;
	output["ok"] = true;
	output["directions"] = result;
	output["energy"] = energy;
	output["zero_vertices"] = zeros;
	output["clamped_edges"] = clamped;
	output["iterations"] = iterations;
	output["euler_characteristic"] = n - int(edges.size()) + p_triangles.size() / 3;
	return output;
}

void MathdotGroom::_bind_methods() {
	ClassDB::bind_static_method("MathdotGroom", D_METHOD("solve", "vertices", "triangles", "strokes", "directions"), &MathdotGroom::solve);
}
