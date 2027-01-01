// SPDX-License-Identifier: MIT
#include "register_types.h"
#include "mathdot_living_air.h"
#include "core/object/class_db.h"
void initialize_mathdot_living_air_module(ModuleInitializationLevel p_level){if(p_level==MODULE_INITIALIZATION_LEVEL_SCENE)GDREGISTER_CLASS(MathdotMistGrid);}
void uninitialize_mathdot_living_air_module(ModuleInitializationLevel){}
