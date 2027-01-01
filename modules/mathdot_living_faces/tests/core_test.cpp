#include "../face_core.h"
#include <cassert>
#include <iostream>
#include <chrono>
#include <set>
using namespace md_face;
int main(){
 long checks=0; auto check=[&](bool v){++checks;assert(v);};
 Cue c[]={{0,.12,A,.6},{.12,.24,MBP,.4},{.24,.4,I,.5},{.4,.55,O,.3}};
 for(int e=0;e<ECOUNT;e++){Driver d;d.reset(e+1);for(int j=0;j<600;j++){double t=j*.001;auto s=sample(c,4,t);d.step(.001,s,e,1,.2,.1);double sum=0;for(double v:s.w)sum+=v;check(std::abs(sum-1)<1e-12);for(double v:d.out)check(v>=0&&v<=1&&std::isfinite(v));if(t>=.15&&t<=.21){check(d.out[MOUTH_CLOSE]==1);check(d.out[JAW_OPEN]==0);check(d.out[MOUTH_SMILE_L]==0);check(d.out[MOUTH_PUCKER]==0);}}}
 Driver d;d.reset(42);Speech rest;rest.w[REST]=1;d.step(1./60,rest,NEUTRAL,0,.5,0);check(d.eye_x>d.head_x);int peaks=0;double old=0;std::set<int> levels;for(int j=0;j<1800;j++){d.step(1./60,rest,NEUTRAL,0,.4*std::sin(j*.012),0);if(d.out[EYE_BLINK_L]>.5&&old<=.5)peaks++;old=d.out[EYE_BLINK_L];levels.insert(int(d.eye_x*10000));}check(peaks>=4&&peaks<=15);check(levels.size()>100);std::cout<<"30s listener blink peaks "<<peaks<<", distinct eye positions "<<levels.size()<<"\n";
 float p[480]={};auto a=features(p,480);check(a.energy==0);for(int j=0;j<480;j++)p[j]=.1f*std::sin(j*.1);a=features(p,480);check(a.energy>.4&&a.texture<.2);for(int j=0;j<480;j++)p[j]=(j&1)?-.1f:.1f;check(features(p,480).texture>.8);
 for(int count:{1,10,50}){std::array<Driver,50> ds;for(int j=0;j<count;j++)ds[j].reset(j+1);auto begin=std::chrono::steady_clock::now();double total=0;for(int i=0;i<3000;i++)for(int j=0;j<count;j++){ds[j].step(1./60,sample(c,4,std::fmod(i/60.,.55)),i%8,.8,.3,.1);total+=ds[j].out[JAW_OPEN];}auto dt=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-begin).count()/3000;std::cout<<count<<" faces core ms/frame "<<dt<<" checksum "<<total<<"\n";}
 std::cout<<checks<<" checks\n";
}
