// SPDX-License-Identifier: MIT
#include "register_types.h"
#include "mathdot_locomotion.h"
#include "core/object/class_db.h"
void initialize_mathdot_locomotion_module(ModuleInitializationLevel p_level){if(p_level==MODULE_INITIALIZATION_LEVEL_SCENE){GDREGISTER_CLASS(MathdotMotionMatchTable);GDREGISTER_CLASS(MathdotLocomotion3D);}}
void uninitialize_mathdot_locomotion_module(ModuleInitializationLevel){}

