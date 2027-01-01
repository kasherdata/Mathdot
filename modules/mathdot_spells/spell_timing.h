// SPDX-License-Identifier: MIT
#pragma once
#include <cmath>
#include <algorithm>
namespace mathdot_spells {
enum Phase { GATHER=0, RELEASE=1, HIT=2, FADE=3, DONE=4 };
struct Durations {
	double gather=.35,release=.20,hit=.16,fade=.75;
	bool valid() const {return std::isfinite(gather)&&std::isfinite(release)&&std::isfinite(hit)&&std::isfinite(fade)&&gather>=.01&&release>=.01&&hit>=.01&&fade>=.01&&gather+release+hit+fade<=30;}
	double total() const{return gather+release+hit+fade;}
};
struct Sample { int phase=DONE; double u=1,alpha=0,light=0,scale=0; };
inline double smooth(double u){u=std::clamp(u,0.,1.);return u*u*(3.-2.*u);}
inline double lerp(double a,double b,double x){return a+(b-a)*x;}
inline Sample evaluate(double t,Durations d,unsigned seed) {
	Sample s;
	if(!d.valid()||!std::isfinite(t)||t<0||t>=d.total())return s;
	double q=t;
	if(q<d.gather){s.phase=GATHER;s.u=q/d.gather;s.alpha=lerp(0,.5,smooth(s.u));s.light=lerp(0,.35,smooth(s.u));s.scale=lerp(.12,.65,smooth(s.u));}
	else if((q-=d.gather)<d.release){s.phase=RELEASE;s.u=q/d.release;s.alpha=lerp(.5,1,smooth(s.u));s.light=lerp(.35,1.1,smooth(s.u));s.scale=lerp(.65,1,smooth(s.u));}
	else if((q-=d.release)<d.hit){s.phase=HIT;s.u=q/d.hit;s.alpha=lerp(1,.82,smooth(s.u));s.light=lerp(1.1,.7,smooth(s.u));s.scale=lerp(1,1.20,smooth(s.u));}
	else{q-=d.hit;s.phase=FADE;s.u=q/d.fade;s.alpha=lerp(.82,0,smooth(s.u));s.light=lerp(.7,0,smooth(s.u));s.scale=lerp(1.20,1.5,smooth(s.u));}
	double ph=double(seed%65521)*.1979;
	s.light*=1+.07*std::sin(t*33.3+ph)+.03*std::sin(t*57.1+ph*.73);
	return s;
}
}

