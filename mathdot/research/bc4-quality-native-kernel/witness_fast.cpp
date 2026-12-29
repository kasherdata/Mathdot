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
volatile uint64_t sink=0;
int main(){auto v=inputs();std::vector<Hist> hs;std::vector<Score> seed;for(auto b:v){hs.push_back(hist(b));seed.push_back(local(hs.back(),*std::min_element(b.begin(),b.end()),*std::max_element(b.begin(),b.end())));}
std::cout<<"{\"rows\":[";for(size_t i=0;i<v.size();i++){if(i)std::cout<<",";auto b=v[i];auto q=exact(hs[i],seed[i]);auto n=native(b),l=pack(b,seed[i]),g=pack(b,q.q);auto [ni,na]=decoded(b,n);auto [li,la]=decoded(b,l);auto [gi,ga]=decoded(b,g);if(gi.s!=q.q.s||gi.m!=q.q.m)std::abort();std::cout<<"{\"family\":"<<i/48<<",\"input\":";arr(b);std::cout<<",\"native\":";bytes(n);std::cout<<",\"local\":";bytes(l);std::cout<<",\"exact\":";bytes(g);std::cout<<",\"scores\":["<<ni.s<<","<<ni.m<<","<<na.s<<","<<na.m<<","<<li.s<<","<<li.m<<","<<la.s<<","<<la.m<<","<<gi.s<<","<<gi.m<<","<<ga.s<<","<<ga.m<<"],\"nodes\":"<<q.nodes<<",\"leaves\":"<<q.leaves<<"}";}
std::cout<<"],\"timings_us_per_block\":[";for(int rep=0;rep<5;rep++){if(rep)std::cout<<",";std::array<double,3> t;for(int off=0;off<3;off++){int mode=(off+rep)%3;int loops=mode==0?256:mode==1?4:1;uint64_t sum=0;auto st=std::chrono::steady_clock::now();for(int r=0;r<loops;r++)for(size_t i=0;i<v.size();i++){auto b=v[i];if(mode==0)sum+=native(b);else{auto h=hist(b);auto s=local(h,*std::min_element(b.begin(),b.end()),*std::max_element(b.begin(),b.end()));sum+=pack(b,mode==1?s:exact(h,s).q);}}auto en=std::chrono::steady_clock::now();sink=sum;t[mode]=std::chrono::duration<double,std::micro>(en-st).count()/(v.size()*loops);}std::cout<<"["<<t[0]<<","<<t[1]<<","<<t[2]<<"]";}std::cout<<"]}\n";}

