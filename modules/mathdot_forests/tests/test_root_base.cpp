// SPDX-License-Identifier: MIT
// Compile against the exact pre-repair forest_core.h staged as ROOT_LEGACY_HEADER.
// The old namespace is renamed only for this test translation unit.
#ifndef ROOT_LEGACY_HEADER
#error "Stage the pinned original forest_core.h as ROOT_LEGACY_HEADER"
#endif
#define md_forest legacy_md_forest
#include ROOT_LEGACY_HEADER
#undef md_forest
#include "../forest_core.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <limits>
using namespace md_forest;
static unsigned long long checks=0;
static void need(bool b,const char*label){checks++;if(!b){std::fprintf(stderr,"ROOT_BASE_REFUSED %s\n",label);std::exit(2);}}
static bool bits(double a,double b){return std::memcmp(&a,&b,sizeof(double))==0;}
template<class A,class B>static bool vecbits(const A&a,const B&b){return bits(a.x,b.x)&&bits(a.y,b.y)&&bits(a.z,b.z);}
template<class A,class B>static bool vertexbits(const A&a,const B&b){return vecbits(a.p,b.p)&&vecbits(a.n,b.n)&&vecbits(a.c,b.c)&&bits(a.wind,b.wind)&&bits(a.id,b.id)&&vecbits(a.anchor,b.anchor);}
template<class A,class B>static bool tribits(const A&a,const B&b){if(a.leaf!=b.leaf||a.lod!=b.lod)return false;for(int i=0;i<3;i++)if(!vertexbits(a.a[i],b.a[i]))return false;return true;}
template<class A,class B>static bool meta(const A&a,const B&b){return bits(a.h,b.h)&&bits(a.radius,b.radius)&&bits(a.nominal_h,b.nominal_h)&&vecbits(a.center,b.center)&&a.shoots==b.shoots;}
template<class A,class B>static bool same(const A&a,const B&b){if(a.tris.size()!=b.tris.size()||!meta(a,b))return false;for(size_t i=0;i<a.tris.size();i++)if(!tribits(a.tris[i],b.tris[i]))return false;return true;}
static size_t first_band(uint64_t seed){RNG r{seed};(void)r.range(.84,1.20);return (6+r.next()%4)*28;}
static void verify(const Tree&legacy,const Tree&x,uint64_t seed,int mode){
 const size_t begin=first_band(seed),count=mode==1?28:84,extra=count-28;
 need(!x.tris.empty()&&meta(legacy,x)&&x.tris.size()==legacy.tris.size()+extra,"exact metadata, expected triangle count");
 for(size_t i=0;i<begin;i++)need(tribits(legacy.tris[i],x.tris[i]),"all root prefix bytes");
 for(size_t i=begin+28;i<legacy.tris.size();i++)need(tribits(legacy.tris[i],x.tris[i+extra]),"all upper trunk, branches, foliage bytes");
 std::vector<std::array<Vertex,14>> rings(count/28+1);
 for(size_t k=0;k+1<rings.size();k++)for(size_t i=0;i<14;i++){
   const auto&t=x.tris[begin+k*28+2*i];const auto&u=x.tris[begin+k*28+2*i+1];
   rings[k][i]=t.a[0];rings[k+1][i]=u.a[1];
 }
 for(size_t k=0;k+1<rings.size();k++)for(size_t i=0;i<14;i++){
  size_t j=(i+1)%14;const Tri&t=x.tris[begin+k*28+2*i],&u=x.tris[begin+k*28+2*i+1];
  need(!t.leaf&&!u.leaf&&t.lod==2&&u.lod==2,"changed triangles only wood lod2");
  need(vertexbits(t.a[0],rings[k][i])&&vertexbits(t.a[1],rings[k+1][j])&&vertexbits(t.a[2],rings[k][j])&&vertexbits(u.a[0],rings[k][i])&&vertexbits(u.a[1],rings[k+1][i])&&vertexbits(u.a[2],rings[k+1][j]),"exact ring incidence");
  for(const auto*f:{&t,&u}){
   V n=cross(f->a[2].p-f->a[0].p,f->a[1].p-f->a[0].p);need(len(n)>1e-10,"nondegenerate");
   for(const Vertex&v:f->a){need(root_finite(v.p)&&root_finite(v.n)&&std::abs(len(v.n)-1)<1e-8&&len(v.p-x.center)<x.radius,"finite unit normals and old enclosing sphere");need(dot(n,V{v.p.x,0,v.p.z})>0,"outward face every vertex");}
  }
 }
 for(size_t i=0;i<14;i++){need(vertexbits(rings.back()[i],legacy.tris[begin+2*i+1].a[1]),"unchanged shared upper ring bytes");need(rings.front()[i].p.y<0&&rings[1][i].p.y>0,"closed planar crossing");}
 double prev_hi=-1e100;for(const auto&ring:rings){double lo=1e100,hi=-1e100;for(const Vertex&v:ring){lo=std::min(lo,v.p.y);hi=std::max(hi,v.p.y);}need(lo>prev_hi,"strict Y bands");prev_hi=hi;}
 // Independently check every vertex of the plane-section polygon, its strict
 // clockwise angular steps and total winding; disjoint sector cones are simple.
 double turns=0;std::array<V,28> section{};
 for(size_t i=0;i<14;i++){V a=rings.front()[i].p;for(size_t j=0;j<2;j++){V b=rings[1][(i+j)%14].p;double t=-a.y/(b.y-a.y);need(t>0&&t<1,"crossing inside edge");section[2*i+j]=a+(b-a)*t;}}
 for(size_t i=0;i<28;i++){V a=section[i],b=section[(i+1)%28];double c=a.x*b.z-a.z*b.x;need(c<0&&len(b-a)>0,"simple clockwise section");turns+=std::atan2(c,a.x*b.x+a.z*b.z);}
 need(std::abs(turns+2*PI)<1e-8,"one closed contact loop");
}
int main(){
 const double heights[]={7,8,7,5,8,6,2};
 for(int k=0;k<7;k++)for(uint64_t seed=1234;seed<1239;seed++){auto old=legacy_md_forest::generate(k,seed,heights[k]);Tree now=generate(k,seed,heights[k]);need(same(old,now),"all 35 legacy byte-exact old source");need(same(now,generate(k,seed,heights[k],0)),"explicit mode0 byte-exact");}
 int primary=0,held=0,refused=0;
 for(uint64_t seed=1234;seed<1239;seed++)for(double h:{.5,7.,30.}){Tree old=generate(OAK,seed,h);for(int m=1;m<=2;m++){Tree x=generate(OAK,seed,h,m);verify(old,x,seed,m);need(same(x,generate(OAK,seed,h,m)),"candidate deterministic");primary++;}}
 for(uint64_t seed:{uint64_t(1),uint64_t(77),uint64_t(2027),uint64_t(0xffffffffffffffffULL)}){Tree old=generate(OAK,seed,7);for(int m=1;m<=2;m++){Tree x=generate(OAK,seed,7,m);if(x.tris.empty()){refused++;continue;}verify(old,x,seed,m);held++;}}
 need(held>0,"heldout positive cases");
 for(int k=1;k<7;k++){for(int m=1;m<=2;m++)need(generate(k,1,7,m).tris.empty(),"unsupported species refused");}
 for(int m:{-1,3})need(generate(OAK,1,7,m).tris.empty(),"unsupported mode refused");
 need(generate(OAK,1,0,1).tris.empty()&&generate(OAK,1,std::numeric_limits<double>::quiet_NaN(),2).tris.empty(),"invalid settings refused");
 std::printf("FOREST_ROOT_CORE checks=%llu legacy=35 primary=%d held=%d refused=%d failures=0\n",checks,primary,held,refused);
}
