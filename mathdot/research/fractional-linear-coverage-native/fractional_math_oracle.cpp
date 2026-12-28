#include "mathdot_coverage_mask_math.h"
#include <cstdint>
#include <iostream>
#include <algorithm>
using namespace MathdotCoverageMaskMath;
static uint32_t units(uint16_t b) {
 const uint32_t e=b>>10,f=b&1023; return e==0?f:(1024U+f)<<(e-1);
}
static uint16_t oracle(uint32_t s,uint32_t shift) {
 uint64_t target=uint64_t(s)<<24,den=uint64_t(255)<<shift;
 uint16_t lo=0,hi=0x3c00;
 while(hi-lo>1) {
  auto m=uint16_t((lo+hi)/2);
  if(uint64_t(units(m))*den<=target)lo=m;else hi=m;
 }
 const auto a=target-uint64_t(units(lo))*den;
 const auto z=uint64_t(units(hi))*den-target;
 return a<z||(a==z&&!(lo&1))?lo:hi;
}
int main() {
 uint64_t n=0,bad=0;
 auto check=[&](uint32_t s,uint32_t shift){++n;bad+=oracle(s,shift)!=fractional_coverage_half_rne(s,shift);};
 for(uint32_t shift=0;shift<=7;shift++)
  for(uint32_t sum=0;sum<=(255U<<shift);sum++)check(sum,shift);
 uint32_t rng=0x42ac8e6dU;
 for(uint32_t shift=0;shift<=24;shift++) {
  uint64_t d=uint64_t(255)<<shift;
  for(uint16_t b=0;b<0x3c00;b++) {
   uint64_t s=(uint64_t(units(b))+units(b+1))*d/(1ULL<<25);
   for(int t=-2;t<=2;t++) {
    int64_t z=int64_t(s)+t;
    if(z>=0&&uint64_t(z)<=d)check(uint32_t(z),shift);
   }
  }
  for(int i=0;i<4096;i++){rng=rng*1664525U+1013904223U;check(uint32_t(uint64_t(rng)%(d+1)),shift);}
 }
 std::cout<<"{\"checks\":"<<n<<",\"mismatches\":"<<bad<<"}\n";
 return bad?1:0;
}
