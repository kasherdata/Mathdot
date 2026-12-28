#pragma once

#ifdef TOOLS_ENABLED
#include "core/object/ref_counted.h"
#include "core/variant/dictionary.h"

// Bounded read-only snapshots of the editor's selected scene.
class MathdotEditorSnapshot : public RefCounted {
	GDCLASS(MathdotEditorSnapshot, RefCounted);

	static constexpr int MAX_NODES = 4096;
	static constexpr int MAX_DEPTH = 128;
	static constexpr int MAX_FIELD = 256;
	static constexpr int MAX_BYTES = 1048576;

	String session;
	ObjectID root_id;
	uint64_t generation = 0;
	int64_t revision = 0;
	Dictionary current, previous;
	bool available = false;

	String _epoch() const;
	void _invalidate();
	Dictionary _fail(const String &p_reason);
	Dictionary _full(const Dictionary &p_records, int64_t p_revision) const;

protected:
	static void _bind_methods();

public:
	Dictionary capture();
	Dictionary read(const String &p_epoch = String(), int64_t p_revision = -1);
};
#endif // TOOLS_ENABLED
