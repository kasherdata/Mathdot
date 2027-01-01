#include "register_types.h"
#include "conversation_director.h"
#include "core/object/class_db.h"
void initialize_mathdot_cinematics_module(ModuleInitializationLevel level){if(level==MODULE_INITIALIZATION_LEVEL_SCENE)GDREGISTER_CLASS(MathdotConversationDirector3D);}
void uninitialize_mathdot_cinematics_module(ModuleInitializationLevel){}
