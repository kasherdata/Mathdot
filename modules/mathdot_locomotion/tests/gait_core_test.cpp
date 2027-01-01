// SPDX-License-Identifier: MIT
#include "../gait_core.h"
#include <cstdio>
#include <random>
#include <chrono>
#include <algorithm>
using namespace md_loco;
int main(){
 std::mt19937 rng(93);std::uniform_real_distribution<double> u(-1,1);
 int checks=0,fail=0;
 auto check=[&](bool v){++checks;if(!v)++fail;};
 double max_l=0,max_reach=0,max_yaw_delta=0;
 for(int i=0;i<50000;++i){
  double l1=.25+.15*std::abs(u(rng)),l2=.25+.15*std::abs(u(rng));
  V hip{u(rng),u(rng),u(rng)},dir{u(rng),u(rng),u(rng)},pole{u(rng),u(rng),u(rng)};
  dir=dir/dir.len();
  double d=std::abs(l1-l2)+(l1+l2-std::abs(l1-l2))*(.001+.998*std::abs(u(rng)));
  V target=hip+dir*d;
  auto r=solve_leg(hip,hip+pole*l1,target,pole,l1,l2);
  check(r.valid&&r.feasible);
  double a=std::abs((r.knee-hip).len()-l1),b=std::abs((r.foot-r.knee).len()-l2);
  max_l=std::max({max_l,a,b});max_reach=std::max(max_reach,(r.foot-target).len());
  check(a<1e-10&&b<1e-10&&(r.foot-target).len()<1e-10);
  auto impossible=solve_leg(hip,hip+pole*l1,hip+dir*(l1+l2+.1),pole,l1,l2);
  check(impossible.valid&&!impossible.feasible);
  check((impossible.foot-hip).len()<=l1+l2+1e-10);
 }
 for(int i=0;i<36000;++i){
  double theta=2*PI*i/36000,pos=2*PI*(i+1)/36000;
  V dir{std::sin(theta),0,-std::cos(theta)},next{std::sin(pos),0,-std::cos(pos)};
  V w=direction_weights(dir);
  check(std::abs(w.x+w.y+w.z-1)<1e-12&&w.x>=0&&w.y>=0&&w.z>=0);
  max_yaw_delta=std::max(max_yaw_delta,std::abs(pelvis_yaw(dir)-pelvis_yaw(next)));
  check(std::abs(pelvis_yaw(dir)-pelvis_yaw(next))<.001);
 }
 int limited=0;
 for(int i=0;i<=10000;++i){
  double speed=.001+i*.0008;
  auto s=stride(speed,2.7);
  if(speed>.015){check(s.rate>=.55&&s.rate<=1.55&&s.length>=.55&&s.length<=1.4);if(s.limited)++limited;else check(std::abs(s.rate*s.length-speed/2.7)<1e-6);}
 }
 for(int actors:{1,10,50}){
  double digest=0;auto t=std::chrono::steady_clock::now();
  for(int k=0;k<20000;++k)for(int a=0;a<actors;++a){
   double theta=(a+k*.002),d=std::sin(theta)*.35;V hip{0,.73,0},target{d,.1,.2*std::cos(theta)};
   auto r=solve_leg(hip,{0,.4,-.2},target,{0,0,-1},.4,.37);auto s=solve_leg(hip,{0,.4,-.2},{-d,.1,-.2*std::cos(theta)},{0,0,-1},.4,.37);
   digest+=r.knee.x+s.knee.z+stride(2+std::sin(theta),2.7).rate+pelvis_yaw({std::sin(theta),0,std::cos(theta)});
  }
  double ms=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-t).count()/20000;
  std::printf("gait core actors %d ms/batch %.8f checksum %.5f\n",actors,ms,digest);
 }
 std::printf("max leg length error %.12g m reach error %.12g m, max yaw delta %.8g rad, limited ratios %d\n",max_l,max_reach,max_yaw_delta,limited);
 std::printf("CHECKS %d FAILURES %d\n",checks,fail);return fail?1:0;
}

