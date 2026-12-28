#pragma once

#ifdef TOOLS_ENABLED

#include "core/object/ref_counted.h"
#include "core/variant/array.h"
#include "core/variant/dictionary.h"
#include "core/templates/vector.h"

class Node;

// Opt-in owned blank synthetic project authoring pilot. No arbitrary project loading.
class MathdotOwnedScene : public RefCounted {
	GDCLASS(MathdotOwnedScene, RefCounted);

	static ObjectID claim;
	ObjectID root_id;
	String project_id;
	String project_root_path;
	String disk_sha;
	String project_file_sha;
	String token;
	String action_name;
	Array descriptors;
	Array blank_storage;
	Array applied_storage;
	Vector<ObjectID> node_ids;
	int history = 0;
	uint64_t history_version = 0;
	uint64_t initial_history_version = 0;
	int revision = 0;
	enum Phase { UNOPENED, EMPTY, APPLIED, UNDONE, SAVED, SEALED };
	Phase phase = UNOPENED;
	bool busy = false;

	Dictionary fail(const char *p_reason) const;
	Dictionary result() const;
	bool new_token();
	void external_change();
	Dictionary verification_failed(const char *p_reason);
	bool verify(Node *&r_root, const char *&r_reason) const;
	bool context_matches(Node *&r_root, const String &p_disk_sha) const;
	void seal();

protected:
	static void _bind_methods();

public:
	Dictionary begin(const String &p_project_id);
	Dictionary capture();
	Dictionary apply(const String &p_token, const Array &p_entries);
	Dictionary undo(const String &p_token);
	Dictionary save(const String &p_token);
	Dictionary discard(const String &p_token);
	~MathdotOwnedScene();
};

#endif // TOOLS_ENABLED
