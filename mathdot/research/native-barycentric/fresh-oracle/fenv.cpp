#include <cfenv>
#include <cstdio>
#include <immintrin.h>
#include "mathdot_triangle_barycentric_math.h"
int main(){
 using namespace mathdot_barycentric;
 Points p{0,0,0,1e9,0,0,1e9,1,0,7.5e8,.25,0};
 int fail=0;
 auto q=query(p,true,1e-6);if(q.status!=BaryStatus::OK)++fail;
 unsigned csr=_mm_getcsr(); int mode=std::fegetround();
 std::fesetround(FE_DOWNWARD);
 if(query(p,true,1e-6).status!=BaryStatus::UNSUPPORTED_ARITHMETIC)++fail;
 std::fesetround(mode);_mm_setcsr(csr);
 _mm_setcsr(csr|0x8000u);
 if(query(p,true,1e-6).status!=BaryStatus::UNSUPPORTED_ARITHMETIC)++fail;
 _mm_setcsr(csr);
 _mm_setcsr((csr&~0x6000u)|0x4000u);
 if(query(p,true,1e-6).status!=BaryStatus::UNSUPPORTED_ARITHMETIC)++fail;
 _mm_setcsr(csr);
 if(query(p,true,1e-6).status!=BaryStatus::OK)++fail;
 std::printf("BARY_FENV failures=%d restored=%d\n",fail,int(_mm_getcsr()==csr));
 return fail;
}
