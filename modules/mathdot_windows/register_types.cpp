// SPDX-License-Identifier: MIT
#include "register_types.h"
#include "mathdot_window_3d.h"
#include "core/object/class_db.h"
void initialize_mathdot_windows_module(ModuleInitializationLevel p_level) {
    if (p_level == MODULE_INITIALIZATION_LEVEL_SCENE) { GDREGISTER_CLASS(MathdotWindow3D); }
}
void uninitialize_mathdot_windows_module(ModuleInitializationLevel p_level) {
    if (p_level == MODULE_INITIALIZATION_LEVEL_SCENE) { MathdotWindow3D::release_shared_material(); }
}
