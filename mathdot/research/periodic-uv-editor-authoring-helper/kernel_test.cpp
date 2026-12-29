#include "mathdot_periodic_uv_kernel.h"
#include <iostream>
#include <cmath>
namespace K=MathdotPeriodicUVKernel;
uint32_t state=0x1b5c2dd3;
double rnd(){state^=state<<13;state^=state>>17;state^=state<<5;return state/4294967296.;}
int main(){
	int fail=0,valid=0,unit=0,center=0,invalid=0;
	for(int k=0;k<10000;k++){
		std::vector<K::UV> uv,uv2;std::vector<int32_t> chart,indices;
		for(int j=0;j<4;j++){
			double x=std::floor(2000*rnd())-1000+(rnd()*.5),y=std::floor(2000*rnd())-1000+rnd()*.5,w=.1+(k%2?8.:.3)*rnd(),h=.1+(k%2?8.:.3)*rnd();
			int i=uv.size();uv.push_back({x,y});uv.push_back({x+w,y});uv.push_back({x,y+h});for(int z=0;z<3;z++){chart.push_back(j);indices.push_back(i+z);}
			if(k%3==0){uv2.push_back({.1,.2});uv2.push_back({.2,.2});uv2.push_back({.1,.3});}
		}
		auto p=K::make_plan(uv,uv2,chart,indices,true);if(!p.ok){fail++;continue;}valid++;if(p.unit_possible)unit++;else center++;
		for(int j=0;j<4;j++)for(int axis=0;axis<2;axis++){
			double lo=1e100,hi=-1e100;for(int i=3*j;i<3*j+3;i++){double x=axis?uv[i].y:uv[i].x;lo=std::min(lo,x);hi=std::max(hi,x);}
			double a=axis?p.centered[j].y:p.centered[j].x,b=axis?p.floor[j].y:p.floor[j].x;
			if(a!=std::floor(a)||b!=std::floor(lo))fail++;
			if(p.unit_possible){if(lo-a<0||hi-a>1)fail++;}
			else{double m=std::max(std::abs(lo-a),std::abs(hi-a));for(int z=-5;z<=5;z++)if(std::max(std::abs(lo-a-z),std::abs(hi-a-z))+1e-12<m)fail++;}
		}
	}
	std::vector<K::UV> uv{{.1,.1},{.2,.1},{.1,.2}},empty;
	std::vector<int32_t> charts{0,0,0},idx{0,1,2};
	auto reject=[&](const auto&a,const auto&b,const auto&c,const auto&d,bool flag){if(!K::make_plan(a,b,c,d,flag).ok)invalid++;else fail++;};
	reject(uv,empty,charts,idx,false);
	reject(uv,empty,std::vector<int32_t>{0,1,0},idx,true);
	reject(uv,empty,std::vector<int32_t>{1,1,1},idx,true);
	reject(uv,empty,charts,std::vector<int32_t>{0,0,2},true);
	reject(uv,empty,charts,std::vector<int32_t>{0,1,3},true);
	reject(uv,empty,charts,std::vector<int32_t>{0,1},true);
	reject(std::vector<K::UV>{{NAN,0},{0,0},{0,0}},empty,charts,idx,true);
	reject(std::vector<K::UV>{{65537,0},{0,0},{0,0}},empty,charts,idx,true);
	reject(uv,std::vector<K::UV>{{.1,.1}},charts,idx,true);
	reject(std::vector<K::UV>{{.1,.1},{.2,.1},{.1,.2},{.4,.4}},empty,std::vector<int32_t>{0,0,0,0},idx,true);
	if(K::safe_native_pack(std::vector<K::UV>{{0,2},{0,3},{0,4}},empty))fail++;
	if(!K::safe_native_pack(std::vector<K::UV>{{0,.2},{0,.3},{0,.4}},empty))fail++;
	std::cout<<"valid="<<valid<<" unit="<<unit<<" centered="<<center<<" invalid="<<invalid<<" failures="<<fail<<"\n";return fail?1:0;
}

