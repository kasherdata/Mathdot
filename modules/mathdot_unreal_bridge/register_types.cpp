#include "register_types.h"
#include "mathdot_level_bridge.h"
#include "core/object/class_db.h"
void initialize_mathdot_unreal_bridge_module(ModuleInitializationLevel p_level) {
	if (p_level == MODULE_INITIALIZATION_LEVEL_SCENE) {
		GDREGISTER_CLASS(MathdotLevelBridge);
	}
}
void uninitialize_mathdot_unreal_bridge_module(ModuleInitializationLevel p_level) {}
