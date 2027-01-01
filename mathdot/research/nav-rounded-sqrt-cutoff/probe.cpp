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
using V=std::array<float,3>;
struct Cut{bool valid;float value;};
Cut cutoff(float t){
 if(!(std::isfinite(t)&&t>0))return{false,0};
 uint32_t b=std::bit_cast<uint32_t>(t);double prev=std::bit_cast<float>(b-1),m=(double(t)+prev)*.5,q=m*m;bool inclusive=b&1;
 if(q>double(std::numeric_limits<float>::max()))return {true,std::numeric_limits<float>::max()};
 float c=float(q);uint32_t cb=std::bit_cast<uint32_t>(c);
 if(!std::isfinite(c)||double(c)>q||(double(c)==q&&!inclusive))--cb;
 return{true,std::bit_cast<float>(cb)};
}
float sentinel(float t){if(std::isnan(t))return std::numeric_limits<float>::quiet_NaN();if(t<=0)return -1.f;if(std::isinf(t))return std::numeric_limits<float>::max();return cutoff(t).value;}
float s2(V a,V b){float x=b[0]-a[0],y=b[1]-a[1],z=b[2]-a[2];return x*x+y*y+z*z;}
bool lt(float s,float t,Cut c){return c.valid? s<=c.value : std::sqrt(s)<t;}
bool ge(float s,float t,Cut c){return c.valid&&s>=0? s>c.value : std::sqrt(s)>=t;}
struct R{std::string fam;V a,b;float t;Cut c,ref;};
int main(){std::ifstream f("cases.txt");std::vector<R> rows;R r;auto dec=[&]{uint32_t u;f>>u;return std::bit_cast<float>(u);};int ok;while(f>>r.fam){for(auto&x:r.a)x=dec();for(auto&x:r.b)x=dec();r.t=dec();f>>ok;r.ref={bool(ok),dec()};r.c=cutoff(r.t);rows.push_back(r);}
 std::map<std::string,std::array<uint64_t,9>> stats;
 for(auto&r:rows){auto&z=stats[r.fam];float s=s2(r.a,r.b),l=std::sqrt(s);z[0]++;z[1]+=r.c.valid;z[2]+=r.c.valid!=r.ref.valid||(r.c.valid&&r.c.value!=r.ref.value);z[3]+=lt(s,r.t,r.c)!=(l<r.t);z[4]+=ge(s,r.t,r.c)!=(l>=r.t);z[5]+=(s<r.t*r.t)!=(l<r.t);z[6]+=(s>=r.t*r.t)!=(l>=r.t);z[7]+=(s<=sentinel(r.t))!=(l<r.t);z[8]+=(s>sentinel(r.t))!=(l>=r.t);}
 for(auto[f,z]:stats){std::cout<<"stats "<<f;for(auto x:z)std::cout<<" "<<x;std::cout<<"\n";}
 // Scalar exhaustive local stencil around each exact cutoff for random positive finite threshold bits.
 uint32_t seed=91791;auto rand=[&]{seed=1664525u*seed+1013904223u;return seed;};uint64_t cases=0,bad=0,naive=0;
 for(int i=0;i<1000000;i++){uint32_t b=1+rand()%0x7f7fffff;float t=std::bit_cast<float>(b);auto c=cutoff(t);uint32_t cb=std::bit_cast<uint32_t>(c.value);for(int j=-3;j<=3;j++){int64_t m=int64_t(cb)+j;if(m<0||m>0x7f800000)continue;float s=std::bit_cast<float>(uint32_t(m));bool old=std::sqrt(s)<t;cases++;bad+=lt(s,t,c)!=old||ge(s,t,c)!=(std::sqrt(s)>=t);naive+=(s<t*t)!=old;}}
 std::cout<<"scalar_stencil "<<cases<<" "<<bad<<" "<<naive<<"\n";
 std::vector<R> ord;for(auto&r:rows)if(r.fam=="ordinary"||r.fam=="near-threshold")ord.push_back(r);
 volatile uint64_t sink=0;for(int rep=0;rep<7;rep++)for(int k=0;k<5;k++){int m=(rep+k)%5;auto start=std::chrono::steady_clock::now();uint64_t s=0;for(int j=0;j<300;j++)for(auto&r:ord){float q=s2(r.a,r.b);s+= m==0?std::sqrt(q)<r.t:m==1?q<r.t*r.t:m==2?lt(q,r.t,r.c):m==3?lt(q,r.t,cutoff(r.t)):q<=r.c.value;}sink=sink+s;std::cout<<"timing "<<m<<" "<<rep<<" "<<std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-start).count()<<"\n";}std::cout<<"sink "<<sink<<"\n";
}
