/**************************************************************************/
/*  mathdot_surface_flow_math.h                                                      */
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

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <limits>
#include <functional>
#include <utility>
#include <map>
#include <queue>
#include <set>
#include <vector>

// Surface vorticity on a fixed, connected, genus-zero triangle manifold.
// The finite element solver is separate from Godot's binding.
namespace MathdotSurfaceFlowMath {

struct Vec3 {
	double x = 0, y = 0, z = 0;
	Vec3 operator-(Vec3 b) const { return {x-b.x,y-b.y,z-b.z}; }
	Vec3 operator+(Vec3 b) const { return {x+b.x,y+b.y,z+b.z}; }
	Vec3 operator*(double s) const { return {x*s,y*s,z*s}; }
	double dot(Vec3 b) const { return x*b.x+y*b.y+z*b.z; }
	Vec3 cross(Vec3 b) const { return {y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x}; }
	double norm() const { return std::sqrt(dot(*this)); }
	bool finite() const { return std::isfinite(x)&&std::isfinite(y)&&std::isfinite(z); }
};
using Tri = std::array<int,3>;
using Field = std::vector<double>;

class Flow {
	struct Factor { int i; double l; };
	std::vector<std::vector<Factor>> factors;
	std::vector<int> order;
	Field d;
	std::vector<Tri> triangles;
	std::vector<std::array<Vec3,3>> gradients;
	std::vector<Vec3> normals;
	Field mass;
	double area = 0, altitude = 0;

	static bool finite(const Field &x) {
		for(double q:x) if(!std::isfinite(q)) return false;
		return true;
	}
	static uint64_t key(int a,int b) { return (uint64_t(uint32_t(a))<<32)|uint32_t(b); }

	bool factor(std::vector<std::map<int,double>> &rows) {
		using Pair = std::pair<int,int>;
		std::priority_queue<Pair,std::vector<Pair>,std::greater<Pair>> q;
		std::vector<bool> done(d.size(),false);
		factors.resize(d.size());
		double maxd = *std::max_element(d.begin()+1,d.end());
		if(!(maxd>0)||!std::isfinite(maxd)) return false;
		for(int i=0;i<int(d.size());++i) q.push({int(rows[i].size()),i});
		uint64_t work=0, stored=0, active=0;
		for(const auto &r:rows) active+=r.size();
		while(!q.empty()) {
			const auto [degree,i]=q.top(); q.pop();
			if(done[i]||degree!=int(rows[i].size())) continue;
			if(!(d[i]>((i==0)?0:maxd*1e-13))||!std::isfinite(d[i])) return false;
			work+=uint64_t(degree)*degree;
			stored+=degree;
			if(work>100000000||stored>3000000||degree>1000) return false;
			done[i]=true; order.push_back(i);
			for(const auto &[j,v]:rows[i]) {
				factors[i].push_back({j,v/d[i]}); rows[j].erase(i); active-=2;
			}
			const auto &f=factors[i];
			for(size_t a=0;a<f.size();++a) {
				const auto [j,l]=f[a]; const double scaled=l*d[i];
				d[j]-=scaled*l;
				for(size_t b=a+1;b<f.size();++b) {
					const auto [k,m]=f[b];
					if(!rows[j].count(k)) { active+=2; if(active>3000000) return false; }
					rows[j][k]-=scaled*m;
					rows[k][j]-=scaled*m;
				}
			}
			for(auto [j,l]:f) q.push({int(rows[j].size()),j});
			rows[i].clear();
		}
		return order.size()==d.size();
	}

	bool setup_impl(const std::vector<Vec3> &v,const std::vector<Tri> &f) {
		const int n=int(v.size());
		if(n<4||n>20000||f.size()!=size_t(2*n-4)) return false; // Euler sphere, provided edges pair.
		for(const auto &p:v) if(!p.finite()) return false;
		std::map<uint64_t,int> half;
		std::vector<int> first(n,-1),degree(n,0);
		std::vector<std::map<int,double>> rows(n);
		mass.assign(n,0); d.assign(n,0);
		altitude=std::numeric_limits<double>::infinity();
		triangles=f;
		for(const auto &t:f) {
			for(int j=0;j<3;++j) if(t[j]<0||t[j]>=n||t[j]==t[(j+1)%3]) return false;
			const Vec3 e=v[t[1]]-v[t[0]], g=v[t[2]]-v[t[0]], c=e.cross(g);
			const double a=c.norm(), longest=std::max({e.norm(),g.norm(),(e-g).norm()});
			if(!(longest>0)||!(a>longest*longest*1e-8)||!std::isfinite(a)) return false;
			altitude=std::min(altitude,a/longest);
			area+=a/2;
			Vec3 N=c*(1/a);
			normals.push_back(N);
			std::array<Vec3,3> grad;
			for(int j=0;j<3;++j) {
				const int p=t[j], r=t[(j+1)%3], s=t[(j+2)%3];
				if(!half.emplace(key(p,r),s).second) return false;
				first[p]=r; ++degree[p];
				mass[p]+=a/6;
				grad[j]=N.cross(v[s]-v[r])*(1/a);
				if(!grad[j].finite()) return false;
				const double w=.5*(v[r]-v[p]).dot(v[s]-v[p])/a;
				d[r]+=w; d[s]+=w;
				if(r!=0&&s!=0) { rows[r][s]-=w; rows[s][r]-=w; }
			}
			gradients.push_back(grad);
		}
		if(!(area>0)||!std::isfinite(area)||!(altitude>0)||!std::isfinite(altitude)) return false;
		for(auto [k,c]:half) {
			const int a=int(k>>32), b=int(uint32_t(k));
			if(!half.count(key(b,a))) return false;
		}
		for(int a=0;a<n;++a) {
			if(degree[a]<3||!(mass[a]>0)||!std::isfinite(mass[a])) return false;
			int b=first[a];
			for(int j=0;j<degree[a];++j) {
				auto it=half.find(key(a,b));
				if(it==half.end()||(j>0&&b==first[a])) return false;
				b=it->second;
			}
			if(b!=first[a]) return false;
		}
		std::vector<int> visit{0}; std::vector<bool> seen(n,false);seen[0]=true;
		for(size_t k=0;k<visit.size();++k) {
			const int a=visit[k]; int b=first[a];
			for(int j=0;j<degree[a];++j) {
				if(!seen[b]) {seen[b]=true;visit.push_back(b);}
				b=half.at(key(a,b));
			}
		}
		if(visit.size()!=size_t(n)) return false;
		d[0]=1;
		return factor(rows);
	}

