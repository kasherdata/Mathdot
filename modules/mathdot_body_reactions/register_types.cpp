// SPDX-License-Identifier: MIT
#include "register_types.h"
#include "mathdot_body_reactions.h"
#include "core/object/class_db.h"
void initialize_mathdot_body_reactions_module(ModuleInitializationLevel p_level) {
	if (p_level == MODULE_INITIALIZATION_LEVEL_SCENE) {
		GDREGISTER_CLASS(MathdotBodyReactions3D);
	}
}
void uninitialize_mathdot_body_reactions_module(ModuleInitializationLevel) {}
