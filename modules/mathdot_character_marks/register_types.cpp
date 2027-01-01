#include "register_types.h"
#include "character_mark_geometry.h"
#include "core/object/class_db.h"
void initialize_mathdot_character_marks_module(ModuleInitializationLevel p_level) {
    if (p_level == MODULE_INITIALIZATION_LEVEL_SCENE) {
        GDREGISTER_CLASS(MathdotCharacterMarkGeometry);
    }
}
void uninitialize_mathdot_character_marks_module(ModuleInitializationLevel p_level) {}
