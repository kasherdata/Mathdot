/**************************************************************************/
/*  mathdot_triangle_barycentric_math.h                                   */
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

// Bounded opt-in projected triangle coordinates. No Geometry3D/cache,
// closest-point, inside/outside or collision changes.
namespace mathdot_barycentric {
using namespace mathdot_triangle_distance;
enum class BaryStatus { INVALID_INPUT, UNSUPPORTED_ARITHMETIC, DEGENERATE_OR_UNCERTAIN, REFUSED_TOLERANCE, OK };
struct BaryResult {
	BaryStatus status=BaryStatus::INVALID_INPUT;
	Vec bounds;
	std::array<double,3> midpoint{}, radius{};
	int scale_exp=0;
};

// Power-of-two interval scaling. Expand adjacent finite rounded endpoints;
// zero stays exact. Subnormal precision loss is enclosed, overflow refuses.
inline Interval rescale(Ops &o,Interval a,int e) {
	if(!o.valid||!finite(a)){o.valid=false;return{};}
	if(zero(a))return{};
	return o.hull(std::ldexp(a.lo,e),std::ldexp(a.hi,e));
}
inline Interval localized_difference(double x,double y,int scale_exp,bool &valid) {
	// Translate first to avoid needless common-offset widening; quarter both
	// inputs only when full-size subtraction cannot be enclosed.
	for(int pre:{0,2}){
		Ops o;
		const Interval a=pre?o.mul(exact(x),exact(0.25)):exact(x);
		const Interval b=pre?o.mul(exact(y),exact(0.25)):exact(y);
		const Interval d=o.sub(a,b);
		const Interval q=rescale(o,d,pre-scale_exp);
		if(o.valid){valid=true;return q;}
	}
	valid=false;return{};
}
inline bool same_point(const Points &p,int i,int j){
	for(int k=0;k<3;++k)if(p[3*i+k]!=p[3*j+k])return false;
	return true;
}
inline BaryResult query(const Points &P,bool local,double tolerance) {
	BaryResult r;
	if(!local||!std::isfinite(tolerance)||tolerance<0.0)return r;
	for(double x:P)if(!std::isfinite(x))return r;
	r.status=BaryStatus::UNSUPPORTED_ARITHMETIC;
	if(!mathdot_cubic_arc_length::arc_supported_arithmetic())return r;
	if(same_point(P,0,1)||same_point(P,0,2)||same_point(P,1,2)){
		r.status=BaryStatus::DEGENERATE_OR_UNCERTAIN;return r;
	}
	// Normalize geometry only, not query. A distant extrapolation must not
	// arbitrarily shrink the reference triangle before the normal is computed.
	Points triangle=P;
	for(int k=0;k<3;++k)triangle[9+k]=P[k];
	mathdot_cubic_arc_length::Cubic q{};
	int exponent=0;
	if(!mathdot_cubic_arc_length::normalize(triangle,q,exponent))return r;
	r.scale_exp=exponent;
	Ops o;
	const Vec a=o.sub_vec(q[1],q[0]),b=o.sub_vec(q[2],q[0]);
	const Vec n=o.cross(a,b);
	if(!o.valid)return r;
	// Normal scale avoids squaring a very tiny normal merely to divide it
	// out later. n'=n/2^ne. Gradients use n', then divide by 2^ne once.
	double nmag=0.0;
	for(Interval x:n)nmag=max2(nmag,max2(std::abs(x.lo),std::abs(x.hi)));
	if(!(nmag>0.0)){r.status=BaryStatus::DEGENERATE_OR_UNCERTAIN;return r;}
	const int ne=std::ilogb(nmag);
	Vec nn{};
	for(int k=0;k<3;++k)nn[k]=rescale(o,n[k],-ne);
	const Interval det=o.norm(nn);
	if(!o.valid)return r;
	if(!(det.lo>0.0)){r.status=BaryStatus::DEGENERATE_OR_UNCERTAIN;return r;}
	// For v use b cross n', for w use n' cross a. Work in normalized
	// triangle units, not world gradient units.
	Vec g=o.cross(b,nn),h=o.cross(nn,a);
	for(int k=0;k<3;++k){
		g[k]=rescale(o,o.div(g[k],det),-ne);
		h[k]=rescale(o,o.div(h[k],det),-ne);
	}
	if(!o.valid)return r;
	Vec p{};
	for(int k=0;k<3;++k){
		bool valid=false;
		p[k]=localized_difference(P[9+k],P[k],exponent,valid);
		if(!valid)return r;
	}
	const Interval v=o.dot(p,g),w=o.dot(p,h);
	const Interval u=o.sub(o.sub(exact(1.0),v),w);
	if(!o.valid||!finite(u)||!finite(v)||!finite(w))return r;
	r.bounds={u,v,w};
	bool accepted=true;
	for(int k=0;k<3;++k){
		const double l=r.bounds[k].lo,hk=r.bounds[k].hi;
		const double m=rounded_add(l,rounded_mul(0.5,rounded_sub(hk,l)));
		if(!(m>=l&&m<=hk))return r;
		const double rr=max2(m==l?0.0:up(rounded_sub(m,l)),m==hk?0.0:up(rounded_sub(hk,m)));
		if(!std::isfinite(rr))return r;
		r.midpoint[k]=m;r.radius[k]=rr;
		if(rr>tolerance)accepted=false;
	}
	r.status=accepted?BaryStatus::OK:BaryStatus::REFUSED_TOLERANCE;
	return r;
}
} // namespace mathdot_barycentric
