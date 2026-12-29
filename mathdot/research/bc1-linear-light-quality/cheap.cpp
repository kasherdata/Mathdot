#include <array>
#include <vector>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <chrono>
#include "ProcessDxtc.hpp"
#define BCDEC_IMPLEMENTATION
#include "bcdec.h"
using C=std::array<int,3>;using Block=std::array<C,16>;
struct Metrics{double enc=0,lin=0,emax=0,lmax=0;};
struct Choice{uint64_t code=0;Metrics m;};
double L[256],LD[256][256];int ED[256][256];
void setup(){for(int i=0;i<256;i++){double x=i/255.;L[i]=x<=.04045?x/12.92:std::pow((x+.055)/1.055,2.4);}for(int i=0;i<256;i++)for(int j=0;j<256;j++){LD[i][j]=(L[i]-L[j])*(L[i]-L[j]);ED[i][j]=(i-j)*(i-j);}}
void errors(C a,C b,double &e,double&l){e=l=0;for(int k=0;k<3;k++){e+=ED[a[k]][b[k]];l+=LD[a[k]][b[k]];}}
void add(Metrics&m,double e,double l){m.enc+=e;m.lin+=l;m.emax=std::max(m.emax,e);m.lmax=std::max(m.lmax,l);}
Metrics decoded(Block t,uint64_t code,bool&opaque){std::array<uint8_t,64> b;bcdec_bc1(&code,b.data(),16);Metrics m;opaque=true;for(int i=0;i<16;i++){double e,l;errors(t[i],{b[i*4],b[i*4+1],b[i*4+2]},e,l);add(m,e,l);opaque&=b[i*4+3]==255;}return m;}
std::array<C,4> palette(uint16_t a,uint16_t b){uint64_t q=uint64_t(a)|(uint64_t(b)<<16)|(uint64_t(0xe4)<<32);std::array<uint8_t,64> out;bcdec_bc1(&q,out.data(),16);std::array<C,4> p;for(int i=0;i<4;i++)p[i]={out[4*i],out[4*i+1],out[4*i+2]};return p;}
Choice evaluate(const Block&t,uint16_t a,uint16_t b,bool linear){auto p=palette(a,b);Choice c;c.code=uint64_t(a)|(uint64_t(b)<<16);int count=a>b?4:3;for(int i=0;i<16;i++){double be=1e100,bl=1e100;int best=0;for(int k=0;k<count;k++){double e,l;errors(t[i],p[k],e,l);if(linear?l<bl||(l==bl&&e<be):e<be||(e==be&&l<bl)){best=k;be=e;bl=l;}}add(c.m,be,bl);c.code|=uint64_t(best)<<(32+2*i);}return c;}
uint64_t native(const Block&t){std::array<uint32_t,16> p;for(int i=0;i<16;i++)p[i]=0xff000000u|uint32_t(t[i][0])|(uint32_t(t[i][1])<<8)|(uint32_t(t[i][2])<<16);uint64_t q;CompressBc1(p.data(),&q,1,4);return q;}
uint16_t q565(C a){return uint16_t((int(std::lround(a[0]*31./255))<<11)|(int(std::lround(a[1]*63./255))<<5)|int(std::lround(a[2]*31./255)));}
std::vector<uint16_t> neighbors(uint16_t x){int a=x>>11,b=(x>>5)&63,c=x&31;std::vector<uint16_t> v;for(int i=std::max(0,a-1);i<=std::min(31,a+1);i++)for(int j=std::max(0,b-1);j<=std::min(63,b+1);j++)for(int k=std::max(0,c-1);k<=std::min(31,c+1);k++)v.push_back((i<<11)|(j<<5)|k);return v;}
std::pair<uint16_t,uint16_t> principal(const Block&t,bool linear){double mean[3]{},cov[3][3]{};for(auto c:t)for(int k=0;k<3;k++)mean[k]+=(linear?L[c[k]]:double(c[k]))/16;for(auto c:t){double v[3];for(int k=0;k<3;k++)v[k]=(linear?L[c[k]]:double(c[k]))-mean[k];for(int i=0;i<3;i++)for(int j=0;j<3;j++)cov[i][j]+=v[i]*v[j];}double v[3]={1.,.7,.3};for(int k=0;k<12;k++){double p[3]{};for(int i=0;i<3;i++)for(int j=0;j<3;j++)p[i]+=cov[i][j]*v[j];double n=std::sqrt(p[0]*p[0]+p[1]*p[1]+p[2]*p[2]);if(n<1e-15)break;for(int i=0;i<3;i++)v[i]=p[i]/n;}double mn=1e100,mx=-1e100;C lo{},hi{};for(auto c:t){double p=0;for(int k=0;k<3;k++)p+=(linear?L[c[k]]:double(c[k]))*v[k];if(p<mn){mn=p;lo=c;}if(p>mx){mx=p;hi=c;}}return {q565(lo),q565(hi)};}
bool better(const Metrics&a,const Metrics&b,bool linear){return linear?(a.lin<b.lin||(a.lin==b.lin&&a.enc<b.enc)):(a.enc<b.enc||(a.enc==b.enc&&a.lin<b.lin));}
bool safe(const Metrics&a,const Metrics&b){return a.enc<=b.enc&&a.emax<=b.emax&&a.lin<=b.lin&&a.lmax<=b.lmax;}
uint32_t state=0x81af319d;int rnd(int a,int b){state^=state<<13;state^=state>>17;state^=state<<5;return a+state%uint32_t(b-a+1);}int clamp(int a){return std::max(0,std::min(255,a));}
std::vector<Block> inputs(){std::vector<Block> v;for(int f=0;f<8;f++)for(int k=0;k<32;k++){Block t;for(int i=0;i<16;i++){int n=rnd(-8,8);C c{};switch(f){case 0:c={20+i*3+n,15+i*2+n,10+i+n};break;case 1:c={170+i*5+n,140+i*4+n,130+i*3+n};break;case 2:c={110+i*4+n,60+i*4+n,45+i*3+n};break;case 3:c={i<8?20+n:220+n,i<8?70+n:180+n,i<8?30+n:90+n};break;case 4:c={200-i*7+n,30+i*8+n,220-i*3+n};break;case 5:c={rnd(0,255),rnd(0,255),rnd(0,255)};break;case 6:c={121+n,97+n,64+n};break;case 7:c={100,120,140};break;}for(auto &x:c)x=clamp(x);t[i]=c;}v.push_back(t);}return v;}
void printm(Metrics m){std::cout<<"["<<m.enc<<","<<m.lin<<","<<m.emax<<","<<m.lmax<<"]";}
void printb(uint64_t q){std::cout<<"[";for(int i=0;i<8;i++){if(i)std::cout<<",";std::cout<<((q>>(8*i))&255);}std::cout<<"]";}
int main(){setup();auto all=inputs();std::cout.precision(17);std::cout<<"{\"rows\":[";int bad=0,opaque_bad=0;uint64_t visits=0;
for(size_t i=0;i<all.size();i++){auto t=all[i];uint64_t n=native(t);bool opaque;Metrics nm=decoded(t,n,opaque);if(!opaque)opaque_bad++;
Choice enc{n,nm},lin{n,nm},strict{n,nm},author{n,nm};auto p=principal(t,false),q=principal(t,true);
std::vector<std::pair<uint16_t,uint16_t>> seeds{{uint16_t(n),uint16_t(n>>16)},p,q};
auto visit=[&](uint16_t x,uint16_t y){for(int order=0;order<2;order++){uint16_t p=order?y:x,q=order?x:y;for(int mode=0;mode<2;mode++){visits++;Choice c=evaluate(t,p,q,mode!=0);if(better(c.m,enc.m,false))enc=c;if(better(c.m,lin.m,true))lin=c;if(safe(c.m,nm)&&c.m.lin<strict.m.lin)strict=c;if(c.m.enc<=nm.enc*1.05&&c.m.emax<=nm.emax&&c.m.lmax<=nm.lmax&&c.m.lin<author.m.lin)author=c;}}};
auto search=[&](std::pair<uint16_t,uint16_t> s){visit(s.first,s.second);for(uint16_t x:neighbors(s.first))visit(x,s.second);for(uint16_t y:neighbors(s.second))visit(s.first,y);};
for(auto s:seeds)search(s);for(int round=0;round<2;round++){auto a=enc.code,b=lin.code;search({uint16_t(a),uint16_t(a>>16)});search({uint16_t(b),uint16_t(b>>16)});}
for(auto v:{enc,lin,strict,author}){bool o;auto m=decoded(t,v.code,o);if(!o||std::abs(m.enc-v.m.enc)>1e-8||std::abs(m.lin-v.m.lin)>1e-12)bad++;}
if(i)std::cout<<",";std::cout<<"{\"family\":"<<i/32<<",\"input\":[";for(int j=0;j<16;j++){if(j)std::cout<<",";auto c=t[j];std::cout<<"["<<c[0]<<","<<c[1]<<","<<c[2]<<"]";}std::cout<<"],\"native\":";printb(n);std::cout<<",\"encoded\":";printb(enc.code);std::cout<<",\"linear\":";printb(lin.code);std::cout<<",\"strict\":";printb(strict.code);std::cout<<",\"author\":";printb(author.code);std::cout<<",\"metrics\":[";printm(nm);std::cout<<",";printm(enc.m);std::cout<<",";printm(lin.m);std::cout<<",";printm(strict.m);std::cout<<",";printm(author.m);std::cout<<"]}";
}std::cout<<"],\"failures\":"<<bad<<",\"opaque_bad\":"<<opaque_bad<<",\"visits\":"<<visits<<"}\n";return bad||opaque_bad;}

