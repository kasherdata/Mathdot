// SPDX-License-Identifier: MIT
// Original Mathdot ribbon algorithms; independent of rendering backend.
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>

namespace mathdot_trails {
struct V3 {
	double x = 0, y = 0, z = 0;
	V3 operator+(V3 q) const { return {x+q.x,y+q.y,z+q.z}; }
	V3 operator-(V3 q) const { return {x-q.x,y-q.y,z-q.z}; }
	V3 operator*(double s) const { return {x*s,y*s,z*s}; }
	V3 operator/(double s) const { return *this*(1/s); }
	double dot(V3 q) const { return x*q.x+y*q.y+z*q.z; }
	V3 cross(V3 q) const { return {y*q.z-z*q.y,z*q.x-x*q.z,x*q.y-y*q.x}; }
	double length() const { return std::sqrt(dot(*this)); }
	bool finite() const { return std::isfinite(x)&&std::isfinite(y)&&std::isfinite(z); }
	V3 unit(V3 fallback = {1,0,0}) const { const double l=length(); return l>1e-12?*this/l:fallback; }
};
struct Edge { V3 a,b; double time=0; };
struct Vertex { V3 pos; double alpha; };
inline V3 curve(V3 a,V3 b,V3 ma,V3 mb,double dt,double t) {
	const double t2=t*t,t3=t2*t;
	return a*(2*t3-3*t2+1)+ma*(dt*(t3-2*t2+t))+b*(-2*t3+3*t2)+mb*(dt*(t3-t2));
}
// Bound excessive cubic overshoot on a poorly observed frame; retain smooth ordinary motion.
inline V3 bounded_slope(V3 slope,V3 chord,double dt) {
	const double limit=3*chord.length()/dt;
	const double n=slope.length();
	return n>limit&&n>0?slope*(limit/n):slope;
}
inline Edge interpolate(const Edge &p,const Edge &a,const Edge &b,const Edge &q,double time) {
	const double dt=b.time-a.time;
	const double t=std::clamp((time-a.time)/dt,0.,1.);
	const V3 da=bounded_slope((b.a-p.a)/std::max(b.time-p.time,dt),b.a-a.a,dt);
	const V3 ea=bounded_slope((q.a-a.a)/std::max(q.time-a.time,dt),b.a-a.a,dt);
	const V3 db=bounded_slope((b.b-p.b)/std::max(b.time-p.time,dt),b.b-a.b,dt);
	const V3 eb=bounded_slope((q.b-a.b)/std::max(q.time-a.time,dt),b.b-a.b,dt);
	return {curve(a.a,b.a,da,ea,dt,t),curve(a.b,b.b,db,eb,dt,t),time};
}
// Fixed time grid. A future frame finalizes the preceding interval; preview
// emits the newest interval immediately with one-sided derivatives.
class History {
	Edge frames[3]{};
	int count=0;
	double next=0;
	std::vector<Edge> samples;
public:
	History() { samples.reserve(2048); }
	void clear() { count=0; next=0; samples.clear(); }
	// Ends the swing: what was drawn stays and fades, and the next push starts a new ribbon.
	void finish(double step) {
		if(count>=2) {
			const Edge a=frames[count-2],b=frames[count-1],p=count==3?frames[0]:a;
			for(int i=0;next<b.time-step*1e-7&&i<2048;++i,next+=step)
				if(next>a.time) samples.push_back(interpolate(p,a,b,b,next));
			if(samples.empty()||b.time>samples.back().time) samples.push_back(b);
		}
		count=0;
	}
	void prune(double cutoff) {
		auto it=std::lower_bound(samples.begin(),samples.end(),cutoff,[](const Edge &a,double b){return a.time<b;});
		samples.erase(samples.begin(),it);
	}
	void push(Edge e,double step,double lifetime) {
		if(!e.a.finite()||!e.b.finite()||!std::isfinite(e.time)||!(step>0)||!(lifetime>0)) return;
		if(count&&e.time<=frames[count-1].time) return;
		// Avoid filling a long pause with fabricated motion.
		if(count&&e.time-frames[count-1].time>std::min(lifetime,0.25)) clear();
		if(!count) {
			frames[0]=e; count=1; next=e.time+step; samples.push_back(e); return;
		}
		if(count==1){ frames[1]=e; count=2; return; }
		const Edge p=count==2?frames[0]:frames[0];
		const Edge a=count==2?frames[0]:frames[1];
		const Edge b=count==2?frames[1]:frames[2];
		for(int i=0;next<=b.time+step*1e-7&&i<2048;++i,next+=step)
			if(next>a.time) samples.push_back(interpolate(p,a,b,e,next));
		if(count==2){frames[2]=e;count=3;} else {frames[0]=frames[1];frames[1]=frames[2];frames[2]=e;}
		prune(e.time-lifetime-step);
	}
	void get(double now,double step,double lifetime,std::vector<Edge> &out) const {
		out.clear();
		for(const Edge &e:samples) if(e.time>=now-lifetime) out.push_back(e);
		if(count<2) return;
		Edge a=frames[count-2],b=frames[count-1],p=count==3?frames[0]:a;
		for(double t=next;t<b.time-step*1e-7 && out.size()<2048;t+=step)
			if(t>a.time&&t>=now-lifetime) out.push_back(interpolate(p,a,b,b,t));
		if(b.time>=now-lifetime&&(out.empty()||b.time>out.back().time+step*1e-7)) out.push_back(b);
	}
};
// Shared triangle ribbon topology for blade and lightning. Break when edges
// reverse (>90 degrees ambiguity) rather than creating a bow-tie quad.
// Non-additive blending avoids additive brightness spikes at crossings.
// Samples further apart in time than max_gap belong to different swings.
inline void ribbon(const std::vector<Edge> &edges,double now,double lifetime,std::vector<Vertex> &out,bool timed=true,double scale=1,double opacity=1,double end_scale=1,double max_gap=1e30) {
	auto scaled=[&](const Edge &v) { const double age=timed?std::clamp((now-v.time)/lifetime,0.,1.):0.; V3 c=(v.a+v.b)*0.5, h=(v.b-v.a)*(0.5*scale*(1+(end_scale-1)*age)); return Edge{c-h,c+h,v.time}; };
	auto alpha=[&](const Edge &e) {return opacity*(timed?std::clamp(1-(now-e.time)/lifetime,0.,1.):1.);};
	for(size_t i=1;i<edges.size();++i) {
		if(edges[i].time-edges[i-1].time>max_gap) continue;
		Edge a=scaled(edges[i-1]), b=scaled(edges[i]);
		const V3 wa=a.b-a.a,wb=b.b-b.a;
		if(wa.length()<1e-8||wb.length()<1e-8||wa.dot(wb)<=0) continue;
		double aa=alpha(a),ab=alpha(b);
		// Two triangles sharing the diagonal; do not emit zero-area triangles.
		if((a.b-a.a).cross(b.a-a.a).length()>1e-10) {out.push_back({a.a,aa});out.push_back({a.b,aa});out.push_back({b.a,ab});}
		if((b.b-a.b).cross(b.a-a.b).length()>1e-10) {out.push_back({a.b,aa});out.push_back({b.b,ab});out.push_back({b.a,ab});}
	}
}
class Random {
	uint32_t state;
public:
	explicit Random(uint32_t seed):state(seed?seed:0x9e3779b9u){}
	uint32_t word(){state^=state<<13;state^=state>>17;state^=state<<5;return state;}
	double signed_value(){return double(word()>>8)*(2.0/16777216.0)-1;}
};
inline V3 orthogonal(V3 d) {
	return d.cross(std::abs(d.y)<0.8?V3{0,1,0}:V3{1,0,0}).unit({0,0,1});
}
// Seeded target-preserving polylines, made segment by segment so target
// positions remain exact even at corners. Branches have their own tapes.
inline void bolt(const std::vector<V3> &targets,uint32_t seed,uint32_t flicker_tick,int segments,int branches,double displacement,std::vector<std::vector<V3>> &out) {
	out.clear();
	Random rng(seed ^ (0x9e3779b9u*(flicker_tick+1)));
	segments=std::clamp(segments,2,64);
	branches=std::clamp(branches,0,8);
	for(size_t k=1;k<targets.size()&&k<=32;++k) {
		V3 a=targets[k-1],b=targets[k],d=b-a;
		double length=d.length(); if(length<1e-8||!a.finite()||!b.finite()) continue;
		V3 axis=d.unit(),u=orthogonal(axis),v=axis.cross(u);
		std::vector<V3> path;path.reserve(segments+1);path.push_back(a);
		for(int j=1;j<segments;++j) {
			double t=double(j)/segments;
			double amp=std::sin(3.141592653589793*t)*length*displacement;
			path.push_back(a+d*t+(u*rng.signed_value()+v*rng.signed_value())*amp);
		}
		path.push_back(b);
		out.push_back(path);
		for(int j=0;j<branches;++j) {
			int index=1+int(rng.word()%uint32_t(segments-1));
			V3 p=path[index], dir=(axis*0.5+u*rng.signed_value()+v*rng.signed_value()).unit(u);
			std::vector<V3> arm;arm.reserve(5);arm.push_back(p);
			for(int k2=1;k2<=4;++k2) {
				double t=double(k2)/4;
				arm.push_back(p+dir*(length*0.28*t)+(u*rng.signed_value()+v*rng.signed_value())*(length*displacement*0.25*t));
			}
			out.push_back(arm);
		}
	}
}
inline void facing_edges(const std::vector<V3> &path,V3 camera,double width,std::vector<Edge> &edges) {
	edges.clear();
	V3 old;
	for(size_t i=0;i<path.size();++i) {
		V3 tangent=(path[std::min(i+1,path.size()-1)]-path[i?i-1:0]).unit({0,1,0});
		V3 face=(camera-path[i]).unit({0,0,1});
		V3 side=tangent.cross(face).unit(i?old:orthogonal(tangent));
		if(i&&side.dot(old)<0) side=side*(-1);
		old=side;
		V3 half=side*(width*0.5);
		edges.push_back({path[i]-half,path[i]+half,0});
	}
}
}
