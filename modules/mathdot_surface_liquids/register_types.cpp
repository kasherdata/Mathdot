// SPDX-License-Identifier: MIT
#include "register_types.h"
#include "mathdot_surface_liquids.h"
#include "core/object/class_db.h"
void initialize_mathdot_surface_liquids_module(ModuleInitializationLevel p_level){
 if(p_level==MODULE_INITIALIZATION_LEVEL_SCENE)GDREGISTER_CLASS(MathdotSurfaceLiquids3D);
}
void uninitialize_mathdot_surface_liquids_module(ModuleInitializationLevel p_level){}
