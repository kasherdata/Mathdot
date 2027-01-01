#include "../rope_core.h"
#include <iostream>
using namespace mathdot_ropes;
int main(){
	for(int n:{8,16,32})for(double d:{0.,.5,1.5,2.8,2.97,3.}){
		Rope r;r.reset({0,3,0},{d,3,0},true,3,n);r.impulse({d*.5,2,0},{0,0,8});
		double worst=0.;int bad=0;
		for(int i=0;i<120;i++){r.anchors({0,3,0},{d,.1*std::sin(i*.05)+3,.05*std::sin(i*.1)});r.advance(1./60);if(!r.overstretched){double e=std::abs(r.total()/3-1);worst=std::max(worst,e);bad+=e>.01;}}
		std::cout<<n<<" span "<<d<<" worst "<<worst<<" bad "<<bad<<"\n";
	}
}
