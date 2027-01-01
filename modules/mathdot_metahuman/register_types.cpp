// SPDX-License-Identifier: MIT
#include "register_types.h"
#include "mathdot_character_import.h"
#include "core/object/class_db.h"
void initialize_mathdot_metahuman_module(ModuleInitializationLevel level) {
	if(level==MODULE_INITIALIZATION_LEVEL_SCENE) GDREGISTER_CLASS(MathdotCharacterImport);
}
void uninitialize_mathdot_metahuman_module(ModuleInitializationLevel) {}

