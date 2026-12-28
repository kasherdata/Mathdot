#pragma once

#ifdef TOOLS_ENABLED
#include "core/object/ref_counted.h"
#include "core/variant/dictionary.h"

class MathdotEditorRunSnapshot : public RefCounted {
	GDCLASS(MathdotEditorRunSnapshot, RefCounted);

	String session;

protected:
	static void _bind_methods();

public:
	Dictionary capture();
};
#endif // TOOLS_ENABLED
