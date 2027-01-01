// SPDX-License-Identifier: MIT
#include "register_types.h"
#include "mathdot_rain.h"
#include "core/object/class_db.h"

void initialize_mathdot_rain_module(ModuleInitializationLevel p_level) {
    if (p_level == MODULE_INITIALIZATION_LEVEL_SCENE) {
        GDREGISTER_CLASS(MathdotRain);
    }
}

void uninitialize_mathdot_rain_module(ModuleInitializationLevel p_level) {
}

