#include "mathdot_editor_snapshot.h"

#ifdef TOOLS_ENABLED
#include "core/config/engine.h"
#include "core/crypto/crypto.h"
#include "core/io/json.h"
#include "core/object/callable_mp.h"
#include "core/object/class_db.h"
#include "core/os/thread.h"
#include "core/templates/local_vector.h"
#include "editor/editor_interface.h"
#include "editor/editor_node.h"
#include "scene/main/node.h"

void MathdotEditorSnapshot::_bind_methods() {
	ClassDB::bind_method(D_METHOD("capture"), &MathdotEditorSnapshot::capture);
	ClassDB::bind_method(D_METHOD("read", "epoch", "revision"), &MathdotEditorSnapshot::read, DEFVAL(String()), DEFVAL(-1));
}

String MathdotEditorSnapshot::_epoch() const {
	return session + ":" + String::num_uint64(generation);
}

void MathdotEditorSnapshot::_invalidate() {
	generation++;
	root_id = ObjectID();
	revision = 0;
	current = Dictionary();
	previous = Dictionary();
	available = false;
}

Dictionary MathdotEditorSnapshot::_fail(const String &p_reason) {
	_invalidate();
	Dictionary result;
	result["ok"] = false;
	result["reason"] = p_reason;
	return result;
}

Dictionary MathdotEditorSnapshot::_full(const Dictionary &p_records, int64_t p_revision) const {
	Dictionary result;
	result["mode"] = "full";
	result["epoch"] = _epoch();
	result["revision"] = p_revision;
	result["nodes"] = p_records.values();
	return result;
}

Dictionary MathdotEditorSnapshot::capture() {
	ERR_FAIL_COND_V(!Thread::is_main_thread(), Dictionary());
	if (!Engine::get_singleton()->is_editor_hint()) {
		return _fail("not an editor session");
	}
	EditorNode *editor = EditorNode::get_singleton();
	EditorInterface *iface = EditorInterface::get_singleton();
	if (!editor || !iface) {
		return _fail("editor unavailable");
	}
	const Callable callback = callable_mp(this, &MathdotEditorSnapshot::_invalidate);
	if (!editor->is_connected(SNAME("scene_changed"), callback) && editor->connect(SNAME("scene_changed"), callback) != OK) {
		return _fail("scene change observation unavailable");
	}
	if (session.is_empty()) {
		Ref<Crypto> crypto(Crypto::create());
		if (crypto.is_null()) {
			return _fail("session entropy unavailable");
		}
		const PackedByteArray nonce = crypto->generate_random_bytes(16);
		if (nonce.size() != 16) {
			return _fail("session entropy unavailable");
		}
		session = String::hex_encode_buffer(nonce.ptr(), nonce.size());
	}
	Node *root = iface->get_edited_scene_root();
	if (!root) {
		return _fail("no edited scene");
	}
	if (root->get_instance_id() != root_id) {
		_invalidate();
		root_id = root->get_instance_id();
	}

	struct Visit {
		Node *node;
		String parent;
		int order;
		int depth;
	};
	Dictionary records;
	LocalVector<Visit> pending;
	pending.push_back(Visit{ root, String(), 0, 0 });
	while (!pending.is_empty()) {
		const Visit item = pending[pending.size() - 1];
		pending.remove_at(pending.size() - 1);
		Node *node = item.node;
		if (!node || item.depth > MAX_DEPTH) {
			return _fail("invalid node or depth limit");
		}
		const String id = String::num_uint64(uint64_t(node->get_instance_id()));
		const String name = String(node->get_name());
		const String kind = node->get_class();
		if (name.utf8().length() > MAX_FIELD || kind.utf8().length() > MAX_FIELD || records.has(id)) {
			return _fail("field limit or repeated identity");
		}
		Dictionary record;
		record["id"] = id;
		record["parent"] = item.parent;
		record["order"] = item.order;
		record["name"] = name;
		record["class"] = kind;
		records[id] = record;
		const int count = node->get_child_count(false);
		if (uint64_t(records.size()) + pending.size() + uint64_t(count) > MAX_NODES) {
			return _fail("node limit");
		}
		for (int i = count - 1; i >= 0; --i) {
			pending.push_back(Visit{ node->get_child(i, false), id, i, item.depth + 1 });
		}
	}
	if (JSON::stringify(_full(records, revision + 1)).utf8().length() > MAX_BYTES) {
		return _fail("response byte limit");
	}
	if (!available || records != current) {
		previous = current;
		current = records;
		revision++;
	}
	available = true;
	Dictionary result;
	result["ok"] = true;
	result["epoch"] = _epoch();
	result["revision"] = revision;
	result["count"] = records.size();
	return result;
}

Dictionary MathdotEditorSnapshot::read(const String &p_epoch, int64_t p_revision) {
	ERR_FAIL_COND_V(!Thread::is_main_thread(), Dictionary());
	if (!Engine::get_singleton()->is_editor_hint()) {
		Dictionary unavailable;
		unavailable["mode"] = "unavailable";
		return unavailable;
	}
	EditorInterface *iface = EditorInterface::get_singleton();
	Node *root = iface ? iface->get_edited_scene_root() : nullptr;
	if (available && (!root || root->get_instance_id() != root_id)) {
		_invalidate();
	}
	Dictionary result;
	result["epoch"] = _epoch();
	if (!available) {
		result["mode"] = "unavailable";
		return result;
	}
	result["revision"] = revision;
	if (p_epoch == _epoch() && p_revision == revision) {
		result["mode"] = "unchanged";
		return result;
	}
	Dictionary full = _full(current, revision);
	if (p_epoch == _epoch() && revision > 1 && p_revision == revision - 1) {
		Array upserts, removed;
		const Array ids = current.keys();
		for (int i = 0; i < ids.size(); ++i) {
			const Variant &id = ids[i];
			if (!previous.has(id) || previous[id] != current[id]) {
				upserts.push_back(current[id]);
			}
		}
		const Array old_ids = previous.keys();
		for (int i = 0; i < old_ids.size(); ++i) {
			if (!current.has(old_ids[i])) {
				removed.push_back(old_ids[i]);
			}
		}
		result["mode"] = "delta";
		result["base"] = p_revision;
		result["upserts"] = upserts;
		result["removed"] = removed;
		if (JSON::stringify(result).utf8().length() < JSON::stringify(full).utf8().length()) {
			return result.duplicate(true);
		}
	}
	return full.duplicate(true);
}
#endif // TOOLS_ENABLED
