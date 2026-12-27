// SPDX-License-Identifier: MIT
#include "../../../modules/mathdot/mathdot_periodic_edt.h"
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdlib>
#include <iostream>
#include <limits>
#include <vector>

using I = int64_t;
using V = std::vector<I>;
using Mask = std::vector<uint8_t>;

static void require(bool v, const char *what) { if (!v) { std::cerr << "FAIL " << what << "\n"; std::exit(1); } }
static uint32_t rnd(uint32_t &s) { s ^= s << 13; s ^= s >> 17; s ^= s << 5; return s; }

struct Workspace {
	V out,in,line,starts;
	std::vector<int32_t> sites;
	std::vector<double> z;
	Workspace(int w,int h):out(w*h),in(std::max(w,h)),line(in.size()),starts(3*in.size()),sites(starts.size()),z(starts.size()) {}
};

static void exact(Workspace &a, const Mask &m,int w,int h,bool wx,bool wy) {
	MathdotEDT::distance_squared(m.data(),w,h,wx,wy,a.out.data(),a.in.data(),a.line.data(),a.sites.data(),a.starts.data());
}

// Floating-breakpoint implementation of the conventional optimized envelope;
// exactly the same periodic metric and preallocated workspace, not brute force.
static void float_line(const I *f,I *g,int n,bool wrap,int32_t *v,double *z) {
	const int limit=wrap?3*n:n;
	int k=-1;
	for(int q=0;q<limit;q++){
		if(f[q%n]<0)continue;
		double s=-std::numeric_limits<double>::infinity();
		while(k>=0) {
			I p=v[k];
			s=double(f[q%n]+I(q)*q-f[p%n]-p*p)/double(2*(q-p));
			if(s>z[k])break;
			k--;
		}
		if(k<0)s=-std::numeric_limits<double>::infinity();
		v[++k]=q;z[k]=s;
	}
	if(k<0){std::fill(g,g+n,I(-1));return;}
	int idx=0,offset=wrap?n:0;
	for(int i=0;i<n;i++){
		int q=i+offset;
		while(idx<k&&z[idx+1]<=q)idx++;
		I d=q-v[idx];g[i]=d*d+f[v[idx]%n];
	}
}
static void floating(Workspace &a,const Mask &m,int w,int h,bool wx,bool wy){
	for(int y=0;y<h;y++){
		for(int x=0;x<w;x++)a.in[x]=m[y*w+x]?0:-1;
		float_line(a.in.data(),a.out.data()+y*w,w,wx,a.sites.data(),a.z.data());
	}
	for(int x=0;x<w;x++){
		for(int y=0;y<h;y++)a.in[y]=a.out[y*w+x];
		float_line(a.in.data(),a.line.data(),h,wy,a.sites.data(),a.z.data());
		for(int y=0;y<h;y++)a.out[y*w+x]=a.line[y];
	}
}
static V brute(const Mask&m,int w,int h,bool wx,bool wy){
	V a(w*h,-1); std::vector<std::pair<int,int>> pts;
	for(int y=0;y<h;y++)for(int x=0;x<w;x++)if(m[y*w+x])pts.emplace_back(x,y);
	for(int y=0;y<h;y++)for(int x=0;x<w;x++){
		I best=-1;
		for(auto p:pts){I dx=abs(x-p.first),dy=abs(y-p.second);if(wx)dx=std::min(dx,I(w)-dx);if(wy)dy=std::min(dy,I(h)-dy);
			I z=dx*dx+dy*dy;if(best<0||z<best)best=z;}
		a[y*w+x]=best;
	}return a;
}
static uint64_t cases=0,values=0;
static void check(const Mask&m,int w,int h){
	Workspace e(w,h), f(w,h);
	for(int mode=0;mode<4;mode++){
		exact(e,m,w,h,mode&1,mode&2); floating(f,m,w,h,mode&1,mode&2);
		auto oracle=brute(m,w,h,mode&1,mode&2);
		require(e.out==oracle,"integer vs independent brute");
		require(f.out==oracle,"float optimized vs independent brute");
		cases++;values+=m.size();
	}
}
static double timed(Workspace&a, const Mask&m,int w,int h,bool periodic,bool fp,int iterations){
	using C=std::chrono::steady_clock;
	std::vector<double> ms;
	for(int j=0;j<iterations;j++){
		auto t=C::now();
		if(fp)floating(a,m,w,h,periodic,periodic);else exact(a,m,w,h,periodic,periodic);
		ms.push_back(std::chrono::duration<double,std::milli>(C::now()-t).count());
	}
	std::sort(ms.begin(),ms.end());return ms[ms.size()/2];
}
int main(){
	require(!MathdotEDT::valid_dimensions(0,0,1),"zero side");
	require(!MathdotEDT::valid_dimensions(1,-1,1),"negative side");
	require(!MathdotEDT::valid_dimensions(INT64_MAX,INT32_MAX,INT32_MAX),"overflow dimensions");
	require(!MathdotEDT::valid_dimensions(4,3,2),"mask length mismatch");
	require(!MathdotEDT::valid_dimensions(8192LL*8192,8192,8192),"pixel cap");
	require(MathdotEDT::valid_dimensions(8192,8192,1),"side cap");
	for(int bits=0;bits<512;bits++){Mask m(9);for(int i=0;i<9;i++)m[i]=(bits>>i)&1;check(m,3,3);}
	for(auto dims: {std::pair<int,int>{1,17},{21,1},{13,19},{32,47},{67,31},{8192,1},{1,8192}}){
		int w=dims.first,h=dims.second;uint32_t seed=319121+w+131*h;
		for(int density: {0,3,50,100}) {
			Mask m(w*h);for(auto &v:m)v=(rnd(seed)%100<uint32_t(density))?255:0;
			check(m,w,h);
		}
	}
	Mask single(8); single[0]=1; Workspace e(8,1);exact(e,single,8,1,false,false);require(e.out[7]==49,"ordinary seam");exact(e,single,8,1,true,false);require(e.out[7]==1,"wrapped seam");
	std::cout<<"PASS cases="<<cases<<" values="<<values<<"\n";
	for(int side:{256,1024})for(int density:{1,15,100})for(bool wrap:{false,true}){
		Mask m(side*side);uint32_t seed=0x6512+side+density;for(auto&v:m)v=(rnd(seed)%100<uint32_t(density))?1:0;
		Workspace a(side,side),b(side,side);exact(a,m,side,side,wrap,wrap);floating(b,m,side,side,wrap,wrap);require(a.out==b.out,"bench exact/optimized");
		double em=timed(a,m,side,side,wrap,false,7),fm=timed(b,m,side,side,wrap,true,7);
		require(a.out==b.out,"timed exact/optimized");
		std::cout<<"bench "<<side<<" density "<<density<<" wrap "<<wrap<<" integer_ms "<<em<<" floating_ms "<<fm<<" ratio "<<em/fm<<"\n";
	}
}
