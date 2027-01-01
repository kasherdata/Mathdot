// SPDX-License-Identifier: MIT
#pragma once
#include <vector>
#include <cmath>
#include <algorithm>
#include <cstdint>
namespace mdair {
struct Wake{float x,z,radius,amount,vx,vz;};
struct Settings{int n=48;float span=24,dt=.1f,wind_x=.25f,wind_z=.0f,diffusion=.12f,relax=.25f;};
struct Result{std::vector<float> q;double before=0,transported=0,after=0,source_net=0;float max_speed=0,max_density=0;bool limited=false;};
inline bool valid(Settings s){return s.n>=8&&s.n<=96&&std::isfinite(s.span)&&s.span>=s.n*.2f&&s.span<=200&&s.dt>0&&s.dt<=.12f&&std::isfinite(s.wind_x)&&std::isfinite(s.wind_z)&&std::abs(s.wind_x)<=2.5f&&std::abs(s.wind_z)<=2.5f&&s.diffusion>=0&&s.diffusion<=.6f&&s.relax>=0&&s.relax<=3;}
inline bool wake_valid(const Wake&w){return std::isfinite(w.x)&&std::isfinite(w.z)&&w.radius>=.2f&&w.radius<=8.f&&w.amount>=0&&w.amount<=1&&std::isfinite(w.vx)&&std::isfinite(w.vz)&&std::abs(w.vx)<=30&&std::abs(w.vz)<=30;}
inline float smooth(float t){t=std::clamp(t,0.f,1.f);return t*t*(3-2*t);}
inline Result step(const std::vector<float>&q,const std::vector<uint8_t>&solid,const std::vector<float>&target,const std::vector<Wake>&wakes,Settings s){Result r;if(!valid(s)||q.size()!=size_t(s.n)*s.n||solid.size()!=q.size()||target.size()!=q.size()||wakes.size()>64)return r;for(auto v:wakes)if(!wake_valid(v))return r;for(size_t i=0;i<q.size();i++){if(!std::isfinite(q[i])||q[i]<0||q[i]>1000||!std::isfinite(target[i])||target[i]<0||target[i]>4||(solid[i]&&q[i]!=0))return r;}
 int n=s.n,sz=n*n;float h=s.span/n;std::vector<float> ux(sz,s.wind_x),uz(sz,s.wind_z);for(const auto&w:wakes){int x0=std::max(0,int(std::floor((w.x-w.radius)/h))),x1=std::min(n-1,int(std::floor((w.x+w.radius)/h)));int z0=std::max(0,int(std::floor((w.z-w.radius)/h))),z1=std::min(n-1,int(std::floor((w.z+w.radius)/h)));float speed=std::hypot(w.vx,w.vz),gain=w.amount*std::min(2.f,.3f+.45f*speed);for(int z=z0;z<=z1;z++)for(int x=x0;x<=x1;x++){int k=z*n+x;if(solid[k])continue;float dx=(x+.5f)*h-w.x,dz=(z+.5f)*h-w.z,d=std::hypot(dx,dz);if(d>=w.radius)continue;float a=gain*(1-smooth(d/w.radius));float inv=1/std::max(h*.35f,d);float tx=speed>.001f?w.vx/speed:0,tz=speed>.001f?w.vz/speed:0;ux[k]+=a*(dx*inv+.28f*tx-.24f*dz*inv);uz[k]+=a*(dz*inv+.28f*tz+.24f*dx*inv);}}
 for(int k=0;k<sz;k++){float sp=std::hypot(ux[k],uz[k]);if(sp>2.5f){ux[k]*=2.5f/sp;uz[k]*=2.5f/sp;sp=2.5f;}r.max_speed=std::max(r.max_speed,sp);r.before+=q[k];}
 // Conservative paired internal edge transfers. Bound donor outflow before applying, preserving positivity even if a large wake violates the regular CFL.
 struct Edge{int a,b;float m;};std::vector<Edge> edges;edges.reserve(2*sz);std::vector<double> outgoing(sz,0),delta(sz,0);
 auto edge=[&](int a,int b,float u){if(solid[a]||solid[b])return;float m=s.dt*(u/h*(u>=0?q[a]:q[b])+s.diffusion/(h*h)*(q[a]-q[b]));if(m>0){outgoing[a]+=m;}else{outgoing[b]-=m;}edges.push_back({a,b,m});};
 for(int z=0;z<n;z++)for(int x=0;x<n;x++){int k=z*n+x;if(x+1<n)edge(k,k+1,(ux[k]+ux[k+1])*.5f);if(z+1<n)edge(k,k+n,(uz[k]+uz[k+n])*.5f);}
 std::vector<double> scale(sz,1);for(int k=0;k<sz;k++)if(outgoing[k]>q[k]){scale[k]=.999999*q[k]/outgoing[k];r.limited=true;}
 for(auto e:edges){double m=e.m*(e.m>=0?scale[e.a]:scale[e.b]);delta[e.a]-=m;delta[e.b]+=m;}
 r.q.resize(sz);float a=-std::expm1(-s.relax*s.dt);for(int k=0;k<sz;k++){double d=std::max(0.,double(q[k])+delta[k]);r.transported+=d;double final=solid[k]?0:d+(target[k]-d)*a;r.q[k]=float(final);r.after+=r.q[k];r.source_net+=final-d;r.max_density=std::max(r.max_density,r.q[k]);}return r;}
}
