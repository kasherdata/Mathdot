#include "register_types.h"
#include "mathdot_drift_field.h"
#include "core/object/class_db.h"
void initialize_mathdot_drifts_module(ModuleInitializationLevel p_level){if(p_level==MODULE_INITIALIZATION_LEVEL_SCENE)GDREGISTER_CLASS(MathdotDriftField);}
void uninitialize_mathdot_drifts_module(ModuleInitializationLevel){}
