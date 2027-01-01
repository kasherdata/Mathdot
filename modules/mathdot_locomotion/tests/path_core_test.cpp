// SPDX-License-Identifier: MIT
#include "../path_core.h"
#include <cstdio>
#include <random>
#include <chrono>
#include <vector>
using namespace md_loco;
int main(){
 int checks=0,fail=0;
 auto check=[&](bool c){++checks;if(!c)++fail;};
 double max_stop=0;
 for(int hz:{30,60,120})for(int avail:{0,63})for(int side=0;side<2;++side){
  double dt=1./hz;PathPlan p;V pos{},face{0,0,-1};
  for(int i=0;i<8;++i)check(p.update(pos,{}, {},face,dt,3,avail,4));
  check(p.mode==PATH_IDLE&&p.clip==CLIP_IDLE);
  V dir{side?1.:0.,0,side?0.:-1.};
  // Exactly one free foot: choose it rather than preferred alternation.
  int mask=side?1:2;
  check(p.update(pos,dir*1.4,dir*1.4,face,dt,mask,avail,4));
  check(p.mode==PATH_START&&p.free_side==side);
  check(p.clip==(avail?CLIP_START_L+side:CLIP_WALK));
  check(p.step_direction.dot(dir)>.99999);
  if(!avail)check(std::abs(p.phase-(side?p.phase_r:p.phase_l))<1e-12);
  for(int i=0;i<hz;++i){pos=pos+dir*(1.4*dt);check(p.update(pos,dir*1.4,dir*1.4,face,dt,3,avail,4));}
  check(p.mode==PATH_CRUISE);
  V v=dir*1.4;check(p.update(pos,v,{},face,dt,3,avail,4));check(p.mode==PATH_STOP);
  V expected=pos+dir*(1.4*1.4/8);
  check((p.stop_target-expected).len()<1e-12);
  check(p.clip==(avail?CLIP_STOP_L+p.free_side:CLIP_WALK));
  double speed=1.4;
  for(int i=0;i<hz;++i){
   double stop_step=std::min(dt,speed/4.0),next_speed=std::max(0.,speed-4*stop_step);
   pos=pos+dir*((speed+next_speed)*.5*stop_step);speed=next_speed;
   check(p.update(pos,dir*speed,{},face,dt,3,avail,4));
  }
  max_stop=std::max(max_stop,(pos-expected).len());check((pos-expected).len()<1e-12);
  check(p.mode==PATH_IDLE);
  V newface{1,0,0};
  check(p.update(pos,{}, {},newface,dt,3,avail,4));check(p.mode==PATH_TURN);
  int initial_serial=p.step_serial,first=p.free_side;
  check(p.clip==(avail?CLIP_TURN_L+first:CLIP_WALK));
  bool second=false;
  for(int i=0;i<hz;++i){check(p.update(pos,{}, {},newface,dt,3,avail,4));if(p.step_serial==initial_serial+1){second=true;check(p.free_side==1-first);}}
  check(second&&p.mode==PATH_IDLE);
 }
 // Nonfinite or invalid input is rejected; state does not update.
 PathPlan invalid;check(!invalid.update({},{},{},{},.016,0,0,8));check(!invalid.update({},{},{},{0,0,-1},.016,0,64,8));check(!invalid.update({},{},{},{0,0,-1},0,0,0,8));
 std::mt19937 rng(2471);std::uniform_real_distribution<double> u(-1,1);
 for(int trials=0;trials<1000;++trials){
  PathPlan p;V pos;
  for(int i=0;i<120;++i){
   V v{u(rng)*3,0,u(rng)*3},intent=i%15<6?V{}:v,face=unit_planar({u(rng),0,u(rng)});pos=pos+v*.016;
   check(p.update(pos,v,intent,face,.016,rng()%4,rng()%64,8));
   check(p.progress()>=0&&p.progress()<=1&&p.clip>=0&&p.clip<=9&&p.free_side>=0&&p.free_side<=1&&p.stop_target.finite());
   check(p.mode>=PATH_IDLE&&p.mode<=PATH_TURN);
  }
 }
 for(int count:{1,10,50}){
  std::vector<PathPlan> plans(count);double digest=0;auto t=std::chrono::steady_clock::now();
  for(int i=0;i<20000;++i)for(auto &p:plans){
   V v{std::sin(i*.01)*1.7,0,std::cos(i*.01)*1.7};V intent=i%100<50?v:V{};
   p.update({i*.001,0,i*.002},v,intent,{0,0,-1},1./60,3,63,8);digest+=p.clip+p.progress();
  }
  std::printf("path core count %d ms/frame %.8f checksum %.4f\n",count,std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-t).count()/20000,digest);
 }
 std::printf("max prediction error analytic deceleration %.12g m\nCHECKS %d FAILURES %d\n",max_stop,checks,fail);return fail?1:0;
}

