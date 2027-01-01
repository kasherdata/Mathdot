// SPDX-License-Identifier: MIT
#include "mathdot_surface_liquids.h"
#include "core/object/class_db.h"
#include "core/variant/typed_array.h"
using namespace mathdot_liquids;
void MathdotSurfaceLiquids3D::_bind_methods(){
 ClassDB::bind_method(D_METHOD("configure","centers","areas","boundaries","cell_vertices","vertex_count","endpoints","widths","lengths","kinds"),&MathdotSurfaceLiquids3D::configure);
 ClassDB::bind_method(D_METHOD("pour","cell","kind","litres"),&MathdotSurfaceLiquids3D::pour);
 ClassDB::bind_method(D_METHOD("foot_contact","foot_id","cell","pickup","deposit"),&MathdotSurfaceLiquids3D::foot_contact,DEFVAL(.25),DEFVAL(.5));
 ClassDB::bind_method(D_METHOD("request_oil_effect","cell"),&MathdotSurfaceLiquids3D::request_oil_effect);
 ClassDB::bind_method(D_METHOD("set_automatic","value"),&MathdotSurfaceLiquids3D::set_automatic);
 ClassDB::bind_method(D_METHOD("is_automatic"),&MathdotSurfaceLiquids3D::is_automatic);
 ClassDB::bind_method(D_METHOD("set_evaporation_scale","value"),&MathdotSurfaceLiquids3D::set_evaporation_scale);
 ClassDB::bind_method(D_METHOD("get_evaporation_scale"),&MathdotSurfaceLiquids3D::get_evaporation_scale);
 ClassDB::bind_method(D_METHOD("is_pending"),&MathdotSurfaceLiquids3D::is_pending);
 ClassDB::bind_method(D_METHOD("advance","steps"),&MathdotSurfaceLiquids3D::advance);
 ClassDB::bind_method(D_METHOD("get_cell_count"),&MathdotSurfaceLiquids3D::get_cell_count);
 ClassDB::bind_method(D_METHOD("get_vertex_count"),&MathdotSurfaceLiquids3D::get_vertex_count);
 ClassDB::bind_method(D_METHOD("get_ticks"),&MathdotSurfaceLiquids3D::get_ticks);
 ClassDB::bind_method(D_METHOD("get_dropped_ticks"),&MathdotSurfaceLiquids3D::get_dropped_ticks);
 ClassDB::bind_method(D_METHOD("get_volumes"),&MathdotSurfaceLiquids3D::get_volumes);
 ClassDB::bind_method(D_METHOD("get_ledger"),&MathdotSurfaceLiquids3D::get_ledger);
 ClassDB::bind_method(D_METHOD("get_vertex_rgba8"),&MathdotSurfaceLiquids3D::get_vertex_rgba8);
 ClassDB::bind_method(D_METHOD("get_drips"),&MathdotSurfaceLiquids3D::get_drips);
 ADD_PROPERTY(PropertyInfo(Variant::BOOL,"automatic"),"set_automatic","is_automatic");
 ADD_PROPERTY(PropertyInfo(Variant::FLOAT,"evaporation_scale",PROPERTY_HINT_RANGE,"0,20,.01"),"set_evaporation_scale","get_evaporation_scale");
 ADD_SIGNAL(MethodInfo("snapshot_changed"));
 ADD_SIGNAL(MethodInfo("oil_effect_requested",PropertyInfo(Variant::INT,"cell"),PropertyInfo(Variant::FLOAT,"represented_litres")));
}
MathdotSurfaceLiquids3D::~MathdotSurfaceLiquids3D(){if(pending())WorkerThreadPool::get_singleton()->wait_for_task_completion(task);}
void MathdotSurfaceLiquids3D::apply(Model&m,const Command&c){if(c.type==0)m.pour(c.a,c.b,c.x);else m.foot(c.a,c.b,c.x,c.y);}
void MathdotSurfaceLiquids3D::draw_data(const Model&m,Output&out){
 out.pixels.clear();out.drops.clear();if(!m.graph)return;
 struct Sample{double area=0;Amount depth{};};std::vector<Sample> samples(m.graph->vertices);
 for(size_t i=0;i<m.volume.size();i++){
  const Cell&c=m.graph->cells[i];for(int id:c.verts){Sample&s=samples[id];s.area+=c.area;for(int k=0;k<KINDS;k++)s.depth[k]+=m.volume[i][k];}
 }
 out.pixels.resize(size_t((m.graph->vertices+255)/256)*256*4,0);
 auto byte=[](double v){return uint8_t(std::clamp(int(std::lround(v*255)),0,255));};
 for(size_t i=0;i<samples.size();i++){
  const Sample&s=samples[i];double total=0;std::array<double,3> rgb{};
  for(int k=0;k<KINDS;k++){total+=s.depth[k];for(int j=0;j<3;j++)rgb[j]+=s.depth[k]*pigment[k][j];}
  if(total<=0||s.area<=0)continue;
  for(int j=0;j<3;j++)out.pixels[4*i+j]=byte(rgb[j]/total);
  out.pixels[4*i+3]=byte(std::sqrt(std::clamp((total/s.area)/.008,0.,1.)));
 }
 struct Drop{double amount;V p;std::array<double,3>rgb;};std::vector<Drop> dr;
 const int slot=int(m.ticks%RING);
 for(const Edge&e:m.graph->edges)if(e.kind==2){
  for(int j=0;j<RING;j++){
   const auto&v=m.flying[e.drip].buf[j];double total=0;std::array<double,3>rgb{};
   for(int k=0;k<KINDS;k++){total+=v[k];for(int d=0;d<3;d++)rgb[d]+=v[k]*pigment[k][d];}
   if(total<1e-9)continue;
   int remain=(j-slot+RING)%RING;double t=std::clamp(1.-double(remain)/e.delay,0.,1.);
   V a=m.graph->cells[e.a].center,b=m.graph->cells[e.b].center;V p=a+(b-a)*t;p.y=a.y+(b.y-a.y)*t*t;
   for(double&c:rgb){c/=total;}dr.push_back({total,p,rgb});
  }
 }
 std::sort(dr.begin(),dr.end(),[](const Drop&a,const Drop&b){return a.amount>b.amount;});
 size_t n=std::min<size_t>(512,dr.size());out.drops.reserve(n*7);
 for(size_t i=0;i<n;i++){const auto&d=dr[i];out.drops.push_back(d.p.x);out.drops.push_back(d.p.y);out.drops.push_back(d.p.z);out.drops.push_back(std::clamp(std::cbrt(d.amount*.24),.008,.065));for(double c:d.rgb)out.drops.push_back(c);}
}
void MathdotSurfaceLiquids3D::run(void*data){Work*w=static_cast<Work*>(data);for(const Command&c:w->commands)apply(w->state,c);for(int i=0;i<w->steps;i++)w->state.step();draw_data(w->state,w->output);}
void MathdotSurfaceLiquids3D::update_processing(){if(is_inside_tree())set_physics_process(pending()||(automatic&&(model.active()||!commands.empty())));}
void MathdotSurfaceLiquids3D::consume(){WorkerThreadPool::get_singleton()->wait_for_task_completion(task);task=WorkerThreadPool::INVALID_TASK_ID;std::swap(model,work.state);std::swap(visible,work.output);model.evaporation_scale=evaporation_scale;emit_signal(SNAME("snapshot_changed"));}
void MathdotSurfaceLiquids3D::pump(double dt){
 auto*pool=WorkerThreadPool::get_singleton();
 if(automatic)accumulator+=dt;
 if(accumulator>.12){dropped_ticks+=uint64_t((accumulator-.12)/DT);accumulator=.12;}
 if(pending()){if(!pool->is_task_completed(task))return;consume();}
 if(automatic&&(model.active()||!commands.empty())&&accumulator+1e-9>=DT){
  work.state=model;work.state.evaporation_scale=evaporation_scale;work.commands.swap(commands);commands.clear();
  work.steps=std::min(2,int((accumulator+1e-9)/DT));accumulator=std::max(0.,accumulator-work.steps*DT);
  task=pool->add_native_task(&MathdotSurfaceLiquids3D::run,&work,false,"Mathdot surface liquid flux");
 }
 update_processing();
}
void MathdotSurfaceLiquids3D::_notification(int what){if(what==NOTIFICATION_READY)update_processing();if(what==NOTIFICATION_PHYSICS_PROCESS)pump(get_physics_process_delta_time());}
bool MathdotSurfaceLiquids3D::configure(PackedVector3Array centers,PackedFloat32Array areas,PackedFloat32Array boundaries,PackedInt32Array cell_vertices,int vertex_count,PackedInt32Array endpoints,PackedFloat32Array widths,PackedFloat32Array lengths,PackedInt32Array kinds){
 if(pending()||centers.size()!=areas.size()||centers.size()!=boundaries.size()||cell_vertices.size()!=centers.size()*3||endpoints.size()!=widths.size()*2||widths.size()!=lengths.size()||widths.size()!=kinds.size())return false;
 std::vector<Cell>cells;std::vector<Edge>edges;cells.reserve(centers.size());edges.reserve(widths.size());
 for(int i=0;i<centers.size();i++){Vector3 p=centers[i];cells.push_back({{p.x,p.y,p.z},areas[i],boundaries[i],{cell_vertices[i*3],cell_vertices[i*3+1],cell_vertices[i*3+2]}});}
 for(int i=0;i<widths.size();i++)edges.push_back({endpoints[i*2],endpoints[i*2+1],widths[i],lengths[i],kinds[i]});
 if(!model.reset(std::move(cells),std::move(edges),vertex_count,evaporation_scale))return false;
 commands.clear();work.commands.clear();accumulator=0;dropped_ticks=0;draw_data(model,visible);update_processing();emit_signal(SNAME("snapshot_changed"));return true;
}
bool MathdotSurfaceLiquids3D::pour(int c,int k,double litres){
 double amount=litres*.001;if(!model.accept(c,k,amount)||commands.size()>=512)return false;
 commands.push_back({0,c,k,amount,0});update_processing();return true;
}
bool MathdotSurfaceLiquids3D::foot_contact(int id,int c,double pickup,double deposit){
 if(!model.graph||id<0||id>=SOLES||c<0||c>=int(model.volume.size())||!std::isfinite(pickup)||!std::isfinite(deposit)||pickup<0||pickup>1||deposit<0||deposit>1||commands.size()>=512)return false;
 commands.push_back({1,id,c,pickup,deposit});update_processing();return true;
}
bool MathdotSurfaceLiquids3D::request_oil_effect(int c){
 // A game-art event only. No combustion simulation, temperature, real ignition, fuel consumption, or fire-system edit.
 if(!model.graph||c<0||c>=int(model.volume.size())||model.volume[c][1]<=1e-9)return false;
 emit_signal(SNAME("oil_effect_requested"),c,model.volume[c][1]*1000.);return true;
}
void MathdotSurfaceLiquids3D::set_automatic(bool p){automatic=p;accumulator=0;update_processing();}
void MathdotSurfaceLiquids3D::set_evaporation_scale(double p){if(std::isfinite(p))evaporation_scale=std::clamp(p,0.,20.);}
int MathdotSurfaceLiquids3D::advance(int steps){if(automatic||pending()||!model.graph||steps<1||steps>3600)return -1;model.evaporation_scale=evaporation_scale;for(auto&c:commands)apply(model,c);commands.clear();for(int i=0;i<steps;i++)model.step();draw_data(model,visible);emit_signal(SNAME("snapshot_changed"));return steps;}
PackedFloat64Array MathdotSurfaceLiquids3D::get_volumes()const{PackedFloat64Array out;out.resize(model.volume.size()*KINDS);double*w=out.ptrw();for(const auto&v:model.volume)for(double q:v)*w++=q;return out;}
PackedFloat64Array MathdotSurfaceLiquids3D::get_ledger()const{PackedFloat64Array out;out.resize(KINDS*5);double*w=out.ptrw();for(int k=0;k<KINDS;k++){*w++=model.poured[k];*w++=model.total_surface(k);*w++=model.total_flight(k);*w++=model.total_feet(k);*w++=model.evaporated[k];}return out;}
PackedByteArray MathdotSurfaceLiquids3D::get_vertex_rgba8()const{PackedByteArray out;out.resize(visible.pixels.size());if(!visible.pixels.empty())memcpy(out.ptrw(),visible.pixels.data(),visible.pixels.size());return out;}
PackedFloat32Array MathdotSurfaceLiquids3D::get_drips()const{PackedFloat32Array out;out.resize(visible.drops.size());if(!visible.drops.empty())memcpy(out.ptrw(),visible.drops.data(),visible.drops.size()*sizeof(float));return out;}
