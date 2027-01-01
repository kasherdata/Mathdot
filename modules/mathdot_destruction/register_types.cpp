// SPDX-License-Identifier: MIT
#include "register_types.h"
#include "mathdot_destruction.h"
#include "core/object/class_db.h"
void initialize_mathdot_destruction_module(ModuleInitializationLevel p_level){if(p_level==MODULE_INITIALIZATION_LEVEL_SCENE)GDREGISTER_CLASS(MathdotBreakGraph);}
void uninitialize_mathdot_destruction_module(ModuleInitializationLevel){}
