// SPDX-License-Identifier: MIT
#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
namespace mathdot_windows {
inline uint32_t next_lane(uint32_t v) { return (v * 251u + 13849u) % 65521u; }
inline std::array<float,4> style(uint32_t seed) {
    uint32_t v = seed % 65521u;
    std::array<float,4> s{};
    for (float &x : s) { v = next_lane(v); x = float(v) / 65521.f; }
    return s;
}
inline float smooth(float a,float b,float x) {
    const float t = std::clamp((x-a)/(b-a),0.f,1.f); return t*t*(3.f-2.f*t);
}
inline float dusk_amount(float dusk, float schedule) {
    return smooth(.10f+.65f*schedule,.22f+.65f*schedule,dusk);
}
struct V { double x,y,z; };
struct Hit { V p; double t; int face; };
inline Hit intersect_room(V p,V d,double depth) {
    const double lo[3]={-.30,-.48,0},hi[3]={1.30,1.12,depth};
    const double q[3]={p.x,p.y,p.z},r[3]={d.x,d.y,d.z};
    double t=1e30; int face=-1;
    for(int j=0;j<3;j++) {
        if(std::abs(r[j])<1e-12) continue;
        double h=((r[j]>0?hi[j]:lo[j])-q[j])/r[j];
        if(h>=0 && h<t){t=h;face=j*2+(r[j]>0);}
    }
    return {{p.x+t*d.x,p.y+t*d.y,p.z+t*d.z},t,face};
}
}
