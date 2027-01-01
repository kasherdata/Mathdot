// SPDX-License-Identifier: MIT
#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>

namespace mathdot_ropes {
struct V {
	double x=0,y=0,z=0;
	V operator+(V b) const { return {x+b.x,y+b.y,z+b.z}; }
	V operator-(V b) const { return {x-b.x,y-b.y,z-b.z}; }
	V operator*(double s) const { return {x*s,y*s,z*s}; }
	V operator/(double s) const { return *this*(1/s); }
	double dot(V b) const { return x*b.x+y*b.y+z*b.z; }
	double norm() const { return std::sqrt(dot(*this)); }
	bool finite() const { return std::isfinite(x)&&std::isfinite(y)&&std::isfinite(z); }
	V unit(V fallback={0,-1,0}) const { double n=norm();return n>1e-12 ? *this/n : fallback; }
};
inline V mix(V a,V b,double t){ return a+(b-a)*t; }
class Rope {
public:
	static constexpr int MAX_SEG=32;
	static constexpr double STEP=1.0/120.0;
	std::array<V,MAX_SEG+1> x{},old{};
	int n=16;
	double length=3, accumulator=0, quiet=0;
	V a{},b{},target_a{},target_b{},wind{};
	bool both=false,asleep=false,configured=false,overstretched=false;
	uint64_t ticks=0;
	double total() const {double r=0;for(int i=1;i<=n;i++)r+=(x[i]-x[i-1]).norm();return r;}
	void wake(){asleep=false;quiet=0;}
	bool reset(V A,V B,bool pinned,double L,int count) {
		if(!A.finite()||!B.finite()||!std::isfinite(L)||L<0.05||L>100||count<4||count>MAX_SEG)return false;
		n=count+(count%2);length=L;both=pinned; a=target_a=A;b=target_b=B;accumulator=0;quiet=0;configured=true;asleep=false;
		overstretched=both&&(B-A).norm()>L;
		if(!both){for(int i=0;i<=n;i++)x[i]=A+V{0,-L*i/n,0};}
		else {
			V chord=B-A;double span=chord.norm();
			V axis=chord.unit({1,0,0});V g={0,-1,0};V direction=(g-axis*g.dot(axis)).unit({1,0,0});
			if(std::abs(direction.dot(axis))>0.999)direction=V{0,0,1};
			double sag=0.5*std::sqrt(std::max(0.0,L*L-span*span));
			V mid=(A+B)*0.5+direction*sag;
			for(int i=0;i<=n;i++)x[i]=i<=n/2?mix(A,mid,2.0*i/n):mix(mid,B,2.0*i/n-1);
		}
		old=x;return true;
	}
	bool anchors(V A,V B) {
		if(!configured||!A.finite()||!B.finite())return false;
		double dist=std::max((A-target_a).norm(),both?(B-target_b).norm():0.0);
		if(dist<1e-8)return true;
		// Large discontinuities must not inject a velocity or enormous strain.
		if(dist>std::max(.25,length*.35))return reset(A,B,both,length,n);
		target_a=A;target_b=B;wake();return true;
	}
	bool set_wind(V v) {if(!v.finite()||v.norm()>100)return false;if((wind-v).norm()>1e-8){wind=v;wake();}return true;}
	bool impulse(V point,V velocity) {
		if(!configured||!point.finite()||!velocity.finite()||velocity.norm()>100)return false;
		int idx=1;double best=(point-x[1]).norm();
		for(int i=2;i<=n-(both?1:0);i++){double d=(point-x[i]).norm();if(d<best){idx=i;best=d;}}
		old[idx]=old[idx]-velocity*STEP;wake();return true;
	}
	void constrain(int i) {
		V delta=x[i+1]-x[i];double d=delta.norm();
		V dir=delta.unit();double diff=d-length/n;
		double wa=i==0?0:1, wb=(both&&i+1==n)?0:1;
		V corr=dir*(diff/(wa+wb));
		x[i]=x[i]+corr*wa;x[i+1]=x[i+1]-corr*wb;
	}
	void substep(V A,V B) {
		ticks++;
		a=A;b=B;overstretched=both&&(B-A).norm()>length;
		auto before=x;
		if(overstretched) {
			double move=0;
			for(int i=0;i<=n;i++){V next=mix(A,B,double(i)/n);move=std::max(move,(next-x[i]).norm());x[i]=old[i]=next;}
			if(move<STEP*.025&&(target_a-A).norm()<1e-7&&(target_b-B).norm()<1e-7)quiet+=STEP;else quiet=0;
			if(quiet>.75)asleep=true;
			return;
		}
		x[0]=old[0]=A;if(both)x[n]=old[n]=B;
		const V acceleration=V{0,-9.81,0}+wind;
		int stop=n-(both?1:0);
		for(int i=1;i<=stop;i++){V prev=x[i];x[i]=x[i]+(x[i]-old[i])*0.97+acceleration*(STEP*STEP);old[i]=prev;}
		// Bidirectional Gauss-Seidel, fixed budget. Early terminate once length residual is low.
		for(int k=0;k<48;k++){
			for(int i=0;i<n;i++)constrain(i);
			for(int i=n-1;i>=0;i--)constrain(i);
			double max_error=0;
			for(int i=0;i<n;i++)max_error=std::max(max_error,std::abs((x[i+1]-x[i]).norm()-length/n));
			if(max_error<length/n*0.002)break;
		}
		double movement=0;
		for(int i=0;i<=n;i++)movement=std::max(movement,(x[i]-before[i]).norm());
		if(movement<STEP*.025&&(target_a-A).norm()<1e-7&&(!both||(target_b-B).norm()<1e-7))quiet+=STEP;else quiet=0;
		if(quiet>.75){asleep=true;old=x;}
	}
	int advance(double delta) {
		if(!configured||asleep||!std::isfinite(delta)||delta<=0)return 0;
		// Catch-up is deliberately bounded. A long pause drops excess time instead of spiking.
		accumulator+=std::min(delta,0.1);
		int steps=std::min(12,int(std::floor((accumulator+1e-10)/STEP)));
		if(!steps)return 0;
		accumulator=std::max(0.0,accumulator-steps*STEP);
		V start_a=a,start_b=b;int done=0;
		for(int k=1;k<=steps;k++){substep(mix(start_a,target_a,double(k)/steps),mix(start_b,target_b,double(k)/steps));done++;if(asleep){accumulator=0;break;}}
		return done;
	}
};
}
