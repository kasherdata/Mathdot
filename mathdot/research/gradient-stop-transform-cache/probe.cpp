#include <array>
#include <bit>
#include <cmath>
#include <chrono>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <algorithm>
#include <vector>
#include <map>
#include <string>
#include <limits>
#include <thirdparty/misc/ok_color.h>
using C=std::array<float,4>;
struct P{float x;C c;};
struct Q{float x;C native;std::array<int,4> rgba;};
struct S{std::string fam;int mode,space;std::vector<P> p;std::vector<Q> q;};
float lin(float x){return x<.04045f?x*(1.f/12.92f):std::pow(float((x+.055)*(1./(1.+.055))),2.4f);}
float srgb(float x){return x<.0031308f?12.92f*x:float((1.+.055)*std::pow(x,1.f/2.4f)-.055);}
C trans(C c,int sp){if(sp==0)return c;for(int i=0;i<3;i++)c[i]=lin(c[i]);if(sp==2){auto v=ok_color::linear_srgb_to_oklab({c[0],c[1],c[2]});c[0]=v.L;c[1]=v.a;c[2]=v.b;}return c;}
C inv(C c,int sp){if(sp==0)return c;if(sp==2){auto v=ok_color::oklab_to_linear_srgb({c[0],c[1],c[2]});c[0]=v.r;c[1]=v.g;c[2]=v.b;}for(int i=0;i<3;i++)c[i]=srgb(c[i]);return c;}
float cubic(float a,float b,float p,float q,float w){return .5f*((a*2.f)+(-p+b)*w+(2.f*p-5.f*a+4.f*b-q)*(w*w)+(-p+3.f*a-3.f*b+q)*(w*w*w));}
std::array<int,4> rgba(C c){std::array<int,4>a;for(int i=0;i<4;i++)a[i]=int(std::clamp(std::round(c[i]*255.f),0.f,255.f));return a;}
struct Loc{int a,b;};
Loc locate(const std::vector<P>&p,float x){if(p.empty())return{-1,-1};int low=0,high=int(p.size())-1,m=0;
 while(low<=high){m=(low+high)/2;if(p[m].x>x)high=m-1;else if(p[m].x<x)low=m+1;else return{m,m};}
 if(p[m].x>x)m--;int a=m,b=m+1;if(b>=int(p.size()))return{int(p.size())-1,int(p.size())-1};if(a<0)return{0,0};return{a,b};
}
template<class Get>C mix(const S&s,float x,Loc loc,Get get){
 auto&p=s.p;if(loc.a<0)return{0,0,0,1};if(loc.a==loc.b||s.mode==1)return p[loc.a].c;float w=(x-p[loc.a].x)/(p[loc.b].x-p[loc.a].x);C out;
 if(s.mode==0){auto a=get(loc.a),b=get(loc.b);for(int i=0;i<4;i++)out[i]=a[i]+(b[i]-a[i])*w;}
 else{auto a=get(std::max(0,loc.a-1)),b=get(loc.a),c=get(loc.b),d=get(std::min(int(p.size())-1,loc.b+1));for(int i=0;i<4;i++)out[i]=cubic(b[i],c[i],a[i],d[i],w);}
 return inv(out,s.space);
}
C source(const S&s,float x){return mix(s,x,locate(s.p,x),[&](int i){return trans(s.p[i].c,s.space);});}
std::vector<C> snapshot(const S&s){std::vector<C> a;if(s.mode==1||s.space==0||s.p.size()<2)return a;a.reserve(s.p.size());for(auto&p:s.p)a.push_back(trans(p.c,s.space));return a;}
C cached(const S&s,float x,const std::vector<C>&c){return mix(s,x,locate(s.p,x),[&](int i){return c.empty()?s.p[i].c:c[i];});}
struct Interval{int first=-1;std::array<C,4> c;};
C last_cached(const S&s,float x,Interval&old){auto l=locate(s.p,x);if(l.a<0||l.a==l.b||s.mode==1||s.space==0)return source(s,x);
 if(old.first!=l.a){old.first=l.a;if(s.mode==2){old.c[0]=trans(s.p[std::max(0,l.a-1)].c,s.space);old.c[3]=trans(s.p[std::min(int(s.p.size())-1,l.b+1)].c,s.space);}old.c[1]=trans(s.p[l.a].c,s.space);old.c[2]=trans(s.p[l.b].c,s.space);}
 return mix(s,x,l,[&](int i){if(i==l.a)return old.c[1];if(i==l.b)return old.c[2];if(i<l.a)return old.c[0];return old.c[3];});
}
bool eq(C a,C b){for(int i=0;i<4;i++)if(std::bit_cast<uint32_t>(a[i])!=std::bit_cast<uint32_t>(b[i]))return false;return true;}
int main(int argc,char**argv){std::ifstream f(argc>1?argv[1]:"native_cases.txt");std::vector<S> sets;S s;int n,m;auto dec=[&]{uint32_t u;f>>u;return std::bit_cast<float>(u);};while(f>>s.fam>>s.mode>>s.space>>n>>m){s.p.resize(n);s.q.resize(m);for(auto&v:s.p){v.x=dec();for(auto&x:v.c)x=dec();}for(auto&q:s.q){q.x=dec();for(auto&x:q.native)x=dec();for(auto&x:q.rgba)f>>x;}sets.push_back(s);}
 std::map<std::pair<int,int>,std::array<double,7>> stats;for(auto&s:sets){auto c=snapshot(s);Interval old;auto&z=stats[{s.mode,s.space}];for(auto&q:s.q){auto a=source(s,q.x),b=cached(s,q.x,c),d=last_cached(s,q.x,old);z[0]++;z[1]+=!eq(a,b);z[2]+=rgba(a)!=rgba(b);z[3]+=!eq(a,q.native);z[4]+=rgba(a)!=q.rgba;z[5]+=!eq(a,d);for(int i=0;i<4;i++)z[6]=std::max(z[6],std::abs(double(a[i])-q.native[i]));}}
 for(auto[k,z]:stats){std::cout<<"stats "<<k.first<<" "<<k.second;for(auto x:z)std::cout<<" "<<x;std::cout<<"\n";}
 if(argc>1)return 0;
 // Ordinary image-like offsets, precomputed to isolate stop sampling (not geometry projection or GPU upload).
 std::vector<std::vector<float>> grids;for(int kind=0;kind<4;kind++){std::vector<float> q;for(int y=0;y<256;y++)for(int x=0;x<256;x++){float a=float(x)/255,b=float(y)/255,v;
 if(kind==0)v=.8f*a+.2f*b;else if(kind==1)v=std::hypot(a-.5f,b-.5f)/.5f;else if(kind==2)v=std::max(std::abs(a-.5f),std::abs(b-.5f))/.5f;else v=std::atan2(b-.5f,a-.5f)/6.2831853f;
 v=std::fmod(v,1.f);if(v<0)v+=1;q.push_back(v);}grids.push_back(q);}
 std::vector<S> bench;for(auto&s:sets)if(s.fam=="ordinary"&&s.space!=0&&s.mode!=1){bench.push_back(s);if(bench.size()>=16)break;}
 for(size_t shape=0;shape<grids.size();shape++){uint64_t per=0,last=0,full=0,interior=0,changes=0;for(auto&s:bench){full+=s.p.size();int prev=-1;for(float x:grids[shape]){auto l=locate(s.p,x);if(l.a<0||l.a==l.b||s.mode==1||s.space==0)continue;interior++;per+=s.mode==2?4:2;if(l.a!=prev){changes++;last+=s.mode==2?4:2;prev=l.a;}}}std::cout<<"work "<<shape<<" "<<interior<<" "<<changes<<" "<<per<<" "<<full<<" "<<last<<"\n";}
 volatile uint64_t sink=0;for(int rep=0;rep<5;rep++)for(int k=0;k<3;k++){int mode=(k+rep)%3;auto start=std::chrono::steady_clock::now();uint64_t sum=0;for(auto&s:bench)for(auto&q:grids){auto c=mode==1?snapshot(s):std::vector<C>{};Interval old;for(float x:q){auto a=mode==0?source(s,x):mode==1?cached(s,x,c):last_cached(s,x,old);auto v=rgba(a);sum+=v[0]+v[1]+v[2]+v[3];}}sink=sink+sum;std::cout<<"timing "<<mode<<" "<<rep<<" "<<std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-start).count()<<"\n";}std::cout<<"sink "<<sink<<"\n";

 // Cold snapshot cost for small images (large stop count regime), and HDR output path.
 for(int width:{4,16,256})for(int hdr:{0,1})for(int rep=0;rep<3;rep++)for(int k=0;k<3;k++){
  int mode=(k+rep)%3;auto start=std::chrono::steady_clock::now();double sum=0;std::vector<float> q;for(int y=0;y<width;y++)for(int x=0;x<width;x++)q.push_back(std::fmod(std::hypot(float(x)/std::max(1,width-1)-.5f,float(y)/std::max(1,width-1)-.5f)*2.f,1.f));
  int used=0;for(auto&s:sets)if(s.fam=="many"&&s.space!=0&&s.mode!=1&&used++<8){for(int repeat=0;repeat<(width==256?4:100);repeat++){auto c=mode==1?snapshot(s):std::vector<C>{};Interval old;for(float x:q){auto v=mode==0?source(s,x):mode==1?cached(s,x,c):last_cached(s,x,old);if(hdr)sum+=v[0]+v[1]+v[2]+v[3];else{auto a=rgba(v);sum+=a[0]+a[1]+a[2]+a[3];}}}}
  sink=sink+uint64_t(sum);std::cout<<"small "<<width<<" "<<hdr<<" "<<mode<<" "<<rep<<" "<<std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-start).count()<<"\n";
 }
 std::cout<<"small_sink "<<sink<<"\n";
}
