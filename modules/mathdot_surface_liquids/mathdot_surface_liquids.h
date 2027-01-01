// SPDX-License-Identifier: MIT
#pragma once
#include "scene/3d/node_3d.h"
#include "core/object/worker_thread_pool.h"
#include "liquid_core.h"
class MathdotSurfaceLiquids3D : public Node3D{
 GDCLASS(MathdotSurfaceLiquids3D,Node3D);
 mathdot_liquids::Model model;
 struct Command{int type=0,a=0,b=0;double x=0,y=0;};
 struct Output{std::vector<uint8_t> pixels;std::vector<float> drops;};
 struct Work{mathdot_liquids::Model state;std::vector<Command> commands;Output output;int steps=0;}work;
 Output visible;
 std::vector<Command> commands;
 WorkerThreadPool::TaskID task=WorkerThreadPool::INVALID_TASK_ID;
 bool automatic=true;
 double evaporation_scale=1,accumulator=0;
 uint64_t dropped_ticks=0;
 static void apply(mathdot_liquids::Model &m,const Command& c);
 static void draw_data(const mathdot_liquids::Model &m,Output &out);
 static void run(void* data);
 bool pending()const{return task!=WorkerThreadPool::INVALID_TASK_ID;}
 void update_processing();
 void consume();
 void pump(double dt);
protected:
 static void _bind_methods();
 void _notification(int what);
public:
 ~MathdotSurfaceLiquids3D();
 bool configure(PackedVector3Array centers,PackedFloat32Array areas,PackedFloat32Array boundaries,PackedInt32Array cell_vertices,int vertex_count,PackedInt32Array endpoints,PackedFloat32Array widths,PackedFloat32Array lengths,PackedInt32Array kinds);
 bool pour(int cell,int kind,double litres);
 bool foot_contact(int id,int cell,double pickup=.25,double deposit=.5);
 bool request_oil_effect(int cell);
 void set_automatic(bool p);
 bool is_automatic()const{return automatic;}
 void set_evaporation_scale(double p);
 double get_evaporation_scale()const{return evaporation_scale;}
 bool is_pending()const{return pending();}
 int advance(int steps);
 int get_cell_count()const{return int(model.volume.size());}
 int get_vertex_count()const{return model.graph?model.graph->vertices:0;}
 int64_t get_ticks()const{return model.ticks;}
 int64_t get_dropped_ticks()const{return dropped_ticks;}
 PackedFloat64Array get_volumes()const;
 PackedFloat64Array get_ledger()const;
 PackedByteArray get_vertex_rgba8()const;
 PackedFloat32Array get_drips()const;
};
