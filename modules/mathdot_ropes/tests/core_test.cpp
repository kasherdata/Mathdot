#include "../rope_core.h"
#include <cassert>
#include <iostream>
#include <chrono>
using namespace mathdot_ropes;
int main(){
	int assertions=0;
	auto check=[&](bool v){++assertions;if(!v){std::cerr<<"failure "<<assertions<<"\n";std::abort();}};
	double worst=0;double agreement=0;
	for(bool both:{false,true})for(int n:{8,16,32}){
		Rope a,b,c;
		for(auto *r:{&a,&b,&c}){check(r->reset({0,3,0},{2,3,0},both,3,n));check(r->impulse({1,2,0},{0,0,2}));}
		for(int i=0;i<120;i++){
			a.advance(1./30);
			for(int j=0;j<4;j++)b.advance(1./120);
			for(int k=0;k<=a.n;k++)agreement=std::max(agreement,(a.x[k]-b.x[k]).norm());
			worst=std::max(worst,std::abs(a.total()/3-1));check(std::abs(a.total()/3-1)<.01);
		}
		for(int i=0;i<80;i++){c.advance(.05);check(std::abs(c.total()/3-1)<.01);}
		check(c.anchors({100,4,0},{102,4,0}));check((c.x[0]-V{100,4,0}).norm()<1e-8);
		for(int i=0;i<80;i++){c.advance(.05);check(std::abs(c.total()/3-1)<.01);}
		check(c.set_wind({1,0,0}));check(!c.asleep);check(c.advance(.05)>0);
	}
	Rope impossible;
	check(impossible.reset({0,0,0},{4,0,0},true,3,8));check(impossible.overstretched);
	for(int i=0;i<180&&!impossible.asleep;i++)impossible.advance(1./60);
	check(impossible.asleep);check(impossible.anchors({0,0,0},{2,0,0}));check(!impossible.overstretched);
	std::array<Rope,200> sleepers;
	for(auto &r:sleepers){check(r.reset({0,3,0},{},false,3,8));for(int i=0;i<300&&!r.asleep;i++)r.advance(1./60);if(!r.asleep)std::cerr<<"quiet "<<r.quiet<<" len "<<r.total()<<" ticks "<<r.ticks<<"\n";check(r.asleep);}
	uint64_t ticks=0;for(auto&r:sleepers)ticks+=r.ticks;
	for(auto&r:sleepers)check(r.advance(1./20)==0);
	uint64_t end_ticks=0;for(auto&r:sleepers)end_ticks+=r.ticks;
	check(ticks==end_ticks);
	std::array<Rope,50> crowd;
	for(auto&r:crowd){r.reset({0,3,0},{2,3,0},true,3,16);r.impulse({1,2,0},{0,0,2});}
	auto start=std::chrono::steady_clock::now();
	for(auto&r:crowd)r.advance(1./60);
	double ms=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-start).count();
	std::cout<<"checks "<<assertions<<" worst relative length "<<worst<<" 30 vs120 max "<<agreement<<" m 50 active 1/60 core elapsed "<<ms<<" ms 200 sleepers ticks unchanged\n";
}
