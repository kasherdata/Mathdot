// SPDX-License-Identifier: MIT
#pragma once
#include "scene/3d/node_3d.h"
#include "core/variant/dictionary.h"
#include "impact_core.h"
class MathdotImpacts3D:public Node3D {
 GDCLASS(MathdotImpacts3D,Node3D);
 struct Mark{ObjectID target;bool anchored=false,live=false;Transform3D local;int kind=0;double born=0;};
 std::array<Mark,md_impact::MARK_CAP> marks{};size_t cursor=0;uint64_t mark_evictions=0,seed=1;md_impact::Pool pool;double clock=0,floor_height=0,mark_lifetime=0;
 String error;
 bool world_mark(Mark &m,Transform3D &result);
protected: static void _bind_methods();
public:
 enum MaterialKind{STONE,WOOD,DIRT,METAL,CLOTH};
 int resolve_material(Node3D *target)const;
 Dictionary emit_impact(Node3D *target,Vector3 position,Vector3 normal,Vector3 direction,double effect=1,int kind=-1,double detail=1);
 bool advance(double delta);
 Array get_render_frame();Dictionary get_mark(int slot);
 int get_mark_count();int get_particle_count()const{return int(pool.live_count());}int64_t get_mark_evictions()const{return int64_t(mark_evictions);}int64_t get_particle_evictions()const{return int64_t(pool.evicted);}
 String get_last_error()const{return error;}
 void set_floor_height(double h);double get_floor_height()const{return floor_height;}
 void set_mark_lifetime(double t);double get_mark_lifetime()const{return mark_lifetime;}
 void set_seed(int64_t s){seed=uint64_t(s);if(!seed)seed=1;}int64_t get_seed()const{return int64_t(seed);}
 void clear();
};
VARIANT_ENUM_CAST(MathdotImpacts3D::MaterialKind);
