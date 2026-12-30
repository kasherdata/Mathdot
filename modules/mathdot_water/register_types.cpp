#include "register_types.h"

#include "core/object/class_db.h"
#include "mathdot_water_body_3d.h"

void initialize_mathdot_water_module(ModuleInitializationLevel p_level) {
	if (p_level != MODULE_INITIALIZATION_LEVEL_SCENE) {
		return;
	}
	GDREGISTER_CLASS(MathdotWaterBody3D);
}

void uninitialize_mathdot_water_module(ModuleInitializationLevel p_level) {
}
