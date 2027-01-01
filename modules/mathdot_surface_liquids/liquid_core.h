// SPDX-License-Identifier: MIT
#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <memory>
#include <vector>
namespace mathdot_liquids {
constexpr int KINDS=5, SOLES=100, RING=32;
constexpr double DT=1./30.;
struct V {double x=0,y=0,z=0; V operator+(V b)const{return{x+b.x,y+b.y,z+b.z};}V operator-(V b)const{return{x-b.x,y-b.y,z-b.z};}V operator*(double d)const{return{x*d,y*d,z*d};}double norm()const{return std::sqrt(x*x+y*y+z*z);}bool finite()const{return std::isfinite(x)&&std::isfinite(y)&&std::isfinite(z);}};
using Amount=std::array<double,KINDS>;
constexpr std::array<double,KINDS> mobility{{1.35,.72,1.90,1.25,1.00}};
constexpr std::array<double,KINDS> drying{{.000024,.000001,.000036,.000021,.000018}};
constexpr std::array<std::array<double,3>,KINDS> pigment{{{{.35,.035,.10}},{{.52,.32,.06}},{{.24,.53,.63}},{{.17,.65,.35}},{{.48,.06,.12}}}};
struct Cell {V center;double area=.1,boundary=0;std::array<int,3> verts{{-1,-1,-1}};};
struct Edge {int a=0,b=0;double width=.1,length=.2;int kind=0;int delay=0,drip=-1;}; // 0 surface,1 groove,2 directed falling
struct Graph{
 std::vector<Cell> cells;std::vector<Edge> edges;
 std::vector<double> perimeter;std::vector<int> degree;
 int vertices=0,drips=0;
};
struct Flight{std::array<Amount,RING> buf{};};
struct Model{
 std::shared_ptr<Graph> graph;
 std::vector<Amount> volume,delta,outgoing,raw,exposed;
 std::vector<Flight> flying;
 std::array<Amount,SOLES> sole{};
 Amount poured{},evaporated{};
 double evaporation_scale=1;
 uint64_t ticks=0;
 bool configured()const{return bool(graph);}
 bool reset(std::vector<Cell> cells,std::vector<Edge> edges,int vertices,double evap){
  if(cells.empty()||cells.size()>8192||edges.size()>32768||vertices<1||vertices>24576||!std::isfinite(evap)||evap<0||evap>20)return false;
  auto g=std::make_shared<Graph>();g->cells=std::move(cells);g->edges=std::move(edges);g->vertices=vertices;
  g->degree.resize(g->cells.size(),0);g->perimeter.resize(g->cells.size(),0);
  for(size_t i=0;i<g->cells.size();i++){
   const Cell&c=g->cells[i];if(!c.center.finite()||c.center.norm()>1e5||!std::isfinite(c.area)||c.area<1e-6||c.area>100||!std::isfinite(c.boundary)||c.boundary<0||c.boundary>100)return false;
   for(int v:c.verts)if(v<0||v>=vertices)return false;
   g->perimeter[i]=c.boundary;
  }
  std::vector<uint64_t> keys;keys.reserve(g->edges.size());
  for(auto&e:g->edges){
   if(e.a<0||e.b<0||e.a==e.b||e.a>=int(g->cells.size())||e.b>=int(g->cells.size())||!std::isfinite(e.length)||!std::isfinite(e.width)||e.width<=0||e.width>100||e.length<.0001||e.length>100||e.kind<0||e.kind>2)return false;
   uint64_t key=(uint64_t(std::min(e.a,e.b))<<32)|uint64_t(std::max(e.a,e.b));keys.push_back(key);
   ++g->degree[e.a];++g->degree[e.b];g->perimeter[e.a]+=e.width;g->perimeter[e.b]+=e.width;
   if(g->degree[e.a]>32||g->degree[e.b]>32)return false;
   if(e.kind==2){
    double drop=g->cells[e.a].center.y-g->cells[e.b].center.y;
    if(drop<.01||g->drips>=256)return false;
    e.delay=std::clamp(int(std::ceil(std::sqrt(2*drop/9.81)/DT)),1,RING-1);e.drip=g->drips++;
   }
  }
  std::sort(keys.begin(),keys.end());if(std::adjacent_find(keys.begin(),keys.end())!=keys.end())return false;
  Model fresh;fresh.graph=std::move(g);fresh.evaporation_scale=evap;
  size_t n=fresh.graph->cells.size();
  fresh.volume.resize(n);fresh.delta.resize(n);fresh.outgoing.resize(n);fresh.exposed.resize(n);
  fresh.raw.resize(fresh.graph->edges.size());fresh.flying.resize(fresh.graph->drips);
  *this=std::move(fresh);return true;
 }
 bool accept(int i,int kind,double amount)const{return graph&&i>=0&&i<int(volume.size())&&kind>=0&&kind<KINDS&&std::isfinite(amount)&&amount>0&&amount<=1.;}
 bool pour(int i,int kind,double amount){if(!accept(i,kind,amount))return false;volume[i][kind]+=amount;poured[kind]+=amount;return true;}
 bool foot(int id,int cell,double pickup,double deposit){
  if(!graph||id<0||id>=SOLES||cell<0||cell>=int(volume.size())||!std::isfinite(pickup)||!std::isfinite(deposit)||pickup<0||pickup>1||deposit<0||deposit>1)return false;
  for(int k=0;k<KINDS;k++){
   double s=sole[id][k]*deposit;sole[id][k]-=s;volume[cell][k]+=s;
   // Cap only the new pickup volume, not preexisting mass.
   double f=std::min({volume[cell][k]*pickup,.000025,std::max(0.,.00005-sole[id][k])});
   volume[cell][k]-=f;sole[id][k]+=f;
  }
  return true;
 }
 double total_surface(int k)const{double s=0;for(const auto&v:volume)s+=v[k];return s;}
 double total_feet(int k)const{double s=0;for(const auto&v:sole)s+=v[k];return s;}
 double total_flight(int k)const{double s=0;for(const auto&f:flying)for(const auto&v:f.buf)s+=v[k];return s;}
 bool active()const{if(!graph)return false;for(const auto&v:volume)for(double x:v)if(x>0)return true;for(const auto&f:flying)for(const auto&v:f.buf)for(double x:v)if(x>0)return true;return false;}
 double depth(int i,int k)const{return volume[i][k]/graph->cells[i].area;}
 void step(){
  if(!graph)return;
  // Deliver already-accounted airborne parcels only at their scheduled slot.
  const int slot=int(ticks%RING);
  for(const Edge&e:graph->edges)if(e.kind==2){
   Amount& parcel=flying[e.drip].buf[slot];for(int k=0;k<KINDS;k++){volume[e.b][k]+=parcel[k];parcel[k]=0;}
  }
  for(size_t i=0;i<volume.size();i++){delta[i]={};outgoing[i]={};for(int k=0;k<KINDS;k++)exposed[i][k]=graph->cells[i].boundary;}
  // Every edge is evaluated once from a frozen nonnegative state; calculate both directions independently per type.
  for(size_t j=0;j<graph->edges.size();j++){
   const Edge&e=graph->edges[j];const Cell&a=graph->cells[e.a],&b=graph->cells[e.b];
   raw[j]={};
   for(int k=0;k<KINDS;k++){
    double d0=depth(e.a,k),d1=depth(e.b,k);
    if(d1<1e-5)exposed[e.a][k]+=e.width;
    if(d0<1e-5)exposed[e.b][k]+=e.width;
    double dh=(a.center.y-b.center.y)+d0-d1;
    if(e.kind==2&&dh<=0)continue;
    int from=dh>0?e.a:e.b,to=dh>0?e.b:e.a;
    double donor=depth(from,k);
    if(donor<=0||std::abs(dh)<1e-12)continue;
    // Head-driven film flux (m³/s); grooves concentrate flow, falling edges use explicit flight ring.
    double head=std::abs(dh);
    double rate=mobility[k]*(e.kind==1?2.4:1.)*e.width*donor*std::sqrt(2*9.81*head)/std::max(.25,e.length/.18);
    double equalize=head/(1./graph->cells[from].area+1./graph->cells[to].area);
    double q=std::min({rate*DT,equalize/std::max(1,graph->degree[from]),volume[from][k]*.65});
    if(q<=0)continue;
    raw[j][k]=from==e.a?q:-q;outgoing[from][k]+=q;
   }
  }
  for(size_t j=0;j<graph->edges.size();j++){
   const Edge&e=graph->edges[j];
   for(int k=0;k<KINDS;k++){
    double q=raw[j][k];if(q==0)continue;
    int from=q>0?e.a:e.b,to=q>0?e.b:e.a;
    double amount=std::abs(q)*std::min(1.,volume[from][k]/outgoing[from][k]);
    delta[from][k]-=amount;
    if(e.kind==2)flying[e.drip].buf[(slot+e.delay)%RING][k]+=amount;
    else delta[to][k]+=amount;
   }
  }
  for(size_t i=0;i<volume.size();i++)for(int k=0;k<KINDS;k++){
   // Roundoff clamp only; ledger audits maximum conservation error.
   double x=std::max(0.,volume[i][k]+delta[i][k]);
   double edge=std::clamp(exposed[i][k]/std::max(1e-9,graph->perimeter[i]),0.,1.);
   double loss=std::min(x,evaporation_scale*drying[k]*graph->cells[i].area*DT*edge);
   volume[i][k]=x-loss;evaporated[k]+=loss;
  }
  ++ticks;
 }
};
} // namespace
