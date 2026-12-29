#include <algorithm>
#include <array>
#include <cassert>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <iostream>
#include <vector>
#include <limits>
#include "ProcessDxtc.hpp"
#define BCDEC_IMPLEMENTATION
#include "bcdec.h"
using Block=std::array<uint8_t,16>;using P=std::array<int,8>;
struct Score {int64_t s=INT64_MAX;int m=INT32_MAX;int a=0,b=0;};
struct Result {Score q;uint64_t nodes=0,leaves=0;};
P pal(int a,int b){P p={35*a,35*b};if(a>b){for(int k=1;k<7;k++)p[k+1]=5*((7-k)*a+k*b);}else{for(int k=1;k<5;k++)p[k+1]=7*((5-k)*a+k*b);p[6]=0;p[7]=8925;}return p;}
bool better(Score a,Score b){return a.s<b.s||(a.s==b.s&&a.m<b.m);}
std::vector<std::pair<int,int>> hist(Block v){std::array<int,256> h={};for(int x:v)h[x]++;std::vector<std::pair<int,int>> out;for(int i=0;i<256;i++)if(h[i])out.push_back({35*i,h[i]});return out;}
using Hist=std::vector<std::pair<int,int>>;
Score score(const Hist& h,int a,int b){auto p=pal(a,b);Score z{0,0,a,b};for(auto [x,w]:h){int d=100000;for(int y:p)d=std::min(d,std::abs(x-y));z.s+=int64_t(d)*d*w;z.m=std::max(z.m,d);}return z;}
Score local(const Hist& h,int lo,int hi){Score best;for(int mode=0;mode<2;mode++)for(int u=std::max(0,hi-8);u<=std::min(255,hi+8);u++)for(int v=std::max(0,lo-8);v<=std::min(255,lo+8);v++){int a=mode?v:u,b=mode?u:v;if(mode?a>b:a<=b)continue;auto z=score(h,a,b);if(better(z,best))best=z;}return best;}
struct Node{int a,b,c,d,mode;int64_t lb;};
P boundpal(int a,int b,int mode){P p={35*a,35*b};if(mode==0){for(int k=1;k<7;k++)p[k+1]=5*((7-k)*a+k*b);}else{for(int k=1;k<5;k++)p[k+1]=7*((5-k)*a+k*b);p[6]=0;p[7]=8925;}return p;}
int64_t lower(const Hist& h,Node n){auto p=boundpal(n.a,n.c,n.mode),q=boundpal(n.b,n.d,n.mode);int64_t s=0;for(auto [x,w]:h){int d=100000;for(int k=0;k<8;k++)d=std::min(d,x<p[k]?p[k]-x:x>q[k]?x-q[k]:0);s+=int64_t(d)*d*w;}return s;}
Result exact(const Hist& h,Score seed){Result r{seed};if(seed.s==0)return r;std::vector<Node> stack{{0,255,0,255,0,0},{0,255,0,255,1,0}};while(!stack.empty()){Node n=stack.back();stack.pop_back();r.nodes++;if((n.mode?n.a>n.d:n.b<=n.c)||n.lb>r.q.s)continue;if(n.a==n.b&&n.c==n.d){r.leaves++;auto z=score(h,n.a,n.c);if(better(z,r.q))r.q=z;if(r.q.s==0)return r;continue;}Node p=n,q=n;if(n.b-n.a>=n.d-n.c){p.b=(n.a+n.b)/2;q.a=p.b+1;}else{p.d=(n.c+n.d)/2;q.c=p.d+1;}p.lb=lower(h,p);q.lb=lower(h,q);if(p.lb<q.lb){stack.push_back(q);stack.push_back(p);}else{stack.push_back(p);stack.push_back(q);}}return r;}
uint64_t pack(Block v,Score s){auto p=pal(s.a,s.b);uint64_t q=s.a|(uint64_t(s.b)<<8);for(int i=0;i<16;i++){int k=0;for(int j=1;j<8;j++)if(std::abs(35*v[i]-p[j])<std::abs(35*v[i]-p[k]))k=j;q|=uint64_t(k)<<(16+3*i);}return q;}
uint64_t native(Block v){std::array<uint32_t,16> p;for(int i=0;i<16;i++)p[i]=v[i]|0xff000000u;uint64_t q;CompressBc4(p.data(),&q,1,4);return q;}
std::pair<Score,Score> decoded(Block v,uint64_t q){Block out;bcdec_bc4(&q,out.data(),4);auto p=pal(q&255,(q>>8)&255);Score ir{0,0},ar{0,0};for(int i=0;i<16;i++){int k=(q>>(16+3*i))&7,d=std::abs(35*v[i]-p[k]),e=std::abs(int(v[i])-out[i]);ir.s+=int64_t(d)*d;ir.m=std::max(ir.m,d);ar.s+=e*e;ar.m=std::max(ar.m,e);if(out[i]!=p[k]/35){std::cerr<<"DECODE MISMATCH\n";std::abort();}}return {ir,ar};}
uint32_t rng=0x71dd3acd;double rand01(){rng^=rng<<13;rng^=rng>>17;rng^=rng<<5;return rng/4294967296.;}
std::vector<Block> inputs(){std::vector<Block> v;for(int family=0;family<8;family++)for(int k=0;k<48;k++){Block a;double phase=rand01()*6.28,base=40+rand01()*170;for(int i=0;i<16;i++){double x=i%4,y=i/4,n=rand01(),p=0;switch(family){case 0:p=base+18*sin(.8*x+phase)*cos(.6*y+phase)+8*(n-.5);break;case 1:p=base+8*(n-.5);break;case 2:p=base+80*sin(1.3*x+.5*y+phase)+10*(n-.5);break;case 3:p=(x+y*.62+phase/3>2.5?255:0);break;case 4:p=255*std::clamp((x-.5*y+phase-2.2)*.8,0.,1.);break;case 5:p=n<.15?255:std::max(0.,base*.2+8*(n-.5));break;case 6:p=base;break;case 7:p=n*255;break;}a[i]=std::clamp<int>(std::lround(p),0,255);}v.push_back(a);}return v;}
void arr(Block v){std::cout<<"[";for(int i=0;i<16;i++){if(i)std::cout<<",";std::cout<<int(v[i]);}std::cout<<"]";}
void bytes(uint64_t q){std::cout<<"[";for(int i=0;i<8;i++){if(i)std::cout<<",";std::cout<<((q>>(8*i))&255);}std::cout<<"]";}
#include "mathdot_bc4_quality_kernel.h"
namespace K=MathdotBC4QualityKernel;
int main(){
	auto blocks=inputs();uint64_t tested=0,fail=0,strict_local=0,strict_exact=0,capped=0,zero=0,exact_better=0,oracle_checks=0,tot_nodes=0;std::array<int64_t,3> ideal{},actual{};std::array<int64_t,3> maxerr{};
	for(size_t i=0;i<blocks.size();++i){ auto v=blocks[i];auto n=native(v);auto nb=K::from_u64(n);auto ml=K::choose(v,nb,K::Mode::LOCAL);auto me=K::choose(v,nb,K::Mode::EXACT);auto mc=K::choose(v,nb,K::Mode::EXACT,0);auto nm=K::metrics(v,nb);
		auto h=K::histogram(v);auto s=K::local(h,*std::min_element(v.begin(),v.end()),*std::max_element(v.begin(),v.end()));auto x=K::exact(h,s,K::MAX_NODES);
		auto hs=hist(v);auto ss=local(hs,*std::min_element(v.begin(),v.end()),*std::max_element(v.begin(),v.end()));auto xr=exact(hs,ss);
		if(!x.complete||x.endpoint.sse!=xr.q.s||x.endpoint.maximum!=xr.q.m)fail++;
		// Independent exhaustive held-out subset against the completed endpoint search.
		if(i%17==0){Score b;for(int u=0;u<256;u++)for(int w=0;w<256;w++){auto q=score(hs,u,w);if(better(q,b))b=q;}oracle_checks++;if(x.endpoint.sse!=b.s||x.endpoint.maximum!=b.m)fail++;}
		if(!K::no_worse(ml.metrics,nm)||!K::no_worse(me.metrics,ml.metrics))fail++;
		if(ml.status==K::Status::LOCAL){strict_local++;if(!K::improves(ml.metrics,nm))fail++;}else if(ml.bytes!=nb)fail++;
		if(me.status==K::Status::EXACT){strict_exact++;if(!K::improves(me.metrics,ml.metrics))fail++;}else if(me.bytes!=ml.bytes)fail++;
		if(mc.cap_reached){capped++;if(mc.bytes!=ml.bytes)fail++;}
		if(nm.ideal.sse==0&&nm.floor.sse==0){zero++;if(me.bytes!=nb||ml.bytes!=nb||me.nodes||mc.cap_reached)fail++;}
		for(int k=0;k<3;k++){K::Bytes bytes=k==0?nb:k==1?ml.bytes:me.bytes;auto mm=K::metrics(v,bytes);auto [ri,ra]=decoded(v,K::to_u64(bytes));if(mm.ideal.sse!=ri.s||mm.ideal.maximum!=ri.m||mm.floor.sse!=ra.s||mm.floor.maximum!=ra.m)fail++;ideal[k]+=ri.s;actual[k]+=ra.s;maxerr[k]=std::max<int64_t>(maxerr[k],ra.m);}
		tot_nodes+=me.nodes;tested++;
	}
	std::cout<<"{\"blocks\":"<<tested<<",\"failures\":"<<fail<<",\"local_selected\":"<<strict_local<<",\"exact_beyond_local_selected\":"<<strict_exact<<",\"forced_cap\":"<<capped<<",\"zero_noop\":"<<zero<<",\"oracle_checks\":"<<oracle_checks<<",\"nodes\":"<<tot_nodes<<",\"ideal_sse\":["<<ideal[0]<<","<<ideal[1]<<","<<ideal[2]<<"],\"actual_sse\":["<<actual[0]<<","<<actual[1]<<","<<actual[2]<<"],\"actual_max\":["<<maxerr[0]<<","<<maxerr[1]<<","<<maxerr[2]<<"]}\n";return fail?1:0;
}
