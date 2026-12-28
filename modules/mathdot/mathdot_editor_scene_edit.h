#pragma once

#ifdef TOOLS_ENABLED
#include "core/object/ref_counted.h"
#include "core/variant/dictionary.h"

class Node;

// Experimental fixture-only authoring proof. Not a general project editor API.
class MathdotEditorSceneEdit : public RefCounted {
	GDCLASS(MathdotEditorSceneEdit, RefCounted);
	String active_token;
	Dictionary baseline;
	bool busy = false;
	bool sealed = false;

	void _invalidate();
	Dictionary _fail(const String &p_reason, bool p_committed = false);
	bool _observe_changes();
	bool _collect(Dictionary &r_records, Dictionary &r_nodes, int &r_history);
	static bool _valid_name(const String &p_name);
	static bool _valid_position(const Variant &p_value);

protected:
	static void _bind_methods();

public:
	Dictionary capture();
	Dictionary apply(const String &p_token, const Array &p_operations);
};
#endif // TOOLS_ENABLED
