// SPDX-License-Identifier: MIT
#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <limits>
#include <vector>
namespace mathdot_crowds {
constexpr double PI=3.14159265358979323846, TAU=2*PI, DT=0.05;
struct V {
 double x=0,z=0;
 V operator+(V a)const{return {x+a.x,z+a.z};}
 V operator-(V a)const{return {x-a.x,z-a.z};}
 V operator*(double t)const{return {x*t,z*t};}
 double dot(V a)const{return x*a.x+z*a.z;}
 double norm2()const{return dot(*this);}
 double norm()const{return std::sqrt(norm2());}
 V unit()const{double d=norm();return d>1e-12?*this*(1/d):V{};}
 V rot(double a)const{return {x*std::cos(a)-z*std::sin(a),x*std::sin(a)+z*std::cos(a)};}
 bool finite()const{return std::isfinite(x)&&std::isfinite(z);}
};
inline double point_seg2(V p,V a,V b){V v=b-a;double l=v.norm2();return (p-(a+v*(l>1e-18?std::clamp((p-a).dot(v)/l,0.,1.):0.))).norm2();}
inline double cross(V a,V b){return a.x*b.z-a.z*b.x;}
inline double segment2(V a,V b,V c,V d){
 V v=b-a,w=d-c;double den=cross(v,w);
 if(std::abs(den)>1e-14){double t=cross(c-a,w)/den,u=cross(c-a,v)/den;if(t>=0&&t<=1&&u>=0&&u<=1)return 0;}
 return std::min({point_seg2(a,c,d),point_seg2(b,c,d),point_seg2(c,a,b),point_seg2(d,a,b)});
}
inline uint64_t bits(uint64_t &s){s+=0x9e3779b97f4a7c15ULL;uint64_t z=s;z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;z=(z^(z>>27))*0x94d049bb133111ebULL;return z^(z>>31);}
inline double random(uint64_t &s){return (bits(s)>>11)*(1.0/9007199254740992.0);}
struct Place {V p;int kind=0;double weight=1;}; // 0 route,1 stall,2 group,3 seat,4 density
enum Action { STROLL, WATCH, TALK, SIT, CARRY, FLEE, RETURN, IDLE };
struct Person {
 V p,old,v,goal,home; double phase=0,old_phase=0,old_yaw=0,pace=1,scale=1,radius=.27,yaw=0,timer=0,body=0,tint=0,travel=0;
 int action=STROLL,scheduled=STROLL,place=-1;bool waiting=false,afraid=false;uint64_t rng=0;
};
struct Event {V point;double radius=0,seconds=0;};
struct World {
 std::vector<Person> a;
 std::vector<Place> places;
 std::vector<int> cell_start, next; int dim=0;double half=16,elapsed=0;uint64_t ticks=0;
 V hero,hero_v;bool hero_on=false;Event fear;
 uint64_t rejected=0,hero_overlaps=0;int placed=0;
 int cell(V p)const{int x=std::clamp(int(std::floor(p.x+half)),0,dim-1),z=std::clamp(int(std::floor(p.z+half)),0,dim-1);return z*dim+x;}
 void insert(int i){int c=cell(a[i].old);next[i]=cell_start[c];cell_start[c]=i;}
 void build_grid(){std::fill(cell_start.begin(),cell_start.end(),-1);for(int i=0;i<(int)a.size();++i)insert(i);}
 bool valid(V p,double r)const{return p.finite()&&std::abs(p.x)<=half-r&&std::abs(p.z)<=half-r;}
 V clamp(V p,double r)const{return {std::clamp(p.x,-half+r,half-r),std::clamp(p.z,-half+r,half-r)};}
 bool init(int count,double extent,uint64_t seed,const std::vector<Place>& input){
  if(count<1||count>512||!std::isfinite(extent)||extent<4||extent>128||input.size()>2048)return false;
  for(const auto& m:input)if(!m.p.finite()||std::abs(m.p.x)>extent||std::abs(m.p.z)>extent||m.kind<0||m.kind>4||!std::isfinite(m.weight)||m.weight<0||m.weight>20)return false;
  World candidate;candidate.half=extent;candidate.dim=int(std::ceil(2*extent))+1;
  candidate.cell_start.resize(candidate.dim*candidate.dim,-1);candidate.next.resize(count,-1);candidate.places=input;candidate.a.reserve(count);
  // Bounded staggered lattice placement, then weighted selection near painted density locations.
  const double spacing=.90;
  struct Slot {V p;double key;};std::vector<Slot> slots;
  for(double z=-extent+.6;z<extent-.55;z+=spacing)for(double x=-extent+.6;x<extent-.55;x+=spacing){
   V p{x+(random(seed)-.5)*.12,z+(random(seed)-.5)*.12};
   double w=1;for(const Place& m:input)if(m.kind==4)w+=m.weight*std::exp(-(p-m.p).norm2()/24.);
   slots.push_back({p,-std::log(std::max(1e-12,random(seed)))/w});
  }
  if(count>(int)slots.size())return false;
  std::sort(slots.begin(),slots.end(),[](const Slot& l,const Slot& r){return l.key<r.key;});
  for(int i=0;i<count;i++){
   Person p;p.rng=bits(seed);p.p=p.old=p.home=slots[i].p;
   p.pace=.75+.68*random(p.rng);p.scale=.87+.24*random(p.rng);p.radius=.27*p.scale;p.phase=random(p.rng);p.yaw=TAU*random(p.rng)-PI;
   p.old_phase=p.phase;p.old_yaw=p.yaw;p.body=random(p.rng);p.tint=random(p.rng);p.timer=1.+8*random(p.rng);
   candidate.choose(p);candidate.a.push_back(p);
  }
  candidate.placed=count;*this=std::move(candidate);return true;
 }
 void choose(Person& p){
  p.waiting=false;p.place=-1;p.timer=0;
  double sum=0;for(const Place& m:places)if(m.kind!=4)sum+=m.weight;
  if(sum>0&&random(p.rng)<.8){
   double ticket=sum*random(p.rng);
   for(int k=0;k<(int)places.size();k++){const Place&m=places[k];if(m.kind==4)continue;ticket-=m.weight;if(ticket>0)continue;
    p.place=k;p.scheduled=m.kind==1?WATCH:m.kind==2?TALK:m.kind==3?SIT:(random(p.rng)<.22?CARRY:STROLL);
    double angle=TAU*random(p.rng),r=m.kind==3?0.:m.kind==2?.8:m.kind==1?.65:.7;
    p.goal=clamp(m.p+V{std::cos(angle),std::sin(angle)}*r,p.radius);break;
   }
  }
  if(p.place<0){p.goal={(-.85+1.7*random(p.rng))*half,(-.85+1.7*random(p.rng))*half};p.scheduled=random(p.rng)<.25?CARRY:STROLL;}
  p.action=p.scheduled==CARRY?CARRY:STROLL;
 }
 void set_hero(V pos,V velocity,bool on){hero=pos;hero_v=velocity;hero_on=on;}
 void panic(V p,double r,double sec){fear={p,r,sec};}
 bool clearance(int i,V target)const{
  const Person& p=a[i];if(!valid(target,p.radius))return false;
  int cx=std::clamp(int(std::floor(p.old.x+half)),0,dim-1),cz=std::clamp(int(std::floor(p.old.z+half)),0,dim-1);
  for(int z=std::max(0,cz-2);z<=std::min(dim-1,cz+2);z++)for(int x=std::max(0,cx-2);x<=std::min(dim-1,cx+2);x++)
   for(int j=cell_start[z*dim+x];j>=0;j=next[j])if(j!=i){
    const Person& q=a[j];double r=p.radius+q.radius+.015;
    if(segment2(p.old,target,q.old,q.p)<r*r)return false;
   }
  return true;
 }
 void step(){
  if(a.empty())return;
  for(Person& p:a){p.old=p.p;p.old_phase=p.phase;p.old_yaw=p.yaw;}
  build_grid();bool alarm=fear.seconds>0;
  for(int k=0;k<(int)a.size();k++){
   int i=int((k+ticks*17)%a.size());Person& p=a[i];p.timer-=DT;
   bool threatened=alarm&&(p.p-fear.point).norm()<fear.radius;
   if(threatened){p.afraid=true;p.waiting=false;p.action=FLEE;}
   else if(p.afraid&&!alarm){p.afraid=false;p.action=RETURN;p.waiting=false;p.goal=p.home;}
   if(p.action==RETURN&&(p.goal-p.p).norm()<.35)choose(p);
   if(!p.afraid&&p.action!=RETURN){
    if(p.waiting&&p.timer<=0)choose(p);
    if(!p.waiting&&(p.goal-p.p).norm()<(p.scheduled==SIT?.12:.42)){p.waiting=true;p.action=p.scheduled==STROLL||p.scheduled==CARRY?IDLE:p.scheduled;
     p.timer=p.action==SIT?6+12*random(p.rng):p.action==TALK?4+8*random(p.rng):1.8+4*random(p.rng);}
   }
   V target=p.afraid?clamp(p.p+(p.p-fear.point).unit()*4,p.radius):p.goal;
   V desired=(target-p.p).unit();double speed=p.afraid?2.15:p.pace;
   if(p.waiting)speed=0;
   if(hero_on){
    V ahead=hero+hero_v*.36;double dist=std::sqrt(point_seg2(p.p,hero,ahead));
    if(dist<1.7){
     V away=(p.p-ahead).unit();if(away.norm2()<1e-12)away=V{1,0};
     desired=(desired*.40+away*1.15+away.rot((i%2?1:-1)*PI/2)*.25).unit();
     speed=std::max(speed,p.pace*std::clamp((1.7-dist)/.8,0.,1.));
     if(p.waiting&&dist<1.1){p.waiting=false;p.action=STROLL;p.timer=0;choose(p);}
    }
   }
   if(!p.waiting&&!p.afraid&&p.action!=RETURN&&p.action!=CARRY)p.action=STROLL;
   V next_pos=p.p;double best=-1e30;bool found=false;
   if(speed>0.01&&desired.norm2()>1e-10){
    // Break sustained marching lockstep by adjusting desired pace, never by jumping phase.
    int cx=std::clamp(int(std::floor(p.old.x+half)),0,dim-1),cz=std::clamp(int(std::floor(p.old.z+half)),0,dim-1);
    int partner=-1;
    for(int z=std::max(0,cz-2);z<=std::min(dim-1,cz+2)&&partner<0;z++)for(int x=std::max(0,cx-2);x<=std::min(dim-1,cx+2)&&partner<0;x++)for(int j=cell_start[z*dim+x];j>=0;j=next[j])if(j!=i&&(p.old-a[j].old).norm2()<1.44&&a[j].v.norm()>.1&&std::abs(std::remainder(p.phase-a[j].phase,1.))<.04&&std::abs(p.pace-a[j].pace)<.18){partner=j;break;}
    if(partner>=0)speed*=i<partner?.85:1.12;
    // Probe bounded angular detours, with explicit swept clearance against the old→new path of earlier walkers.
    // Every accepted pair of swept segments is disjoint, not merely their endpoints.
    const std::array<double,11> angles{{0,.35,-.35,.7,-.7,1.1,-1.1,1.57,-1.57,2.2,-2.2}};
    for(double scale:{1.,.5}){
     for(double angle:angles){
      V d=desired.rot(angle)*std::min(.12,speed*DT*scale);V q=p.p+d;
      if(!clearance(i,q))continue;
      if(hero_on){
       double r=p.radius+.42;
       double oldd=point_seg2(p.p,hero,hero+hero_v*.10),newd=point_seg2(q,hero,hero+hero_v*.10);
       if(newd<r*r&&newd<oldd+1e-8)continue;
      }
      double score=d.dot(desired)+.16*d.dot(p.v.unit())-.008*std::abs(angle);
      if(score>best){best=score;next_pos=q;found=true;}
      if(angle==0&&scale==1&&found)break;
     }
     if(found&&best>speed*DT*.75)break;
    }
    if(!found){++rejected;
     // Escape from local deadlocks without teleporting: change future goal after staggered timeout.
     if(!p.afraid&&!p.waiting&&p.timer<-3.5){choose(p);p.timer=0;}
    }else p.timer=std::max(p.timer,-.25);
   }
   p.p=next_pos;V move=p.p-p.old;p.v=move*(1/DT);double len=move.norm();p.travel+=len;
   // Walk cycle advances with *actual* distance, not wall time. The skin/VAT stride length is 0.9 m × body scale.
   p.phase=std::fmod(p.phase+len/(.90*p.scale),1.);
   if(len>1e-7){double goal_yaw=std::atan2(-move.x,-move.z);double delta=std::remainder(goal_yaw-p.yaw,TAU);p.yaw=std::remainder(p.yaw+std::clamp(delta,-.25,.25),TAU);}
   else if(p.waiting&&p.place>=0){V look=p.action==SIT?V{}-p.p:places[p.place].p-p.p;if(look.norm2()>.01){double delta=std::remainder(std::atan2(-look.x,-look.z)-p.yaw,TAU);p.yaw=std::remainder(p.yaw+std::clamp(delta,-.10,.10),TAU);}}
   if(hero_on&&(p.p-hero).norm()<p.radius+.38)++hero_overlaps;
  }
  fear.seconds=std::max(0.,fear.seconds-DT);elapsed+=DT;++ticks;
 }
};
} // namespace
