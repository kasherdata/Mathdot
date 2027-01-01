// SPDX-License-Identifier: MIT
#include "mathdot_living_air.h"
#include "mist_core.h"
#include "core/object/class_db.h"
void MathdotMistGrid::_bind_methods(){ClassDB::bind_method(D_METHOD("step_grid","density","solid","target","wakes","settings"),&MathdotMistGrid::step_grid);}
Dictionary MathdotMistGrid::step_grid(const PackedFloat32Array &p_density,const PackedByteArray &p_solid,const PackedFloat32Array &p_target,const PackedFloat32Array &p_wakes,const Dictionary &p_settings) const {
 Dictionary out;mdair::Settings s;s.n=int(p_settings.get("n",48));s.span=float(p_settings.get("span",24));s.dt=float(p_settings.get("dt",.1));s.wind_x=float(p_settings.get("wind_x",.25));s.wind_z=float(p_settings.get("wind_z",0));s.diffusion=float(p_settings.get("diffusion",.12));s.relax=float(p_settings.get("relax",.25));
 const int total=s.n>=8&&s.n<=96?s.n*s.n:0;if(!mdair::valid(s)||p_density.size()!=total||p_solid.size()!=total||p_target.size()!=total||p_wakes.size()%6!=0||p_wakes.size()>384){out["error"]="Invalid grid size, settings or wake inputs";return out;}
 std::vector<float> q,t;std::vector<uint8_t> mask;std::vector<mdair::Wake>w; q.reserve(total);t.reserve(total);mask.reserve(total);for(int i=0;i<total;i++){q.push_back(p_density[i]);t.push_back(p_target[i]);mask.push_back(p_solid[i]);}for(int i=0;i<p_wakes.size();i+=6)w.push_back({p_wakes[i],p_wakes[i+1],p_wakes[i+2],p_wakes[i+3],p_wakes[i+4],p_wakes[i+5]});
 auto r=mdair::step(q,mask,t,w,s);if(r.q.empty()){out["error"]="Nonfinite/invalid density, target, blocked-cell mass or wake";return out;}PackedFloat32Array data;data.resize(total);std::copy(r.q.begin(),r.q.end(),data.ptrw());out["density"]=data;out["before"]=r.before;out["transported"]=r.transported;out["after"]=r.after;out["source_net"]=r.source_net;out["max_speed"]=r.max_speed;out["max_density"]=r.max_density;out["limited"]=r.limited;return out;
}
