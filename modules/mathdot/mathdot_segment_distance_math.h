/**************************************************************************/
/*  mathdot_segment_distance_math.h                                       */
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

#include "mathdot_cubic_arc_length_math.h"

// Bounded opt-in scalar segment distance. Candidate parameters are internal
// heuristics, never returned as certified points, normals or collision data.
namespace mathdot_segment_distance {
using namespace mathdot_triangle_distance;
using DVec = std::array<double, 3>;
using Param = std::array<double, 2>;
enum class SegmentStatus { INVALID_INPUT, UNSUPPORTED_ARITHMETIC, REFUSED_TOLERANCE, OK };
enum class Route { NONE, COINCIDENT_ENDPOINT, BASELINE, CROSS };
struct SegmentResult {
	SegmentStatus status = SegmentStatus::INVALID_INPUT;
	Route route = Route::NONE;
	Interval distance;
	double midpoint = 0.0, radius = 0.0;
	int candidate_count = 0, certificate_count = 0;
};

inline double dot(const DVec &a, const DVec &b) {
	return rounded_add(rounded_add(rounded_mul(a[0],b[0]),rounded_mul(a[1],b[1])),rounded_mul(a[2],b[2]));
}
inline DVec cross(const DVec &a, const DVec &b) {
	return { rounded_sub(rounded_mul(a[1],b[2]),rounded_mul(a[2],b[1])),
		rounded_sub(rounded_mul(a[2],b[0]),rounded_mul(a[0],b[2])),
		rounded_sub(rounded_mul(a[0],b[1]),rounded_mul(a[1],b[0])) };
}
inline bool feasible(const Param &x) {
	return std::isfinite(x[0]) && std::isfinite(x[1]) && x[0]>=0.0 && x[0]<=1.0 && x[1]>=0.0 && x[1]<=1.0;
}
inline DVec midpoint(const Vec &x) {
	DVec r{};
	for (int j=0;j<3;++j) r[j]=rounded_add(x[j].lo,rounded_mul(0.5,rounded_sub(x[j].hi,x[j].lo)));
	return r;
}
inline DVec residual(const DVec &p,const DVec &q,const DVec &r,const Param &x) {
	DVec v{};
	for(int j=0;j<3;++j) v[j]=rounded_sub(rounded_add(r[j],rounded_mul(x[0],p[j])),rounded_mul(x[1],q[j]));
	return v;
}
struct Coeff {
	double a,b,c,d,e,det;
	DVec n;
};
inline Coeff coefficients(const DVec &p,const DVec &q,const DVec &r) {
	const DVec n = cross(p,q);
	return {dot(p,p),dot(p,q),dot(q,q),dot(p,r),dot(q,r),dot(n,n),n};
}
inline Param baseline(const Coeff &g) {
	double s=0.0,t=0.0;
	if(g.a<=0.0&&g.c<=0.0) {}
	else if(g.a<=0.0) t=clamp01(rounded_div(g.e,g.c));
	else if(g.c<=0.0) s=clamp01(rounded_div(-g.d,g.a));
	else {
		if(g.det>rounded_mul(rounded_mul(1e-10,g.a),g.c))
			s=clamp01(rounded_div(rounded_sub(rounded_mul(g.b,g.e),rounded_mul(g.c,g.d)),g.det));
		t=rounded_div(rounded_add(rounded_mul(g.b,s),g.e),g.c);
		if(t<0.0){t=0.0;s=clamp01(rounded_div(-g.d,g.a));}
		else if(t>1.0){t=1.0;s=clamp01(rounded_div(rounded_sub(g.b,g.d),g.a));}
	}
	return feasible({s,t})?Param{s,t}:Param{};
}
inline Param cross_candidate(const DVec &p,const DVec &q,const DVec &r,const Coeff &g,int &count) {
	Param best{};
	double val=std::numeric_limits<double>::infinity();
	auto take=[&](const Param &x) {
		if(!feasible(x)) return;
		++count;
		const DVec y=residual(p,q,r,x);
		const double z=dot(y,y);
		if(std::isfinite(z)&&z<val){val=z;best=x;}
	};
	take({0.0,g.c>0.0?clamp01(rounded_div(g.e,g.c)):0.0});
	take({1.0,g.c>0.0?clamp01(rounded_div(rounded_add(g.b,g.e),g.c)):0.0});
	take({g.a>0.0?clamp01(rounded_div(-g.d,g.a)):0.0,0.0});
	take({g.a>0.0?clamp01(rounded_div(rounded_sub(g.b,g.d),g.a)):0.0,1.0});
	if(g.det>0.0) {
		const double s=rounded_div(dot(cross(q,r),g.n),g.det);
		const double t=rounded_div(dot(cross(p,r),g.n),g.det);
		take({s,t});
	}
	return best;
}
inline bool distance_sqrt(Ops &o, Interval a, Interval &out) {
	if(!finite(a)||a.lo<0.0||!mathdot_cubic_arc_length::sqrt_endpoint(a.lo,true,out.lo)||
			!mathdot_cubic_arc_length::sqrt_endpoint(a.hi,false,out.hi)) { o.valid=false;return false; }
	return o.valid&&finite(out);
}

// Lower bound from the support interval along any represented fixed axis.
// No assertion of exact perpendicularity or unit length is needed.
inline double support_squared(const Vec &p,const Vec &q,const Vec &r,const DVec &axis) {
	Ops o;
	Vec n{};
	for(int j=0;j<3;++j){if(!std::isfinite(axis[j])) return 0.0;n[j]=exact(axis[j]);}
	const Interval length=mathdot_cubic_arc_length::norm(o,n);
	if(!o.valid||!finite(length)||length.hi<=0.0)return 0.0;
	const Interval a=o.dot(r,n),b=o.dot(p,n),c=o.dot(q,n);
	const Interval min_projection=o.add(o.add(a,exact(min2(0.0,b.lo))),exact(min2(0.0,-c.hi)));
	const Interval max_projection=o.add(o.add(a,exact(max2(0.0,b.hi))),exact(max2(0.0,-c.lo)));
	if(!o.valid)return 0.0;
	const double gap=max2(0.0,max2(min_projection.lo,-max_projection.hi));
	const double d=max2(0.0,down(rounded_div(gap,length.hi)));
	const double z=max2(0.0,down(rounded_mul(d,d)));
	return std::isfinite(z)?z:0.0;
}
inline double minimum_tangent(Ops &o, Interval g,double x) {
	const Interval left=o.mul(g,exact(-x)),right=o.mul(g,o.sub(exact(1.0),exact(x)));
	return min2(left.lo,right.lo);
}
inline bool certificate(const Vec &p,const Vec &q,const Vec &r,const Param &x,const DVec &axis0,const DVec &axis1,Interval &out) {
	if(!feasible(x))return false;
	Ops o;
	Vec R{};
	for(int j=0;j<3;++j)R[j]=o.sub(o.add(r[j],o.mul(exact(x[0]),p[j])),o.mul(exact(x[1]),q[j]));
	const Interval F=o.norm(R),gs=o.mul(exact(2.0),o.dot(R,p)),gt=o.mul(exact(-2.0),o.dot(R,q));
	const double s=minimum_tangent(o,gs,x[0]),t=minimum_tangent(o,gt,x[1]);
	const Interval lower=o.add(o.add(F,exact(s)),exact(t));
	if(!o.valid)return false;
	Interval sq={max2(0.0,lower.lo),F.hi};
	sq.lo=max2(sq.lo,support_squared(p,q,r,axis0));
	sq.lo=max2(sq.lo,support_squared(p,q,r,axis1));
	return distance_sqrt(o,sq,out);
}
inline bool finish(Interval d,int exp,double abs,double rel,Route route,SegmentResult &r) {
	if(!finite(d)||d.lo<0.0)return false;
	double lo=std::ldexp(d.lo,exp),hi=std::ldexp(d.hi,exp);
	if(!std::isfinite(lo)||!std::isfinite(hi)) return false;
	Interval world=d.hi==0.0?Interval{}:Interval{max2(0.0,down(lo)),up(hi)};
	if(!finite(world))return false;
	const double m=rounded_add(world.lo,rounded_mul(0.5,rounded_sub(world.hi,world.lo)));
	if(!(m>=world.lo&&m<=world.hi))return false;
	const double rr=max2(m==world.lo?0.0:up(rounded_sub(m,world.lo)),m==world.hi?0.0:up(rounded_sub(world.hi,m)));
	Ops o;
	const Interval allowed=o.add(exact(abs),o.mul(exact(rel),exact(world.lo)));
	if(!o.valid||!std::isfinite(rr))return false;
	r.status=rr<=max2(0.0,allowed.lo)?SegmentStatus::OK:SegmentStatus::REFUSED_TOLERANCE;
	r.route=route;r.distance=world;r.midpoint=m;r.radius=rr;return true;
}
inline SegmentResult query(const Points &P,bool local,double abs,double rel) {
	SegmentResult r;
	if(!local||!std::isfinite(abs)||!std::isfinite(rel)||abs<0.0||rel<0.0||rel>1.0)return r;
	for(double x:P)if(!std::isfinite(x))return r;
	r.status=SegmentStatus::UNSUPPORTED_ARITHMETIC;
	if(!mathdot_cubic_arc_length::arc_supported_arithmetic())return r;
	// Exact equality of any cross-pair endpoint proves zero, unlike an
	// unverified near-intersection. Prior precision loss is caller's problem.
	for(int i=0;i<2;++i)for(int j=2;j<4;++j){
		bool same=true;
		for(int k=0;k<3;++k)if(P[3*i+k]!=P[3*j+k])same=false;
		if(same){r.status=SegmentStatus::OK;r.route=Route::COINCIDENT_ENDPOINT;return r;}
	}
	mathdot_cubic_arc_length::Cubic points{};
	int exp=0;
	if(!mathdot_cubic_arc_length::normalize(P,points,exp))return r;
	Ops o;
	const Vec p=o.sub_vec(points[1],points[0]),q=o.sub_vec(points[3],points[2]),v=o.sub_vec(points[0],points[2]);
	if(!o.valid)return r;
	const DVec pp=midpoint(p),qq=midpoint(q),vv=midpoint(v);
	const Coeff g=coefficients(pp,qq,vv);
	++r.candidate_count;
	const Param b=baseline(g);
	Interval range{};
	++r.certificate_count;
	bool have=certificate(p,q,v,b,g.n,residual(pp,qq,vv,b),range)&&finish(range,exp,abs,rel,Route::BASELINE,r);
	if(have&&r.status==SegmentStatus::OK)return r;
	const Param c=cross_candidate(pp,qq,vv,g,r.candidate_count);
	SegmentResult alt=r;
	++alt.certificate_count;
	if(certificate(p,q,v,c,g.n,residual(pp,qq,vv,c),range)&&finish(range,exp,abs,rel,Route::CROSS,alt)){
		if(!have||alt.status==SegmentStatus::OK||alt.radius<r.radius)return alt;
	}
	r.certificate_count=alt.certificate_count;
	return r;
}
} // namespace mathdot_segment_distance
