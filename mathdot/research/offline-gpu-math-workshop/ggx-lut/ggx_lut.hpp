#pragma once
#include <cmath>
#include <cstdint>
#ifdef __HIPCC__
#define HD __host__ __device__
#else
#define HD
#endif
template<class T> struct Pair { T a,b; };
template<class T> struct Sample { T u,c,s; };
template<class T> HD inline T root(T x) { return sqrt(x); }
template<class T> HD inline T max0(T x) { return x > T(0) ? x : T(0); }
template<class T> HD inline Pair<T> ggx_lut(T nv,T rough,const Sample<T>* samples,int n) {
    const T a2=rough*rough*rough*rough;
    const T vx=root(max0(T(1)-nv*nv));
    const T gv=root(a2+(T(1)-a2)*nv*nv);
    T A=0,B=0;
    for(int i=0;i<n;++i) {
        const Sample<T> q=samples[i];
        const T den=T(1)-q.u+a2*q.u;
        const T hz=root((T(1)-q.u)/den);
        const T hxy=root(a2*q.u/den);
        const T hv=vx*hxy*q.c+nv*hz;
        const T nl=T(2)*hv*hz-nv;
        if(nl<=T(0)||hv<=T(0)) continue;
        const T gl=root(a2+(T(1)-a2)*nl*nl);
        const T g2=T(2)*nv*nl/(nl*gv+nv*gl);
        const T f=T(1)-(hv>T(1)?T(1):hv);
        const T fc=f*f*f*f*f;
        const T weight=g2*hv/(nv*hz);
        A+=(T(1)-fc)*weight; B+=fc*weight;
    }
    return {A/T(n),B/T(n)};
}
#undef HD
