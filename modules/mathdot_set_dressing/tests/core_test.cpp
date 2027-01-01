#include "../dressing_core.h"
#include <cassert>
#include <chrono>
#include <fstream>
#include <iostream>
#include <set>
using namespace md_dress;
std::vector<Prop> catalog={{"bed","bed",1.35,.85,2,96},{"cabinet","cabinet",.85,1.6,.4,48},{"table","table",1.15,.8,.8,60},{"chair","chair",.44,.95,.48,72},{"cup","cup",.11,.16,.11,12},{"rug","rug",1.2,.02,.9,12},{"counter","counter",1.8,.91,.55,60},{"pot","pot",.23,.3,.23,12},{"crate","crate",.5,.5,.5,36},{"barrel","barrel",.5,.82,.5,12},{"book","book",.21,.06,.28,12},{"tool","tool",.26,.12,.25,12},{"pebble","pebble",.14,.10,.12,12},{"leaf","leaf",.18,.02,.09,12},{"straw","straw",.21,.03,.15,12},{"puddle","puddle",.7,.008,.4,12},{"moss","moss",.25,.02,.15,12}};
void write(std::ostream&o,const Result &r){o<<"[";bool first=true;for(auto &v:r.places){if(!first)o<<",";first=false;o<<"{\"prop\":"<<v.prop<<",\"position\":["<<v.x<<","<<v.y<<","<<v.z<<"],\"rotation\":"<<v.rotation<<",\"support\":"<<v.support<<"}";}o<<"]";}
int main(int argc,char**argv){Room rm;rm.doors={{0,3.5},{8,3.5}};rm.low_spots={{2.4,2.4}};rm.shade_spots={{.35,1.3},{.35,2.5},{.35,5.2},{2.5,6.65},{5,6.65},{7.65,1.5}};int count=0,total=0,missing=0;std::set<std::string> unique;auto start=std::chrono::steady_clock::now();std::ofstream file;if(argc>1){file.open(argv[1]);file<<"{\"catalog\":[";for(size_t i=0;i<catalog.size();i++){auto &p=catalog[i];if(i)file<<",";file<<"{\"id\":\""<<p.id<<"\",\"kind\":\""<<p.kind<<"\",\"size\":["<<p.w<<","<<p.h<<","<<p.d<<"],\"triangles\":"<<p.triangles<<"}";}file<<"],\"rooms\":[";}
 int room_no=0;for(auto purpose:{"bedroom","kitchen","tavern","storeroom","study","outside"})for(int i=0;i<2;i++){
 auto r=generate(rm,catalog,preset(purpose),i+173);auto again=generate(rm,catalog,preset(purpose),i+173);assert(r.ok&&again.ok&&valid(rm,catalog,r.places));
 assert(r.places.size()==again.places.size());for(size_t j=0;j<r.places.size();j++){auto a=r.places[j],b=again.places[j];assert(a.x==b.x&&a.z==b.z&&a.prop==b.prop&&a.rotation==b.rotation);count++;}assert(r.places.size()>=2);total+=r.places.size();missing+=r.missing.size();if(file){if(room_no++)file<<",";file<<"{\"purpose\":\""<<purpose<<"\",\"seed\":"<<i+173<<",\"placements\":";write(file,r);file<<",\"triangles\":"<<r.triangles<<"}";}
 std::vector<Place> lock{r.places[0]};assert(lock[0].support==-1);auto regen=generate(rm,catalog,preset(purpose),111,lock);assert(regen.ok&&regen.places[0].locked&&regen.places[0].x==lock[0].x&&regen.places[0].z==lock[0].z);count+=4;
 }
 if(file)file<<"]}";
 Room impossible=rm;impossible.budget=0;auto blank=generate(impossible,catalog,preset("tavern"),2);assert(blank.ok&&blank.places.empty()&&!blank.missing.empty());Room invalid=rm;invalid.clearance=1e9;assert(!generate(invalid,catalog,preset("study"),2).ok);
 auto bad=generate(rm,catalog,preset("study"),2,{{0,4,1,3,0,true,-1}});assert(!bad.ok);
 std::cout<<"checks "<<count+3<<" rooms "<<room_no<<" placed "<<total<<" missing slots "<<missing<<" ms "<<std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-start).count()<<"\n";
 return 0;
}
