// SPDX-License-Identifier: MIT
#include "register_types.h"
#include "mathdot_overgrowth.h"
#include "core/object/class_db.h"
void initialize_mathdot_overgrowth_module(ModuleInitializationLevel p_level) {
 if (p_level == MODULE_INITIALIZATION_LEVEL_SCENE) {
  GDREGISTER_CLASS(MathdotOvergrowth);
 }
}
void uninitialize_mathdot_overgrowth_module(ModuleInitializationLevel) {}
