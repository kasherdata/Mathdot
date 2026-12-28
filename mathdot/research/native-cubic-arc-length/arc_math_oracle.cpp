#include "mathdot_cubic_arc_length_math.h"
#include "tests/mathdot_cubic_arc_length_fixtures.h"
#include <chrono>
#include <iostream>
#include <iomanip>
#include <limits>
#include <cfenv>
#include <xmmintrin.h>
using namespace mathdot_cubic_arc_length;
int main(){
 if(!arc_supported_arithmetic()){std::cerr<<"UNSUPPORTED";return 2;}
 uint64_t checks=0,bad=0,nodes[2]={},refs[2]={};double elapsed[2]={};
 for(int mode=0;mode<2;mode++){
  auto start=std::chrono::steady_clock::now();
  for(auto &f:TestMathdotCubicArcLength::fixtures){
   auto r=query(f.p,true,f.tolerance,0.,20,20001,mode!=0);
   checks++;nodes[mode]+=r.nodes;
   bad+=r.status!=ArcStatus::OK||r.radius>f.tolerance||r.nodes>20001;
   if(r.status==ArcStatus::OK){refs[mode]++;bad+=r.length.lo>f.reference+1e-8||r.length.hi<f.reference-1e-8;}
  }
  elapsed[mode]=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-start).count();
 }
 for(auto &f:TestMathdotCubicArcLength::fixtures){
  auto r=query(f.p,true,.2*f.tolerance,1e-6,20,20001,true);
  checks++;bad+=r.status!=ArcStatus::OK||r.radius>.2*f.tolerance+1e-6*r.length.lo||r.length.lo>f.reference+1e-8||r.length.hi<f.reference-1e-8;
 }
 Points loop{0,0,0,1,1,0,-1,1,0,0,0,0};
 for(int exp:{-1000,-700,-300,-100,0,100,300,700,1000}){
  Points p=loop;for(auto &x:p)x=std::ldexp(x,exp);
  auto z=query(p,true,0,1e-5,20,20001,true);checks++;
  bad+=z.status!=ArcStatus::OK||std::ldexp(z.length.lo,-exp)>2.036693895484153+1e-12||std::ldexp(z.length.hi,-exp)<2.036693895484153-1e-12;
 }
 const int initial=std::fegetround();bool down_ok=false,ftz_ok=false,up_ok=false,restore_ok=false;
 if(initial==FE_TONEAREST&&std::fesetround(FE_DOWNWARD)==0){
  const auto z=query(loop,true,1e-5,0.,20,20001,true);
  down_ok=z.status==ArcStatus::UNSUPPORTED_ARITHMETIC&&std::fegetround()==FE_DOWNWARD;
  std::fesetround(initial);
 }
 const unsigned csr=_mm_getcsr(), mask=(1u<<6)|(1u<<15)|(3u<<13);
 unsigned ftz=(csr&~(1u<<6))|(1u<<15);
 _mm_setcsr(ftz);auto z=query(loop,true,1e-5,0.,20,20001,true);
 ftz_ok=z.status==ArcStatus::UNSUPPORTED_ARITHMETIC&&((_mm_getcsr()&mask)==(ftz&mask));_mm_setcsr(csr);
 unsigned upward=(csr&~(3u<<13))|(2u<<13);
 _mm_setcsr(upward);z=query(loop,true,1e-5,0.,20,20001,true);
 up_ok=z.status==ArcStatus::UNSUPPORTED_ARITHMETIC&&((_mm_getcsr()&mask)==(upward&mask));_mm_setcsr(csr);
 restore_ok=_mm_getcsr()==csr && std::fegetround()==initial;bad+=!down_ok+!ftz_ok+!up_ok+!restore_ok;
 std::cout<<std::setprecision(17)<<"{\"checks\":"<<checks<<",\"failures\":"<<bad<<",\"ordinary_nodes\":"<<nodes[0]<<",\"projected_nodes\":"<<nodes[1]<<",\"ordinary_ms\":"<<elapsed[0]<<",\"projected_ms\":"<<elapsed[1]<<",\"ordinary_accepted\":"<<refs[0]<<",\"projected_accepted\":"<<refs[1]<<",\"down_refused\":"<<down_ok<<",\"ftz_refused\":"<<ftz_ok<<",\"upward_refused\":"<<up_ok<<",\"restored\":"<<restore_ok<<"}\n";
 return bad?1:0;
}
