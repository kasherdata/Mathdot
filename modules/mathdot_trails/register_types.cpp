// SPDX-License-Identifier: MIT
#include "register_types.h"
#include "mathdot_trails.h"
#include "core/object/class_db.h"
void initialize_mathdot_trails_module(ModuleInitializationLevel p_level) {
	if(p_level!=MODULE_INITIALIZATION_LEVEL_SCENE)return;
	GDREGISTER_CLASS(MathdotWeaponTrail3D);
	GDREGISTER_CLASS(MathdotLightning3D);
}
void uninitialize_mathdot_trails_module(ModuleInitializationLevel p_level) {}
