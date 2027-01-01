#include "../trail_core.h"
#include <cassert>
#include <iostream>
using namespace mathdot_trails;
static Edge swing(double t,double w=4.5) {
	V3 center{std::cos(w*t),0.15*std::sin(2*w*t),std::sin(w*t)};
	V3 axis{std::cos(w*t),0.1,std::sin(w*t)};
	return {center-axis*0.35,center+axis*0.35,t};
}
static std::vector<Edge> trace(int fps,double w) {
	History h;
	for(int i=0;i<=fps;++i) h.push(swing(double(i)/fps,w),1./240,2);
	std::vector<Edge> out;h.get(1,1./240,2,out);return out;
}
int main(){
	std::vector<Edge> a,b;
	for(double speed : {1.5,4.5,7.0}) {
	a=trace(30,speed);b=trace(120,speed);
	assert(a.size()==241&&b.size()==241);
	double maxerr=0, rms=0;
	for(size_t i=0;i<a.size();++i){
		assert(std::abs(a[i].time-b[i].time)<1e-8);
		double e=std::max((a[i].a-b[i].a).length(),(a[i].b-b[i].b).length());
		maxerr=std::max(maxerr,e);rms+=e*e;
	}
	assert(maxerr<0.025);
	std::cout<<"speed "<<speed<<" rad/s, 30/120 at 240 grid: "<<a.size()<<" samples, max "<<maxerr<<" m, rms "<<std::sqrt(rms/a.size())<<" m\n";
	}
	std::vector<Vertex> v;ribbon(a,1.,2.,v);
	assert(!v.empty()&&v.size()<=6*(a.size()-1));
	for(auto q:v) assert(q.pos.finite()&&q.alpha>=0&&q.alpha<=1);
	std::vector<Edge> reversal={{{0,0,0},{1,0,0},0},{{1,1,0},{0,1,0},1}};
	v.clear();ribbon(reversal,1,2,v);assert(v.empty());
	History h;h.push(swing(0),1./240,0.5);h.push(swing(1),1./240,0.5);
	h.get(1,1./240,0.5,a);assert(a.size()==1);
	h.get(2,1./240,0.5,a);assert(a.empty());
	std::vector<V3> targets={{0,0,0},{1,1,0},{3,2,1},{4,0,2},{5,1,0}};
	std::vector<std::vector<V3>> p,q,r;
	bolt(targets,123,0,12,2,.08,p);bolt(targets,123,0,12,2,.08,q);bolt(targets,124,0,12,2,.08,r);
	assert(p.size()==12&&p.size()==q.size()&&r.size()==p.size());
	double other=0;
	for(size_t i=0;i<p.size();++i)for(size_t j=0;j<p[i].size();++j){assert((p[i][j]-q[i][j]).length()==0);other+=(p[i][j]-r[i][j]).length();}
	assert(other>0);
	for(size_t i=0;i<4;++i){assert((p[3*i][0]-targets[i]).length()==0);assert((p[3*i].back()-targets[i+1]).length()==0);}
	bolt(targets,123,1,12,2,.08,q);assert((p[0][1]-q[0][1]).length()>0);
	std::vector<Edge> e;facing_edges(p[0],{0,4,6},.06,e);v.clear();ribbon(e,0,1,v,false);
	assert(!v.empty());for(auto vv:v)assert(vv.pos.finite());
	std::cout<<"Ribbon finite, reversed edge refused, expiration/gap, 5 exact targets, seed and flicker: PASS\n";
}