	double weighted_dot(const Field &a,const Field &b) const {
		double sum=0;
		for(size_t i=0;i<mass.size();++i) sum+=mass[i]*a[i]*b[i];
		return sum;
	}
	Field turn(const Field &p,const Field &w) const {
		Field r(mass.size(),0);
		for(const auto &[a,b,c]:triangles) {
			const double g=((p[b]-p[a])*(w[c]-w[a])-(p[c]-p[a])*(w[b]-w[a]))/6;
			r[a]-=g;r[b]-=g;r[c]-=g;
		}
		for(size_t i=0;i<mass.size();++i) r[i]/=mass[i];
		return r;
	}
	bool rate(const Field &w,double dt,double tau,Field &r) const {
		Field p;
		if(!solve(w,p)) return false;
		double speed=0;
		for(const Vec3 &v:velocities(p)) { if(!v.finite()) return false; speed=std::max(speed,v.norm()); }
		// Conservative geometry-aware heuristic for both the advective and
		// anticipated-vorticity term; not an unconditional stability proof.
		if(!std::isfinite(speed)||speed*dt>0.25*altitude) return false;
		r=turn(p,w);
		if(tau>0) {
			const Field second=turn(p,r);
			for(size_t i=0;i<r.size();++i) r[i]+=tau*second[i];
		}
		return finite(r);
	}

public:
	bool setup(const std::vector<Vec3> &v,const std::vector<Tri> &f) {
		Flow next;
		if(!next.setup_impl(v,f)) return false;
		*this=std::move(next);return true;
	}
	const Field& masses() const { return mass; }
	double minimum_altitude() const { return altitude; }
	bool project(Field &w) const {
		if(w.size()!=mass.size()||mass.empty()||!finite(w)) return false;
		double mean=0;
		for(size_t i=0;i<w.size();++i) mean+=w[i]*mass[i]/area;
		if(!std::isfinite(mean)) return false;
		for(double &x:w) x-=mean;
		return finite(w);
	}
	bool solve(const Field &w,Field &p) const {
		Field x=w;
		if(!project(x)) return false;
		for(size_t i=0;i<x.size();++i) x[i]*=mass[i];
		x[0]=0;
		for(int i:order) for(auto [j,l]:factors[i]) x[j]-=l*x[i];
		for(auto it=order.rbegin();it!=order.rend();++it) {
			const int i=*it;
			x[i]/=d[i];
			for(auto [j,l]:factors[i]) x[i]-=l*x[j];
		}
		if(!project(x)) return false;
		p=std::move(x);return true;
	}
	std::vector<Vec3> velocities(const Field &p) const {
		std::vector<Vec3> v;
		if(p.size()!=mass.size()) return v;
		v.reserve(triangles.size());
		for(size_t i=0;i<triangles.size();++i) {
			const auto &t=triangles[i]; const auto &g=gradients[i];
			v.push_back(normals[i].cross(g[1]*(p[t[1]]-p[t[0]])+g[2]*(p[t[2]]-p[t[0]])));
		}
		return v;
	}
	double energy(const Field &w,const Field &p) const { return .5*weighted_dot(w,p); }
	double enstrophy(const Field &w) const { return weighted_dot(w,w); }
	bool step(const Field &input,double dt,double tau,Field &output,Field &psi) const {
		if(!(dt>0)||!std::isfinite(dt)||!(tau>=0)||tau>dt/2||!std::isfinite(tau)) return false;
		Field w=input, p0;
		if(!project(w)||!solve(w,p0)) return false;
		Field k1,k2,k3,k4,tmp(w.size());
		auto advance=[&](const Field &k,double h) { for(size_t i=0;i<w.size();++i) tmp[i]=w[i]+h*k[i]; };
		if(!rate(w,dt,tau,k1)) return false;
		advance(k1,dt/2);
		if(!rate(tmp,dt,tau,k2)) return false;
		advance(k2,dt/2);
		if(!rate(tmp,dt,tau,k3)) return false;
		advance(k3,dt);
		if(!rate(tmp,dt,tau,k4)) return false;
		for(size_t i=0;i<w.size();++i) tmp[i]=w[i]+dt/6*(k1[i]+2*k2[i]+2*k3[i]+k4[i]);
		Field p;
		if(!project(tmp)||!solve(tmp,p)) return false;
		const double e0=energy(w,p0), e1=energy(tmp,p);
		const double z0=enstrophy(w),z1=enstrophy(tmp);
		if(!std::isfinite(e0)||!std::isfinite(e1)||!std::isfinite(z0)||!std::isfinite(z1)||
				e0<0||e1<0||std::abs(e1-e0)>1e-5*e0||z1>z0*(1+1e-5)) return false;
		output=std::move(tmp);psi=std::move(p);return true;
	}
};

} // namespace MathdotSurfaceFlowMath
