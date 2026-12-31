#include "meshoptimizer.h"
#include <string.h>
extern "C" size_t simp(unsigned*d,const unsigned*i,size_t n,const float*p,size_t v,const float*a,const float*w,size_t t,unsigned o,float*e){return meshopt_simplifyWithAttributes(d,i,n,p,v,12,a,12,w,3,0,t,1.f,o,e);}
extern "C" size_t upd(unsigned*i,size_t n,float*p,size_t v,float*a,const float*w,size_t t,unsigned o,float*e){return meshopt_simplifyWithUpdate(i,n,p,v,12,a,12,w,3,0,t,1.f,o,e);}
