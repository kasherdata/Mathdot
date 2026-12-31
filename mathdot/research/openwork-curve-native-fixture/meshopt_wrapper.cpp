#include "meshoptimizer.h"
extern "C" size_t simplify(unsigned int*dst,const unsigned int*idx,size_t n,const float*p,size_t v,const float*a,const float*w,size_t target,float*err){
 return meshopt_simplifyWithAttributes(dst,idx,n,p,v,12,a,12,w,3,nullptr,target,1.f,0,err);
}
