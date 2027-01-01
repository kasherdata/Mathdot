#include "mathdot_surface_flow_math.h"
#include <chrono>
#include <iomanip>
#include <iostream>
#include <string>
using namespace MathdotSurfaceFlowMath;
int main(int argc,char **argv) {
	int n,m,s;double dt,tau;
	if(!(std::cin>>n>>m>>s>>dt>>tau)) return 1;
	std::vector<Vec3> v(n);
	std::vector<Tri> f(m);
	Field w(n),p;
	for(auto &x:v) std::cin>>x.x>>x.y>>x.z;
	for(auto &t:f) std::cin>>t[0]>>t[1]>>t[2];
	for(double &x:w) std::cin>>x;
	Flow flow;
	auto tick=std::chrono::steady_clock::now();
	if(!flow.setup(v,f)||!flow.project(w)||!flow.solve(w,p)) return 2;
	double setup_ms=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-tick).count();
	auto print=[](const Field &x) {for(double a:x) std::cout<<a<<" ";std::cout<<"\n";};
	std::cout<<std::setprecision(17);
	print(p);print(w);print(flow.masses());
	Field velocities;
	for(auto u:flow.velocities(p)) {velocities.push_back(u.x);velocities.push_back(u.y);velocities.push_back(u.z);}
	print(velocities);
	const double e0=flow.energy(w,p),z0=flow.enstrophy(w);
	double maxdrift=0, maxspin=0;
	double spin0=0;
	for(int i=0;i<n;++i) spin0+=flow.masses()[i]*w[i];
	tick=std::chrono::steady_clock::now();
	for(int k=0;k<s;++k) {
		Field q,p_next;
		if(!flow.step(w,dt,tau,q,p_next)) {std::cerr<<"failed at "<<k<<"\n";return 3;}
		w=std::move(q);p=std::move(p_next);
		maxdrift=std::max(maxdrift,std::abs(flow.energy(w,p)/e0-1));
		double spin=0;
		for(int i=0;i<n;++i) spin+=flow.masses()[i]*w[i];
		maxspin=std::max(maxspin,std::abs(spin-spin0));
	}
	print(w);print(p);
	std::cout<<maxdrift<<" "<<maxspin<<" "<<flow.enstrophy(w)/z0<<" "<<setup_ms<<" "<<std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-tick).count()<<"\n";
	// Negative contracts; setup / step failure leaves state unchanged.
	if(s>0) {
		Field a{123},b{456};
		if(flow.step(w,1e9,tau,a,b)||a!=Field{123}||b!=Field{456}) return 4;
		auto broken=f;broken.pop_back();
		if(flow.setup(v,broken)||flow.masses().size()!=size_t(n)) return 5;
		broken=f;std::swap(broken[0][0],broken[0][1]);
		if(flow.setup(v,broken)) return 6;
		if(flow.step(w,dt,dt,a,b)) return 7;
	}
}
