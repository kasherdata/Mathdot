#include "../../../modules/mathdot/mathdot_periodic_edt.h"
#include <cassert>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <random>

using namespace MathdotPeriodicEDT;
static std::vector<int64_t> brute(const std::vector<uint8_t> &mask,int w,int h,bool wx,bool wy){
	std::vector<std::pair<int,int>> sites;
	for(int i=0;i<w*h;++i)if(mask[i])sites.push_back({i%w,i/w});
	std::vector<int64_t> out(w*h,EMPTY);
	for(int y=0;y<h;++y)for(int x=0;x<w;++x){
		int64_t d=EMPTY;
		for(auto p:sites){int dx=std::abs(x-p.first),dy=std::abs(y-p.second);if(wx)dx=std::min(dx,w-dx);if(wy)dy=std::min(dy,h-dy);
		int64_t q=int64_t(dx)*dx+int64_t(dy)*dy;d=d==EMPTY?q:std::min(d,q);}
		out[y*w+x]=d;
	}
	return out;
}
int main(){
	std::mt19937 rng(0x91753);
	int64_t cases=0,values=0;
	auto test=[&](const std::vector<uint8_t>&mask,int w,int h){
		for(int mode=0;mode<4;++mode){
			std::vector<int64_t> out(w*h);
			transform(mask.data(),w,h,mode&1,mode&2,out.data());
			assert(out==brute(mask,w,h,mode&1,mode&2));++cases;values+=w*h;
		}
	};
	for(int bits=0;bits<512;++bits){std::vector<uint8_t>mask(9);for(int i=0;i<9;++i)if(bits&(1<<i))mask[i]=1+rng()%255;test(mask,3,3);}
	for(int t=0;t<350;++t){
		int w=1+rng()%41,h=1+rng()%39;
		if(t%11==0)w=1;
		if(t%13==0)h=1;
		std::vector<uint8_t>mask(w*h);
		int density=rng()%101;
		for(auto &v:mask)v=(rng()%100<density)?1+rng()%255:0;
		test(mask,w,h);
	}
	// Very long thin dimensions and sparse points; all outputs compared analytically.
	for(auto shape:{std::pair<int,int>{8192,1},{1,8192},{8192,17},{19,8192}}){
		int w=shape.first,h=shape.second;std::vector<uint8_t>mask(w*h);
		for(int i=0;i<13;++i)mask[rng()%mask.size()]=255;
		test(mask,w,h);
	}
	assert(valid_dimensions(8192,512,4194304)); assert(!valid_dimensions(INT64_MAX,INT64_MAX,1));
	assert(!valid_dimensions(8192,513,4202496)); assert(!valid_dimensions(4,4,15));
	printf("Exact independent oracle: %lld cases, %lld values, zero mismatches\n",(long long)cases,(long long)values);
	const int w=128,h=128;std::vector<uint8_t>mask(w*h);for(auto &v:mask)v=rng()%100<15;
	std::vector<int64_t>out(w*h);
	auto t=std::chrono::steady_clock::now();
	for(int i=0;i<10;++i)transform(mask.data(),w,h,true,true,out.data());
	auto mid=std::chrono::steady_clock::now();auto expected=brute(mask,w,h,true,true);auto end=std::chrono::steady_clock::now();
	assert(expected==out);
	printf("128x128 periodic native O2 mean %.3f ms; brute direct %.3f ms\n",std::chrono::duration<double,std::milli>(mid-t).count()/10,std::chrono::duration<double,std::milli>(end-mid).count());
	for(auto shape:{std::pair<int,int>{256,256},{512,512},{1024,1024},{2048,2048},{8192,512}}){
		int x=shape.first,y=shape.second;std::vector<uint8_t>m(x*y);std::vector<int64_t>o(x*y);
		for(auto &v:m)v=rng()%100<15;
		t=std::chrono::steady_clock::now();transform(m.data(),x,y,true,true,o.data());end=std::chrono::steady_clock::now();
		for(size_t i=0;i<o.size();++i)if(m[i])assert(o[i]==0);
		printf("%dx%d periodic O2 %.3f ms\n",x,y,std::chrono::duration<double,std::milli>(end-t).count());
	}
}
