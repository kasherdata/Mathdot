#include "forest_core.h"
#include <iostream>
#include <cassert>
using namespace md_forest;
bool eq(V a,V b){return a.x==b.x&&a.y==b.y&&a.z==b.z;}
bool eqv(Vertex a,Vertex b){return eq(a.p,b.p)&&eq(a.n,b.n)&&eq(a.c,b.c)&&a.wind==b.wind&&a.id==b.id&&eq(a.anchor,b.anchor);}
double area(const Tri&t){return .5*len(cross(t.a[2].p-t.a[0].p,t.a[1].p-t.a[0].p));}
int main(){
 size_t checks=0,foliage=0,wood=0;double min_area=1,max_area=0,max_width_ratio=0;
 for(uint64_t seed:{0ULL,1ULL,20ULL,1234ULL,987654321ULL})for(double h:{.5,2.,8.,30.}){
  Tree a=generate(PINE,seed,h),b=a,c=a;assert(narrow_pine_fascicles(b)&&narrow_pine_fascicles(c));assert(a.tris.size()==b.tris.size()&&b.tris.size()==c.tris.size());assert(eq(a.center,b.center)&&a.h==b.h&&a.radius==b.radius&&a.shoots==b.shoots);
  double old_area=0,new_area=0;
  for(size_t j=0;j<a.tris.size();++j){const Tri&o=a.tris[j],&n=b.tris[j],&d=c.tris[j];assert(o.lod==n.lod&&o.leaf==n.leaf);
   for(int k=0;k<3;k++){assert(eqv(n.a[k],d.a[k]));if(!o.leaf)assert(eqv(o.a[k],n.a[k]));else{assert(o.a[0].id==n.a[k].id&&o.a[0].wind==n.a[k].wind&&eq(o.a[0].anchor,n.a[k].anchor));assert(std::abs(len(n.a[k].n)-1.)<1e-10);assert(dot(n.a[k].n,unit(cross(n.a[2].p-n.a[0].p,n.a[1].p-n.a[0].p)))>.999999);}}
   if(o.leaf){++foliage;old_area+=area(o);new_area+=area(n);assert(area(n)>1e-10);const double L=len(n.a[1].p-(n.a[0].p+n.a[2].p)*.5);const double w=len(n.a[2].p-n.a[0].p);max_width_ratio=std::max(max_width_ratio,w/L);assert(w/L<.043);}else ++wood;
   checks+=10;
  }
  const double ratio=new_area/old_area;min_area=std::min(min_area,ratio);max_area=std::max(max_area,ratio);assert(ratio>.45&&ratio<.65);
 }
 std::cout<<"PINE_FASCICLE_CPU checks="<<checks<<" foliage_tris="<<foliage<<" wood_tris="<<wood<<" area_ratio_min="<<min_area<<" area_ratio_max="<<max_area<<" max_width_length="<<max_width_ratio<<"\n";
}
