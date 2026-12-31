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
static Values fast_close(const Values &a, int w, int h, int64_t ax, int64_t ay, bool wx, bool wy) {
	Values out(w*h);
	transform_values(a.data(),w,h,ax,ay,wx,wy,true,out.data());
	transform_values(out.data(),w,h,ax,ay,wx,wy,false,out.data());
	return out;
}
static bool verify_closing_properties(const Values &a, int w, int h, int64_t ax, int64_t ay, bool wx, bool wy, const Values &c, const Values &cr, const Values &open_neg) {
	if(c!=cr||c!=fast_close(c,w,h,ax,ay,wx,wy)) return false;
	for(size_t j=0;j<a.size();j++) if(c[j]<a[j]||c[j]!=-open_neg[j]) return false;
	return true;
}
static bool check_case(const Values &a, int w, int h, int64_t ax, int64_t ay, bool wx, bool wy) {
	const auto e=fast(a,w,h,ax,ay,wx,wy,false),d=fast(a,w,h,ax,ay,wx,wy,true),o=fast(a,w,h,ax,ay,wx,wy,false,true),c=fast_close(a,w,h,ax,ay,wx,wy);
	const Values er=direct(a,w,h,ax,ay,wx,wy,false),dr=direct(a,w,h,ax,ay,wx,wy,true),or_=direct(er,w,h,ax,ay,wx,wy,true),cr=direct(dr,w,h,ax,ay,wx,wy,false);
	if(e!=er||d!=dr||o!=or_||o!=fast(o,w,h,ax,ay,wx,wy,false,true)) return false;
	Values neg_a(a.size());
	for(size_t j=0;j<a.size();j++) neg_a[j]=-a[j];
	const auto open_neg=fast(neg_a,w,h,ax,ay,wx,wy,false,true);
	if(!verify_closing_properties(a,w,h,ax,ay,wx,wy,c,cr,open_neg)) return false;
	for(size_t j=0;j<a.size();j++) if(o[j]>a[j]||e[j]>a[j]||d[j]<a[j]) return false;
	return true;
}
int main() {
	// Live -DNDEBUG negative mutation check on closing validator.
	{
		const Values sample={10,-5,8,12,-3,9};
		const auto dr=direct(sample,3,2,2,3,true,true,true),cr=direct(dr,3,2,2,3,true,true,false);
		const auto c=fast_close(sample,3,2,2,3,true,true);
		Values neg_s(sample.size());
		for(size_t j=0;j<sample.size();j++) neg_s[j]=-sample[j];
		const auto open_neg=fast(neg_s,3,2,2,3,true,true,false,true);
		if(!verify_closing_properties(sample,3,2,2,3,true,true,c,cr,open_neg)) return 8;
		Values bad=c; bad[1]+=1;
		if(verify_closing_properties(sample,3,2,2,3,true,true,bad,cr,open_neg)) return 9;
		bad=c; bad[1]=sample[1]-1;
		if(verify_closing_properties(sample,3,2,2,3,true,true,bad,bad,open_neg)) return 10;
	}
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
	// Exhaustive 2x2 signed fields including -1 across all four wrap modes and anisotropic curvatures.
	const int64_t samples[]={-1,0,13};
	int64_t exhaustive_cases=0,exhaustive_values=0;
	for(int code=0;code<81;code++) {
		Values a(4);
		int digits=code;
		for(int i=0;i<4;i++){a[i]=samples[digits%3];digits/=3;}
		for(int mode=0;mode<4;mode++) {
			if(!check_case(a,2,2,1,3,mode&1,mode&2)) return 5;
			if(!check_case(a,2,2,MAX_CURVATURE,1,mode&1,mode&2)) return 6;
			exhaustive_cases+=2;
			exhaustive_values+=2*4*4;
		}
	}
	std::mt19937_64 rng(230785);
	int64_t values=0;
	for(int mode=0;mode<4;mode++) for(int i=0;i<600;i++) {
		const int w=1+rng()%13,h=1+rng()%11;
		const int64_t ax=i%2?1+rng()%MAX_CURVATURE:1+rng()%50;
		const int64_t ay=i%2?1+rng()%MAX_CURVATURE:1+rng()%50;
		const bool wx=mode&1,wy=mode&2;
		Values a(w*h);
		for(auto &x:a) x=i%2?int64_t(rng()%(2*MAX_COST+1))-MAX_COST:int64_t(rng()%1001)-500;
		if(!check_case(a,w,h,ax,ay,wx,wy)) return 1;
		values += 4*w*h;
	}
	// Full-axis values force both negative and positive integer crossover computations.
	Values axis(MAX_AXIS,MAX_COST);axis[0]=-MAX_COST;
	const auto e=fast(axis,MAX_AXIS,1,MAX_CURVATURE,1,true,false,false);
	const auto c_axis=fast_close(axis,MAX_AXIS,1,MAX_CURVATURE,1,true,false);
	Values neg_axis(MAX_AXIS);
	for(int i=0;i<MAX_AXIS;i++) neg_axis[i]=-axis[i];
	const auto open_neg_axis=fast(neg_axis,MAX_AXIS,1,MAX_CURVATURE,1,true,false,false,true);
	for(int i=0;i<MAX_AXIS;i++){
		int64_t near=std::min(i,MAX_AXIS-i);
		if(e[i]!=std::min(MAX_COST,-MAX_COST+MAX_CURVATURE*near*near))return 3;
		if(c_axis[i]<axis[i]||c_axis[i]!=-open_neg_axis[i])return 7;
	}
	std::cout<<exhaustive_cases<<" exhaustive 2x2 cases / "<<exhaustive_values<<" values; 2400 random cases / "<<values<<" exact E/D/open/close oracle values; "<<MAX_AXIS<<" full-axis exact values; idempotence, extensivity and sign duality pass\n";
	for(int n:{256,512,1024,2048}) {
		Values a(n*n),o(n*n),c(n*n);for(auto &x:a)x=rng()%65536;
		const auto t=std::chrono::steady_clock::now();int64_t checksum=0;
		for(int trial=0;trial<3;trial++){
			transform_values(a.data(),n,n,3,3,true,true,false,o.data());
			transform_values(o.data(),n,n,3,3,true,true,true,o.data());
			transform_values(a.data(),n,n,3,3,true,true,true,c.data());
			transform_values(c.data(),n,n,3,3,true,true,false,c.data());
			checksum+=o[n*n/2]+c[n*n/2];
		}
		std::cout<<n<<"^2 periodic open+close mean_ms "<<std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-t).count()/3<<" checksum "<<checksum<<"\n";
	}
}
