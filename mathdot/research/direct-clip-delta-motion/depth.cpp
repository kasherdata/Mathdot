#include <array>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <iomanip>
#include <algorithm>
using M=std::array<std::array<long double,4>,4>;using MF=std::array<std::array<float,4>,4>;
using V=std::array<long double,4>;using VF=std::array<float,4>;using UV=std::array<long double,2>;using UF=std::array<float,2>;
M mm(M a,M b){M z{};for(int i=0;i<4;i++)for(int j=0;j<4;j++)for(int k=0;k<4;k++)z[i][j]+=a[i][k]*b[k][j];return z;}
V mv(M a,V b){V z{};for(int i=0;i<4;i++)for(int k=0;k<4;k++)z[i]+=a[i][k]*b[k];return z;}
VF mfv(MF a,VF b){VF z{};for(int i=0;i<4;i++)for(int k=0;k<4;k++)z[i]+=a[i][k]*b[k];return z;}
MF cast(M a){MF z{};for(int i=0;i<4;i++)for(int j=0;j<4;j++)z[i][j]=float(a[i][j]);return z;}
struct RNG{uint32_t x;long double next(){x^=x<<13;x^=x>>17;x^=x<<5;return (long double)x/4294967296.L;}};
float half(float x){return float((_Float16)x);}
struct Case{M d,R;float u,v,depth;bool provenance;};
Case make(int seed,int fam){
 RNG r{uint32_t(seed)};long double near=.1L,far=1000.L,f=1.3L+.5L*r.next(),aspect=16.L/9.L,az=-(far+near)/(far-near),bz=-2*far*near/(far-near);
 M P{{{{f/aspect,0,0,0}},{{0,f,0,0}},{{0,0,az,bz}},{{0,0,-1,0}}}};
 M I{{{{aspect/f,0,0,0}},{{0,1/f,0,0}},{{0,0,0,-1}},{{0,0,1/bz,az/bz}}}};
 long double scale=fam==0?0:fam==1?std::pow(10.L,-10.L+5*r.next()):fam==2?std::pow(10.L,-5.L+3*r.next()):fam==3?.05L+.3L*r.next():.001L;
 long double angle=scale*(2*r.next()-1),s=std::sin(angle),cm=-2*std::pow(std::sin(angle/2),2);
 M D{};D[0][0]=cm;D[0][2]=s;D[2][0]=-s;D[2][2]=cm;
 D[0][3]=scale*(2*r.next()-1);D[1][3]=scale*(2*r.next()-1);D[2][3]=scale*(2*r.next()-1);
 if(fam==4)D[2][3]=4; // deliberate near-plane crossing / large transform
 M d=mm(mm(P,D),I),R=d;for(int j=0;j<4;j++)R[j][j]+=1;
 return{d,R,float(r.next()),float(r.next()),float(r.next()),fam!=5};
}
struct S{long double sq=0,halfSq=0,max=0,halfMax=0;long long n=0,better=0,worse=0;};
long double err(UF a,UV b,bool h){long double x=h?half(a[0]):a[0],y=h?half(a[1]):a[1];return std::hypot((x-b[0])*3840,(y-b[1])*2160);}
void acc(S& s,UF a,UV b,UF base){auto e=err(a,b,false),h=err(a,b,true),bh=err(base,b,true);s.sq+=e*e;s.max=std::max(s.max,e);s.halfSq+=h*h;s.halfMax=std::max(s.halfMax,h);s.better+=h<bh;s.worse+=h>bh;s.n++;}
void show(S s){std::cout<<"{\"n\":"<<s.n<<",\"rmse_px\":"<<std::sqrt(s.sq/s.n)<<",\"half_rmse_px\":"<<std::sqrt(s.halfSq/s.n)<<",\"max_px\":"<<s.max<<",\"half_max_px\":"<<s.halfMax<<",\"better\":"<<s.better<<",\"worse\":"<<s.worse<<"}";}
int main(){std::cout<<std::setprecision(12)<<"{\"rows\":[";
 for(int fam=0;fam<6;fam++){
  int refused=0,baselineInvalid=0;std::array<S,4> st{};
  for(int i=1;i<=24000;i++){
   auto c=make(i*2239+fam*17,fam);auto R=cast(c.R),D=cast(c.d),Dr=R;
   for(int k=0;k<4;k++)Dr[k][k]-=1.f;
   VF q{2*c.u-1,2*c.v-1,2*c.depth-1,1};
   V qref{2*(long double)c.u-1,2*(long double)c.v-1,2*(long double)c.depth-1,1};
   auto dd=mv(c.d,qref);UV ref{.5L*(dd[0]-qref[0]*dd[3])/(1+dd[3]),.5L*(dd[1]-qref[1]*dd[3])/(1+dd[3])};
   auto prev=mfv(R,q),delta=mfv(D,q),dr=mfv(Dr,q);
   UF base{.5f+.5f*prev[0]/prev[3]-c.u,.5f+.5f*prev[1]/prev[3]-c.v};
   UF roundedDelta{.5f*std::fma(-q[0],dr[3],dr[0])/(1+dr[3]),.5f*std::fma(-q[1],dr[3],dr[1])/(1+dr[3])};
   M Rd{};for(int k=0;k<4;k++)for(int j=0;j<4;j++)Rd[k][j]=R[k][j];auto pr=mv(Rd,qref);
   UF strong{float(.5L+.5L*pr[0]/pr[3]-c.u),float(.5L+.5L*pr[1]/pr[3]-c.v)};
   float mx=0;for(int k=0;k<4;k++)for(int j=0;j<4;j++)mx=std::max(mx,std::abs(D[k][j]));
   bool ok=c.provenance&&mx<=.25f&&1+delta[3]>.05f&&std::isfinite(delta[0])&&std::isfinite(delta[1])&&std::abs(delta[3])<=.25f;
   UF candidate=ok?UF{.5f*std::fma(-q[0],delta[3],delta[0])/(1+delta[3]),.5f*std::fma(-q[1],delta[3],delta[1])/(1+delta[3])}:base;
   if(!ok){refused++;continue;}if(!std::isfinite(base[0])||!std::isfinite(base[1])||!std::isfinite(candidate[0])||!std::isfinite(candidate[1])){baselineInvalid++;continue;}
   acc(st[0],base,ref,base);acc(st[1],strong,ref,base);acc(st[2],roundedDelta,ref,base);acc(st[3],candidate,ref,base);
  }
  if(fam){std::cout<<",";}std::cout<<"{\"family\":"<<fam<<",\"refused\":"<<refused<<",\"invalid\":"<<baselineInvalid;
  if(st[0].n){std::cout<<",\"ordinary\":";show(st[0]);std::cout<<",\"strong_rounded\":";show(st[1]);std::cout<<",\"rounded_delta\":";show(st[2]);std::cout<<",\"direct_delta\":";show(st[3]);}std::cout<<"}";
 }std::cout<<"]}\n";
}
