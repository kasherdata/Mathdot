// SPDX-License-Identifier: MIT
#pragma once
#include <array>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstddef>
namespace md_face {
enum Shape { BROW_DOWN_L,BROW_DOWN_R,BROW_INNER_UP,BROW_OUTER_L,BROW_OUTER_R,
 CHEEK_PUFF,CHEEK_SQUINT_L,CHEEK_SQUINT_R,EYE_BLINK_L,EYE_BLINK_R,
 EYE_LOOK_DOWN_L,EYE_LOOK_DOWN_R,EYE_LOOK_IN_L,EYE_LOOK_IN_R,EYE_LOOK_OUT_L,EYE_LOOK_OUT_R,EYE_LOOK_UP_L,EYE_LOOK_UP_R,
 EYE_SQUINT_L,EYE_SQUINT_R,EYE_WIDE_L,EYE_WIDE_R,JAW_FORWARD,JAW_LEFT,JAW_OPEN,JAW_RIGHT,
 MOUTH_CLOSE,MOUTH_DIMPLE_L,MOUTH_DIMPLE_R,MOUTH_FROWN_L,MOUTH_FROWN_R,MOUTH_FUNNEL,MOUTH_LEFT,MOUTH_LOWER_DOWN_L,
 MOUTH_LOWER_DOWN_R,MOUTH_PRESS_L,MOUTH_PRESS_R,MOUTH_PUCKER,MOUTH_RIGHT,MOUTH_ROLL_LOWER,MOUTH_ROLL_UPPER,
 MOUTH_SHRUG_LOWER,MOUTH_SHRUG_UPPER,MOUTH_SMILE_L,MOUTH_SMILE_R,MOUTH_STRETCH_L,MOUTH_STRETCH_R,
 MOUTH_UPPER_UP_L,MOUTH_UPPER_UP_R,NOSE_SNEER_L,NOSE_SNEER_R,TONGUE_OUT,COUNT };
inline constexpr std::array<const char*,COUNT> names={"browDownLeft","browDownRight","browInnerUp","browOuterUpLeft","browOuterUpRight","cheekPuff","cheekSquintLeft","cheekSquintRight","eyeBlinkLeft","eyeBlinkRight","eyeLookDownLeft","eyeLookDownRight","eyeLookInLeft","eyeLookInRight","eyeLookOutLeft","eyeLookOutRight","eyeLookUpLeft","eyeLookUpRight","eyeSquintLeft","eyeSquintRight","eyeWideLeft","eyeWideRight","jawForward","jawLeft","jawOpen","jawRight","mouthClose","mouthDimpleLeft","mouthDimpleRight","mouthFrownLeft","mouthFrownRight","mouthFunnel","mouthLeft","mouthLowerDownLeft","mouthLowerDownRight","mouthPressLeft","mouthPressRight","mouthPucker","mouthRight","mouthRollLower","mouthRollUpper","mouthShrugLower","mouthShrugUpper","mouthSmileLeft","mouthSmileRight","mouthStretchLeft","mouthStretchRight","mouthUpperUpLeft","mouthUpperUpRight","noseSneerLeft","noseSneerRight","tongueOut"};
enum Viseme { REST, MBP, FV, TH, DT, KG, SH, SZ, NL, R, A, E, I, O, U, VCOUNT };
enum Emotion { NEUTRAL, ANGER, FEAR, JOY, GRIEF, DISGUST, CONTEMPT, EFFORT, ECOUNT };
using Values=std::array<double,COUNT>;
using VWeights=std::array<double,VCOUNT>;
inline double sat(double x){return std::max(0.,std::min(1.,x));}
inline double smooth(double x){x=sat(x);return x*x*(3-2*x);}
inline double mix(double a,double b,double t){return a+(b-a)*t;}
inline double ease(double a,double b,double dt,double tau){return mix(a,b,1-std::exp(-dt/tau));}
inline void pair(Values &v,int a,int b,double x){v[a]=v[b]=x;}
inline Values shape(int id){
 Values v{};
 switch(id){
 case MBP: v[MOUTH_CLOSE]=1; pair(v,MOUTH_PRESS_L,MOUTH_PRESS_R,.75); break;
 case FV: v[JAW_OPEN]=.16;v[MOUTH_ROLL_LOWER]=.85;pair(v,MOUTH_UPPER_UP_L,MOUTH_UPPER_UP_R,.25);break;
 case TH: v[JAW_OPEN]=.23;v[TONGUE_OUT]=.35;break;
 case DT: v[JAW_OPEN]=.25;pair(v,MOUTH_STRETCH_L,MOUTH_STRETCH_R,.16);break;
 case KG: v[JAW_OPEN]=.39;break;
 case SH: v[JAW_OPEN]=.22;v[MOUTH_FUNNEL]=.48;v[MOUTH_PUCKER]=.4;break;
 case SZ: v[JAW_OPEN]=.12;pair(v,MOUTH_STRETCH_L,MOUTH_STRETCH_R,.3);break;
 case NL: v[JAW_OPEN]=.26;break;
 case R: v[JAW_OPEN]=.27;v[MOUTH_PUCKER]=.24;break;
 case A: v[JAW_OPEN]=.83;pair(v,MOUTH_LOWER_DOWN_L,MOUTH_LOWER_DOWN_R,.32);break;
 case E: v[JAW_OPEN]=.48;pair(v,MOUTH_STRETCH_L,MOUTH_STRETCH_R,.45);break;
 case I: v[JAW_OPEN]=.28;pair(v,MOUTH_STRETCH_L,MOUTH_STRETCH_R,.56);break;
 case O: v[JAW_OPEN]=.5;v[MOUTH_FUNNEL]=.7;v[MOUTH_PUCKER]=.35;break;
 case U: v[JAW_OPEN]=.19;v[MOUTH_PUCKER]=.9;v[MOUTH_FUNNEL]=.43;break; default: break;
 }return v;
}
inline Values emotional(int id){Values v{};switch(id){
 case ANGER:pair(v,BROW_DOWN_L,BROW_DOWN_R,.75);pair(v,EYE_SQUINT_L,EYE_SQUINT_R,.35);pair(v,MOUTH_PRESS_L,MOUTH_PRESS_R,.35);break;
 case FEAR:v[BROW_INNER_UP]=.9;pair(v,BROW_OUTER_L,BROW_OUTER_R,.65);pair(v,EYE_WIDE_L,EYE_WIDE_R,.8);pair(v,MOUTH_STRETCH_L,MOUTH_STRETCH_R,.35);break;
 case JOY:pair(v,MOUTH_SMILE_L,MOUTH_SMILE_R,.75);pair(v,CHEEK_SQUINT_L,CHEEK_SQUINT_R,.65);break;
 case GRIEF:v[BROW_INNER_UP]=.8;pair(v,MOUTH_FROWN_L,MOUTH_FROWN_R,.7);pair(v,EYE_SQUINT_L,EYE_SQUINT_R,.25);break;
 case DISGUST:pair(v,NOSE_SNEER_L,NOSE_SNEER_R,.8);pair(v,MOUTH_UPPER_UP_L,MOUTH_UPPER_UP_R,.45);pair(v,BROW_DOWN_L,BROW_DOWN_R,.4);break;
 case CONTEMPT:v[MOUTH_DIMPLE_L]=.7;v[MOUTH_SMILE_L]=.55;v[BROW_OUTER_L]=.25;break;
 case EFFORT:pair(v,BROW_DOWN_L,BROW_DOWN_R,.5);pair(v,EYE_SQUINT_L,EYE_SQUINT_R,.5);pair(v,MOUTH_PRESS_L,MOUTH_PRESS_R,.35);break;
 default:break;}return v;}
struct Cue {double start,end;int viseme;double stress;};
inline bool valid(Cue x){return std::isfinite(x.start)&&std::isfinite(x.end)&&x.start>=0&&x.end>x.start&&x.viseme>=0&&x.viseme<VCOUNT&&std::isfinite(x.stress)&&x.stress>=0&&x.stress<=1;}
struct Speech{VWeights w{};double closure=0,stress=0;};
inline Speech sample(const Cue *c,size_t n,double t){
 Speech s;s.w[REST]=1;
 if(!n||!std::isfinite(t))return s;
 // Cues are nonoverlapping; only active and immediately neighboring cues contribute.
 size_t l=0,h=n;while(l<h){size_t m=(l+h)/2;if(c[m].end<=t)l=m+1;else h=m;} 
 int i=int(l);if(i>=int(n)||t<c[i].start){
  // Short quiet gap may carry neighboring articulations, but preserve no-speech rest.
  return s;
 }
 const Cue &x=c[i]; double window=std::min(.065,(x.end-x.start)*.45);
 double a=(i>0&&x.start-c[i-1].end<.005)?(1-smooth((t-x.start)/window))*.5:0;
 double b=(i+1<int(n)&&c[i+1].start-x.end<.005)?(1-smooth((x.end-t)/window))*.5:0;
 s.w.fill(0);s.w[x.viseme]=1-a-b;if(a)s.w[c[i-1].viseme]+=a;if(b)s.w[c[i+1].viseme]+=b;
 s.stress=x.stress;
 if(x.viseme==MBP){
 // Center 50% (at least one 60-Hz sample for a >=34ms cue) is exactly closed.
 double edge=std::min(.018,(x.end-x.start)*.25);
 s.closure=std::min(smooth((t-x.start)/edge),smooth((x.end-t)/edge));
 }return s;
}
struct Audio {double energy=0,texture=0;};
inline Audio features(const float *x,size_t n){Audio a;if(n<2)return a;double p=0,d=0,prev=0;for(size_t i=0;i<n;i++){double v=std::isfinite(x[i])?std::max(-1.,std::min(1.,double(x[i]))):0;p+=v*v;if(i)d+=(v-prev)*(v-prev);prev=v;}a.energy=sat((std::sqrt(p/n)-.006)/.12);a.texture=sat(std::sqrt(d/std::max(1e-12,p))*.9);return a;}
inline Speech acoustic(Audio a){Speech s;double active=sat(a.energy),t=sat(a.texture);s.w[REST]=1-active;s.w[A]=active*(1-t)*.65;s.w[O]=active*(1-t)*.35;s.w[SZ]=active*t*.7;s.w[I]=active*t*.3;s.stress=active;s.closure=0;return s;}
struct Driver{
 uint32_t rng=1;double clock=0,next_blink=0,blink_start=-10,next_shift=0,shift_x=0,shift_y=0,eye_x=0,eye_y=0,head_x=0,head_y=0,emotion=0,energy=0,breathe=0,stress_nod=0;Values affect{},out{};
 double draw(){rng^=rng<<13;rng^=rng>>17;rng^=rng<<5;return double(rng)/4294967296.;}
 void reset(uint32_t seed){*this=Driver{};rng=seed?seed:1;next_blink=1.1+draw()*2.6;next_shift=.25+draw()*.8;}
 void step(double dt,const Speech &s,int eid,double strength,double yaw,double pitch){
 if(!std::isfinite(dt)||dt<=0)return;
 dt=std::min(dt,.25);clock+=dt;strength=sat(strength);yaw=std::max(-.7,std::min(.7,yaw));pitch=std::max(-.45,std::min(.45,pitch));
 if(clock>=next_blink){blink_start=next_blink;next_blink=clock+1.5+draw()*4.8;}
 if(clock>=next_shift){shift_x=(draw()-.5)*.036;shift_y=(draw()-.5)*.027;next_shift=clock+.23+draw()*1.25;}
 double b=clock-blink_start;double blink=b>=0&&b<.18?(b<.055?smooth(b/.055):1-smooth((b-.055)/.125)):0;
 eye_x=ease(eye_x,yaw+shift_x,dt,.042);eye_y=ease(eye_y,pitch+shift_y,dt,.042);
 head_x=ease(head_x,yaw*.66,dt,.23);head_y=ease(head_y,pitch*.56,dt,.23);
 breathe=std::sin(clock*1.54+.15*std::sin(clock*.37));
 energy=ease(energy,s.stress,dt,.09);stress_nod=ease(stress_nod,energy*.036*std::sin(clock*4.1),dt,.12);
 auto e=emotional(eid);for(int k=0;k<COUNT;k++)affect[k]=ease(affect[k],e[k]*strength,dt,.14);
 Values v{};for(int j=0;j<VCOUNT;j++){auto sv=shape(j);for(int k=0;k<COUNT;k++)v[k]+=s.w[j]*sv[k];}
 double speech_active=1-sat(s.w[REST]);
 for(int k=0;k<COUNT;k++){double a0=affect[k];if(k>=JAW_FORWARD&&k<=MOUTH_UPPER_UP_R)a0*=1-.72*speech_active;v[k]=sat(v[k]+a0);}
 double c=sat(s.closure);
 // Closure must override emotion and neighboring open/round cues; explicit close calibration required.
 v[JAW_OPEN]*=1-c;v[MOUTH_FUNNEL]*=1-c;v[MOUTH_PUCKER]*=1-c;
 for(int k:{MOUTH_SMILE_L,MOUTH_SMILE_R,MOUTH_STRETCH_L,MOUTH_STRETCH_R,MOUTH_LOWER_DOWN_L,MOUTH_LOWER_DOWN_R,MOUTH_UPPER_UP_L,MOUTH_UPPER_UP_R,MOUTH_FROWN_L,MOUTH_FROWN_R,TONGUE_OUT})v[k]*=1-c;
 v[MOUTH_CLOSE]=std::max(v[MOUTH_CLOSE],c);
 v[MOUTH_PRESS_L]=std::max(v[MOUTH_PRESS_L],c*.75);v[MOUTH_PRESS_R]=std::max(v[MOUTH_PRESS_R],c*.75);
 pair(v,EYE_BLINK_L,EYE_BLINK_R,blink);
 double ex=eye_x-head_x,ey=eye_y-head_y;
 v[EYE_LOOK_OUT_L]=v[EYE_LOOK_IN_R]=sat(-ex/.55);v[EYE_LOOK_IN_L]=v[EYE_LOOK_OUT_R]=sat(ex/.55);
 pair(v,EYE_LOOK_UP_L,EYE_LOOK_UP_R,sat(ey/.45));pair(v,EYE_LOOK_DOWN_L,EYE_LOOK_DOWN_R,sat(-ey/.45));
 v[EYE_WIDE_L]*=1-blink;v[EYE_WIDE_R]*=1-blink;out=v;
 }
};
}
