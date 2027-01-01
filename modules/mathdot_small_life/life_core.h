// SPDX-License-Identifier: MIT
#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <vector>
namespace md_life {
constexpr double PI=3.141592653589793;
struct V{double x=0,y=0,z=0;V operator+(V a)const{return {x+a.x,y+a.y,z+a.z};}V operator-(V a)const{return {x-a.x,y-a.y,z-a.z};}V operator*(double a)const{return {x*a,y*a,z*a};}V operator/(double a)const{return (*this)*(1/a);}};
inline double dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
inline double norm(V a){return std::sqrt(dot(a,a));}
inline bool finite(V a){return std::isfinite(a.x)&&std::isfinite(a.y)&&std::isfinite(a.z);}
inline V unit(V a){double n=norm(a);return n>1e-9?a/n:V{};}
inline V limit(V a,double n){double m=norm(a);return m>n?a*(n/m):a;}
inline double clamp(double x,double a,double b){return std::max(a,std::min(b,x));}
inline double wrap(double x){return std::remainder(x,2*PI);}
struct Box{V low,high;bool valid()const{return finite(low)&&finite(high)&&high.x-low.x>.05&&high.y-low.y>.01&&high.z-low.z>.05&&high.x-low.x<=10000&&high.y-low.y<=10000&&high.z-low.z<=10000;}bool contains(V p)const{return p.x>=low.x&&p.y>=low.y&&p.z>=low.z&&p.x<=high.x&&p.y<=high.y&&p.z<=high.z;}V clip(V p)const{return {clamp(p.x,low.x,high.x),clamp(p.y,low.y,high.y),clamp(p.z,low.z,high.z)};}};
inline bool segment_box(V a,V b,Box box){V d=b-a;double lo=0,hi=1;double s[]={a.x,a.y,a.z},v[]={d.x,d.y,d.z},mn[]={box.low.x,box.low.y,box.low.z},mx[]={box.high.x,box.high.y,box.high.z};for(int k=0;k<3;k++){if(std::abs(v[k])<1e-10){if(s[k]<mn[k]||s[k]>mx[k])return false;}else{double t0=(mn[k]-s[k])/v[k],t1=(mx[k]-s[k])/v[k];if(t0>t1)std::swap(t0,t1);lo=std::max(lo,t0);hi=std::min(hi,t1);if(lo>hi)return false;}}return true;}
enum Species{GULL,PIGEON,RAT,CAT,BUTTERFLY,FISH,FLY,BAT,COUNT};
enum State{WANDER,REST,APPROACH,PERCHED,FLEE,FEED};
enum Stimulus{PERSON,NOISE,LIGHT,SPELL};
struct Config{double speed,burst,accel,turn,flap,rest_chance,perch_chance;bool ground,wing,swim;};
inline constexpr std::array<Config,COUNT> config={{{2.8,5.6,5.5,3.0,2.8,.0,.22,false,true,false},{1.4,4.5,6.8,4.8,5.4,.0,.36,false,true,false},{.85,2.4,7.0,8.,0,.16,0,true,false,false},{.55,1.7,4.2,5.,0,.31,0,true,false,false},{.48,1.2,3.8,6.,5.1,.0,.34,false,true,false},{.48,1.6,3.2,5.,0,.0,0,false,false,true},{.76,2.2,9.,9.,12.,.0,.24,false,true,false},{2.1,4.7,7.,6.,6.4,.0,.12,false,true,false}}};
struct RNG{uint32_t s=1;double next(){s^=s<<13;s^=s>>17;s^=s<<5;return double(s)/4294967296.;}};
struct Edge{V a,b;};
struct Agent{
 RNG rng;V pos,prev,vel,target,threat;double size=1,yaw=0,prev_yaw=0,pitch=0,prev_pitch=0,flap=0,prev_flap=0,roll=0,prev_roll=0,fold=0,prev_fold=0,phase=0,clock=0,timer=0,pace=1,bank=0;
 int state=WANDER,perch=-1;bool ground_foraging=false;uint64_t decisions=0,landings=0,reacts=0,avoidances=0;
};
struct Habitat{
 int species=0;Box bounds;std::vector<Agent> agents;std::vector<Edge> edges;std::vector<Box> blockers;std::vector<int> occupancies;
 double elapsed=0;
 std::array<int,1024> cell_head{};std::vector<int> cell_next;
 static int bucket(int x,int y,int z){return int((uint32_t(x)*73856093u^uint32_t(y)*19349663u^uint32_t(z)*83492791u)&1023u);}
 double spacing()const{constexpr double radii[]={.45,.30,.20,.38,.09,.19,.035,.22};return radii[species];}
 void make_grid(){cell_head.fill(-1);cell_next.resize(agents.size());double r=spacing();for(int j=0;j<int(agents.size());j++){auto p=agents[j].pos;int c=bucket(int(std::floor((p.x-bounds.low.x)/r)),int(std::floor((p.y-bounds.low.y)/r)),int(std::floor((p.z-bounds.low.z)/r)));cell_next[j]=cell_head[c];cell_head[c]=j;}}
 V separate(const Agent&a,int index)const{double r=spacing();V result{};int x=int(std::floor((a.pos.x-bounds.low.x)/r)),y=int(std::floor((a.pos.y-bounds.low.y)/r)),z=int(std::floor((a.pos.z-bounds.low.z)/r));int seen[27],nseen=0,visited=0;for(int dx=-1;dx<=1;dx++)for(int dy=-1;dy<=1;dy++)for(int dz=-1;dz<=1;dz++){int c=bucket(x+dx,y+dy,z+dz);bool duplicate=false;for(int q=0;q<nseen;q++)if(seen[q]==c)duplicate=true;if(duplicate)continue;seen[nseen++]=c;for(int j=cell_head[c];j>=0&&visited<24;j=cell_next[j]){visited++;if(j==index)continue;V d=a.pos-agents[j].prev;double len=norm(d);if(len<r){if(len<1e-7){d={index<j?1.:-1.,0,0};len=.001;}result=result+unit(d)*(1-len/r);}}}return result;}
 bool blocked(V a,V b)const{for(auto&box:blockers)if(segment_box(a,b,box))return true;return false;}
 V random_point(Agent &a) const{
  V p{};for(int k=0;k<8;k++){double r1=a.rng.next(),r2=a.rng.next(),r3=a.rng.next();p={bounds.low.x+(bounds.high.x-bounds.low.x)*(.07+.86*r1),bounds.low.y+(bounds.high.y-bounds.low.y)*(.08+.84*r2),bounds.low.z+(bounds.high.z-bounds.low.z)*(.07+.86*r3)};
  if(config[species].ground)p.y=bounds.low.y;
  if(species==PIGEON&&a.ground_foraging)p.y=bounds.low.y;
  if(!blocked(p,p))return p;}return a.pos;
 }
 void release(Agent &a){if(a.perch>=0&&a.perch<int(occupancies.size()))occupancies[a.perch]=0;a.perch=-1;}
 void wander(Agent &a){release(a);a.state=WANDER;a.ground_foraging=species==PIGEON&&a.rng.next()<.42;a.target=random_point(a);a.timer=1.+a.rng.next()*(species==FLY?1.6:species==CAT?7.:4.8);++a.decisions;}
 bool init(int k,int n,Box b,uint32_t seed){
  if(k<0||k>=COUNT||n<1||n>512||!b.valid())return false;
  species=k;bounds=b;agents.resize(n);
  for(int i=0;i<n;i++){Agent &a=agents[i];a=Agent{};a.rng.s=(seed^((uint32_t(i)+1)*0x9e3779b9u));if(!a.rng.s)a.rng.s=1;
   a.size=.85+.32*a.rng.next();a.pace=.8+.45*a.rng.next();a.phase=2*PI*a.rng.next();a.yaw=a.prev_yaw=2*PI*a.rng.next();a.pos={(b.low.x+b.high.x)*.5,b.low.y,(b.low.z+b.high.z)*.5};a.ground_foraging=k==PIGEON&&i%3==0;a.pos=random_point(a);a.prev=a.pos;a.target=random_point(a);a.timer=.7+4*a.rng.next();}return true;
 }
 bool set_edges(const std::vector<Edge>&e){if(e.size()>256)return false;for(auto &x:e)if(!finite(x.a)||!finite(x.b)||norm(x.a-x.b)<.04||!bounds.contains(x.a)||!bounds.contains(x.b))return false;for(auto&a:agents){if(a.state==PERCHED||a.state==APPROACH)wander(a);a.perch=-1;}edges=e;occupancies.assign(e.size(),0);return true;}
 bool set_blockers(const std::vector<Box>&b){if(b.size()>32)return false;for(auto &x:b)if(!x.valid())return false;for(auto &x:b)for(auto &a:agents)if(x.contains(a.pos))return false;blockers=b;return true;}
 bool edge(Agent &a){if(edges.empty())return false;int n=int(edges.size()),start=int(a.rng.next()*n);for(int j=0;j<n;j++){int k=(start+j)%n;if(occupancies[k])continue;auto e=edges[k];V p=e.a+(e.b-e.a)*(.15+.7*a.rng.next());if(blocked(p,p))continue;if(norm(p-a.pos)>.1){a.perch=k;occupancies[k]=1;a.target=p;a.state=APPROACH;a.timer=std::max(3.,norm(p-a.pos)/config[species].speed*3.5+2.);a.ground_foraging=false;++a.decisions;return true;}}return false;}
 void scare(Agent &a,V p,double strength,int kind){
  if(kind==LIGHT&&species!=RAT&&species!=BAT&&species!=FLY)return;
  if(kind==NOISE&&species==FISH)strength*=.25;
  if(kind==PERSON&&species==BUTTERFLY)strength*=.55;
  if(strength<.08)return;
  bool already=a.state==FLEE;
  release(a);a.ground_foraging=false;a.state=FLEE;a.threat=p;a.timer=std::max(a.timer,1.+2.2*clamp(strength,0,1));a.timer=std::min(a.timer,4.5);
  V d=unit(a.pos-p);if(norm(d)<.1)d={std::sin(a.yaw),.2,std::cos(a.yaw)};
  if(config[species].ground)d.y=0;
  if(species==GULL||species==PIGEON||species==BAT)d.y=std::max(.4,d.y);
  a.target=bounds.clip(a.pos+unit(d)*(2+config[species].burst*.8));if(config[species].ground)a.target.y=bounds.low.y;
  if(!already)++a.reacts;
 }
 void step(double dt){
  if(!std::isfinite(dt)||dt<=0||dt>.1)return;
  elapsed+=dt;const auto c=config[species];
  for(auto &a:agents)a.prev=a.pos;
  make_grid();
  V center{};int nc=0;if(species==FISH||species==GULL){for(auto &a:agents)if(a.state==WANDER){center=center+a.pos;nc++;}if(nc)center=center/double(nc);}
  for(auto &a:agents){a.prev=a.pos;a.prev_yaw=a.yaw;a.prev_pitch=a.pitch;a.prev_flap=a.flap;a.prev_roll=a.roll;a.prev_fold=a.fold;a.clock+=dt;a.timer-=dt;
   bool idle=a.state==REST||a.state==PERCHED||a.state==FEED;
   if(a.timer<=0){
    if(a.state==APPROACH||idle||a.state==FLEE)wander(a);
    else if(c.rest_chance>0&&a.rng.next()<c.rest_chance){a.state=REST;a.timer=1.2+5*a.rng.next();++a.decisions;}
    else if(species==PIGEON&&a.ground_foraging&&a.rng.next()<.35){a.state=FEED;a.timer=.5+1.8*a.rng.next();++a.decisions;}
    else if(c.perch_chance>0&&a.rng.next()<c.perch_chance&&edge(a)){}
    else wander(a);
   }
   idle=a.state==REST||a.state==PERCHED||a.state==FEED;
   V delta=a.target-a.pos;double dist=norm(delta);
   if(a.state==APPROACH&&dist<.065&&norm(a.vel)<.45){a.pos=a.target;a.vel={};a.state=PERCHED;a.timer=1.6+6*a.rng.next();++a.landings;idle=true;}
   else if(a.state==WANDER&&dist<.18)wander(a);
   delta=a.target-a.pos;dist=norm(delta);
   double speed=(a.state==FLEE?c.burst:c.speed)*a.pace;
   double desired_speed=std::min(speed,std::sqrt(std::max(0.,2*c.accel*dist)));
   if(a.state==APPROACH)desired_speed=std::min(desired_speed,dist*2.5+.04);
   if(a.ground_foraging)desired_speed=std::min(desired_speed,.5*a.pace);
   V wanted=idle?V{}:unit(delta)*desired_speed;
   if(nc>2&&a.state==WANDER){V group=center-a.pos;wanted=wanted+limit(group*.018,speed*.09);}
   if(!idle&&a.state!=APPROACH){V away=separate(a,int(&a-agents.data()));wanted=limit(wanted+limit(away*speed*.8,speed*.8),speed);}
   if(c.ground){wanted.y=0;a.pos.y=bounds.low.y;a.vel.y=0;}
   if(a.ground_foraging&&a.pos.y>bounds.low.y+.02)wanted.y=std::min(wanted.y,-.3);
   if(idle&&(a.state==PERCHED||a.state==FEED))a.vel={};
   else a.vel=a.vel+limit(wanted-a.vel,c.accel*dt);
   V next=bounds.clip(a.pos+a.vel*dt);
   if(blocked(a.pos,next)){++a.avoidances;a.vel={};if(a.state!=FLEE)wander(a);else{V d=unit(a.target-a.pos);a.target=bounds.clip(a.pos+V{-d.z,d.y,d.x}*(1.2+c.burst));}next=a.pos;}
   if(c.ground)next.y=bounds.low.y;
   // Bounded clipping never creates singular motion; zero the clipped velocity component.
   V move=(next-a.pos)/dt;a.vel=move;a.pos=next;
   double horizontal=std::hypot(a.vel.x,a.vel.z);
   if(horizontal>.025){double heading=std::atan2(-a.vel.x,-a.vel.z);double diff=wrap(heading-a.yaw);a.yaw=wrap(a.yaw+clamp(diff,-c.turn*dt,c.turn*dt));a.bank=clamp(diff*.22,-.5,.5);}
   double target_pitch=c.ground?0:clamp(std::atan2(a.vel.y,std::max(.15,horizontal)),-.6,.6);
   if(idle)target_pitch=a.state==FEED?.18:0;
   a.pitch+=(target_pitch-a.pitch)*(1-std::exp(-dt*8));
   double rhythm=c.flap*(.9+.2*a.pace);
   if(c.ground)rhythm=horizontal/(species==CAT?.45:.24);
   if(c.swim)rhythm=1.6+horizontal*2;
   a.phase=wrap(a.phase+2*PI*rhythm*dt);
   double flight=(!idle&&!(species==PIGEON&&a.pos.y<bounds.low.y+.025))?1:0;
   double glide=species==GULL?(.22+.78*clamp(std::sin(a.clock*.57+a.pace*7)*.8+.5,0,1)):1;
   double angle=flight?(std::sin(a.phase)*(.62*glide)+.1):0;
   double target_fold=c.wing&&!flight?1.:0.;
   if(species==BUTTERFLY)angle=flight?angle:1.1;
   a.fold+=(target_fold-a.fold)*(1-std::exp(-dt*9));
   if(c.ground)angle=std::sin(a.phase)*std::min(.23,horizontal*.45);
   if(c.swim)angle=std::sin(a.phase)*std::min(.54,horizontal*.55+.1);
   double target_roll=species==BAT&&(a.state==PERCHED||(a.state==APPROACH&&dist<.18))?PI:0;
   a.roll+=(target_roll-a.roll)*(1-std::exp(-dt*7));
   a.flap+=(angle-a.flap)*std::min(1.,dt*30);
  }
 }
};
}
