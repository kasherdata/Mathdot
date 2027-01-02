// SPDX-License-Identifier: MIT
#pragma once
#include "scene/3d/mesh_instance_3d.h"
#include "forest_core.h"
class MathdotForestTree3D: public MeshInstance3D{
 GDCLASS(MathdotForestTree3D,MeshInstance3D);
 int species=0,tree_seed=1,atlas_size=96,bark_detail=0,pine_fascicles=0,root_base=0;
 float height=6.0,lod_start=90,lod_end=110,wind_strength=.4,leaf_loss=0,shake_amount=0;
 bool picture_enabled=false;
 String last_error;
 MeshInstance3D *picture()const;
 void apply_properties();
 void scatter_leaves(float amount);
 protected:
 static void _bind_methods();
 void _notification(int p_what);
 public:
 bool bake();
 void shake(float strength,float shed=0);
 void set_species(int p){if(p>=0&&p<=6)species=p;}int get_species()const{return species;}
 void set_tree_seed(int p){tree_seed=p;}int get_tree_seed()const{return tree_seed;}
 void set_height(float p){if(std::isfinite(p)&&p>=.5&&p<=30)height=p;}float get_height()const{return height;}
 void set_atlas_size(int p){if(p>=32&&p<=256)atlas_size=p;}int get_atlas_size()const{return atlas_size;}
 void set_pine_fascicles(int p){if(p>=0&&p<=1)pine_fascicles=p;}int get_pine_fascicles()const{return pine_fascicles;}
 void set_bark_detail(int p){if(p>=0&&p<=2)bark_detail=p;}int get_bark_detail()const{return bark_detail;}
 void set_root_base(int p){if(p>=0&&p<=2)root_base=p;}int get_root_base()const{return root_base;}
 void set_picture_enabled(bool p){picture_enabled=p;}bool is_picture_enabled()const{return picture_enabled;}
 void set_lod_start(float p){if(std::isfinite(p)&&p>=4&&p<1000)lod_start=p;}float get_lod_start()const{return lod_start;}
 void set_lod_end(float p){if(std::isfinite(p)&&p>4&&p<2000)lod_end=p;}float get_lod_end()const{return lod_end;}
 void set_wind_strength(float p);float get_wind_strength()const{return wind_strength;}
 void set_leaf_loss(float p);float get_leaf_loss()const{return leaf_loss;}
 void set_bake_now(bool p){if(p)bake();}bool get_bake_now()const{return false;}
 String get_last_error()const{return last_error;}
};
