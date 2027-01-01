#include "../life_core.h"
#include <iostream>
#include <iomanip>
using namespace md_life;
int main(){
 std::cout<<std::setprecision(8);std::array<Habitat,8> h;
 for(int k=0;k<8;k++){
  int col=k%4,row=k/4;double x=-12+6*col,z=-6+6*row;
  double y=k==FISH?-.65:(k==RAT||k==CAT||k==PIGEON?0.:0.08),top=k==FISH?-.08:(k==GULL?4.5:k==BAT?2.8:k==BUTTERFLY||k==FLY?1.6:k==PIGEON?2.8:1.5);
  Box b{{x+.2,y,z+.2},{x+5.8,top,z+5.8}};h[k].init(k,25,b,9876+k);
  if(config[k].wing){std::vector<Edge> e;for(int j=0;j<6;j++)e.push_back({{x+.45+j*.85,k==BUTTERFLY?.72:k==FLY?.45:k==BAT?2.4:1.0,z+5.1},{x+.9+j*.85,k==BUTTERFLY?.72:k==FLY?.45:k==BAT?2.4:1.0,z+5.1}});h[k].set_edges(e);}
 }
 for(int frame=0;frame<=3600;frame++){
  if(frame%600==120){for(auto&a:h[PIGEON].agents)h[PIGEON].scare(a,{-3,0,-3},.85,NOISE);for(auto&a:h[GULL].agents)h[GULL].scare(a,{-9,0,-3},.7,NOISE);}
  if(frame%900==60)for(auto&a:h[RAT].agents)h[RAT].scare(a,{3,0,-3},1,LIGHT);
  if(frame%750==180)for(auto&a:h[CAT].agents)if(norm(a.pos-V{9,0,-3})<2.6)h[CAT].scare(a,{9,0,-3},.8,PERSON);
  if(frame%3==0){
   std::cout<<"{\"t\":"<<frame/30.0<<",\"rows\":[";bool first=true;
   for(int k=0;k<8;k++)for(auto&a:h[k].agents){if(!first)std::cout<<",";first=false;std::cout<<"["<<a.pos.x<<","<<a.pos.y<<","<<a.pos.z<<","<<a.yaw<<","<<a.pitch<<","<<a.flap<<","<<a.size<<","<<a.state<<","<<a.perch<<","<<a.roll<<","<<a.fold<<"]";}
   std::cout<<"]}\n";
  }
  if(frame<3600)for(auto &b:h)b.step(1./30);
 }
 for(int k=0;k<8;k++){uint64_t dec=0,land=0,react=0;for(auto&a:h[k].agents){dec+=a.decisions;land+=a.landings;react+=a.reacts;}std::cerr<<"habitat "<<k<<" decisions "<<dec<<" landings "<<land<<" reactions "<<react<<"\n";}
}
