#include "meshoptimizer.h"
extern "C" size_t sel(unsigned*d,const unsigned*i,size_t n,const float*p,size_t v,const float*a,const float*w,size_t t,unsigned o,float*e){return meshopt_simplifyWithAttributes(d,i,n,p,v,12,a,28,w,7,0,t,1.f,o,e);}
extern "C" size_t upd(unsigned*i,size_t n,float*p,size_t v,float*a,const float*w,size_t t,unsigned o,float*e){return meshopt_simplifyWithUpdate(i,n,p,v,12,a,28,w,7,0,t,1.f,o,e);}
