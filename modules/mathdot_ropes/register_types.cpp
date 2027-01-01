// SPDX-License-Identifier: MIT
#include "register_types.h"
#include "mathdot_rope.h"
#include "core/object/class_db.h"
void initialize_mathdot_ropes_module(ModuleInitializationLevel level){
	if (level == MODULE_INITIALIZATION_LEVEL_SCENE) {
		GDREGISTER_CLASS(MathdotRope3D);
		GDREGISTER_INTERNAL_CLASS(MathdotRopeWatcher);
	}
}
void uninitialize_mathdot_ropes_module(ModuleInitializationLevel level){}
