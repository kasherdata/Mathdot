#include <cmath>
#include <algorithm>
#include <array>
#include <iostream>
#include <iomanip>
#include <map>
#include <string>
#ifdef DOUBLE_REAL
using real_t=double;
#else
using real_t=float;
#endif
#define CLAMP(x,l,h) std::clamp((x),(l),(h))
namespace Math { bool is_finite(double x){return std::isfinite(x);} double sqrt(double x){return std::sqrt(x);} double abs(double x){return std::abs(x);} }
struct Vector3 {real_t x,y,z;Vector3 operator+(const Vector3&b)const{return {x+b.x,y+b.y,z+b.z};} Vector3 operator-(const Vector3&b)const{return {x-b.x,y-b.y,z-b.z};} bool operator==(const Vector3&b)const{return x==b.x&&y==b.y&&z==b.z;} real_t length()const{return std::sqrt(x*x+y*y+z*z);}};
Vector3 operator*(real_t s,Vector3 a){return {s*a.x,s*a.y,s*a.z};}
namespace Geometry3D{void get_closest_points_between_segments(const Vector3&,const Vector3&,const Vector3&,const Vector3&,Vector3&,Vector3&);}
void Geometry3D::get_closest_points_between_segments(const Vector3 &p_p0, const Vector3 &p_p1, const Vector3 &p_q0, const Vector3 &p_q1, Vector3 &r_ps, Vector3 &r_qt) {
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


int main(){std::map<std::string,std::array<int,8>> stats;std::string k;Vector3 p0,p1,q0,q1;double expected;while(std::cin>>k){for(auto p:{&p0,&p1,&q0,&q1})std::cin>>p->x>>p->y>>p->z;std::cin>>expected;
for(int mode=0;mode<4;mode++){real_t radius_sum=mode==0?expected+.25:mode==1?expected*.9:mode==2?expected+std::max(.25,expected*.1):expected*.99;if(radius_sum<=0)radius_sum=.01;real_t ra=radius_sum*.4,rb=radius_sum-ra; // effective radii, mode2/3 includes partitioned margins equivalently
Vector3 ps,qt;Geometry3D::get_closest_points_between_segments(p0,p1,q0,q1,ps,qt);Vector3 x=ps,y=qt;real_t actual_sum=ra+rb;bool old_hit=(qt-ps).length()<=actual_sum;
_refine_missed_capsule_capsule_contact(p0,p1,q0,q1,ra,rb,x,y);bool new_hit=(y-x).length()<=actual_sum, changed=!(x==ps)||!(y==qt),truth=expected<=double(actual_sum);
auto&z=stats[k];z[0]++;z[1]+=old_hit&&!new_hit;z[2]+=old_hit&&changed;z[3]+=!old_hit&&new_hit;z[4]+=!old_hit&&new_hit&&!truth;z[5]+=!old_hit&&truth;z[6]+=!new_hit&&truth;z[7]+=changed;
}}
for(auto&[k,z]:stats){std::cout<<k;for(auto n:z)std::cout<<" "<<n;std::cout<<"\n";}
}

