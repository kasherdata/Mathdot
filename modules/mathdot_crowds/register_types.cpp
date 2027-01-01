// SPDX-License-Identifier: MIT
#include "register_types.h"
#include "mathdot_crowds.h"
#include "core/object/class_db.h"
void initialize_mathdot_crowds_module(ModuleInitializationLevel p_level){
 if(p_level==MODULE_INITIALIZATION_LEVEL_SCENE)GDREGISTER_CLASS(MathdotCrowd3D);
}
void uninitialize_mathdot_crowds_module(ModuleInitializationLevel p_level){}
