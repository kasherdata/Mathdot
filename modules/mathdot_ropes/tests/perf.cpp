#include "../rope_core.h"
#include <iostream>
#include <chrono>
using namespace mathdot_ropes;
int main(){
	for(int n:{16,32})for(double span:{2.,2.97}){
		std::array<Rope,50> r;for(auto&v:r){v.reset({0,3,0},{span,3,0},true,3,n);v.impulse({span/2,2,0},{0,0,8});}
		double worst=0,avg=0;for(int i=0;i<60;i++){auto t=std::chrono::steady_clock::now();for(auto&v:r)v.advance(1./60);double ms=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-t).count();worst=std::max(worst,ms);avg+=ms/60;}std::cout<<n<<" span "<<span<<" 50 active mean "<<avg<<" peak "<<worst<<" ms\n";
	}
}
