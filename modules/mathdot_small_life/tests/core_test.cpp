#include "../life_core.h"
#include <cassert>
#include <chrono>
#include <iostream>
#include <set>
using namespace md_life;
int main(){
 uint64_t checks=0;auto check=[&](bool v){++checks;assert(v);};
 std::array<Habitat,8> h,repeat;Box bounds{{-8,.2,-8},{8,6,8}};
 std::vector<Edge> edges;for(int i=0;i<12;i++)edges.push_back({{-7.+i*.9,1.25,5},{-6.5+i*.9,1.25,5}});
 for(int k=0;k<8;k++){check(h[k].init(k,25,bounds,1234+k));check(repeat[k].init(k,25,bounds,1234+k));if(config[k].wing){check(h[k].set_edges(edges));check(repeat[k].set_edges(edges));}}
 check(!h[0].set_edges({{{0,0,0},{0,0,0}}}));check(!h[0].set_blockers({{{0,0,0},{0,0,0}}}));
 std::array<double,8> traveled{},max_step{},min_y{};min_y.fill(1e9);
 double sim_ms=0;
 for(int frame=0;frame<3600;frame++){
  if(frame%600==120){for(auto &a:h[PIGEON].agents)h[PIGEON].scare(a,{0,.2,0},.85,NOISE);for(auto &a:repeat[PIGEON].agents)repeat[PIGEON].scare(a,{0,.2,0},.85,NOISE);}
  if(frame%900==60){for(auto &a:h[RAT].agents)h[RAT].scare(a,{0,.2,0},1,LIGHT);for(auto &a:repeat[RAT].agents)repeat[RAT].scare(a,{0,.2,0},1,LIGHT);}
  auto begin=std::chrono::steady_clock::now();for(auto &b:h)b.step(1./30);sim_ms+=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-begin).count();for(auto &b:repeat)b.step(1./30);
  for(int k=0;k<8;k++){std::set<int> occupied;
   for(int i=0;i<25;i++){auto&a=h[k].agents[i];auto&b=repeat[k].agents[i];check(finite(a.pos));check(bounds.contains(a.pos));check(a.pos.x==b.pos.x&&a.pos.y==b.pos.y&&a.pos.z==b.pos.z&&a.state==b.state);double ds=norm(a.pos-a.prev);check(ds<config[k].burst*1.3/30+.07);traveled[k]+=ds;max_step[k]=std::max(max_step[k],ds);min_y[k]=std::min(min_y[k],a.pos.y);if(config[k].ground)check(a.pos.y==bounds.low.y);if(a.perch>=0){check(occupied.insert(a.perch).second);if(a.state==PERCHED){auto e=edges[a.perch];double t=dot(a.pos-e.a,e.b-e.a)/dot(e.b-e.a,e.b-e.a);check(t>=0&&t<=1&&norm(a.pos-(e.a+(e.b-e.a)*t))<1e-8);}}}
  }
 }
 for(int k=0;k<8;k++){uint64_t decisions=0,landings=0,reacts=0;std::set<std::array<int,3>> endpoints;for(auto&a:h[k].agents){decisions+=a.decisions;landings+=a.landings;reacts+=a.reacts;endpoints.insert({int(a.pos.x*10),int(a.pos.y*10),int(a.pos.z*10)});}check(decisions>=100);check(traveled[k]>20);check(endpoints.size()>15);if(config[k].wing)check(landings>0);if(k==RAT||k==PIGEON)check(reacts>10);std::cout<<k<<" distance sum "<<traveled[k]<<" decisions "<<decisions<<" landings "<<landings<<" reactions "<<reacts<<" max step "<<max_step[k]<<" distinct endpoints "<<endpoints.size()<<"\n";}
 Habitat block;check(block.init(RAT,1,{{-3,0,-3},{3,1,3}},91));auto &a=block.agents[0];a.pos=a.prev={-1,0,0};a.target={2,0,0};a.vel={1,0,0};a.timer=5;check(block.set_blockers({{{-.2,-.1,-.4},{.2,.8,.4}}}));for(int j=0;j<120;j++){block.step(1./30);check(!block.blockers[0].contains(a.pos));}check(a.avoidances>0);
 std::cout<<"200-agent core mean "<<sim_ms/3600<<" ms/tick; "<<checks<<" checks.\n";
}
