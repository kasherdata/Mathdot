#include "../hand_core.h"
#include <iostream>
#include <chrono>
using namespace md_hand;
int main(){volatile double sink=0;Finger f;f.forward={1,0,0};f.curl={0,1,0};for(int n:{1,10,50}){auto start=std::chrono::steady_clock::now();for(int frame=0;frame<10000;++frame)for(int agent=0;agent<n;++agent)for(int side=0;side<2;++side){double a=frame*.01+agent*.13+side;auto r=arm({}, {.25+.04*std::sin(a),.15,.3},{0,0,1},.3,.28);sink+=r.wrist.x;for(int digit=0;digit<5;++digit)sink+=pose(f,{.2,.65,.55})[3].x;}auto end=std::chrono::steady_clock::now();std::cout<<n<<" actors math-only ms per frame "<<std::chrono::duration<double,std::milli>(end-start).count()/10000<<"\n";}std::cout<<sink<<"\n";}
