// SPDX-License-Identifier: MIT
#include "register_types.h"
#include "mathdot_forest_tree.h"
#include "core/object/class_db.h"
void initialize_mathdot_forests_module(ModuleInitializationLevel p_level){if(p_level==MODULE_INITIALIZATION_LEVEL_SCENE)GDREGISTER_CLASS(MathdotForestTree3D);}
void uninitialize_mathdot_forests_module(ModuleInitializationLevel){}
