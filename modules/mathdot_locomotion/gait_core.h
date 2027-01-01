// SPDX-License-Identifier: MIT
#pragma once
#include "inertial_core.h"
namespace md_loco {
struct Reach { V knee,foot; bool feasible=false,valid=false; };
inline Reach solve_leg(V hip,V current_knee,V demand,V pole,double l1,double l2) {
 Reach r;
 if(!hip.finite()||!current_knee.finite()||!demand.finite()||!pole.finite()||!std::isfinite(l1)||!std::isfinite(l2)||l1<1e-5||l2<1e-5) return r;
 V delta=demand-hip;
 double d=delta.len();
 if(d<1e-8) { delta={0,-1,0}; }
 else delta=delta/d;
 double low=std::abs(l1-l2),high=l1+l2;
 r.feasible=d>=low-1e-7&&d<=high+1e-7;
 // Keep away from the singular fully folded/extended configurations.
 double dist=std::clamp(d,std::max(low+1e-7,1e-7),high-1e-7);
 V bend=pole-delta*pole.dot(delta);
 if(bend.len()<1e-7){bend=current_knee-hip; bend=bend-delta*bend.dot(delta);}
 if(bend.len()<1e-7){V axis=std::abs(delta.x)<.8?V{1,0,0}:V{0,0,1};bend=axis-delta*axis.dot(delta);}
 bend=bend/bend.len();
 double along=(l1*l1-l2*l2+dist*dist)/(2*dist);
 double height=std::sqrt(std::max(0.0,l1*l1-along*along));
 r.knee=hip+delta*along+bend*height;
 r.foot=hip+delta*dist;
 r.valid=true;
 return r;
}
struct Stride {
 double rate=1,length=1;
 bool limited=false;
};
inline Stride stride(double actual,double nominal){
 if(!std::isfinite(actual)||!std::isfinite(nominal)||actual<0||nominal<0)return {0,1,true};
 if(actual<=.015)return {nominal<.015?1.0:0.0,1,false};
 if(nominal<.015)return {1,1,true};
 double ratio=actual/nominal;
 double rate=std::clamp(std::sqrt(ratio),.55,1.55);
 double length=std::clamp(ratio/rate,.55,1.4);
 return {rate,length,std::abs(rate*length-ratio)>1e-6};
}
// Smooth direction weights: forward, lateral, backward. No azimuth branch cut.
inline V direction_weights(V d){
 double h=std::hypot(d.x,d.z);if(h<1e-8)return {1,0,0};
 double f=-d.z/h,s=std::abs(d.x)/h,b=std::max(0.0,-f);f=std::max(0.0,f);
 double sum=f+s+b;return {f/sum,s/sum,b/sum};
}
inline double pelvis_yaw(V d){
 double h=std::hypot(d.x,d.z);
 return h<1e-8?0:-std::asin(std::clamp(d.x/h,-1.,1.))*.72;
}
}

