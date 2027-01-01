#include "../meadow_core.h"
#include <cassert>
#include <chrono>
#include <iostream>
#include <cstring>
#include <map>
using namespace mdmeadow;
int main(){long ncheck=0;auto ck=[&](bool x){++ncheck;if(!x)std::abort();};Settings s;s.cells=64;s.seed=42;s.density=1;s.spacing=.2;auto a=bake(s),b=bake(s);ck(a.size()==b.size());ck(std::memcmp(a.data(),b.data(),a.size()*sizeof(Blade))==0);std::map<std::pair<int,int>,Blade> lookup;for(auto v:a){int x=int(v.x/s.spacing),z=int(v.z/s.spacing);ck(v.x>0&&v.x<12.8&&v.z>0&&v.z<12.8);ck(lookup.emplace(std::make_pair(x,z),v).second);ck(v.rank>=0&&v.rank<1);}
for(int tz=0;tz<2;tz++)for(int tx=0;tx<2;tx++){Settings t=s;t.cells=32;t.gx=tx*32;t.gz=tz*32;auto c=bake(t);for(auto v:c){int x=int(v.x/s.spacing)+t.gx,z=int(v.z/s.spacing)+t.gz;auto it=lookup.find({x,z});ck(it!=lookup.end());auto w=it->second;ck(std::abs(v.x+t.gx*s.spacing-w.x)<2e-6&&std::abs(v.z+t.gz*s.spacing-w.z)<2e-6);ck(v.h==w.h&&v.w==w.w&&v.angle==w.angle&&v.kind==w.kind&&v.rank==w.rank);lookup.erase(it);}}
ck(lookup.empty());Grid den;den.nx=den.nz=2;den.data={0,0,0,0};ck(bake(s,den).empty());Grid h;h.nx=h.nz=2;h.data={2,2,2,2};for(auto v:bake(s,{},h))ck(v.y==2);s.cells=257;ck(!valid(s));s.cells=256;s.seed=7;auto start=std::chrono::steady_clock::now();size_t total=0,low=0;for(int tz=0;tz<5;tz++)for(int tx=0;tx<5;tx++){s.gx=tx*256;s.gz=tz*256;auto blades=bake(s);total+=blades.size();std::vector<float> payload;payload.reserve(16*blades.size());for(auto v:blades){append_instance(payload,v);if(v.rank<.25f)low++;}ck(payload.size()==16*blades.size());}double ms=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-start).count();ck(total>1000000);std::cout<<"checks="<<ncheck<<" failures=0\nactual native offline sampled instances="<<total<<" low="<<low<<" elapsed_ms="<<ms<<" payload_bytes_calculated="<<(total+low)*64<<"\n";}
