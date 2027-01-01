#include "register_types.h"
#include "mathdot_spell_fx.h"
#include "core/object/class_db.h"
void initialize_mathdot_spells_module(ModuleInitializationLevel level){if(level==MODULE_INITIALIZATION_LEVEL_SCENE)GDREGISTER_CLASS(MathdotSpellFX3D);}
void uninitialize_mathdot_spells_module(ModuleInitializationLevel){}

