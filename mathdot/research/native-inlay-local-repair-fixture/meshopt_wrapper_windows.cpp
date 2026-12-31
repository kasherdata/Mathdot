#include "meshoptimizer.h"
#if defined(_WIN32)
#define FIXTURE_EXPORT __declspec(dllexport)
#else
#define FIXTURE_EXPORT
#endif
extern "C" FIXTURE_EXPORT size_t simplify(unsigned int*dst,const unsigned int*idx,size_t n,const float*p,size_t v,const float*a,const float*w,const unsigned char*lock,size_t target,float*err){return meshopt_simplifyWithAttributes(dst,idx,n,p,v,12,a,24,w,6,lock,target,1.f,meshopt_SimplifyLockBorder,err);}
