#include <cmath>
#include <array>
#include <string>
#include <iostream>
#include <iomanip>
#include <map>
#include <algorithm>
#ifdef DOUBLE_REAL
using real_t=double;
#else
using real_t=float;
#endif
#define CMP_EPSILON 0.00001
namespace Math {template<class T>T sqrt(T a){return std::sqrt(a);} template<class T>T abs(T a){return std::abs(a);} bool is_finite(double a){return std::isfinite(a);}}
struct Vector3 {real_t x=0,y=0,z=0;Vector3()=default;Vector3(real_t a,real_t b,real_t c):x(a),y(b),z(c){} Vector3 operator+(const Vector3&b)const{return {x+b.x,y+b.y,z+b.z};}Vector3 operator-(const Vector3&b)const{return {x-b.x,y-b.y,z-b.z};}Vector3 operator*(real_t b)const{return {x*b,y*b,z*b};}Vector3 operator/(real_t b)const{return {x/b,y/b,z/b};} real_t dot(const Vector3&b)const{return x*b.x+y*b.y+z*b.z;} real_t length()const{return std::sqrt(dot(*this));}real_t distance_to(const Vector3&b)const{return (*this-b).length();}Vector3 normalized()const{return length()==0?Vector3():*this/length();} bool operator==(const Vector3&b)const{return x==b.x&&y==b.y&&z==b.z;}};
namespace Legacy{inline bool segment_intersects_sphere(const Vector3 &p_from, const Vector3 &p_to, const Vector3 &p_sphere_pos, real_t p_sphere_radius, Vector3 *r_res = nullptr, Vector3 *r_norm = nullptr) {
	Vector3 sphere_pos = p_sphere_pos - p_from;
	Vector3 rel = (p_to - p_from);
	real_t rel_l = rel.length();
	if (rel_l < (real_t)CMP_EPSILON) {
		return false; // Both points are the same.
	}
	Vector3 normal = rel / rel_l;

	real_t sphere_d = normal.dot(sphere_pos);

	real_t ray_distance = sphere_pos.distance_to(normal * sphere_d);

	if (ray_distance >= p_sphere_radius) {
		return false;
	}

	real_t inters_d2 = p_sphere_radius * p_sphere_radius - ray_distance * ray_distance;
	real_t inters_d = sphere_d;

	if (inters_d2 >= (real_t)CMP_EPSILON) {
		inters_d -= Math::sqrt(inters_d2);
	}

	// Check in segment.
	if (inters_d < 0 || inters_d > rel_l) {
		return false;
	}

	Vector3 result = p_from + normal * inters_d;

	if (r_res) {
		*r_res = result;
	}
	if (r_norm) {
		*r_norm = (result - p_sphere_pos).normalized();
	}

	return true;
}

}
namespace Candidate{inline bool segment_intersects_sphere(const Vector3 &p_from, const Vector3 &p_to, const Vector3 &p_sphere_pos, real_t p_sphere_radius, Vector3 *r_res = nullptr, Vector3 *r_norm = nullptr) {
	Vector3 sphere_pos = p_sphere_pos - p_from;
	Vector3 rel = (p_to - p_from);
	real_t rel_l = rel.length();
	if (rel_l < (real_t)CMP_EPSILON) {
		return false; // Both points are the same.
	}
	Vector3 normal = rel / rel_l;

	real_t sphere_d = normal.dot(sphere_pos);

	real_t ray_distance = sphere_pos.distance_to(normal * sphere_d);

	if (ray_distance >= p_sphere_radius) {
		return false;
	}

	real_t inters_d2 = p_sphere_radius * p_sphere_radius - ray_distance * ray_distance;
	real_t inters_d = sphere_d;

