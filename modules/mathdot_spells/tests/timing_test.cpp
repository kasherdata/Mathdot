#include "../spell_timing.h"
#include <cassert>
#include <iostream>
#include <chrono>
#include <random>
using namespace mathdot_spells;
int main(){
	std::mt19937 rng(1207);int checks=0;double worst=0;
	for(int i=0;i<3000;++i){Durations d{.05+(rng()%200)/100.,.05+(rng()%100)/100.,.05+(rng()%100)/100.,.05+(rng()%200)/100.};
		for(double t:{d.gather,d.gather+d.release,d.gather+d.release+d.hit}){
			auto a=evaluate(t-1e-7,d,i),b=evaluate(t+1e-7,d,i);worst=std::max(worst,std::abs(a.light-b.light));
			assert(std::abs(a.alpha-b.alpha)<1e-8&&std::abs(a.scale-b.scale)<1e-8);++checks;
		}
		for(int j=0;j<300;++j){auto a=evaluate(d.total()*j/300.,d,i); assert(a.alpha>=0&&a.alpha<=1&&a.light>=0&&a.light<1.22);++checks;}
		auto end=evaluate(d.total(),d,i);assert(end.phase==DONE&&end.light==0);++checks;
	}
	assert(worst<1e-5);
	volatile double sum=0;Durations d;
	for(int n:{1,10,50}){auto st=std::chrono::steady_clock::now();for(int j=0;j<10000;++j)for(int i=0;i<n;++i)sum+=evaluate((j%100)*.012,d,i).light;
		std::cout<<n<<" timeline CPU batch ms "<<std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-st).count()/10000<<"\n";}
	std::cout<<"checks "<<checks<<" max boundary light delta "<<worst<<" checksum "<<sum<<"\n";
}

