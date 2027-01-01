// SPDX-License-Identifier: MIT
#pragma once
#include <cmath>
#include <cstdint>
#include <algorithm>
#include <vector>
namespace mdmeadow {
struct Settings { int cells=80; int gx=0,gz=0; double spacing=.2; uint32_t seed=1; double density=.9; double height=.34; double width=.029; double dry=.15; };
inline uint32_t hash(uint32_t x){ x ^= x>>16; x*=0x7feb352du; x^=x>>15; x*=0x846ca68bu; return x^(x>>16); }
inline float rand01(int x,int z,uint32_t seed,uint32_t stream){return (hash(uint32_t(x)*0x9e3779b9u ^ uint32_t(z)*0x85ebca6bu ^seed ^stream)>>8)*(1.f/16777216.f);}
inline double smooth(double t){t=std::clamp(t,0.,1.);return t*t*(3.-2.*t);}
inline double field(double x,double z,uint32_t s){int a=int(std::floor(x)),b=int(std::floor(z)); double u=smooth(x-a),v=smooth(z-b); return (rand01(a,b,s,1)*(1-u)+rand01(a+1,b,s,1)*u)*(1-v)+(rand01(a,b+1,s,1)*(1-u)+rand01(a+1,b+1,s,1)*u)*v;}
inline bool valid(const Settings &s){return s.cells>=1&&s.cells<=256&&s.spacing>=.015&&s.spacing<=4&&s.gx>=-10000000&&s.gx<=10000000&&s.gz>=-10000000&&s.gz<=10000000&&std::isfinite(s.density)&&s.density>=0&&s.density<=1&&s.height>=.02&&s.height<=2&&s.width>=.002&&s.width<=.25&&s.dry>=0&&s.dry<=1;}
struct Grid {int nx=0,nz=0; std::vector<float> data; double sample(double u,double v,double d) const {if(nx<2||nz<2||data.size()!=size_t(nx)*nz)return d;u=std::clamp(u,0.,1.)*(nx-1);v=std::clamp(v,0.,1.)*(nz-1);int x=std::min(int(u),nx-2),z=std::min(int(v),nz-2);u-=x;v-=z;return (data[z*nx+x]*(1-u)+data[z*nx+x+1]*u)*(1-v)+(data[(z+1)*nx+x]*(1-u)+data[(z+1)*nx+x+1]*u)*v;}};
struct Blade {float x,y,z,h,w,angle,kind,dry,phase,rank;};
inline std::vector<Blade> bake(const Settings&s,const Grid&density={},const Grid&height={}){std::vector<Blade> out;if(!valid(s))return out;out.reserve(size_t(s.cells)*s.cells);for(int j=0;j<s.cells;j++)for(int i=0;i<s.cells;i++){int gx=s.gx+i,gz=s.gz+j;double x=(i+.10+.80*rand01(gx,gz,s.seed,2))*s.spacing,z=(j+.10+.80*rand01(gx,gz,s.seed,3))*s.spacing;double wx=(gx+(x/s.spacing-i))*s.spacing,wz=(gz+(z/s.spacing-j))*s.spacing;double u=x/(s.cells*s.spacing),v=z/(s.cells*s.spacing);double cluster=field(wx*.48,wz*.48,s.seed+31);double broad=field(wx*.085,wz*.085,s.seed+13);double prob=s.density*density.sample(u,v,1)*(.48+.52*cluster);if(rand01(gx,gz,s.seed,4)>=prob)continue;double dry=smooth((broad+s.dry-.65)*2.4);double species=rand01(gx,gz,s.seed,5);float kind=species<.025?2.f:species<.105?1.f:0.f;double h=s.height*(.58+.66*rand01(gx,gz,s.seed,6))*(.8+.4*cluster)*(kind==1?1.4:kind==2?.75:1.);double w=s.width*(.7+.6*rand01(gx,gz,s.seed,7));out.push_back({float(x),float(height.sample(u,v,0)),float(z),float(h),float(w),float(rand01(gx,gz,s.seed,8)*6.28318530718),kind,float(dry),rand01(gx,gz,s.seed,9),rand01(gx,gz,s.seed,10)});}return out;}
inline void append_instance(std::vector<float>&dst,const Blade&b){double c=std::cos(b.angle),s=std::sin(b.angle);const float a[16]={float(c*b.w),0,float(s*b.w),b.x,0,b.h,0,b.y,float(-s*b.w),0,float(c*b.w),b.z,b.kind,b.dry,b.phase,b.rank};dst.insert(dst.end(),a,a+16);}
}
