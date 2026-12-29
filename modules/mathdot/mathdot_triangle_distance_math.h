/**************************************************************************/
/*  mathdot_triangle_distance_math.h                                           */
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

#include <array>
#include <cfenv>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <limits>

// Bounded offline distance enclosure for represented IEEE binary64 inputs.
// No engine types, heap allocations, global state, or floating-point mode changes.
namespace mathdot_triangle_distance {

enum class Feature { UNCERTAIN, FACE, BOUNDARY, DEGENERATE };
enum class Status { INVALID_INPUT, UNSUPPORTED_ARITHMETIC, REFUSED_TOLERANCE, OK };

struct Interval {
	double lo = 0.0;
	double hi = 0.0;
};
using Vec = std::array<Interval, 3>;
using Points = std::array<double, 12>; // P, A, B, C, each XYZ.
struct Result {
	Status status = Status::INVALID_INPUT;
	Feature feature = Feature::UNCERTAIN;
	int scale_exp = 0;
	Interval squared;
	Interval distance;
};

inline double min2(double a, double b) { return a < b ? a : b; }
inline double max2(double a, double b) { return a > b ? a : b; }
inline Interval exact(double a) { return { a, a }; }
inline bool zero(Interval a) { return a.lo == 0.0 && a.hi == 0.0; }
inline bool finite(Interval a) { return std::isfinite(a.lo) && std::isfinite(a.hi) && a.lo <= a.hi; }
inline Interval nonnegative(Interval a) { return { max2(0.0, a.lo), max2(0.0, a.hi) }; }
inline double clamp01(double a) { return max2(0.0, min2(1.0, a)); }

// Evaluation barriers prevent contraction/reassociation between rounded primitives.
// Builds defining fast-math are rejected before any arithmetic is attempted.
inline double rounded_add(double a, double b) { volatile double r = a + b; return r; }
inline double rounded_sub(double a, double b) { volatile double r = a - b; return r; }
inline double rounded_mul(double a, double b) { volatile double r = a * b; return r; }
inline double rounded_div(double a, double b) { volatile double r = a / b; return r; }
inline double rounded_sqrt(double a) { volatile double r = std::sqrt(a); return r; }
// The neighbouring double, the same as std::nextafter but without a call into the
// C library. Every rounded step needs two of them.
inline double neighbour(double a, bool upwards) {
	if (!(std::abs(a) <= std::numeric_limits<double>::max())) return std::nextafter(a, upwards ? std::numeric_limits<double>::infinity() : -std::numeric_limits<double>::infinity());
	uint64_t bits = 0;
	std::memcpy(&bits, &a, sizeof(bits));
	if ((bits << 1) == 0) bits = upwards ? 1 : (uint64_t(1) << 63) | 1;
	else bits = ((bits >> 63) == 0) == upwards ? bits + 1 : bits - 1;
	std::memcpy(&a, &bits, sizeof(bits));
	return a;
}
inline double down(double a) { return neighbour(a, false); }
inline double up(double a) { return neighbour(a, true); }

inline bool supported_arithmetic() {
#if defined(__FAST_MATH__) || defined(_M_FP_FAST) || (defined(__FINITE_MATH_ONLY__) && __FINITE_MATH_ONLY__ > 0)
	return false;
#else
	if (!std::numeric_limits<double>::is_iec559 || std::numeric_limits<double>::digits != 53 ||
			std::numeric_limits<double>::max_exponent != 1024 || std::fegetround() != FE_TONEAREST) {
		return false;
	}
	volatile double tiny = std::numeric_limits<double>::denorm_min();
	volatile double normal = std::numeric_limits<double>::min();
	volatile double half = 0.5;
	// DAZ/FTZ and non-gradual-underflow guard; no change to caller's mode.
	return rounded_add(tiny, tiny) == 2.0 * std::numeric_limits<double>::denorm_min() &&
			rounded_mul(normal, half) == std::ldexp(1.0, -1023) && tiny > 0.0 &&
			up(0.0) == tiny && down(0.0) == -tiny;
#endif
}

struct Ops {
	bool valid = true;
	Interval checked(Interval r) {
		if (!finite(r)) {
			valid = false;
			return {};
		}
		return r;
	}
	Interval hull(double lo, double hi) {
		// Reject overflow rather than return a misleading finite interval.
		if (!std::isfinite(lo) || !std::isfinite(hi)) {
			valid = false;
			return {};
		}
		return checked({ down(lo), up(hi) });
	}
	Interval add(Interval a, Interval b) {
		if (zero(a)) return b;
		if (zero(b)) return a;
		return hull(rounded_add(a.lo, b.lo), rounded_add(a.hi, b.hi));
	}
	Interval sub(Interval a, Interval b) {
		if (a.lo == a.hi && b.lo == b.hi && a.lo == b.lo) return {};
		return add(a, { -b.hi, -b.lo });
	}
	Interval mul(Interval a, Interval b) {
		if (zero(a) || zero(b)) return {};
		// With known signs, two of the four products are the ends. Rounding keeps their order.
		if (a.lo >= 0.0) {
			if (b.lo >= 0.0) return hull(rounded_mul(a.lo, b.lo), rounded_mul(a.hi, b.hi));
			if (b.hi <= 0.0) return hull(rounded_mul(a.hi, b.lo), rounded_mul(a.lo, b.hi));
		} else if (a.hi <= 0.0) {
			if (b.lo >= 0.0) return hull(rounded_mul(a.lo, b.hi), rounded_mul(a.hi, b.lo));
			if (b.hi <= 0.0) return hull(rounded_mul(a.hi, b.hi), rounded_mul(a.lo, b.lo));
		}
		const std::array<double, 4> t = { rounded_mul(a.lo,b.lo), rounded_mul(a.lo,b.hi), rounded_mul(a.hi,b.lo), rounded_mul(a.hi,b.hi) };
		double lo=t[0], hi=t[0];
		for (double x:t) { if (!std::isfinite(x)) { valid=false; return {}; } lo=min2(lo,x); hi=max2(hi,x); }
		return hull(lo,hi);
	}
	Interval square(Interval a) {
		if (zero(a)) return {};
		const double l=rounded_mul(a.lo,a.lo), h=rounded_mul(a.hi,a.hi);
		if (!std::isfinite(l) || !std::isfinite(h)) { valid=false; return {}; }
		return checked({ (a.lo<=0.0 && a.hi>=0.0) ? 0.0 : max2(0.0,down(min2(l,h))), up(max2(l,h)) });
	}
	Interval div(Interval a, Interval b) {
		if (b.lo<=0.0) { valid=false; return {}; }
		if (zero(a)) return {};
		const std::array<double,4> t={rounded_div(a.lo,b.lo),rounded_div(a.lo,b.hi),rounded_div(a.hi,b.lo),rounded_div(a.hi,b.hi)};
		double lo=t[0],hi=t[0];
		for(double x:t){ if(!std::isfinite(x)){valid=false;return {};}lo=min2(lo,x);hi=max2(hi,x); }
		return hull(lo,hi);
	}
	Interval sqrt_interval(Interval a) {
		if (a.lo<0.0 || !finite(a)) { valid=false;return {}; }
		if(zero(a)) return {};
		return checked({max2(0.0,down(rounded_sqrt(a.lo))),up(rounded_sqrt(a.hi))});
	}
	Vec sub_vec(const Vec &a,const Vec &b) { return {sub(a[0],b[0]),sub(a[1],b[1]),sub(a[2],b[2])}; }
	Interval dot(const Vec &a,const Vec &b) { return add(add(mul(a[0],b[0]),mul(a[1],b[1])),mul(a[2],b[2])); }
	Interval norm(const Vec &a) { return nonnegative(add(add(square(a[0]),square(a[1])),square(a[2]))); }
	Vec cross(const Vec &a,const Vec &b) {
		return {sub(mul(a[1],b[2]),mul(a[2],b[1])),sub(mul(a[2],b[0]),mul(a[0],b[2])),sub(mul(a[0],b[1]),mul(a[1],b[0]))};
	}
};

inline bool localize(const Points &p,std::array<Vec,4> &local,int &scale_exp) {
	// Quartering before subtraction is only used when full-size subtraction
	// overflows; its own underflow is enclosed.
	for (int pre : {0,2}) {
		Ops o;
		std::array<Vec,4> a{};
		for(int i=0;i<4;++i)for(int j=0;j<3;++j) {
			a[i][j]=pre?o.mul(exact(p[3*i+j]),exact(0.25)):exact(p[3*i+j]);
		}
		for(int i=0;i<4;++i) local[i]=(i==1)?Vec{}:o.sub_vec(a[i],a[1]);
		if (!o.valid) continue;
		double m=0.0;
		for(const Vec &v:local)for(Interval x:v) m=max2(m,max2(std::abs(x.lo),std::abs(x.hi)));
		int exp=0;
		if(m>0.0) {
			exp=std::ilogb(m);
			exp=exp<-1022?-1022:(exp>1023?1023:exp);
		}
		double f=std::ldexp(1.0,-exp);
		for(Vec &v:local)for(Interval &x:v)x=o.mul(x,exact(f));
		if(o.valid) { scale_exp=exp+pre;return true; }
	}
	return false;
}

inline Interval segment(Ops &o,const Vec &p,const Vec &a,const Vec &b) {
	Vec e=o.sub_vec(b,a),q=o.sub_vec(p,a);
	Interval l=o.norm(e),t=o.dot(q,e);
	if(l.hi==0.0||t.hi<=0.0) return o.norm(q);
	if(t.lo>=l.hi) return o.norm(o.sub_vec(p,b));
	if(l.lo>0.0 && o.valid) {
		// Optional tighter line/along-line identity. If this interval
		// evaluation overflows, use the bounded residual fallback instead.
		Ops aops;
		Interval delta=aops.sub(t,l);
		Interval over={max2(0.0,max2(-t.hi,delta.lo)),max2(0.0,max2(-t.lo,delta.hi))};
		Interval h=aops.div(aops.add(aops.norm(aops.cross(q,e)),aops.square(over)),l);
		if(aops.valid) return nonnegative(h);
	}
	Interval s={0.0,1.0};
	if(l.lo>0.0) {
		Ops aops;
		Interval f=aops.div(t,l);
		if(aops.valid) s={clamp01(f.lo),clamp01(f.hi)};
	}
	Vec residual{};
	for(int j=0;j<3;++j)residual[j]=o.sub(q[j],o.mul(s,e[j]));
	return o.norm(residual);
}

inline double tube_lower(const Vec &p,const Vec &a,const Vec &b,const Vec &c) {
	Ops o;
	Vec e=o.sub_vec(b,a);
	Interval l=o.norm(e);
	if(!o.valid||l.lo<=0.0)return 0.0;
	Interval pd=o.sqrt_interval(nonnegative(o.div(o.norm(o.cross(o.sub_vec(p,a),e)),l)));
	Interval rd=o.sqrt_interval(nonnegative(o.div(o.norm(o.cross(o.sub_vec(c,a),e)),l)));
	if(!o.valid)return 0.0; // optional lower bound, never poison otherwise valid result
	double d=max2(0.0,down(rounded_sub(pd.lo,rd.hi)));
	return max2(0.0,down(rounded_mul(d,d)));
}

inline Result query(const Points &points,double abs_normalized,double relative) {
	Result r;
	if (!supported_arithmetic()) { r.status=Status::UNSUPPORTED_ARITHMETIC;return r; }
	if(!std::isfinite(abs_normalized)||!std::isfinite(relative)||abs_normalized<0.0||relative<0.0||relative>1.0)return r;
	for(double x:points)if(!std::isfinite(x))return r;
	r.status=Status::UNSUPPORTED_ARITHMETIC;
	std::array<Vec,4> xx{};
	if(!localize(points,xx,r.scale_exp))return r;
	const Vec &p=xx[0],&a=xx[1],&b=xx[2],&c=xx[3];
	Ops o;
	Interval e0=segment(o,p,a,b),e1=segment(o,p,b,c),e2=segment(o,p,c,a);
	if(!o.valid)return r;
	Interval e={min2(e0.lo,min2(e1.lo,e2.lo)),min2(e0.hi,min2(e1.hi,e2.hi))};
	Vec u=o.sub_vec(b,a),v=o.sub_vec(c,a),q=o.sub_vec(p,a),n=o.cross(u,v);
	Interval d=o.norm(n),out={0.0,e.hi};
	if(!o.valid)return r;
	if(zero(n[0])&&zero(n[1])&&zero(n[2])) {
		r.feature=Feature::DEGENERATE;out=e;
	} else if(d.lo>0.0) {
		Ops po;
		Interval pl=nonnegative(po.div(po.square(po.dot(q,n)),d));
		Interval s=o.dot(o.cross(q,v),n),t=o.dot(o.cross(u,q),n);
		Interval w=o.dot(o.cross(o.sub_vec(b,p),o.sub_vec(c,p)),n);
		if(!o.valid)return r;
		if(s.lo>0.0&&t.lo>0.0&&w.lo>0.0) {
			r.feature=Feature::FACE;
			if(po.valid)out=pl; // otherwise retain safe broad range
		} else if(s.hi<0.0||t.hi<0.0||w.hi<0.0) {
			r.feature=Feature::BOUNDARY;out=e;
		} else if(po.valid)out.lo=pl.lo;
	}
	// Distance to an enclosing AABB, then optional edge-line tubes.
	Vec gap{};
	for(int j=0;j<3;++j) {
		double lo=min2(a[j].lo,min2(b[j].lo,c[j].lo)),hi=max2(a[j].hi,max2(b[j].hi,c[j].hi));
		gap[j]=exact(max2(0.0,down(max2(rounded_sub(lo,p[j].hi),rounded_sub(p[j].lo,hi)))));
	}
	out.lo=max2(out.lo,o.norm(gap).lo);
	out.lo=max2(out.lo,tube_lower(p,a,b,c));
	out.lo=max2(out.lo,tube_lower(p,b,c,a));
	out.lo=max2(out.lo,tube_lower(p,c,a,b));
	out.hi=min2(out.hi,e.hi);
	if(!o.valid||!finite(out)||out.lo<0.0)return r;
	Interval dist=o.sqrt_interval(out);
	if(!o.valid)return r;
	// Prove width <= abs + relative * true distance using the lower endpoint.
	// The RHS lower bound is outward rounded; zero exact widths stay zero.
	double width=dist.lo==dist.hi?0.0:up(rounded_sub(dist.hi,dist.lo));
	Interval allowed=o.add(exact(abs_normalized),o.mul(exact(relative),exact(dist.lo)));
	if(!o.valid)return r;
	r.status=width<=max2(0.0,allowed.lo)?Status::OK:Status::REFUSED_TOLERANCE;
	if(r.status==Status::OK){r.squared=out;r.distance=dist;}
	return r;
}

} // namespace mathdot_triangle_distance
