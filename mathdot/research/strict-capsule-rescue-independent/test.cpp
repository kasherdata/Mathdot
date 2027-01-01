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

// Standalone test adapter of exact public source bodies; original geometry function renamed.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <limits>
#include <random>
using namespace std;
#ifdef REAL64
using real_t=double;
#else
using real_t=float;
#endif
struct Vector3{real_t x,y,z;Vector3 operator+(Vector3 b)const{return{x+b.x,y+b.y,z+b.z};}Vector3 operator-(Vector3 b)const{return{x-b.x,y-b.y,z-b.z};}Vector3 operator*(real_t s)const{return{x*s,y*s,z*s};}real_t length()const{return sqrt(x*x+y*y+z*z);}};
Vector3 operator*(real_t s,Vector3 v){return v*s;}
#define CLAMP(x,a,b) std::clamp(x,a,b)
namespace Math{using std::isfinite;using std::sqrt;using std::abs;template<class T>bool is_finite(T x){return isfinite(x);}}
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

// Capsule/capsule contact rescue only. The public closest-point helper and capsule/cylinder SAT
// intentionally keep their legacy semantics; a smaller axis distance need not improve a cylinder cap test.
static void _refine_missed_capsule_capsule_contact(const Vector3 &p_p0, const Vector3 &p_p1, const Vector3 &p_q0, const Vector3 &p_q1, real_t p_radius_a, real_t p_radius_b, Vector3 &r_ps, Vector3 &r_qt) {
	const real_t radius_sum = p_radius_a + p_radius_b;
	if (!(p_radius_a >= 0.0 && p_radius_b >= 0.0 && radius_sum > 0.0) || !Math::is_finite(radius_sum)) {
		return;
	}
	// Preserve every legacy contact, including its chosen point, normal, and exact tangency.
	const real_t old_distance = (r_qt - r_ps).length();
	if (!Math::is_finite(old_distance) || !(old_distance > radius_sum)) {
		return;
	}
	const double ux = (double)p_p1.x - p_p0.x, uy = (double)p_p1.y - p_p0.y, uz = (double)p_p1.z - p_p0.z;
	const double vx = (double)p_q1.x - p_q0.x, vy = (double)p_q1.y - p_q0.y, vz = (double)p_q1.z - p_q0.z;
	const double rx = (double)p_p0.x - p_q0.x, ry = (double)p_p0.y - p_q0.y, rz = (double)p_p0.z - p_q0.z;
	const double a = ux * ux + uy * uy + uz * uz, c = vx * vx + vy * vy + vz * vz;
	const double scale = a * c;
	const double nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
	const double det = nx * nx + ny * ny + nz * nz;
	// Only the resolvably nonparallel interval in the original approximate branch.
	if (!(scale >= 1e-200 && scale <= 1e200 && det > 1e-14 * scale && det <= 1e-10 * scale)) {
		return;
	}
	const double s = -((ry * vz - rz * vy) * nx + (rz * vx - rx * vz) * ny + (rx * vy - ry * vx) * nz) / det;
	const double t = -((ry * uz - rz * uy) * nx + (rz * ux - rx * uz) * ny + (rx * uy - ry * ux) * nz) / det;
	// No correction at endpoints or on uncertain near-boundary solutions.
	if (!(s > 1e-6 && s < 1.0 - 1e-6 && t > 1e-6 && t < 1.0 - 1e-6)) {
		return;
	}
	const double dx = rx + s * ux - t * vx, dy = ry + s * uy - t * vy, dz = rz + s * uz - t * vz;
	const double distance = Math::sqrt(dx * dx + dy * dy + dz * dz);
	// Keep a conservative arithmetic margin relative to the input point magnitudes.
	// This is a double precision heuristic, not interval certification.
	const double mag = Math::abs((double)p_p0.x) + Math::abs((double)p_p0.y) + Math::abs((double)p_p0.z) + Math::abs((double)p_p1.x) + Math::abs((double)p_p1.y) + Math::abs((double)p_p1.z) + Math::abs((double)p_q0.x) + Math::abs((double)p_q0.y) + Math::abs((double)p_q0.z) + Math::abs((double)p_q1.x) + Math::abs((double)p_q1.y) + Math::abs((double)p_q1.z);
	const double guard = 1.5e-14 * mag;
	if (!Math::is_finite(distance) || !Math::is_finite(guard) || !(distance + guard < (double)radius_sum * (1.0 - 1e-6))) {
		return;
	}
	const Vector3 candidate_p = (1 - (real_t)s) * p_p0 + (real_t)s * p_p1;
	const Vector3 candidate_q = (1 - (real_t)t) * p_q0 + (real_t)t * p_q1;
	const real_t rounded_distance = (candidate_q - candidate_p).length();
	// Check the actual centers that will enter the existing real_t sphere test.
	if (Math::is_finite(rounded_distance) && rounded_distance < radius_sum * (real_t)(1.0 - 1e-6)) {
		r_ps = candidate_p;
		r_qt = candidate_q;
	}
}


