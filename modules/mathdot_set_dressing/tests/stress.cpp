#define main core_fixture_main
#include "core_test.cpp"
#undef main
int main(){
 Room rm;rm.doors={{0,3.5},{8,3.5}};rm.low_spots={{2.4,2.4}};rm.shade_spots={{.35,1.3},{.35,2.5},{.35,5.2},{2.5,6.65},{5,6.65},{7.65,1.5}};
 int total=0,missing=0,checks=0;auto start=std::chrono::steady_clock::now();
 for(const char *purpose:{"bedroom","kitchen","tavern","storeroom","study","outside"})for(int i=0;i<50;i++){
 auto a=generate(rm,catalog,preset(purpose),i+701);assert(a.ok&&valid(rm,catalog,a.places));++checks;
 total+=a.places.size();missing+=a.missing.size();
 }
 Place moved{0,2,0,1.5,0,true,-1};
 auto a=generate(rm,catalog,preset("bedroom"),712,{moved});assert(a.ok&&a.places[0].locked&&a.places[0].x==2&&a.places[0].z==1.5);++checks;
 auto blocked=generate(rm,catalog,preset("study"),1,{{0,.68,0,3.5,0,true,-1}});assert(!blocked.ok);++checks;
 Room no=rm;no.low_spots.clear();no.shade_spots.clear();auto exterior=generate(no,catalog,preset("outside"),5);assert(exterior.ok&&std::count(exterior.missing.begin(),exterior.missing.end(),"puddle")==1&&std::count(exterior.missing.begin(),exterior.missing.end(),"moss")==5);++checks;
 std::cout<<checks<<" checks, 300 independent seeded rooms; "<<total<<" placements "<<missing<<" explicit unfilled slots; "<<std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-start).count()<<"ms total standalone editor solver\n";
}
