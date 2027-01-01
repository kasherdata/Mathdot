// SPDX-License-Identifier: MIT
#pragma once
#include <algorithm>
#include <cmath>
namespace md_loco {
constexpr double PI = 3.14159265358979323846;
struct V {
 double x=0,y=0,z=0;
 V operator+(V b) const{return {x+b.x,y+b.y,z+b.z};}
 V operator-(V b) const{return {x-b.x,y-b.y,z-b.z};}
 V operator*(double b)const{return {x*b,y*b,z*b};}
 V operator/(double b)const{return *this*(1/b);}
 double dot(V b)const{return x*b.x+y*b.y+z*b.z;}
 V cross(V b)const{return {y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}
 double len()const{return std::sqrt(dot(*this));}
 bool finite()const{return std::isfinite(x)&&std::isfinite(y)&&std::isfinite(z);}
};
struct Q {
 double x=0,y=0,z=0,w=1;
 V vec()const{return{x,y,z};}
 Q operator*(Q b)const{V a=vec(),d=b.vec(),v=d*w+a*b.w+a.cross(d);return {v.x,v.y,v.z,w*b.w-a.dot(d)};}
 Q inverse()const{return {-x,-y,-z,w};}
 double norm()const{return std::sqrt(x*x+y*y+z*z+w*w);}
 Q normalized()const{double d=norm();return {x/d,y/d,z/d,w/d};}
 bool valid()const{return vec().finite()&&std::isfinite(w)&&norm()>1e-10;}
 V rotate(V v)const{V a=vec();return v+a.cross(v)*(2*w)+a.cross(a.cross(v))*2;}
};
inline Q expq(V v){
 double a=v.len(), s=a<1e-7?0.5-a*a/48:std::sin(a*0.5)/a;
 V b=v*s;return {b.x,b.y,b.z,std::cos(a*0.5)};
}
inline V logq(Q q){
 q=q.normalized();
 // Unique representative except at pi. Lexicographic tie-break, never divide by sin(pi).
 if(q.w<0 || (q.w==0 && (q.x<0 || (q.x==0 && (q.y<0 || (q.y==0 && q.z<0)))))) q={-q.x,-q.y,-q.z,-q.w};
 double l=q.vec().len();
 return q.vec()*(l<1e-8?2:2*std::atan2(l,q.w)/l);
}
// Inverse SO(3) left Jacobian: spatial (parent-frame) angular rate to log derivative.
inline V inverse_left(V r,V w){
 double a=r.len();
 double c=a<1e-4?1.0/12+a*a/720:(1-0.5*a/std::tan(0.5*a))/(a*a);
 V cr=r.cross(w);return w-cr*0.5+r.cross(cr)*c;
}
inline V decay(V x,V v,double t,double T){
 double s=std::clamp(t/T,0.0,1.0),u=1-s;
 return (x*(1+3*s)+v*(T*s))*(u*u*u);
}
struct Pose{V p,logscale;Q q;};
struct Vel{V p,scale,angular;};
inline bool valid(Pose p){return p.p.finite()&&p.logscale.finite()&&p.q.valid()&&p.p.len()<1e6&&p.logscale.len()<30;}
inline Vel diff(Pose a,Pose b,double dt){
 return{(a.p-b.p)/dt,(a.logscale-b.logscale)/dt,logq(a.q*b.q.inverse())/dt};
}
inline Pose extrapolate(Pose p,Vel v,double dt){return {p.p+v.p*dt,p.logscale+v.scale*dt,(expq(v.angular*dt)*p.q).normalized()};}
struct State {
 Pose last{},raw_prev{}; Vel rate{};
 V dp,ds,dr,dvp,dvs,dvr; double elapsed=0,duration=.22;
 int stage=0, samples=0;
 void reset(){*this=State{};}
 bool request(double seconds){
  if(samples<2||!std::isfinite(seconds)||seconds<.04||seconds>2) return false;
  duration=seconds;stage=1;elapsed=0;return true;
 }
 Pose sample(Pose target,double dt){
  target.q=target.q.normalized();
  Pose out=target;
  if(stage==1){
   out=extrapolate(last,rate,dt);
   stage=2;
  } else if(stage==2){
   // The next sample estimates target velocity without reading the previous clip.
   Vel tv=diff(target,raw_prev,dt);
   out=extrapolate(last,rate,dt);
   dp=out.p-target.p;ds=out.logscale-target.logscale;
   Q offset=(out.q*target.q.inverse()).normalized();
   dr=logq(offset);
   dvp=rate.p-tv.p;dvs=rate.scale-tv.scale;
   dvr=inverse_left(dr,rate.angular-offset.rotate(tv.angular));
   elapsed=0; stage=3;
  } else if(stage==3){
   elapsed+=dt;
   if(elapsed>=duration){stage=0;}
   else {
    out.p=target.p+decay(dp,dvp,elapsed,duration);
    out.logscale=target.logscale+decay(ds,dvs,elapsed,duration);
    out.q=(expq(decay(dr,dvr,elapsed,duration))*target.q).normalized();
   }
  }
  if(samples>0)rate=diff(out,last,dt);
  last=out;raw_prev=target;samples=std::min(2,samples+1);
  return out;
 }
};
}

