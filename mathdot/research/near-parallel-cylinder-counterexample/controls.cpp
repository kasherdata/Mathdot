/**************************************************************************/
/*  geometry_3d.cpp                                                       */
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

// Extracted function bodies renamed only; standalone FP32 Vector3 test adapter.
#include <algorithm>
#include <cmath>
#include <cstdio>
using real_t=float;
struct Vector3 {float x,y,z;Vector3 operator+(Vector3 b)const{return{x+b.x,y+b.y,z+b.z};}Vector3 operator-(Vector3 b)const{return{x-b.x,y-b.y,z-b.z};}Vector3 operator*(float s)const{return{x*s,y*s,z*s};}float length()const{return std::sqrt(x*x+y*y+z*z);}};
Vector3 operator*(float s,Vector3 v){return v*s;}
#define CLAMP(x,a,b) std::clamp(x,a,b)
namespace Math { bool is_finite(double x){return std::isfinite(x);} }
void old(const Vector3 &p_p0, const Vector3 &p_p1, const Vector3 &p_q0, const Vector3 &p_q1, Vector3 &r_ps, Vector3 &r_qt) {
	// Double precision, because nearly parallel segments lose most of their digits below.
	const double px = (double)p_p1.x - p_p0.x, py = (double)p_p1.y - p_p0.y, pz = (double)p_p1.z - p_p0.z;
	const double qx = (double)p_q1.x - p_q0.x, qy = (double)p_q1.y - p_q0.y, qz = (double)p_q1.z - p_q0.z;
	const double rx = (double)p_p0.x - p_q0.x, ry = (double)p_p0.y - p_q0.y, rz = (double)p_p0.z - p_q0.z;

	const double a = px * px + py * py + pz * pz;
	const double b = px * qx + py * qy + pz * qz;
	const double c = qx * qx + qy * qy + qz * qz;
	const double d = px * rx + py * ry + pz * rz;
	const double e = qx * rx + qy * ry + qz * rz;

	double s = 0.0;
	double t = 0.0;

	if (a <= 0.0 && c <= 0.0) {
		// Both segments are points.
	} else if (a <= 0.0) {
		t = CLAMP(e / c, 0.0, 1.0);
	} else if (c <= 0.0) {
		s = CLAMP(-d / a, 0.0, 1.0);
	} else {
		// Squared length of the cross product: a * c * sin(angle)^2.
		const double nx = py * qz - pz * qy, ny = pz * qx - px * qz, nz = px * qy - py * qx;
		const double det = nx * nx + ny * ny + nz * nz;
		// Compare against the lengths involved, so that the result doesn't depend on the scale.
		if (det > 1e-10 * a * c) {
			s = CLAMP((b * e - c * d) / det, 0.0, 1.0);
		}
		t = (b * s + e) / c;
		if (t < 0.0) {
			t = 0.0;
			s = CLAMP(-d / a, 0.0, 1.0);
		} else if (t > 1.0) {
			t = 1.0;
			s = CLAMP((b - d) / a, 0.0, 1.0);
		}
	}

	r_ps = (1 - (real_t)s) * p_p0 + (real_t)s * p_p1;
	r_qt = (1 - (real_t)t) * p_q0 + (real_t)t * p_q1;
}
void candidate(const Vector3 &p_p0, const Vector3 &p_p1, const Vector3 &p_q0, const Vector3 &p_q1, Vector3 &r_ps, Vector3 &r_qt) {
	// Double precision, because nearly parallel segments lose most of their digits below.
	const double px = (double)p_p1.x - p_p0.x, py = (double)p_p1.y - p_p0.y, pz = (double)p_p1.z - p_p0.z;
	const double qx = (double)p_q1.x - p_q0.x, qy = (double)p_q1.y - p_q0.y, qz = (double)p_q1.z - p_q0.z;
	const double rx = (double)p_p0.x - p_q0.x, ry = (double)p_p0.y - p_q0.y, rz = (double)p_p0.z - p_q0.z;

	const double a = px * px + py * py + pz * pz;
	const double b = px * qx + py * qy + pz * qz;
	const double c = qx * qx + qy * qy + qz * qz;
	const double d = px * rx + py * ry + pz * rz;
	const double e = qx * rx + qy * ry + qz * rz;

	double s = 0.0;
	double t = 0.0;
	bool refine_near_parallel = false;

	if (a <= 0.0 && c <= 0.0) {
		// Both segments are points.
	} else if (a <= 0.0) {
		t = CLAMP(e / c, 0.0, 1.0);
	} else if (c <= 0.0) {
		s = CLAMP(-d / a, 0.0, 1.0);
	} else {
		// Squared length of the cross product: a * c * sin(angle)^2.
		const double nx = py * qz - pz * qy, ny = pz * qx - px * qz, nz = px * qy - py * qx;
		const double det = nx * nx + ny * ny + nz * nz;
		// Compare against the lengths involved, so that the result doesn't depend on the scale.
		if (det > 1e-10 * a * c) {
			s = CLAMP((b * e - c * d) / det, 0.0, 1.0);
		} else if (a * c >= 1e-200 && a * c <= 1e200 && Math::is_finite(det) && det > 1e-14 * a * c) {
			// Refine resolvably nonparallel cases only; legacy remains the fallback.
			refine_near_parallel = true;
		}
		t = (b * s + e) / c;
		if (t < 0.0) {
			t = 0.0;
			s = CLAMP(-d / a, 0.0, 1.0);
		} else if (t > 1.0) {
			t = 1.0;
			s = CLAMP((b - d) / a, 0.0, 1.0);
		}
	}

	r_ps = (1 - (real_t)s) * p_p0 + (real_t)s * p_p1;
	r_qt = (1 - (real_t)t) * p_q0 + (real_t)t * p_q1;

	if (refine_near_parallel && &r_ps != &r_qt && &r_ps != &p_p0 && &r_ps != &p_p1 && &r_ps != &p_q0 && &r_ps != &p_q1 && &r_qt != &p_p0 && &r_qt != &p_p1 && &r_qt != &p_q0 && &r_qt != &p_q1) {
		// Both objective and actual rounded output points must improve; preserve ties.
		auto objective = [&](double p_s, double p_t) {
			const double x = rx + p_s * px - p_t * qx;
			const double y = ry + p_s * py - p_t * qy;
			const double z = rz + p_s * pz - p_t * qz;
			return x * x + y * y + z * z;
		};
		const double old_objective = objective(s, t);
		double best = old_objective, best_s = s, best_t = t;
		auto consider = [&](double p_s, double p_t) {
			if (!Math::is_finite(p_s) || !Math::is_finite(p_t)) {
				return;
			}
			const double value = objective(p_s, p_t);
			if (Math::is_finite(value) && value < best) {
				best = value;
				best_s = p_s;
				best_t = p_t;
			}
		};
		if (!Math::is_finite(old_objective) || old_objective <= 0.0 || !Math::is_finite(b) || !Math::is_finite(d) || !Math::is_finite(e) || !Math::is_finite(b + e) || !Math::is_finite(b - d)) {
			return;
		}
		consider(0.0, CLAMP(e / c, 0.0, 1.0));
		consider(1.0, CLAMP((b + e) / c, 0.0, 1.0));
		consider(CLAMP(-d / a, 0.0, 1.0), 0.0);
		consider(CLAMP((b - d) / a, 0.0, 1.0), 1.0);
		const double nx = py * qz - pz * qy, ny = pz * qx - px * qz, nz = px * qy - py * qx;
		const double det = nx * nx + ny * ny + nz * nz;
		const double cs = -((ry * qz - rz * qy) * nx + (rz * qx - rx * qz) * ny + (rx * qy - ry * qx) * nz) / det;
		const double ct = -((ry * pz - rz * py) * nx + (rz * px - rx * pz) * ny + (rx * py - ry * px) * nz) / det;
		// Keep uncertain boundary-near interiors on the edge solution.
		if (cs > 1e-6 && cs < 1.0 - 1e-6 && ct > 1e-6 && ct < 1.0 - 1e-6) {
			consider(cs, ct);
		}
		if (!(best < 0.999999 * old_objective)) {
			return;
		}
		const Vector3 candidate_p = (1 - (real_t)best_s) * p_p0 + (real_t)best_s * p_p1;
		const Vector3 candidate_q = (1 - (real_t)best_t) * p_q0 + (real_t)best_t * p_q1;
		auto output_distance_squared = [](const Vector3 &p_a, const Vector3 &p_b) {
			const double dx = (double)p_a.x - p_b.x, dy = (double)p_a.y - p_b.y, dz = (double)p_a.z - p_b.z;
			return dx * dx + dy * dy + dz * dz;
		};
		const double old_rounded = output_distance_squared(r_ps, r_qt);
		const double new_rounded = output_distance_squared(candidate_p, candidate_q);
		if (Math::is_finite(old_rounded) && Math::is_finite(new_rounded) && new_rounded < 0.999999 * old_rounded) {
			r_ps = candidate_p;
			r_qt = candidate_q;
		}
	}
}


