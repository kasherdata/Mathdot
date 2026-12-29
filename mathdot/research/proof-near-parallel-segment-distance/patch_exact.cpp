#include <cmath>
#include <algorithm>
#include <iostream>
#include <iomanip>
#include <array>
#include <map>
#include <string>
#ifdef DOUBLE_REAL
using real_t=double;
#else
using real_t=float;
#endif
#define CLAMP(x,l,h) std::clamp((x),(l),(h))
namespace Math { bool is_finite(double x){return std::isfinite(x);} }
struct Vector3 {real_t x,y,z;Vector3 operator+(const Vector3&b)const{return {x+b.x,y+b.y,z+b.z};}};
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


double dist(Vector3 a,Vector3 b){double x=(double)a.x-b.x,y=(double)a.y-b.y,z=(double)a.z-b.z;return std::sqrt(x*x+y*y+z*z);}
int main(){std::string kind;std::map<std::string,std::array<double,2>> z;while(std::cin>>kind){Vector3 p0,p1,q0,q1,r,s;for(auto p:{&p0,&p1,&q0,&q1})std::cin>>p->x>>p->y>>p->z;double expected;std::cin>>expected;Geometry3D::get_closest_points_between_segments(p0,p1,q0,q1,r,s);double d=dist(r,s);z[kind][0]=std::max(z[kind][0],std::abs(d-expected));z[kind][1]+=expected==0&&d>1e-4;}std::cout<<std::setprecision(9);for(auto&[k,a]:z)std::cout<<k<<" "<<a[0]<<" "<<a[1]<<"\n";}
