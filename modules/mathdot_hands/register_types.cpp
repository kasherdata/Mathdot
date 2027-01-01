// SPDX-License-Identifier: MIT
#include "register_types.h"
#include "mathdot_hands.h"
#include "core/object/class_db.h"
void initialize_mathdot_hands_module(ModuleInitializationLevel p_level){if(p_level==MODULE_INITIALIZATION_LEVEL_SCENE){GDREGISTER_CLASS(MathdotHandGeometry);GDREGISTER_CLASS(MathdotHands3D);}}
void uninitialize_mathdot_hands_module(ModuleInitializationLevel){}
