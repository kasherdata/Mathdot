// SPDX-License-Identifier: MIT
#pragma once
#include "scene/3d/node_3d.h"
#include "core/object/worker_thread_pool.h"
#include "crowd_core.h"
class MathdotCrowd3D : public Node3D {
 GDCLASS(MathdotCrowd3D,Node3D);
 mathdot_crowds::World model;
 struct Work {mathdot_crowds::World state;int count=0;} work;
 WorkerThreadPool::TaskID task=WorkerThreadPool::INVALID_TASK_ID;
 bool automatic=true,have_hero=false,has_fear=false,autostart=false;
 int population=300; double extent=16; int64_t spawn_seed=2026;
 mathdot_crowds::V hero,hero_velocity;mathdot_crowds::Event event;
 double accumulator=0;uint64_t dropped=0;
 static void run(void *data);
 bool pending()const{return task!=WorkerThreadPool::INVALID_TASK_ID;}
 void update_processing();
 void consume();
protected:
 static void _bind_methods();
 void _notification(int what);
public:
 ~MathdotCrowd3D();
 bool configure(int count,double half_extent,int64_t seed,PackedVector3Array points=PackedVector3Array(),PackedInt32Array kinds=PackedInt32Array(),PackedFloat32Array weights=PackedFloat32Array());
 bool set_hero(Vector3 local_position,Vector3 local_velocity,bool enabled=true);
 bool alarm(Vector3 local_position,double radius,double seconds);
 void set_automatic(bool value);
 bool is_automatic()const{return automatic;}
 bool is_pending()const{return pending();}
 int advance(int steps);
 void set_autostart(bool p){autostart=p;} bool get_autostart()const{return autostart;}
 void set_population(int p){population=std::clamp(p,1,512);} int get_population()const{return population;}
 void set_extent(double p){if(std::isfinite(p))extent=std::clamp(p,4.,128.);} double get_extent()const{return extent;}
 void set_spawn_seed(int64_t p){spawn_seed=p;} int64_t get_spawn_seed()const{return spawn_seed;}
 int get_count()const{return int(model.a.size());}
 int64_t get_ticks()const{return model.ticks;}
 int64_t get_dropped_ticks()const{return dropped;}
 int64_t get_hero_overlap_samples()const{return model.hero_overlaps;}
 PackedFloat32Array get_snapshot(double alpha=1.0)const;
 PackedFloat32Array get_render_buffer(Vector3 local_camera,double close_distance,double fade_distance,bool positive_z=false,double alpha=1.0)const;
};
