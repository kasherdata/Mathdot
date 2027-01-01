#include "../crowd_core.h"
#include <cassert>
#include <chrono>
#include <iomanip>
#include <iostream>
using namespace mathdot_crowds;
int main(){
 World w;std::vector<Place> p={{ {-10,-10},1,2},{{10,10},2,3},{{10,-10},3,2},{{-10,10},0,1},{{0,0},4,2}};
 assert(w.init(300,16,2026,p));World other;assert(other.init(300,16,2026,p));double gap=1e9,minimum_swept=1e9,min_phase=1;uint64_t check=0;
 int seen[8]={};int fear_seen=0,return_seen=0;double mean=0,peak=0;int moves=0,near_pairs=0,synced=0,max_streak=0;std::vector<int> streak(90000,0);
 for(int step=0;step<1200;step++){
  double t=step*DT;V hero={-12+.38*t,1.5*std::sin(t*.19)},v={.38,.285*std::cos(t*.19)};
  w.set_hero(hero,v,true);other.set_hero(hero,v,true);
  if(step==300){w.panic({0,0},12,7);other.panic({0,0},12,7);}
  auto start=std::chrono::steady_clock::now();w.step();double ms=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-start).count();peak=std::max(peak,ms);mean+=ms;
  other.step();
  for(int i=0;i<300;i++){auto&a=w.a[i];const auto&b=other.a[i];assert(a.p.x==b.p.x&&a.p.z==b.p.z&&a.phase==b.phase&&a.action==b.action);++check;seen[a.action]++;if(a.action==FLEE)++fear_seen;if(a.action==RETURN)++return_seen;assert(w.valid(a.p,a.radius));
   if((a.p-a.old).norm()>1e-7)++moves;
   for(int j=i+1;j<300;j++){auto&b=w.a[j];double r=a.radius+b.radius;gap=std::min(gap,(a.p-b.p).norm()-r);double sw=std::sqrt(segment2(a.old,a.p,b.old,b.p))-r;minimum_swept=std::min(minimum_swept,sw);assert(sw>=.014999);++check;
    if((a.p-b.p).norm()<1.2&&a.v.norm()>.1&&b.v.norm()>.1){++near_pairs;double d=std::abs(std::remainder(a.phase-b.phase,1.));min_phase=std::min(min_phase,d);if(d<.015)++synced;int &run=streak[i*300+j];if(d<.015&&std::abs(a.v.norm()-b.v.norm())<.04){++run;max_streak=std::max(max_streak,run);}else run=0;}else streak[i*300+j]=0;
   }
  }
 }
 std::cout<<std::fixed<<std::setprecision(6)<<"checks="<<check<<" gap_m="<<gap<<" swept_gap_m="<<minimum_swept<<" moved_samples="<<moves<<" hero_overlap_samples="<<w.hero_overlaps<<" rejected="<<w.rejected<<" near_moving_pairs="<<near_pairs<<" phase_close="<<synced<<" max_close_equal_speed_streak_s="<<max_streak*DT<<" min_phase_delta="<<min_phase<<" mean_ms="<<mean/1200<<" peak_ms="<<peak<<"\naction_samples=";
 for(int s:seen){std::cout<<s<<" ";}
 std::cout<<"\n";for(int s:seen){assert(s>0);}assert(fear_seen&&return_seen);assert(!w.init(300,4,0,{}));
 for(int n:{1,10,50,300}){World q;assert(q.init(n,16,42,p));auto st=std::chrono::steady_clock::now();for(int i=0;i<500;++i)q.step();std::cout<<"count="<<n<<" mean_ms="<<std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-st).count()/500<<"\n";}
}
