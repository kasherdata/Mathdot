#include "mathdot_segment_distance_math.h"
#include "tests/mathdot_segment_distance_fixtures_0.h"
#include "tests/mathdot_segment_distance_fixtures_1.h"
#include "tests/mathdot_segment_distance_fixtures_2.h"
#include "tests/mathdot_segment_distance_fixtures_3.h"
#include <iostream>
#include <limits>
#include <cfenv>
using namespace mathdot_segment_distance;
int main(){
 uint64_t tested=0,accepted=0,refused=0,unsupported=0,bad=0;
 auto test=[&](const TestMathdotSegmentDistance::Fixture &f){auto r=query(f.p,true,f.abs,f.rel);tested++;if(r.status==SegmentStatus::OK||r.status==SegmentStatus::REFUSED_TOLERANCE){
   bad+=r.distance.lo>f.lo||r.distance.hi<f.hi||r.midpoint<r.distance.lo||r.midpoint>r.distance.hi||r.candidate_count>6||r.certificate_count>2;
   if(r.status==SegmentStatus::OK){accepted++;bad+=r.radius>f.abs+f.rel*r.distance.lo;}else refused++;
 }else{unsupported++;bad+=r.status!=SegmentStatus::UNSUPPORTED_ARITHMETIC;}};
 for(auto &f:TestMathdotSegmentDistance::fixtures_0)test(f);
 for(auto &f:TestMathdotSegmentDistance::fixtures_1)test(f);
 for(auto &f:TestMathdotSegmentDistance::fixtures_2)test(f);
 for(auto &f:TestMathdotSegmentDistance::fixtures_3)test(f);
 int witnesses=0;
 for(double L:{1.,10.,100.,1000.,10000.,100000.,1000000.})for(double z:{0.,1.}){
  Points p={0,0,0,L,0,0,0,-1,z,L,1,z};auto r=query(p,true,1e-7,0.0);bad+=r.status!=SegmentStatus::OK||r.distance.lo>z||r.distance.hi<z||r.radius>1e-7;witnesses++;
 }
 Points p={0,0,0,1000000,0,0,0,-1,0,1000000,1,0};
 int initial=std::fegetround();bool mode=false;
 if(initial==FE_TONEAREST&&std::fesetround(FE_DOWNWARD)==0){
  auto r=query(p,true,1e-7,0.0);mode=r.status==SegmentStatus::UNSUPPORTED_ARITHMETIC&&std::fegetround()==FE_DOWNWARD;std::fesetround(initial);
 }
 bad+=!mode;
 std::cout<<"{\"tested\":"<<tested<<",\"accepted\":"<<accepted<<",\"refused\":"<<refused<<",\"unsupported\":"<<unsupported<<",\"witnesses\":"<<witnesses<<",\"fenv_refused\":"<<mode<<",\"failures\":"<<bad<<"}\n";return bad?1:0;
}