	if (inters_d2 >= (real_t)CMP_EPSILON) {
		inters_d -= Math::sqrt(inters_d2);
	} else if (p_sphere_radius > 0.0 && (!r_res || (r_res != &p_from && r_res != &p_to && r_res != &p_sphere_pos && r_res != r_norm)) && (!r_norm || (r_norm != &p_from && r_norm != &p_to && r_norm != &p_sphere_pos))) {
		// Refine only strict outside-start, interior entries in the old small-chord branch.
		// Preserve the legacy path at tangencies, uncertain endpoints, and unrepresentable scales.
		const double dx = (double)p_to.x - p_from.x, dy = (double)p_to.y - p_from.y, dz = (double)p_to.z - p_from.z;
		const double mx = (double)p_sphere_pos.x - p_from.x, my = (double)p_sphere_pos.y - p_from.y, mz = (double)p_sphere_pos.z - p_from.z;
		const double r = p_sphere_radius;
		const double a = dx * dx + dy * dy + dz * dz, b = dx * mx + dy * my + dz * mz;
		const double m2 = mx * mx + my * my + mz * mz, r2 = r * r, c = m2 - r2;
		const double nx = dy * mz - dz * my, ny = dz * mx - dx * mz, nz = dx * my - dy * mx;
		const double ar = a * r2, dm = a * m2;
		const double disc = ar - (nx * nx + ny * ny + nz * nz);
		// Conservative heuristic guard in double precision. The exact fallback below is unchanged.
		if (Math::is_finite(a) && Math::is_finite(b) && Math::is_finite(c) && Math::is_finite(disc) && a > 0.0 && b > 0.0 && ar >= 1e-200 && ar <= 1e200 && dm <= 1e200 && c > 1e-10 * (m2 + r2) && disc > 1e-10 * (ar + dm)) {
			const double t = c / (b + Math::sqrt(disc));
			if (t > 1e-6 && t < 1.0 - 1e-6) {
				const double ux = (dx * t - mx) / r, uy = (dy * t - my) / r, uz = (dz * t - mz) / r;
				const double u2 = ux * ux + uy * uy + uz * uz;
				const Vector3 candidate((real_t)((double)p_from.x + dx * t), (real_t)((double)p_from.y + dy * t), (real_t)((double)p_from.z + dz * t));
				const double ex = (double)candidate.x - p_sphere_pos.x, ey = (double)candidate.y - p_sphere_pos.y, ez = (double)candidate.z - p_sphere_pos.z;
				const double surface_ratio = Math::sqrt(ex * ex + ey * ey + ez * ez) / r;
				if (u2 > 0.999998 && u2 < 1.000002 && Math::is_finite(surface_ratio) && Math::abs(surface_ratio - 1.0) <= 1e-4) {
					const Vector3 candidate_normal = Vector3((real_t)ux, (real_t)uy, (real_t)uz).normalized();
					if (r_res) {
						*r_res = candidate;
					}
					if (r_norm) {
						*r_norm = candidate_normal;
					}
					return true;
				}
			}
		}
	}

	// Check in segment.
	if (inters_d < 0 || inters_d > rel_l) {
		return false;
	}

	Vector3 result = p_from + normal * inters_d;

	if (r_res) {
		*r_res = result;
	}
	if (r_norm) {
		*r_norm = (result - p_sphere_pos).normalized();
	}

	return true;
}

}
int main(){std::map<std::string,std::array<double,8>> outs;std::string k;while(std::cin>>k){Vector3 p,q,c,x,n,y,m;real_t r;double t;for(auto v:{&p,&q,&c})std::cin>>v->x>>v->y>>v->z;std::cin>>r>>t;bool a=Legacy::segment_intersects_sphere(p,q,c,r,&x,&n),b=Candidate::segment_intersects_sphere(p,q,c,r,&y,&m);auto&z=outs[k];z[0]+=a!=b||(a&&b&&(!(x==y)||!(n==m)));if(t<0){z[1]+=a;z[2]+=b;continue;}z[3]+=!a;z[4]+=!b;double px=p.x+((double)q.x-p.x)*t,py=p.y+((double)q.y-p.y)*t,pz=p.z+((double)q.z-p.z)*t;auto err=[&](Vector3 v){return std::hypot((double)v.x-px,(double)v.y-py,(double)v.z-pz)/r;};if(a)z[5]=std::max(z[5],err(x));if(b){z[6]=std::max(z[6],err(y));z[7]=std::max(z[7],std::hypot((double)m.x-(px-c.x)/r,(double)m.y-(py-c.y)/r,(double)m.z-(pz-c.z)/r));}}
std::cout<<std::setprecision(9);for(auto&[k,z]:outs){std::cout<<k;for(double v:z)std::cout<<" "<<v;std::cout<<"\n";}}
