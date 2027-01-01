#include "register_types.h"
#include "mathdot_outfit_fitting.h"
#include "core/object/class_db.h"
void initialize_mathdot_outfit_fitting_module(ModuleInitializationLevel p_level) {
	if (p_level == MODULE_INITIALIZATION_LEVEL_SCENE) {
		GDREGISTER_CLASS(MathdotOutfitFitting);
	}
}
void uninitialize_mathdot_outfit_fitting_module(ModuleInitializationLevel p_level) {}
