/**************************************************************************/
/*  mathdot_cubic_arc_length_math.h                                       */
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

#include "mathdot_triangle_distance_math.h"

#include <cstdint>
#include <cstring>

// Offline-only reference. Reuse the existing checked IEEE interval primitives;
// no change to Curve3D, its cache, or rendering/physics.
namespace mathdot_cubic_arc_length {
using namespace mathdot_triangle_distance;
using Cubic = std::array<Vec, 4>;
enum class ArcStatus { INVALID_INPUT, UNSUPPORTED_ARITHMETIC, REFUSED_TOLERANCE, OK };
struct ArcResult {
	ArcStatus status = ArcStatus::INVALID_INPUT;
	Interval length;
	double midpoint = 0.0, radius = 0.0;
	int nodes = 0, max_depth = 0, projections = 0, valid_projections = 0;
	bool cap = false, line = false, point = false;
};

// Additional arc-specific capability check: compare raw binary64 bit patterns,
// not a subnormal arithmetic expression that could be flushed on both sides
// of a comparison. No changes to the caller's floating-point mode.
inline uint64_t arithmetic_bits(double x) {
	uint64_t bits = 0;
	if constexpr (sizeof(double) == sizeof(uint64_t)) {
		std::memcpy(&bits, &x, sizeof(bits));
	}
	return bits;
}
inline bool arc_supported_arithmetic() {
	if (!supported_arithmetic() || sizeof(double) != sizeof(uint64_t)) return false;
	volatile double tiny = std::numeric_limits<double>::denorm_min();
	volatile double normal = std::numeric_limits<double>::min();
	volatile double half = 0.5;
	// Two independent half-ULP ties also check effective nearest-even addition,
	// including machines where a separate FP control register could differ.
	volatile double one = 0x1.0p0;
	volatile double odd = 0x1.0000000000001p0;
	volatile double half_ulp = 0x1.0p-53;
	return arithmetic_bits(rounded_add(tiny, tiny)) == UINT64_C(0x0000000000000002) &&
			arithmetic_bits(rounded_mul(normal, half)) == UINT64_C(0x0008000000000000) &&
			arithmetic_bits(up(0.0)) == UINT64_C(0x0000000000000001) &&
			arithmetic_bits(down(0.0)) == UINT64_C(0x8000000000000001) &&
			arithmetic_bits(rounded_add(one, half_ulp)) == UINT64_C(0x3ff0000000000000) &&
			arithmetic_bits(rounded_add(odd, half_ulp)) == UINT64_C(0x3ff0000000000002);
}

// Verify sqrt with outward square comparisons in a normal, bounded binade.
// frexp/ldexp are exact for these normal power-of-two normalizations.
inline bool sqrt_endpoint(double x, bool lower, double &out) {
	if (x == 0.0) { out = 0.0; return true; }
	if (!(x > 0.0) || !std::isfinite(x)) return false;
	int e = 0;
	double a = std::frexp(x, &e);
	if (e % 2 != 0) { a = rounded_mul(a, 2.0); --e; }
	if (!(a >= 0.5 && a < 2.0) || std::ldexp(a, e) != x) return false;
	double y = rounded_sqrt(a);
	if (!(y > 0.0 && y < 2.0)) return false;
	for (int i = 0; i < 16; ++i) {
		const double s = rounded_mul(y, y);
		if (lower ? up(s) <= a : down(s) >= a) {
			out = std::ldexp(y, e / 2);
			return std::isfinite(out) && out > 0.0 && std::ldexp(out, -e / 2) == y;
		}
		y = lower ? down(y) : up(y);
	}
	return false;
}
inline Interval norm(Ops &o, const Vec &v) {
	const Interval sq = o.norm(v);
	Interval r;
	if (!o.valid || !sqrt_endpoint(sq.lo, true, r.lo) || !sqrt_endpoint(sq.hi, false, r.hi)) {
		o.valid = false;
		return {};
	}
	return o.checked(r);
}
inline Vec midpoint(Ops &o, const Vec &a, const Vec &b) {
	Vec v{};
	for (int j = 0; j < 3; ++j) v[j] = o.mul(o.add(a[j], b[j]), exact(0.5));
	return v;
}
inline void bisect(Ops &o, const Cubic &p, Cubic &a, Cubic &b) {
	const Vec p01 = midpoint(o, p[0], p[1]), p12 = midpoint(o, p[1], p[2]), p23 = midpoint(o, p[2], p[3]);
	const Vec p012 = midpoint(o, p01, p12), p123 = midpoint(o, p12, p23);
	const Vec p0123 = midpoint(o, p012, p123);
	a = { p[0], p01, p012, p0123 };
	b = { p0123, p123, p23, p[3] };
}
inline bool normalize(const Points &points, Cubic &q, int &exp) {
	// Translate first, falling back to quarter-scale before translation if
	// finite subtraction would overflow. Every inexact operation enclosed.
	for (int pre : { 0, 2 }) {
		Ops o;
		Cubic a{};
		for (int i = 0; i < 4; ++i) for (int j = 0; j < 3; ++j)
			a[i][j] = pre ? o.mul(exact(points[3*i+j]), exact(0.25)) : exact(points[3*i+j]);
		for (int i = 0; i < 4; ++i) q[i] = i == 0 ? Vec{} : o.sub_vec(a[i], a[0]);
		if (!o.valid) continue;
		double m = 0.0;
		for (const Vec &v : q) for (Interval x : v) m = max2(m, max2(std::abs(x.lo), std::abs(x.hi)));
		if (!(m > 0.0)) continue;
		int e = std::ilogb(m);
		e = e < -1022 ? -1022 : e > 1023 ? 1023 : e;
		const double f = std::ldexp(1.0, -e);
		for (Vec &v : q) for (Interval &x : v) x = o.mul(x, exact(f));
		if (o.valid) { exp = e + pre; return true; }
	}
	return false;
}

// Sufficient exact geometric line tests. Axis-aligned monotonic controls
// need only comparisons. Small integer coordinates allow bounded int64 cross
// products: differences <= 2^26, products <= 2^52. All other cases fall back.
inline bool exact_monotonic_line(const Points &p) {
	int axis = -1;
	for (int j = 0; j < 3; ++j) if (p[j] != p[9+j]) { if (axis != -1) { axis = -2; break; } axis = j; }
	if (axis >= 0) {
		bool ok = true;
		const bool ascending = p[axis] < p[9+axis];
		for (int i = 0; i < 3; ++i) for (int j = 0; j < 3; ++j) {
			const double a = p[3*i+j], b = p[3*(i+1)+j];
			if (j == axis ? (ascending ? a > b : a < b) : a != b) ok = false;
		}
		if (ok) return true;
	}
	std::array<int64_t, 12> v{};
	for (int i = 0; i < 12; ++i) {
		if (std::abs(p[i]) > 33554432.0 || std::trunc(p[i]) != p[i]) return false;
		v[i] = static_cast<int64_t>(p[i]);
	}
	std::array<int64_t, 3> D{};
	axis = -1;
	for (int j = 0; j < 3; ++j) { D[j] = v[9+j] - v[j]; if (D[j] != 0) axis = j; }
	if (axis < 0) return false;
	for (int i = 0; i < 3; ++i) {
		const int64_t t = v[3*(i+1)+axis]-v[3*i+axis];
		if (t * D[axis] < 0) return false;
		for (int j = 0; j < 3; ++j) {
			const int64_t d = v[3*(i+1)+j]-v[3*i+j];
			if (d*D[axis] != t*D[j]) return false;
		}
	}
	return true;
}
inline Interval allow(Ops &o, double a, double r, double lo) { return o.add(exact(a), o.mul(exact(r), exact(lo))); }

// A projected-energy calculation is optional; any invalid projection
// arithmetic discards the optional bound, not the baseline geometry bound.
inline Interval bounds(Ops &o, const Cubic &p, double abs, double rel, bool projected, ArcResult &r) {
	const Vec chord = o.sub_vec(p[3], p[0]);
	const std::array<Vec,3> d = { o.sub_vec(p[1], p[0]), o.sub_vec(p[2], p[1]), o.sub_vec(p[3], p[2]) };
	const Interval C = norm(o, chord);
	const std::array<Interval,3> len = { norm(o,d[0]), norm(o,d[1]), norm(o,d[2]) };
	const Interval P = o.add(o.add(len[0],len[1]),len[2]);
	Interval base = { C.lo, P.hi };
	if (!o.valid || !finite(base) || base.lo < 0.0) { o.valid = false; return {}; }
	Ops gate;
	const Interval budget = allow(gate,abs,rel,base.lo);
	const double rad = up(rounded_mul(0.5, up(rounded_sub(base.hi,base.lo))));
	if (!projected || !gate.valid || C.lo <= 0.0 || rad <= max2(0.0,budget.lo)) return base;
	++r.projections;
	Ops aops;
	Vec u{};
	for (int j = 0; j < 3; ++j) u[j] = aops.div(chord[j],C);
	std::array<Vec,3> v{},w{};
	std::array<Interval,3> a{};
	for (int i = 0; i < 3; ++i) {
		for (int j = 0; j < 3; ++j) v[i][j] = aops.mul(d[i][j],exact(3.0));
		a[i] = aops.dot(v[i],u);
	}
	const double m = min2(a[0].lo,min2(a[1].lo,a[2].lo));
	const double A = max2(a[0].hi,max2(a[1].hi,a[2].hi));
	const double M = up(rounded_mul(3.0,max2(len[0].hi,max2(len[1].hi,len[2].hi))));
	if (!aops.valid || !(m > 0.0)) return base;
	for (int i = 0; i < 3; ++i) for (int j = 0; j < 3; ++j) w[i][j] = aops.sub(v[i][j], aops.mul(u[j],a[i]));
	const double W[3][3] = {{1.0/5.0,1.0/10.0,1.0/30.0},{1.0/10.0,2.0/15.0,1.0/10.0},{1.0/30.0,1.0/10.0,1.0/5.0}};
	Interval E{};
	for (int i = 0; i < 3; ++i) for (int j = 0; j < 3; ++j)
		E = aops.add(E, aops.mul({down(W[i][j]),up(W[i][j])},aops.dot(w[i],w[j])));
	E.lo = max2(0.0,E.lo);
	const Interval den_hi = aops.hull(rounded_add(M,A),rounded_add(M,A));
	const Interval den_lo = aops.hull(rounded_mul(2.0,m),rounded_mul(2.0,m));
	if (!aops.valid || !finite(E) || den_hi.lo <= 0.0 || den_lo.lo <= 0.0) return base;
	const Interval lo = aops.add(C,aops.div(E,den_hi)), hi = aops.add(C,aops.div(E,den_lo));
	const Interval candidate = {max2(base.lo,lo.lo), min2(base.hi,hi.hi)};
	if (!aops.valid || !finite(candidate)) return base;
	++r.valid_projections;
	return candidate;
}
inline Interval recurse(Ops &o, const Cubic &p, double abs, double rel, int depth, int max_depth, int max_nodes, bool projected, ArcResult &r) {
	if (depth > r.max_depth) r.max_depth = depth;
	const Interval b = bounds(o,p,abs,rel,projected,r);
	if (!o.valid) return {};
	Ops q;
	const Interval allowed = allow(q,abs,rel,b.lo);
	const double width = b.lo == b.hi ? 0.0 : up(rounded_sub(b.hi,b.lo));
	const double radius = width == 0.0 ? 0.0 : up(rounded_mul(0.5,width));
	if (q.valid && radius <= max2(0.0,allowed.lo)) return b;
	if (depth >= max_depth || r.nodes + 2 > max_nodes) { r.cap = true; return b; }
	Cubic a{},c{};
	bisect(o,p,a,c);
	if (!o.valid) return {};
	r.nodes += 2;
	const double half = max2(0.0,down(rounded_mul(0.5,abs)));
	const Interval left = recurse(o,a,half,rel,depth+1,max_depth,max_nodes,projected,r);
	if (!o.valid) return {};
	const Interval right = recurse(o,c,half,rel,depth+1,max_depth,max_nodes,projected,r);
	return o.valid ? o.add(left,right) : Interval{};
}
inline ArcResult query(const Points &p, bool local, double abs, double rel, int max_depth, int max_nodes, bool projected = true) {
	ArcResult r;
	if (!local || !std::isfinite(abs) || !std::isfinite(rel) || abs < 0.0 || rel < 0.0 || rel > 1.0 ||
			max_depth < 0 || max_depth > 24 || max_nodes < 1 || max_nodes > 1000000) return r;
	for (double x : p) if (!std::isfinite(x)) return r;
	r.status = ArcStatus::UNSUPPORTED_ARITHMETIC;
	if (!arc_supported_arithmetic()) return r;
	bool point = true;
	for (int i = 3; i < 12; ++i) if (p[i] != p[i%3]) point = false;
	if (point) { r.point = true; r.status = ArcStatus::OK; return r; }
	Cubic q{};
	int e = 0;
	if (!normalize(p,q,e)) return r;
	const double scaled_abs = std::ldexp(abs,-e);
	const double a = std::isinf(scaled_abs) ? std::numeric_limits<double>::max() : max2(0.0,down(scaled_abs));
	Ops o;
	r.nodes = 1;
	Interval b;
	if (exact_monotonic_line(p)) { r.line = true; b = norm(o,o.sub_vec(q[3],q[0])); }
	else b = recurse(o,q,a,rel,0,max_depth,max_nodes,projected,r);
	if (!o.valid || !finite(b)) return r;
	const double lo = std::ldexp(b.lo,e), hi = std::ldexp(b.hi,e);
	if (!std::isfinite(lo) || !std::isfinite(hi)) return r;
	r.length = {max2(0.0,down(lo)),up(hi)};
	if (!finite(r.length)) return r;
	const double l = r.length.lo, h = r.length.hi;
	r.midpoint = rounded_add(l,rounded_mul(0.5,rounded_sub(h,l)));
	if (!(r.midpoint >= l && r.midpoint <= h)) return r;
	const double z1 = r.midpoint == l ? 0.0 : up(rounded_sub(r.midpoint,l));
	const double z2 = r.midpoint == h ? 0.0 : up(rounded_sub(h,r.midpoint));
	r.radius = max2(z1,z2);
	const Interval permitted = allow(o,abs,rel,l);
	// Even when a local leaf capped out, final world-unit radius can succeed.
	if (!o.valid || !std::isfinite(r.radius)) return r;
	r.status = r.radius <= max2(0.0,permitted.lo) ? ArcStatus::OK : ArcStatus::REFUSED_TOLERANCE;
	return r;
}
} // namespace mathdot_cubic_arc_length
