// SPDX-License-Identifier: MIT
#include "../forest_core.h"
#include <cassert>
#include <chrono>
#include <cstdio>
#include <set>
#include <cstring>
#include <fstream>
using namespace md_forest;
uint64_t hash_tree(const Tree&t){uint64_t h=1469598103934665603ULL;for(auto&tr:t.tris)for(auto v:tr.a){for(double x:{v.p.x,v.p.y,v.p.z,v.n.x,v.n.y,v.n.z,v.c.x,v.c.y,v.c.z,v.wind,v.id}){uint64_t j;memcpy(&j,&x,8);h^=j;h*=1099511628211ULL;}h^=tr.lod;h^=tr.leaf;}return h;}
int main(int argc,char**argv){unsigned long long checks=0;double heights[]={7,8,7,5,8,6,2};
auto start=std::chrono::steady_clock::now();size_t total=0;double mincov=1,maxcov=0;
for(int k=0;k<7;k++){std::set<uint64_t> seeds;size_t counts=0,fol=0;for(int n=0;n<5;n++){
Tree t=generate(k,1234+n,heights[k]);Tree again=generate(k,1234+n,heights[k]);assert(!t.tris.empty()&&hash_tree(t)==hash_tree(again));checks+=2;assert(seeds.insert(hash_tree(t)).second);checks++;
size_t l0=0,l1=0,l2=0;double root_min=100;
for(auto&tri:t.tris){assert(tri.lod>=0&&tri.lod<=2);checks++;l0++;l1+=tri.lod>=1;l2+=tri.lod>=2;fol+=tri.leaf;
for(auto&v:tri.a){assert(std::isfinite(v.p.x)&&std::isfinite(v.p.y)&&std::isfinite(v.p.z)&&std::abs(len(v.n)-1)<1e-8&&len(v.p-t.center)<t.radius&&v.wind>=0&&v.wind<=1);checks++;root_min=std::min(root_min,v.p.y);}}
assert(l0>=l1&&l1>=l2&&l2>0&&root_min<=0);checks++;if(k!=DEAD){assert(l2<l0);checks++;}counts+=l0;total+=l0;
if(n==0){Atlas a=atlas(t,64);assert(a.width==512&&a.height==192&&a.rgba.size()==size_t(a.width*a.height*4));checks++;
for(int row=0;row<3;row++)for(int az=0;az<8;az++){int count=0;for(int y=0;y<64;y++)for(int x=0;x<64;x++){int p=((row*64+y)*a.width+az*64+x)*4;if(a.rgba[p+3]){count++;V N{a.normal[p]/127.5-1,a.normal[p+1]/127.5-1,a.normal[p+2]/127.5-1};assert(std::abs(len(N)-1)<.014);checks++;} if(x==0||x==63||y==0||y==63){assert(a.rgba[p+3]==0);checks++;}}assert(count>4);checks++;mincov=std::min(mincov,count/4096.0);maxcov=std::max(maxcov,count/4096.0);}
}}
printf("species %d total triangles 5 variants %zu leaf triangles %zu distinct hashes %zu\n",k,counts,fol,seeds.size());
}
for(auto k:{-1,7}){assert(generate(k,1,2).tris.empty());checks++;}for(double h:{0.,.49,31.,double(INFINITY),double(NAN)}){assert(generate(OAK,1,h).tris.empty());checks++;}
printf("checks=%llu total_35_triangles=%zu atlas_tile_coverage_range=%.4f..%.4f elapsed=%.3fs\n",checks,total,mincov,maxcov,std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count());
return 0;}
