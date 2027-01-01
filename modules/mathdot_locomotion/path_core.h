// SPDX-License-Identifier: MIT
#pragma once
#include "gait_core.h"
namespace md_loco {
enum PathMode { PATH_IDLE=0, PATH_CRUISE=1, PATH_START=2, PATH_STOP=3, PATH_TURN=4 };
enum Clip { CLIP_IDLE=0,CLIP_WALK=1,CLIP_RUN=2,CLIP_SPRINT=3,CLIP_START_L=4,CLIP_START_R=5,CLIP_STOP_L=6,CLIP_STOP_R=7,CLIP_TURN_L=8,CLIP_TURN_R=9 };
inline V planar(V v){v.y=0;return v;}
inline V unit_planar(V v){v=planar(v);double n=v.len();return n>1e-9?v/n:V{0,0,-1};}
inline double signed_yaw(V a,V b){a=unit_planar(a);b=unit_planar(b);return std::atan2(a.cross(b).y,a.dot(b));}
inline int base_clip(double speed){return speed<.04?CLIP_IDLE:speed<1.9?CLIP_WALK:speed<3.6?CLIP_RUN:CLIP_SPRINT;}
inline int choose_foot(int mask,int prefer){return mask==1?1:mask==2?0:prefer;}
inline bool optional_clip(int clip,int available){return clip>=4&&(available&(1<<(clip-4)));}
inline double smooth(double s){s=std::clamp(s,0.,1.);return s*s*(3-2*s);}
struct PathPlan {
 int mode=PATH_IDLE,clip=CLIP_IDLE,revision=0,step_serial=0,free_side=0,alternating=0,turn_left=0,stop_steps_left=0;
 bool initialized=false,has_stop=false,special=false;
 double phase=0,elapsed=0,duration=.2,stop_duration=.2,stop_step_elapsed=0,phase_l=.65,phase_r=.15,land_l=0,land_r=.5;
 V heading{0,0,-1},direction{0,0,-1},cruise_direction{0,0,-1},step_direction{0,0,-1},stop_target,step_position;
 void request(int c,double p,bool force=false){if(clip!=c||force){clip=c;phase=p;++revision;}special=clip>=4;}
 void begin_step(int m,V pos,V dir,double speed,int mask,int available,int prefer){
  mode=m;elapsed=0;step_position=pos;step_direction=unit_planar(dir);
  free_side=choose_foot(mask,prefer);alternating=1-free_side;
  ++step_serial;
  duration=m==PATH_TURN?.24:std::clamp(.40/std::max(speed,.5),.11,.24);
  int sc=(m==PATH_TURN?CLIP_TURN_L:CLIP_START_L)+free_side;
  if(optional_clip(sc,available))request(sc,0,true);
  else request(m==PATH_TURN?CLIP_WALK:std::max(int(CLIP_WALK),base_clip(speed)),free_side==0?phase_l:phase_r,true);
 }
 double progress()const{return std::clamp((mode==PATH_STOP?stop_step_elapsed:elapsed)/std::max(duration,1e-6),0.,1.);}
 double stop_progress()const{return has_stop?std::clamp(elapsed/std::max(stop_duration,1e-6),0.,1.):0;}
 bool update(V pos,V velocity,V intent,V facing,double dt,int mask,int available,double brake){
  if(!pos.finite()||!velocity.finite()||!intent.finite()||!facing.finite()||!std::isfinite(dt)||dt<=0||dt>.25||!std::isfinite(brake)||brake<.5||brake>50||planar(facing).len()<1e-6||mask<0||mask>3||available<0||available>63||velocity.len()>50||intent.len()>50)return false;
  const double speed=planar(velocity).len(),desired=planar(intent).len();
  V face=unit_planar(facing);
  if(!initialized){heading=face;initialized=true;}
  direction=desired>.04?unit_planar(intent):speed>.04?unit_planar(velocity):direction;
  if(mode==PATH_START){
   if(desired<.04){ // Interrupt into stop, retaining current contacts.
    mode=PATH_CRUISE;
   }else if(progress()<1){
    if(step_direction.dot(direction)<.25)begin_step(PATH_START,pos,direction,desired,mask,available,free_side);
    elapsed=std::min(duration,elapsed+dt);return true;
   }else{mode=PATH_CRUISE;heading=face;cruise_direction=direction;request(base_clip(std::max(speed,desired)),free_side==0?land_l:land_r,true);}
  }
  if(mode==PATH_TURN){
   if(desired>.04){begin_step(PATH_START,pos,direction,desired,mask,available,free_side);elapsed=std::min(duration,dt);return true;}
   if(progress()<1){elapsed=std::min(duration,elapsed+dt);return true;}
   if(turn_left>1){
    --turn_left;begin_step(PATH_TURN,pos,face,0,mask,available,1-free_side);elapsed=std::min(duration,dt);return true;
   }
   turn_left=0,stop_steps_left=0;mode=PATH_IDLE;heading=face;request(CLIP_IDLE,0);
  }
  if(mode==PATH_STOP){
   if(desired>.04){
    begin_step(PATH_START,pos,direction,desired,mask,available,alternating);elapsed=std::min(duration,dt);return true;
   }
   if(progress()<1){stop_step_elapsed=std::min(duration,stop_step_elapsed+dt);elapsed+=dt;return true;}
   if(stop_steps_left>1){
    --stop_steps_left;free_side=1-free_side;alternating=1-free_side;
    ++step_serial;duration=.18;stop_step_elapsed=std::min(duration,dt);elapsed+=dt;return true;
   }
   if(elapsed<stop_duration||speed>.04){elapsed+=dt;return true;}
   // Previous update had the final stop pose and final parking step at progress==1; idle next.
   mode=PATH_IDLE;heading=face;request(CLIP_IDLE,0);
  }
  if(desired>.04){
   if(mode==PATH_IDLE){begin_step(PATH_START,pos,direction,desired,mask,available,alternating);elapsed=std::min(duration,dt);}
   else if(mode==PATH_CRUISE&&cruise_direction.dot(direction)<.5){
    begin_step(PATH_START,pos,direction,desired,mask,available,alternating);duration=std::min(duration,.16);elapsed=std::min(duration,dt);
   }else{mode=PATH_CRUISE;heading=face;cruise_direction=direction;request(base_clip(std::max(speed,desired)),0);}
   return true;
  }
  if(mode==PATH_CRUISE||speed>.04){
   mode=PATH_STOP;elapsed=0;
   stop_target=pos+planar(velocity)*(speed/(2*brake));stop_duration=std::max(.12,speed/brake);has_stop=true;
   free_side=choose_foot(mask,alternating);
   stop_steps_left=2;stop_step_elapsed=0;duration=std::clamp(stop_duration*.7,.12,.28);++step_serial;
   int sc=CLIP_STOP_L+free_side;
   if(optional_clip(sc,available)) request(sc,0,true);
   else request(std::max(int(CLIP_WALK),base_clip(speed)),0);
   return true;
  }
  const double yaw=signed_yaw(heading,face);
  if(std::abs(yaw)>.60){
   turn_left=2;begin_step(PATH_TURN,pos,face,0,mask,available,yaw>0?1:0);elapsed=std::min(duration,dt);return true;
  }
  mode=PATH_IDLE;request(CLIP_IDLE,0);return true;
 }
};
}

