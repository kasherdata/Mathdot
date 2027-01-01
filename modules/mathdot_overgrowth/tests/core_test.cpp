// SPDX-License-Identifier: MIT
#include "../overgrowth_core.h"
#include <cassert>
#include <iostream>
#include <chrono>
using namespace mathdot_overgrowth;
void quad(std::vector<Tri>&t,Vec a,Vec b,Vec c,Vec d){t.push_back(tri(a,b,c));t.push_back(tri(a,c,d));}
int main(){
 std::vector<Tri> tris;quad(tris,{-2,0,0},{-2,6,0},{2,6,0},{2,0,0});
 quad(tris,{-2,0,0},{-2,0,-2},{-2,6,-2},{-2,6,0}); // adjacent wall
 BVH m(tris);Settings s;s.age=1;s.branching=.7;s.length=5;
 int checks=0;double worst=1e10;int min_tri=100000,max_tri=0;
 for(int seed=1;seed<=20;seed++){s.seed=seed;auto a=grow(m,{0,.2,0},{0,0,1},s),b=grow(m,{0,.2,0},{0,0,1},s);
  assert(!a.error[0]&&a.stems.size()==b.stems.size()&&a.triangles==b.triangles);checks++;
  assert(a.main_length>=4.94&&a.main_length<=5.02&&a.triangles<=s.budget);checks++;
  int sum=0;for(size_t k=0;k<a.stems.size();k++){auto &st=a.stems[k];assert(st.p.size()==b.stems[k].p.size());checks++;
   sum+=END_COST+(st.p.size()-1)*SEG_COST+st.leaves*LEAF_COST;
   for(size_t i=0;i<st.p.size();i++){assert((st.p[i]-b.stems[k].p[i]).sq()==0);checks++;if(i){assert(m.clear(st.p[i-1],st.p[i],st.radius));checks++;
    for(int j=0;j<=16;j++){Vec q=st.p[i-1]+(st.p[i]-st.p[i-1])*(j/16.0);double d=std::sqrt(m.nearest(q).sq)-st.radius;worst=std::min(worst,d);assert(d>=0);checks++;}}}
  }assert(sum==a.triangles);checks++; min_tri=std::min(min_tri,sum);max_tri=std::max(max_tri,sum);
 }
 s.budget=150;s.seed=4;auto low=grow(m,{0,.2,0},{0,0,1},s);assert(!low.error[0]&&low.truncated&&low.triangles<=150);checks++;
 std::vector<Tri> shortwall;quad(shortwall,{-1,0,0},{-1,1,0},{1,1,0},{1,0,0});BVH small_wall(shortwall);s.budget=3000;s.length=3;s.branching=0;auto over=grow(small_wall,{0,.8,0},{0,0,1},s);std::cerr<<"edge: "<<over.error<<" main "<<over.main_length<<" hanging "<<over.hanging<<" attached "<<over.attached<<"\n";assert(!over.error[0]&&over.hanging>0);checks++;
 s.radius=.08;s.step=.05;assert(grow(m,{0,0,0},{0,0,1},s).error[0]);checks++;
 std::cout<<"core checks "<<checks<<" minimum sampled clearance beyond radius "<<worst<<"m, triangle counts "<<min_tri<<".."<<max_tri<<" hanging "<<over.hanging<<"\n";
}
