// SPDX-License-Identifier: MIT
#include "../overgrowth_core.h"
#include <cassert>
#include <chrono>
#include <iostream>
using namespace mathdot_overgrowth;
void quad(std::vector<Tri>&t,Vec a,Vec b,Vec c,Vec d){t.push_back(tri(a,b,c));t.push_back(tri(a,c,d));}
int main(){
 // A vertical wall and upper horizontal cap, a convex 90-degree shared edge;
 // free ends and cap both safe. Explicit signed side tests on a closed tube.
 std::vector<Tri> corner;
 quad(corner,{-1,0,0},{-1,1,0},{1,1,0},{1,0,0});
 quad(corner,{-1,1,0},{-1,1,-2},{1,1,-2},{1,1,0});
 BVH wall(corner);Settings s;s.seed=5;s.length=3;s.branching=0;s.step=.12;s.upward=1;s.light={0,0,-1};
 auto c=grow(wall,{0,.5,0},{0,0,1},s);
 assert(!c.error[0]);int top=0;for(auto p:c.stems[0].p)if(p.y>1&&p.z<-.03)top++;
 assert(top>5);
 std::cout<<"cap points "<<top<<" attached "<<c.attached<<" hanging "<<c.hanging<<"\n";
 // Cylinder with closed top/bottom, original faceted architecture geometry.
 std::vector<Tri> tris;
 constexpr int N=24;
 for(int i=0;i<N;i++){double a=2*3.141592653589793*i/N,b=2*3.141592653589793*(i+1)/N;
  Vec p{std::cos(a),0,std::sin(a)},q{std::cos(b),0,std::sin(b)},u=p+Vec{0,5.6,0},v=q+Vec{0,5.6,0};
  quad(tris,p,q,v,u);tris.push_back(tri({0,0,0},q,p));tris.push_back(tri({0,5.6,0},u,v));
 }
 BVH cylinder(tris);Random random(53);int nearest_checks=0;
 for(int i=0;i<1000;i++){Vec p{random.f()*4-2,random.f()*8-1,random.f()*4-2};double d=1e100;for(auto &t:tris)d=std::min(d,(closest(p,t)-p).sq());assert(std::abs(cylinder.nearest(p).sq-d)<1e-12);nearest_checks++;}
 s.length=5;s.upward=.6;s.branching=.85;s.age=1;s.budget=3000;
 double min_clear=1e100,min_main=1e100,max_ms=0,sum_ms=0;int checks=0,total_triangles=0;
 for(int seed=1;seed<=50;seed++){
  s.seed=seed;auto st=std::chrono::steady_clock::now();auto r=grow(cylinder,{1,.3,0},{1,0,0},s);
  double ms=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-st).count();
  sum_ms+=ms;max_ms=std::max(max_ms,ms);assert(!r.error[0]&&r.triangles<=s.budget);checks++;min_main=std::min(min_main,r.main_length);total_triangles+=r.triangles;
  for(auto &stem:r.stems)for(size_t i=1;i<stem.p.size();i++){
   assert(cylinder.clear(stem.p[i-1],stem.p[i],stem.radius));checks++;
   for(int j=0;j<=8;j++){Vec p=stem.p[i-1]+(stem.p[i]-stem.p[i-1])*(j/8.0);
    // Interior of the cylinder is inside every lateral face plane and y-range.
    bool inside=p.y>0&&p.y<5.6;for(int k=0;k<N&&inside;k++){double ang=2*3.141592653589793*(k+.5)/N;inside=p.x*std::cos(ang)+p.z*std::sin(ang)<std::cos(3.141592653589793/N);}
    assert(!inside);checks++;double d=std::sqrt(cylinder.nearest(p).sq)-stem.radius;min_clear=std::min(min_clear,d);assert(d>=0);checks++;
   }
  }
 }
 std::cout<<"50 editor bakes "<<checks<<" clearance checks, "<<nearest_checks<<" BVH oracle, min main "<<min_main<<", min extra clearance "<<min_clear<<", total triangles "<<total_triangles<<", wall-time sum "<<sum_ms<<"ms max "<<max_ms<<"ms\n";
}
