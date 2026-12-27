#include "../../../modules/mathdot/mathdot_periodic_edt.h"
#include <chrono>
#include <cstdio>
#include <cstdlib>

int main(int argc,char **argv){
	if(argc!=5)return 1;
	const int w=std::atoi(argv[1]),h=std::atoi(argv[2]);
	const bool wx=std::atoi(argv[3]),wy=std::atoi(argv[4]);
	if(!MathdotPeriodicEDT::valid_dimensions(w,h,int64_t(w)*h))return 2;
	std::vector<uint8_t>mask(w*h);
	std::vector<int64_t>out(w*h);
	if(std::fread(mask.data(),1,mask.size(),stdin)!=mask.size())return 3;
	auto t=std::chrono::steady_clock::now();
	MathdotPeriodicEDT::transform(mask.data(),w,h,wx,wy,out.data());
	auto e=std::chrono::steady_clock::now();
	std::fprintf(stderr,"%.6f\n",std::chrono::duration<double,std::milli>(e-t).count());
	return std::fwrite(out.data(),sizeof(int64_t),out.size(),stdout)==out.size()?0:4;
}