#include <random>
#include <cstdint>
#include <cstring>
int main(){std::mt19937_64 g(41211);std::uniform_real_distribution<float>u(-1,1);auto eq=[](Vector3 a,Vector3 b){return std::memcmp(&a,&b,sizeof a)==0;};auto rnd=[&](){return Vector3{u(g),u(g),u(g)};};int changed=0,aliasdiff=0,tiediff=0,rangefail=0,rounded_reg=0,newtiny=0,swapdiff=0,oldswap=0;float maxres=0;for(int i=0;i<100000;i++){Vector3 a=rnd()*0.1f,b=a+Vector3{1,u(g)*.1f,u(g)*.1f},c=rnd()*.1f,d=c+(b-a)+rnd()*1e-6f;
if(i%10==0)d=c+(b-a);Vector3 op,oq,np,nq,sp,sq,osp,osq;old(a,b,c,d,op,oq);candidate(a,b,c,d,np,nq);candidate(c,d,a,b,sq,sp);old(c,d,a,b,osq,osp);
bool ch=!eq(op,np)||!eq(oq,nq);changed+=ch;
auto dist=[](Vector3 p,Vector3 q){double x=(double)p.x-q.x,y=(double)p.y-q.y,z=(double)p.z-q.z;return x*x+y*y+z*z;};rounded_reg+=ch&&dist(np,nq)>=dist(op,oq);tiediff+=ch&&dist(np,nq)==dist(op,oq);newtiny+=ch&&(np-nq).length()<1e-5f&&(op-oq).length()>=1e-5f;swapdiff+=std::abs((np-nq).length()-(sp-sq).length())>1e-7f;oldswap+=std::abs((op-oq).length()-(osp-osq).length())>1e-7f;
auto check=[&](Vector3 p,Vector3 x,Vector3 y){auto v=y-x,w=p-x;float t=(v.x*w.x+v.y*w.y+v.z*w.z)/(v.x*v.x+v.y*v.y+v.z*v.z);float r=(w-v*t).length();maxres=std::max(maxres,r);return t< -1e-6||t>1+1e-6||r>3e-7;};rangefail+=check(np,a,b)||check(nq,c,d);
Vector3 aa=a,bb=b,cc=c,dd=d,other0{},other1{};old(aa,bb,cc,dd,aa,other0);Vector3 ax=a,bx=b,cx=c,dx=d;candidate(ax,bx,cx,dx,ax,other1);aliasdiff+=!eq(aa,ax)||!eq(other0,other1);
Vector3 oo,nn;old(a,b,c,d,oo,oo);candidate(a,b,c,d,nn,nn);aliasdiff+=!eq(oo,nn);
}
printf("changed %d aliasdiff %d tiediff %d rangefail %d rounded_reg %d newtiny %d swapdiff %d oldswap %d maxres %.9g\n",changed,aliasdiff,tiediff,rangefail,rounded_reg,newtiny,swapdiff,oldswap,maxres);}
