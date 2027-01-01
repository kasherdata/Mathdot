// SPDX-License-Identifier: MIT
#include "mathdot_meadow.h"
#include "meadow_core.h"
#include "core/object/class_db.h"
void MathdotMeadowBaker::_bind_methods(){ClassDB::bind_method(D_METHOD("bake_tile","settings","density","height","grid_side"),&MathdotMeadowBaker::bake_tile);}
Dictionary MathdotMeadowBaker::bake_tile(const Dictionary &p_settings,const PackedFloat32Array &p_density,const PackedFloat32Array &p_height,int p_grid_side) const {
 mdmeadow::Settings s; s.cells=int(p_settings.get("cells",80)); s.gx=int(p_settings.get("gx",0));s.gz=int(p_settings.get("gz",0));s.spacing=double(p_settings.get("spacing",.2));s.seed=uint32_t(int64_t(p_settings.get("seed",1)));s.density=double(p_settings.get("density",.9));s.height=double(p_settings.get("height",.34));s.width=double(p_settings.get("width",.029));s.dry=double(p_settings.get("dry",.15));Dictionary d;
 if(!mdmeadow::valid(s)||p_grid_side<0||p_grid_side>257){d["error"]="Invalid bounded tile settings";return d;}
 mdmeadow::Grid grids[2]; const PackedFloat32Array *src[2]={&p_density,&p_height};for(int k=0;k<2;k++){if(src[k]->is_empty())continue;if(p_grid_side<2||src[k]->size()!=p_grid_side*p_grid_side){d["error"]="Grid size mismatch";return d;}grids[k].nx=grids[k].nz=p_grid_side;grids[k].data.reserve(src[k]->size());for(float f:*src[k]){if(!std::isfinite(f)||(k==0&&(f<0||f>1))||std::abs(f)>1000.f){d["error"]="Invalid grid data";return d;}grids[k].data.push_back(f);}}
 auto blades=mdmeadow::bake(s,grids[0],grids[1]);std::vector<float> full,lod;full.reserve(blades.size()*16);lod.reserve(blades.size()*4);for(const auto &b:blades){mdmeadow::append_instance(full,b);if(b.rank<.25f)mdmeadow::append_instance(lod,b);}PackedFloat32Array a,b;a.resize(full.size());b.resize(lod.size());if(!full.empty())std::copy(full.begin(),full.end(),a.ptrw());if(!lod.empty())std::copy(lod.begin(),lod.end(),b.ptrw());d["buffer"]=a;d["lod"]=b;d["count"]=int(blades.size());d["lod_count"]=int(lod.size()/16);return d;
}
