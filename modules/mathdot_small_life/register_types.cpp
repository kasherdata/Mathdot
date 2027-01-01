// SPDX-License-Identifier: MIT
#include "register_types.h"
#include "mathdot_small_life.h"
#include "core/object/class_db.h"
void initialize_mathdot_small_life_module(ModuleInitializationLevel p_level){if(p_level==MODULE_INITIALIZATION_LEVEL_SCENE)GDREGISTER_CLASS(MathdotSmallLife3D);}
void uninitialize_mathdot_small_life_module(ModuleInitializationLevel){}
