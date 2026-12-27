#include "../../../modules/mathdot/mathdot_periodic_edt.h"
#include <chrono>
#include <cstdlib>
#include <iostream>
#include <random>

using Values = std::vector<int64_t>;
using namespace MathdotPeriodicEDT;
static Values direct(const Values &a, int w, int h, int64_t ax, int64_t ay, bool wx, bool wy, bool dilate) {
	Values o(w*h);
	for(int y=0;y<h;y++) for(int x=0;x<w;x++) {
		int64_t best = dilate ? INT64_MIN : INT64_MAX;
		for(int j=0;j<h;j++) for(int i=0;i<w;i++) {
			int64_t dx = std::abs(x-i), dy = std::abs(y-j);
			if(wx) dx=std::min(dx,int64_t(w)-dx);
			if(wy) dy=std::min(dy,int64_t(h)-dy);
			const int64_t penalty=ax*dx*dx+ay*dy*dy;
			best=dilate?std::max(best,a[j*w+i]-penalty):std::min(best,a[j*w+i]+penalty);
		}
		o[y*w+x]=best;
	}
	return o;
}
static Values fast(const Values &a, int w, int h, int64_t ax, int64_t ay, bool wx, bool wy, bool dilate, bool opening=false) {
	Values out(w*h);
	transform_values(a.data(),w,h,ax,ay,wx,wy,dilate,out.data());
	if(opening) transform_values(out.data(),w,h,ax,ay,wx,wy,true,out.data());
	return out;
}
int main() {
	// The legacy binary API must be unchanged, including EMPTY=-1.
	int64_t binary_values=0;
	for(int bits=0;bits<512;bits++) for(int mode=0;mode<4;mode++) {
		const bool wx=mode&1,wy=mode&2;
		std::vector<uint8_t> m(9);
		for(int i=0;i<9;i++) m[i]=(bits & (1<<i))?uint8_t(i+37):0;
		Values got(9);
		transform(m.data(),3,3,wx,wy,got.data());
		for(int y=0;y<3;y++) for(int x=0;x<3;x++) {
			int64_t best=-1;
			for(int j=0;j<9;j++) if(m[j]) {
				int64_t dx=std::abs(x-j%3),dy=std::abs(y-j/3);
				if(wx) dx=std::min(dx,int64_t(3)-dx);
				if(wy) dy=std::min(dy,int64_t(3)-dy);
				const int64_t d=dx*dx+dy*dy;
				best=best<0?d:std::min(best,d);
			}
			if(got[y*3+x]!=best) return 4;
			++binary_values;
		}
	}
	std::cout<<"2048 legacy binary-mask cases / "<<binary_values<<" exact values\n";
	std::mt19937_64 rng(230785);
	int64_t values=0;
	for(int mode=0;mode<4;mode++) for(int i=0;i<600;i++) {
		const int w=1+rng()%13,h=1+rng()%11;
		const int64_t ax=i%2?1+rng()%MAX_CURVATURE:1+rng()%50;
		const int64_t ay=i%2?1+rng()%MAX_CURVATURE:1+rng()%50;
		const bool wx=mode&1,wy=mode&2;
		Values a(w*h);
		for(auto &x:a) x=i%2?int64_t(rng()%(2*MAX_COST+1))-MAX_COST:int64_t(rng()%1001)-500;
		const auto e=fast(a,w,h,ax,ay,wx,wy,false),d=fast(a,w,h,ax,ay,wx,wy,true),o=fast(a,w,h,ax,ay,wx,wy,false,true);
		Values er=direct(a,w,h,ax,ay,wx,wy,false),dr=direct(a,w,h,ax,ay,wx,wy,true),or_=direct(er,w,h,ax,ay,wx,wy,true);
		if(e!=er||d!=dr||o!=or_||o!=fast(o,w,h,ax,ay,wx,wy,false,true)) return 1;
		for(size_t j=0;j<a.size();j++)if(o[j]>a[j]||e[j]>a[j]||d[j]<a[j])return 2;
		values += 3*w*h;
	}
	// Full-axis values force both negative and positive integer crossover computations.
	Values axis(MAX_AXIS,MAX_COST);axis[0]=-MAX_COST;
	const auto e=fast(axis,MAX_AXIS,1,MAX_CURVATURE,1,true,false,false);
	for(int i=0;i<MAX_AXIS;i++){int64_t near=std::min(i,MAX_AXIS-i);if(e[i]!=std::min(MAX_COST,-MAX_COST+MAX_CURVATURE*near*near))return 3;}
	std::cout<<"2400 cases / "<<values<<" exact oracle values; "<<MAX_AXIS<<" full-axis exact values; properties pass\n";
	for(int n:{256,512,1024,2048}) {
		Values a(n*n),o(n*n);for(auto &x:a)x=rng()%65536;
		const auto t=std::chrono::steady_clock::now();int64_t checksum=0;
		for(int trial=0;trial<3;trial++){
			transform_values(a.data(),n,n,3,3,true,true,false,o.data());
			transform_values(o.data(),n,n,3,3,true,true,true,o.data());
			checksum+=o[n*n/2];
		}
		std::cout<<n<<"^2 periodic opening mean_ms "<<std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-t).count()/3<<" checksum "<<checksum<<"\n";
	}
}