struct L{long double x,y,z;L operator+(L b)const{return{x+b.x,y+b.y,z+b.z};}L operator-(L b)const{return{x-b.x,y-b.y,z-b.z};}L operator*(long double s)const{return{x*s,y*s,z*s};}};
L cast(Vector3 a){return{a.x,a.y,a.z};}Vector3 back(L a){return{real_t(a.x),real_t(a.y),real_t(a.z)};}
long double dot(L a,L b){return a.x*b.x+a.y*b.y+a.z*b.z;}L cross(L a,L b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
long double norm(L a){return sqrtl(dot(a,a));}
long double oracle(Vector3 A,Vector3 B,Vector3 C,Vector3 D){L u=cast(B)-cast(A),v=cast(D)-cast(C),w=cast(A)-cast(C);long double a=dot(u,u),b=dot(u,v),c=dot(v,v),d=dot(u,w),e=dot(v,w);long double best=norm(w);auto check=[&](long double s,long double t){if(s>=0&&s<=1&&t>=0&&t<=1)best=min(best,norm(w+u*s-v*t));};auto clip=[](long double t){return clamp(t,0.L,1.L);};if(a>0){check(clip(-d/a),0);check(clip((b-d)/a),1);}if(c>0){check(0,clip(e/c));check(1,clip((b+e)/c));}L n=cross(u,v);auto den=dot(n,n);if(den>0)check(dot(cross(v,w),n)/den,dot(cross(u,w),n)/den);return best;}
bool eq(Vector3 a,Vector3 b){return memcmp(&a,&b,sizeof a)==0;}
int main(){mt19937_64 gen(438862);uniform_real_distribution<long double>U(0,1);auto r=[&](){return 2*U(gen)-1;};auto vec=[&](){return L{r(),r(),r()};};
int changes=0,falsepos=0,oldhit=0,oldchanged=0,oldtie=0,tiechanged=0,actualmiss=0,normtiny=0,swappednew=0,missedtruth=0,oldnonfinite=0,negativeeff=0;long double minslack=1;
for(int i=0;i<200000;i++){int mode=i%10;long double scale=powl(10.L,(i%9-4)*3);L u=vec();u=u*(1/norm(u));L w=cross(u,vec());w=w*(1/norm(w));L n=cross(u,w);long double angle=mode==0?0:mode==1?1e-8L:mode==2?1e-7L:mode==3?1e-6L:mode==4?3e-6L:mode==5?1e-5L:mode==6?2e-5L:mode==7?1e-4L:mode==8?3e-6L:1e-6L;L v=(u+w*angle)*(.3L+U(gen));u=u*scale;v=v*scale;long double s=mode==8?-.2L:.01L+.98L*U(gen),t=mode==9?1.2L:.01L+.98L*U(gen);L origin=vec()*scale*(i%7==0?1e5L:0.05L);L q0=origin+u*s-v*t+n*(scale*angle*.1L*(i%2));Vector3 p0=back(origin),p1=back(origin+u),q00=back(q0),q1=back(q0+v);
Vector3 p,q;old(p0,p1,q00,q1,p,q);auto pp=p,qq=q;real_t olddist=(q-p).length();if(!isfinite(olddist))oldnonfinite++;
long double dist=oracle(p0,p1,q00,q1);real_t target=real_t(dist*(i%4==0?.999999L:i%4==1?1.000001L:i%4==2?1.5L:3.L));if(i%13==0)target=olddist;
if(i%17==0)target=real_t(scale*angle*.2L);
real_t sa=real_t(.5+U(gen)*2),sb=real_t(.5+U(gen)*2),rawa=target*.5/sa,rawb=target*.5/sb;real_t ra=rawa*sa,rb=rawb*sb;
if(i%5==0){real_t ma=ra*real_t(.1),mb=-rb*real_t(.05);ra+=ma;rb+=mb;}if(i%19==0)ra=-ra;real_t sum=ra+rb;if(ra<0||rb<0)negativeeff++;
bool before=!(sum-olddist<0);oldhit+=before;oldtie+=olddist==sum;
_refine_missed_capsule_capsule_contact(p0,p1,q00,q1,ra,rb,p,q);
bool ch=!eq(p,pp)||!eq(q,qq);changes+=ch;oldchanged+=before&&ch;tiechanged+=olddist==sum&&ch;
bool after=!(sum-(q-p).length()<0);actualmiss+=ch&&!after;
if(ch){falsepos+=!(dist<(long double)sum);if(sum>0)minslack=min(minslack,((long double)sum-dist)/sum);normtiny+=(q-p).length()<real_t(1e-5);}
if(!after&&ra>=0&&rb>=0&&dist<(long double)sum)missedtruth++;
Vector3 sp,sq;old(q00,q1,p0,p1,sq,sp);bool other_before=!((ra+rb)-(sq-sp).length()<0);_refine_missed_capsule_capsule_contact(q00,q1,p0,p1,rb,ra,sq,sp);bool other_after=!((ra+rb)-(sq-sp).length()<0);swappednew+=ch&&!other_after&&!other_before;
}
printf("real_bytes %zu changes %d falsepos %d oldhit %d oldchanged %d oldtie %d tiechanged %d actualmiss %d normtiny %d swappednew %d missedtruth %d oldnonfinite %d negativeeff %d minslack %.12Lg\n",sizeof(real_t),changes,falsepos,oldhit,oldchanged,oldtie,tiechanged,actualmiss,normtiny,swappednew,missedtruth,oldnonfinite,negativeeff,minslack);
return falsepos||oldchanged||tiechanged||actualmiss;}
