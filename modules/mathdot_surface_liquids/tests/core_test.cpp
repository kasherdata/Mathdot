#include "../liquid_core.h"
#include <cassert>
#include <chrono>
#include <iomanip>
#include <iostream>
using namespace mathdot_liquids;
struct Example{std::vector<Cell> cells;std::vector<Edge> edges;int bottom=0;};
Example staircase(int width,int steps,int length){
 Example e;
 auto add=[&](int x,double y,double z,double area){int i=int(e.cells.size());e.cells.push_back({{x*.15,y,z},area,.15,{i*3,i*3+1,i*3+2}});return i;};
 auto link=[&](int a,int b,int kind=0){e.edges.push_back({a,b,.15,(e.cells[a].center-e.cells[b].center).norm(),kind});};
 for(int j=0;j<steps;j++){
  int first=e.cells.size();
  for(int x=0;x<width;x++){int i=add(x,(steps-j)*.20,j*.35,.0525);if(x)link(i-1,i,x%4==0?1:0);if(j)link(first-width+x,i,j%2?2:0);}
 }
 e.bottom=e.cells.size();
 for(int z=0;z<length;z++)for(int x=0;x<width;x++){int i=add(x,0,steps*.35+z*.15,.0225);if(x)link(i-1,i);if(z)link(i-width,i);else link(e.bottom-width+x,i,2);}
 return e;
}
int main(){
 auto e=staircase(9,7,14);Model w,other;assert(w.reset(e.cells,e.edges,e.cells.size()*3,0));assert(other.reset(e.cells,e.edges,e.cells.size()*3,0));
 assert(w.pour(4,0,.009));assert(other.pour(4,0,.009));
 uint64_t checks=0;double max_error=0,max_air=0,peak=0,sum=0;int wet_bottom_tick=-1;
 for(int t=0;t<3600;t++){
  auto begin=std::chrono::steady_clock::now();w.step();double ms=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-begin).count();sum+=ms;peak=std::max(peak,ms);other.step();
  double mass=w.total_surface(0)+w.total_flight(0);
  max_error=std::max(max_error,std::abs(mass-.009)/.009);max_air=std::max(max_air,w.total_flight(0));
  assert(std::abs(mass-.009)<1e-11);++checks;
  for(size_t i=0;i<w.volume.size();i++){assert(w.volume[i][0]>=0&&w.volume[i][0]==other.volume[i][0]);++checks;}
  if(wet_bottom_tick<0)for(int i=e.bottom;i<int(w.volume.size());i++)if(w.volume[i][0]>1e-7){wet_bottom_tick=t;break;}
 }
 double bottom=0;for(int i=e.bottom;i<int(w.volume.size());i++)bottom+=w.volume[i][0];assert(bottom>.0081);
 std::cout<<std::fixed<<std::setprecision(9)<<"conservation_relative_max="<<max_error<<" bottom_fraction="<<bottom/.009<<" first_bottom_s="<<wet_bottom_tick*DT<<" max_air_m3="<<max_air<<" checks="<<checks<<" mean_ms="<<sum/3600<<" peak_ms="<<peak<<"\n";
 // Multiple kinds, 50 walkers (100 feet), drying and actual conservative transfer.
 auto f=staircase(20,10,30);Model crowd;assert(crowd.reset(f.cells,f.edges,f.cells.size()*3,1));
 for(int k=0;k<KINDS;k++)assert(crowd.pour(k+8,k,.006));
 for(int t=0;t<1200;t++){
  if(t%3==0)for(int i=0;i<SOLES;i++){int cell=(f.bottom+i*3+t/3)%int(f.cells.size());assert(crowd.foot(i,cell,.22,.45));++checks;}
  crowd.step();
  for(int k=0;k<KINDS;k++){double ledger=crowd.total_surface(k)+crowd.total_flight(k)+crowd.total_feet(k)+crowd.evaporated[k];assert(std::abs(ledger-crowd.poured[k])<1e-10);++checks;}
 }
 double feet=0,dry=0;for(int k=0;k<KINDS;k++){feet+=crowd.total_feet(k);dry+=crowd.evaporated[k];}assert(feet>0&&dry>0);
 assert(!crowd.foot(100,0,1,1));assert(!crowd.pour(0,0,-1));assert(!crowd.reset({}, {},1,0));assert(crowd.configured());
 std::cout<<"crowd_checks="<<checks<<" feet_total_m3="<<feet<<" dried_total_m3="<<dry<<"\n";
 for(int n:{1,10,50}){Model c;assert(c.reset(f.cells,f.edges,f.cells.size()*3,0));for(int k=0;k<KINDS;k++)c.pour(k,k,.006);auto st=std::chrono::steady_clock::now();for(int t=0;t<300;t++){for(int id=0;id<n*2;id++)c.foot(id,(id+t)%c.volume.size(),.2,.4);c.step();}std::cout<<"walkers="<<n<<" graph_cells="<<c.volume.size()<<" mean_ms="<<std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-st).count()/300<<"\n";}
}
