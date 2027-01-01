// SPDX-License-Identifier: MIT
#include "register_types.h"
#include "mathdot_meadow.h"
#include "core/object/class_db.h"
void initialize_mathdot_meadows_module(ModuleInitializationLevel p_level){if(p_level==MODULE_INITIALIZATION_LEVEL_SCENE)GDREGISTER_CLASS(MathdotMeadowBaker);}
void uninitialize_mathdot_meadows_module(ModuleInitializationLevel){}
