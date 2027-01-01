// SPDX-License-Identifier: MIT
#include "../inertial_core.h"
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <random>
#include <vector>
using namespace md_loco;
int checks=0,failed=0;
double worst_p=0,worst_w=0,worst_s=0,worst_pos_jump=0,worst_rot_jump=0,worst_change=0;
void check(bool ok,const char* message){++checks;if(!ok){++failed;if(failed<=20)std::fprintf(stderr,"FAIL %s\n",message);}}
Pose clip(int c,int b,double t){
 double q=.11*b, a=.32+.07*c;
 V p{.018*std::sin(t*(2+c*.3)+q)+.025*c,.015*std::cos(1.7*t+q)+.04*b,.012*std::sin(2.3*t-q)};
 V r{a*std::sin((1.5+.2*c)*t+q),.18*std::cos(t+q)+.12*c,.10*std::sin(2*t+q)};
 return {p,{.02*std::sin(3*t+q),.02*std::cos(t+q),.01*std::sin(t)},expq(r)};
}
int main(){
 std::mt19937 rng(93117);std::uniform_real_distribution<double> u(-1,1);
 for(int n=0;n<3000;++n){
  V r{u(rng),u(rng),u(rng)},v{u(rng),u(rng),u(rng)};
  double angle=n%5==0?PI-1e-10:std::abs(u(rng))*PI;r=r*(angle/std::max(r.len(),1e-12));
  Q q=expq(r);
  V d=inverse_left(r,v);
  auto measured=logq(expq(r+d*1e-7)*q.inverse())/1e-7;
  check((measured-v).len()<1e-6,"SO3 spatial rate Jacobian finite difference");
  check(logq(Q{-q.x,-q.y,-q.z,-q.w}).dot(logq(q))>=0,"quaternion sign invariant");
  check(logq(q).len()<=PI+1e-12,"principal angle");
 }
 for(int hz:{30,60,120}){
  double dt=1.0/hz;
  for(int n=0;n<32;++n){
   State st;int c=0,remaining=0;double t=0;
   Pose previous, now;
   Vel prior;
   for(int f=0;f<600;++f){
    if(f>5 && (remaining<=0 || (f%17==0&&remaining>0))){
     c=(c+1+rng()%5)%6;t=.6+u(rng)*.4;remaining=4+rng()%65;
     check(st.request(.28),"switch request accepted");
    }else --remaining;
    int stage=st.stage;
    now=st.sample(clip(c,n,t),dt);
    check(valid(now),"finite output");
    if(f>1){
     Vel a=diff(now,previous,dt);
     double pj=(now.p-previous.p).len(),rj=logq(now.q*previous.q.inverse()).len();
     worst_pos_jump=std::max(worst_pos_jump,pj);
     worst_rot_jump=std::max(worst_rot_jump,rj);
     worst_change=std::max(worst_change,(a.angular-prior.angular).len());
     if(stage==1||stage==2){
      worst_p=std::max(worst_p,(a.p-prior.p).len());worst_s=std::max(worst_s,(a.scale-prior.scale).len());worst_w=std::max(worst_w,(a.angular-prior.angular).len());
      check((a.p-prior.p).len()<1e-10,"position speed continuity");
      check((a.scale-prior.scale).len()<1e-10,"log-scale speed continuity");
      check((a.angular-prior.angular).len()<1e-9,"angular speed continuity");
     }
     prior=a;
    }else if(f==1)prior=diff(now,previous,dt);
    previous=now;t+=dt;
   }
   // After sufficient uninterrupted time offset is exactly zero.
   for(int f=0;f<hz*2;++f){auto target=clip(c,n,t);now=st.sample(target,dt);t+=dt;if(f>hz){check((now.p-target.p).len()<1e-12,"exact settle translation");check(logq(now.q*target.q.inverse()).len()<1e-12,"exact settle quaternion");}}
  }
 }
 std::printf("switch max velocity errors position %.9g m/s, angular %.9g rad/s, scale %.9g /s\n",worst_p,worst_w,worst_s);
 std::printf("all-frame maxima position step %.9g m, angular step %.9g rad, angular speed delta %.9g rad/s\n",worst_pos_jump,worst_rot_jump,worst_change);
 for(int actors:{1,10,50}){
  std::vector<State> ss(actors*64);for(auto &st:ss){st.sample(clip(0,0,0),1./60);st.sample(clip(0,0,1./60),1./60);}
  auto start=std::chrono::steady_clock::now();double sink=0;
  for(int i=0;i<600;++i){
   for(size_t j=0;j<ss.size();++j){if(i%17==0)ss[j].request(.25);sink+=ss[j].sample(clip(i/17%6,j%64,i/60.0),1./60).p.x;}
  }
  double ms=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-start).count()/600;
  std::printf("core actors=%d bones=64 mean ms/frame %.6f checksum %.9g\n",actors,ms,sink);
 }
 // Coarse-distance reduced explicit subset (16 bones for 50 actors).
 std::vector<State> ss(50*16);double sink=0;auto start=std::chrono::steady_clock::now();
 for(int i=0;i<600;++i){for(size_t j=0;j<ss.size();++j){if(i%17==2)ss[j].request(.25);sink+=ss[j].sample(clip(i/17%6,j%16,i/60.0),1./60).p.x;}}
 std::printf("core actors=50 bones=16 mean ms/frame %.6f checksum %.9g\n",std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-start).count()/600,sink);
 std::printf("CHECKS %d FAILURES %d\n",checks,failed);return failed?1:0;
}

