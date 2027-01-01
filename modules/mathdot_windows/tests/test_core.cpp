// SPDX-License-Identifier: MIT
#include "../window_core.h"
#include <random>
#include <iostream>
#include <chrono>
#include <set>
using namespace mathdot_windows;
int main(){
    int checks=0,bad=0; double err=0,stable=0;
    auto chk=[&](bool x){++checks;if(!x)++bad;};
    std::mt19937 rng(20261231);std::uniform_real_distribution<double> u(0,1);
    // Independent slab-face oracle and reproject world-fixed room points.
    for(int k=0;k<20000;k++){
        V p{u(rng),u(rng),0},d{(u(rng)-.5)*8,(u(rng)-.5)*8,.03+u(rng)*3};double z=.3+5*u(rng);
        Hit h=intersect_room(p,d,z);
        const V q=h.p;
        chk(h.t>=0 && std::isfinite(h.t));chk(q.x>=-.30000001 && q.x<=1.30000001 && q.y>=-.48000001 && q.y<=1.12000001 && q.z>=0 && q.z<=z+1e-8);
        double v=std::min({std::abs(q.x+.30),std::abs(q.x-1.30),std::abs(q.y+.48),std::abs(q.y-1.12),std::abs(q.z-z)});
        err=std::max(err,v);chk(v<1e-10);
        // Sample immediately before the first wall: interior, except zero-distance boundaries.
        V q0{p.x+d.x*(h.t*.999),p.y+d.y*(h.t*.999),p.z+d.z*(h.t*.999)};
        chk(q0.x>-.30&&q0.x<1.30&&q0.y>-.48&&q0.y<1.12&&q0.z<z);
        // For every given interior feature, reconstruct its location from shifting viewpoint.
        V feature{.35+.3*u(rng),.3+.4*u(rng),z*.5};
        for(int j=0;j<4;j++){
            V camera{.1+.8*u(rng),.1+.8*u(rng),-1-4*u(rng)};
            double d0=-camera.z/(feature.z-camera.z);
            V pane{camera.x+d0*(feature.x-camera.x),camera.y+d0*(feature.y-camera.y),0};
            V ray{feature.x-camera.x,feature.y-camera.y,feature.z-camera.z};
            double m=feature.z/ray.z;
            double error=std::hypot(pane.x+m*ray.x-feature.x,pane.y+m*ray.y-feature.y);
            stable=std::max(stable,error);chk(error<1e-12);
        }
    }
    std::set<std::array<float,4>> seen;
    for(int k=0;k<60;k++){
        auto s=style(997+47*k);chk(seen.insert(s).second);chk(s==style(997+47*k));
        float prev=0;
        for(int j=0;j<=100;j++){float v=dusk_amount(j/100.f,s[0]);chk(v>=prev-1e-7f && v<=1);prev=v;}
        chk(dusk_amount(0,s[0])==0);chk(dusk_amount(1,s[0])==1);
    }
    volatile float sink=0;
    auto a=std::chrono::steady_clock::now();
    for(int i=0;i<20000;i++)for(int j=0;j<60;j++){auto s=style(997+47*j);sink=sink+dusk_amount(float(i%200)/200.f,s[0]);}
    auto b=std::chrono::steady_clock::now();
    std::cout<<"checks="<<checks<<" failures="<<bad<<" max_room_plane_error="<<err<<" max_fixed_feature_reprojection="<<stable<<" 60_schedule_math_ms="<<std::chrono::duration<double,std::milli>(b-a).count()/20000<<" sink="<<sink<<"\n";
    return bad?1:0;
}
