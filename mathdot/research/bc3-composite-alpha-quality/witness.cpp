#include <array>
#include <vector>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <fstream>
#include <chrono>
#include <cstring>
#include "ProcessDxtc.hpp"
#include "mathdot_bc4_quality_kernel.h"
#define BCDEC_IMPLEMENTATION
#include "bcdec.h"
namespace K=MathdotBC4QualityKernel;
using Pixel=std::array<uint8_t,4>;
using B=std::array<Pixel,16>;
using Q=std::array<uint8_t,16>;
struct Metrics {double mean=0,worst=0,peak=0,alpha=0,apeak=0,rgb=0;};
double L[256];
void setup(){for(int i=0;i<256;i++){double x=i/255.;L[i]=x<=.04045?x/12.92:std::pow((x+.055)/1.055,2.4);}}
Metrics error(Pixel r,Pixel q){double a=r[3]/255.,b=q[3]/255.,e=a-b;Metrics m;for(int c=0;c<3;c++){double d=b*L[q[c]]-a*L[r[c]];m.mean+=d*d+d*e+e*e/3;m.worst+=std::max(d*d,(d+e)*(d+e));double z=L[q[c]]-L[r[c]];m.rgb+=z*z;}m.peak=m.worst;m.alpha=e*e;m.apeak=m.alpha;return m;}
void add(Metrics &a,Metrics b){a.mean+=b.mean;a.worst+=b.worst;a.peak=std::max(a.peak,b.peak);a.alpha+=b.alpha;a.apeak=std::max(a.apeak,b.apeak);a.rgb+=b.rgb;}
bool guard(Metrics a,Metrics b,bool alpha){return a.mean<=b.mean&&a.worst<=b.worst&&a.peak<=b.peak&&(!alpha||(a.alpha<=b.alpha&&a.apeak<=b.apeak));}
B decode(Q q){B b;std::array<uint64_t,2> words;std::memcpy(words.data(),q.data(),16);bcdec_bc3(words.data(),b.data(),16);return b;}
Metrics metric(B b,Q q){auto d=decode(q);Metrics m;for(int i=0;i<16;i++)add(m,error(b[i],d[i]));return m;}
bool endpoint_safe(B b,Q raw,Q candidate){auto n=decode(raw),d=decode(candidate);for(int i=0;i<16;i++)if((b[i][3]==0||b[i][3]==255)&&n[i][3]==b[i][3]&&d[i][3]!=b[i][3])return false;return true;}
Q native(B b){std::array<uint32_t,16> p;for(int i=0;i<16;i++)p[i]=uint32_t(b[i][0])|(uint32_t(b[i][1])<<8)|(uint32_t(b[i][2])<<16)|(uint32_t(b[i][3])<<24);std::array<uint64_t,2> words{};CompressBc3(p.data(),words.data(),1,4);Q q;std::memcpy(q.data(),words.data(),16);return q;}
uint16_t ep(Q q,int c){return q[c]|(uint16_t(q[c+1])<<8);}
void ep_set(Q&q,int c,uint16_t x){q[c]=x&255;q[c+1]=x>>8;}
std::array<Pixel,4> palette(uint16_t a,uint16_t b){Q q{};q[0]=255;ep_set(q,8,a);ep_set(q,10,b);q[12]=0xe4;auto p=decode(q);return {p[0],p[1],p[2],p[3]};}
Q evaluate(B b,Q seed,int mode,Q raw){Q q{};q[0]=seed[0];q[1]=seed[1];for(int i=8;i<12;i++)q[i]=seed[i];auto colors=palette(ep(q,8),ep(q,10));auto alpha=K::palette(q[0],q[1],q[0]<=q[1]);auto rn=decode(raw);
for(int i=0;i<16;i++){int best=-1;double s=1e100;for(int c=0;c<4;c++)for(int a=0;a<8;a++){Pixel p=colors[c];p[3]=alpha[a]/35;if((b[i][3]==0||b[i][3]==255)&&rn[i][3]==b[i][3]&&p[3]!=b[i][3])continue;auto m=error(b[i],p);double score=mode==0?m.mean:(mode==1?m.worst:m.mean+m.worst);if(score<s){s=score;best=c*8+a;}}if(best<0)return raw;int a=best%8,c=best/8;for(int k=0;k<3;k++)if(a&(1<<k)){int bit=16+3*i+k;q[bit/8]|=1<<(bit%8);}q[12+i/4]|=c<<(2*(i%4));}return q;}
Q independent(B b,Q seed){Q q=seed;auto colors=palette(ep(q,8),ep(q,10));for(int i=12;i<16;i++)q[i]=0;for(int i=0;i<16;i++){double best=1e100;int j=0;for(int c=0;c<4;c++){double e=0;for(int k=0;k<3;k++){double d=L[b[i][k]]-L[colors[c][k]];e+=d*d;}if(e<best){j=c;best=e;}}q[12+i/4]|=j<<(2*(i%4));}return q;}
std::vector<uint16_t> neighbors(uint16_t x){int a=x>>11,b=(x>>5)&63,c=x&31;std::vector<uint16_t> v;for(int i=std::max(0,a-1);i<=std::min(31,a+1);i++)for(int j=std::max(0,b-1);j<=std::min(63,b+1);j++)for(int k=std::max(0,c-1);k<=std::min(31,c+1);k++)v.push_back((i<<11)|(j<<5)|k);return v;}
uint16_t q565(Pixel a){return (std::lround(a[0]*31./255)<<11)|(std::lround(a[1]*63./255)<<5)|std::lround(a[2]*31./255);}
std::pair<uint16_t,uint16_t> principal(B b,bool weighted){double mean[3]{},tot=0,cov[3][3]{};for(auto p:b){double w=weighted?std::pow(p[3]/255.,2):1;tot+=w;for(int k=0;k<3;k++)mean[k]+=w*L[p[k]];}if(tot<=1e-20)return {0,0};for(auto &z:mean)z/=tot;for(auto p:b){double w=weighted?std::pow(p[3]/255.,2):1;double v[3];for(int k=0;k<3;k++)v[k]=L[p[k]]-mean[k];for(int i=0;i<3;i++)for(int j=0;j<3;j++)cov[i][j]+=w*v[i]*v[j];}double v[3]={1,.7,.3};for(int k=0;k<12;k++){double p[3]{};for(int i=0;i<3;i++)for(int j=0;j<3;j++)p[i]+=cov[i][j]*v[j];double n=std::sqrt(p[0]*p[0]+p[1]*p[1]+p[2]*p[2]);if(n<1e-15)break;for(int i=0;i<3;i++)v[i]=p[i]/n;}double mn=1e100,mx=-1e100;Pixel lo{},hi{};for(auto p:b){if(weighted&&p[3]<16)continue;double d=0;for(int k=0;k<3;k++)d+=L[p[k]]*v[k];if(d<mn){mn=d;lo=p;}if(d>mx){mx=d;hi=p;}}return {q565(lo),q565(hi)};}
template<size_t N>void arr(std::array<uint8_t,N>a){std::cout<<"[";for(int i=0;i<N;i++){if(i)std::cout<<",";std::cout<<int(a[i]);}std::cout<<"]";}
std::vector<uint8_t> read(const char*p){std::ifstream f(p,std::ios::binary);return std::vector<uint8_t>((std::istreambuf_iterator<char>(f)),{});}
int main(){setup();auto source=read("fixed.rgba"),known=read("native.bc3");if(source.size()!=8*3072||known.size()!=8*768)return 2;std::cout<<"{\"rows\":[";double dt[2]={};int fail=0,N=0;for(int f=0;f<8;f++)for(int j=0;j<48;j++){B b;for(int i=0;i<16;i++){int x=(j%8)*4+i%4,y=(j/8)*4+i/4;for(int k=0;k<4;k++)b[i][k]=source[f*3072+(y*32+x)*4+k];}Q raw=native(b);if(!std::equal(raw.begin(),raw.end(),known.begin()+f*768+j*16))fail++;auto t0=std::chrono::steady_clock::now();K::Block alpha;for(int i=0;i<16;i++)alpha[i]=b[i][3];auto ah=K::histogram(alpha);auto al=K::pack(alpha,K::local(ah,*std::min_element(alpha.begin(),alpha.end()),*std::max_element(alpha.begin(),alpha.end())));Q ind=raw;std::copy(al.begin(),al.end(),ind.begin());Q bestind=ind;double im=1e100;auto p=principal(b,false);for(auto seed:{std::pair<uint16_t,uint16_t>{ep(raw,8),ep(raw,10)},p})for(int axis:{8,10})for(uint16_t e:neighbors(axis==8?seed.first:seed.second)){Q q=ind;ep_set(q,8,seed.first);ep_set(q,10,seed.second);ep_set(q,axis,e);q=independent(b,q);auto m=metric(b,q);if(m.rgb<im){bestind=q;im=m.rgb;}}
auto t1=std::chrono::steady_clock::now();Metrics rm=metric(b,raw);Q strict=raw,author=raw;auto sm=rm,am=rm;int visits=0;auto visit=[&](Q q){for(int mode=0;mode<3;mode++){Q c=evaluate(b,q,mode,raw);auto m=metric(b,c);visits++;if(!endpoint_safe(b,raw,c))std::abort();if(guard(m,rm,true)&&m.mean<sm.mean){strict=c;sm=m;}if(guard(m,rm,false)&&m.mean<am.mean){author=c;am=m;}}};
visit(raw);visit(bestind);Q seed=bestind;auto w=principal(b,true);ep_set(seed,8,w.first);ep_set(seed,10,w.second);visit(seed);seed=strict;for(int axis:{8,10})for(uint16_t e:neighbors(ep(seed,axis))){Q q=seed;ep_set(q,axis,e);visit(q);}seed=strict;for(int axis:{0,1})for(int d:{-2,-1,1,2}){Q q=seed;q[axis]=std::clamp<int>(int(q[axis])+d,0,255);visit(q);}auto t2=std::chrono::steady_clock::now();dt[0]+=std::chrono::duration<double,std::micro>(t1-t0).count();dt[1]+=std::chrono::duration<double,std::micro>(t2-t1).count();if(N++)std::cout<<",";std::cout<<"{\"family\":"<<f<<",\"input\":[";for(int i=0;i<16;i++){if(i)std::cout<<",";arr(b[i]);}std::cout<<"],\"native\":";arr(raw);std::cout<<",\"scalar\":";arr(bestind);std::cout<<",\"strict\":";arr(strict);std::cout<<",\"author\":";arr(author);std::cout<<",\"visits\":"<<visits<<"}";}std::cout<<"],\"native_failures\":"<<fail<<",\"us_per_block\":["<<dt[0]/N<<","<<dt[1]/N<<"]}\n";return fail?1:0;}
