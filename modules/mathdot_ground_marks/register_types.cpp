#include "register_types.h"

#include "mathdot_ground_marks.h"

#include "core/object/class_db.h"

void initialize_mathdot_ground_marks_module(ModuleInitializationLevel p_level) {
    if (p_level == MODULE_INITIALIZATION_LEVEL_SCENE) {
        GDREGISTER_CLASS(MathdotGroundMarks);
    }
}

void uninitialize_mathdot_ground_marks_module(ModuleInitializationLevel p_level) {
}
