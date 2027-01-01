// SPDX-License-Identifier: MIT
#include "register_types.h"
#include "mathdot_surface_wear.h"
#include "core/object/class_db.h"
void initialize_mathdot_surface_wear_module(ModuleInitializationLevel p_level) {
	if (p_level == MODULE_INITIALIZATION_LEVEL_SCENE) {
		GDREGISTER_CLASS(MathdotSurfaceWearData);
		GDREGISTER_CLASS(MathdotSurfaceWear);
	}
}
void uninitialize_mathdot_surface_wear_module(ModuleInitializationLevel p_level) {}
