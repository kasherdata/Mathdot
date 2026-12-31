#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <vector>
#include <cstring>
#include <chrono>
#include "ProcessDxtc.hpp"
#include "mathdot_bc4_quality_kernel.h"
#define BCDEC_IMPLEMENTATION
#include "bcdec.h"
namespace K=MathdotBC4QualityKernel;
using B=std::array<uint8_t,16>;
using Q=std::array<uint8_t,16>;
struct V {double x,y,z;};
V normal(double x,double y){x=x/127.5-1;y=y/127.5-1;double z=std::sqrt(std::max(0.,1-x*x-y*y));double t=std::sqrt(x*x+y*y+z*z);return {x/t,y/t,z/t};}
double err(V a,V b){return (a.x-b.x)*(a.x-b.x)+(a.y-b.y)*(a.y-b.y)+(a.z-b.z)*(a.z-b.z);}
uint32_t rng=0x918d4ca7;
double rnd(){rng^=rng<<13;rng^=rng>>17;rng^=rng<<5;return rng/4294967296.;}
struct Input {B x,y;int f;};
std::vector<Input> inputs(){std::vector<Input> v;for(int f=0;f<8;f++){double p=rnd()*6.2831853,q=rnd()*6.2831853;for(int j=0;j<48;j++){Input a{{},{},f};for(int k=0;k<16;k++){double u=(j%8)*4+k%4,vv=(j/8)*4+k/4,noise=rnd(),theta=0,r=0;double x=6.2831853*u/32,y=6.2831853*vv/24;switch(f){case 0:r=.12+.13*std::sin(x*3+p)*std::cos(y*2+q);theta=q+x*2;break;case 1:r=.6+.25*std::sin(x*4+y*2+p);theta=q+y*2;break;case 2:r=.92+.065*std::sin(x*3+y*4+p);theta=q+x*2+y;break;case 3:r=.55;theta=q+(std::sin(x*3+y+p)>0?0:2.1);break;case 4:r=.15+.3*std::abs(std::sin(x*5+p));theta=q+3.14159265*(std::sin(x*3)>0);break;case 5:r=.05+.2*noise;theta=6.2831853*rnd();break;case 6:r=.5+.48*noise;theta=6.2831853*rnd();break;case 7:r=.97;theta=p;break;}a.x[k]=std::clamp<int>(std::lround(127.5*(1+r*std::cos(theta))),0,255);a.y[k]=std::clamp<int>(std::lround(127.5*(1+r*std::sin(theta))),0,255);}v.push_back(a);}}return v;}
Q native(Input a){std::array<uint32_t,16> p;for(int i=0;i<16;i++)p[i]=a.x[i]|(uint32_t(a.y[i])<<8)|0xff000000u;std::array<uint64_t,2> words{};CompressBc5(p.data(),words.data(),1,4);Q q;std::memcpy(q.data(),words.data(),q.size());return q;}
K::Bytes half(Q a,int ch){K::Bytes b;std::copy_n(a.begin()+8*ch,8,b.begin());return b;}
Q join(K::Bytes a,K::Bytes b){Q q;std::copy(a.begin(),a.end(),q.begin());std::copy(b.begin(),b.end(),q.begin()+8);return q;}
struct Metrics {double se[2]={0,0},mx[2]={0,0};};
int idx(const Q &q,int ch,int i){uint64_t b=0;for(int k=0;k<8;k++)b|=uint64_t(q[ch*8+k])<<(k*8);return (b>>(16+3*i))&7;}
void addidx(Q &q,int ch,int i,int n){int bit=16+3*i;for(int k=0;k<3;k++)if(n&(1<<k))q[8*ch+(bit+k)/8]|=1<<((bit+k)%8);}
Metrics metric(Input a,Q q){auto px=K::palette(q[0],q[1],q[0]<=q[1]);auto py=K::palette(q[8],q[9],q[8]<=q[9]);Metrics m;for(int i=0;i<16;i++){V ref=normal(a.x[i],a.y[i]);int x=px[idx(q,0,i)],y=py[idx(q,1,i)];double d[2]={err(ref,normal(x/35.,y/35.)),err(ref,normal(x/35,y/35))};for(int k=0;k<2;k++){m.se[k]+=d[k];m.mx[k]=std::max(m.mx[k],d[k]);}}return m;}
bool good(Metrics a,Metrics b){return a.se[0]<=b.se[0]&&a.se[1]<=b.se[1]&&a.mx[0]<=b.mx[0]&&a.mx[1]<=b.mx[1];}
double obj(Metrics a){return a.se[0]+a.se[1];}
Q joint(Input a,Q ep,int mode){Q q{};q[0]=ep[0];q[1]=ep[1];q[8]=ep[8];q[9]=ep[9];auto px=K::palette(q[0],q[1],q[0]<=q[1]);auto py=K::palette(q[8],q[9],q[8]<=q[9]);V ideal[64],floor[64];for(int x=0;x<8;x++)for(int y=0;y<8;y++){ideal[8*x+y]=normal(px[x]/35.,py[y]/35.);floor[8*x+y]=normal(px[x]/35,py[y]/35);}for(int i=0;i<16;i++){V r=normal(a.x[i],a.y[i]);int best=0;double s=1e30;for(int k=0;k<64;k++){double d0=err(r,ideal[k]),d1=err(r,floor[k]);double z=mode==0?d0:(mode==1?d1:d0+d1);if(z<s){s=z;best=k;}}addidx(q,0,i,best/8);addidx(q,1,i,best%8);}return q;}
K::Bytes local(K::Block x){auto h=K::histogram(x);auto q=K::local(h,*std::min_element(x.begin(),x.end()),*std::max_element(x.begin(),x.end()));return K::pack(x,q);}
template<size_t N>void arr(std::array<uint8_t,N>a){std::cout<<"[";for(int i=0;i<N;i++){if(i)std::cout<<",";std::cout<<int(a[i]);}std::cout<<"]";}
int main(){auto vv=inputs();std::cout<<"{\"rows\":[";int n=0;double dt[3]={};for(auto a:vv){auto st=std::chrono::steady_clock::now();Q raw=native(a);auto t0=std::chrono::steady_clock::now();Q independent=join(local(a.x),local(a.y));auto t1=std::chrono::steady_clock::now();auto rawm=metric(a,raw);Q best=raw;auto bm=rawm;Q jointbest=raw;auto jm=rawm;int visits=0;for(int z=0;z<2;z++){Q seed=z?independent:raw;for(int k=-1;k<3;k++){Q q=k<0?seed:joint(a,seed,k);auto m=metric(a,q);visits++;if(obj(m)<obj(jm)){jointbest=q;jm=m;}if(good(m,rawm)&&obj(m)<obj(bm)){best=q;bm=m;}}}Q seed=best;for(int axis: {0,1,8,9})for(int d:{-2,-1,1,2}){Q ep=seed;ep[axis]=std::clamp<int>(int(ep[axis])+d,0,255);auto q=joint(a,ep,2);auto m=metric(a,q);visits++;if(obj(m)<obj(jm)){jointbest=q;jm=m;}if(good(m,rawm)&&obj(m)<obj(bm)){best=q;bm=m;}}auto t2=std::chrono::steady_clock::now();dt[0]+=std::chrono::duration<double,std::micro>(t0-st).count();dt[1]+=std::chrono::duration<double,std::micro>(t1-t0).count();dt[2]+=std::chrono::duration<double,std::micro>(t2-t1).count();if(n++)std::cout<<",";std::cout<<"{\"family\":"<<a.f<<",\"x\":";arr(a.x);std::cout<<",\"y\":";arr(a.y);std::cout<<",\"native\":";arr(raw);std::cout<<",\"scalar\":";arr(independent);std::cout<<",\"joint\":";arr(jointbest);std::cout<<",\"strict\":";arr(best);std::cout<<",\"visits\":"<<visits<<"}";}std::cout<<"],\"us_per_block\":["<<dt[0]/n<<","<<dt[1]/n<<","<<dt[2]/n<<"]}\n";}
