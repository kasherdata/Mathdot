#include "mathdot_editor_position.h"

#ifdef TOOLS_ENABLED
#include "core/config/engine.h"
#include "core/crypto/crypto.h"
#include "core/object/callable_mp.h"
#include "core/object/class_db.h"
#include "core/os/thread.h"
#include "core/templates/hash_set.h"
#include "core/templates/local_vector.h"
#include "core/variant/array.h"
#include "editor/editor_interface.h"
#include "editor/editor_node.h"
#include "editor/editor_undo_redo_manager.h"
#include "editor/run/editor_run_bar.h"
#include "scene/2d/node_2d.h"
#include "scene/3d/node_3d.h"
#include "scene/resources/material.h"
#include "scene/resources/packed_scene.h"

void MathdotEditorPosition::_bind_methods() {
	ClassDB::bind_method(D_METHOD("capture"), &MathdotEditorPosition::capture);
	ClassDB::bind_method(D_METHOD("apply", "token", "operations"), &MathdotEditorPosition::apply);
}

void MathdotEditorPosition::_invalidate() {
	active_token = String();
	baseline = Dictionary();
}

Dictionary MathdotEditorPosition::_fail(const String &p_reason, bool p_committed) {
	Dictionary r;
	r["ok"] = false;
	r["reason"] = p_reason;
	r["committed"] = p_committed;
	r["saved"] = false;
	return r;
}

bool MathdotEditorPosition::_observe_changes() {
	EditorNode *ed = EditorNode::get_singleton();
	EditorUndoRedoManager *mgr = EditorUndoRedoManager::get_singleton();
	if (!ed || !mgr) {
		return false;
	}
	const Callable cb = callable_mp(this, &MathdotEditorPosition::_invalidate);
	if (!ed->is_connected(SNAME("scene_changed"), cb) && ed->connect(SNAME("scene_changed"), cb) != OK) {
		return false;
	}
	if (!mgr->is_connected(SNAME("history_changed"), cb) && mgr->connect(SNAME("history_changed"), cb) != OK) {
		return false;
	}
	if (!mgr->is_connected(SNAME("version_changed"), cb) && mgr->connect(SNAME("version_changed"), cb) != OK) {
		return false;
	}
	return true;
}

bool MathdotEditorPosition::_valid_position(const Variant &v) {
	if (v.get_type() == Variant::VECTOR2) {
		Vector2 x = v;
		return x.is_finite() && Math::abs(x.x) <= 100000 && Math::abs(x.y) <= 100000;
	}
	if (v.get_type() == Variant::VECTOR3) {
		Vector3 x = v;
		return x.is_finite() && Math::abs(x.x) <= 100000 && Math::abs(x.y) <= 100000 && Math::abs(x.z) <= 100000;
	}
	return false;
}

bool MathdotEditorPosition::_collect(Dictionary &r_records, Dictionary &r_nodes, int &r_history) {
	if (!Engine::get_singleton() || !Engine::get_singleton()->is_editor_hint()) {
		return false;
	}
	EditorInterface *iface = EditorInterface::get_singleton();
	EditorUndoRedoManager *mgr = EditorUndoRedoManager::get_singleton();
	if (!iface || !mgr || !EditorNode::get_singleton() || !EditorRunBar::get_singleton() || iface->is_playing_scene()) {
		return false;
	}
	Node *root = iface->get_edited_scene_root();
	if (!root || root->get_class() != String("Node") || root->get_name() != StringName("MathdotPositionFixture") || root->get_scene_file_path() != String("res://mathdot_position_fixture.tscn") || root->get_scene_inherited_state().is_valid()) {
		return false;
	}
	struct Visit {
		Node *node;
		String parent;
		int order;
		int depth;
	};
	LocalVector<Visit> pending;
	pending.push_back(Visit{ root, String(), 0, 0 });
	while (!pending.is_empty()) {
		const Visit item = pending[pending.size() - 1];
		pending.remove_at(pending.size() - 1);
		Node *n = item.node;
		if (!n || item.depth > 32 || n->is_queued_for_deletion() || n->is_internal() || n->get_script_instance()) {
			return false;
		}
		if (n != root && (n->get_owner() != root || !n->get_scene_file_path().is_empty() || n->get_scene_instance_state().is_valid() || n->get_scene_inherited_state().is_valid())) {
			return false;
		}
		List<StringName> node_metadata;
		n->get_meta_list(&node_metadata);
		if (!node_metadata.is_empty()) {
			return false;
		}
		List<Object::Connection> node_connections;
		n->get_all_signal_connections(&node_connections);
		for (const Object::Connection &c : node_connections) {
			if (c.flags & Object::CONNECT_PERSIST) {
				return false;
			}
		}
		const String kind = n->get_class();
		const String id = String::num_uint64(uint64_t(n->get_instance_id()));
		const String name = String(n->get_name());
		if (name.utf8().length() > 128 || r_records.has(id)) {
			return false;
		}
		Variant position;
		if (kind == "Node2D") {
			Node2D *typed = Object::cast_to<Node2D>(n);
			if (!typed || typed->get_material().is_valid()) {
				return false;
			}
			position = typed->get_position();
			if (!_valid_position(position)) {
				return false;
			}
		} else if (kind == "Node3D") {
			Node3D *typed = Object::cast_to<Node3D>(n);
			if (!typed) {
				return false;
			}
			position = typed->get_position();
			if (!_valid_position(position)) {
				return false;
			}
		} else if (kind != "Node") {
			return false;
		}
		Dictionary row;
		row["id"] = id;
		row["parent"] = item.parent;
		row["order"] = item.order;
		row["name"] = name;
		row["class"] = kind;
		row["position"] = position;
		r_records[id] = row;
		r_nodes[id] = n;
		const int count = n->get_child_count(true);
		if (count != n->get_child_count(false) || uint64_t(r_records.size()) + pending.size() + uint64_t(count) > 512) {
			return false;
		}
		for (int i = count - 1; i >= 0; --i) {
			pending.push_back(Visit{ n->get_child(i, false), id, i, item.depth + 1 });
		}
	}
	r_history = mgr->get_history_id_for_object(root);
	return r_history > 0;
}

Dictionary MathdotEditorPosition::capture() {
	ERR_FAIL_COND_V(!Thread::is_main_thread(), Dictionary());
	if (busy) {
		return _fail("busy");
	}
	Dictionary records, nodes;
	int history = 0;
	if (!_collect(records, nodes, history) || !_observe_changes()) {
		_invalidate();
		return _fail("ineligible fixture");
	}
	if (active_token.is_empty() || records != baseline) {
		_invalidate();
		Ref<Crypto> rng(Crypto::create());
		if (rng.is_null()) {
			return _fail("session entropy unavailable");
		}
		const PackedByteArray bytes = rng->generate_random_bytes(16);
		if (bytes.size() != 16) {
			return _fail("session entropy unavailable");
		}
		active_token = String::hex_encode_buffer(bytes.ptr(), bytes.size());
		baseline = records;
	}
	Dictionary r;
	r["ok"] = true;
	r["token"] = active_token;
	r["nodes"] = baseline.values().duplicate(true);
	return r;
}

Dictionary MathdotEditorPosition::apply(const String &p_token, const Array &ops) {
	ERR_FAIL_COND_V(!Thread::is_main_thread(), Dictionary());
	if (busy) {
		return _fail("busy");
	}
	if (active_token.is_empty() || p_token != active_token) {
		return _fail("stale token");
	}
	if (ops.is_empty() || ops.size() > 16) {
		return _fail("batch bound");
	}
	Dictionary records, nodes;
	int history = 0;
	if (!_collect(records, nodes, history) || records != baseline) {
		_invalidate();
		return _fail("scene changed");
	}
	EditorUndoRedoManager *mgr = EditorUndoRedoManager::get_singleton();
	if (mgr->has_pending_action_for_external_edit()) {
		return _fail("editor action pending");
	}
	if (mgr->has_history(history) && mgr->get_history_undo_redo(history)->get_action_level() != 0) {
		return _fail("editor history busy");
	}
	struct Edit {
		Node *node;
		Variant old_value;
		Variant new_value;
	};
	LocalVector<Edit> edits;
	HashSet<String> seen;
	Dictionary expected = records.duplicate(true);
	for (int i = 0; i < ops.size(); ++i) {
		if (ops[i].get_type() != Variant::DICTIONARY) {
			return _fail("operation schema");
		}
		const Dictionary op = ops[i];
		if (op.size() != 3 || !op.has("id") || !op.has("expected") || !op.has("position") || op["id"].get_type() != Variant::STRING) {
			return _fail("operation schema");
		}
		const String id = op["id"];
		if (!records.has(id) || seen.has(id)) {
			return _fail("unknown or repeated node");
		}
		seen.insert(id);
		const Dictionary row = records[id];
		const Variant old_value = row["position"], new_value = op["position"], supplied = op["expected"];
		if (!_valid_position(old_value) || !_valid_position(new_value) || !_valid_position(supplied) || old_value.get_type() != new_value.get_type() || old_value.get_type() != supplied.get_type() || supplied != old_value || new_value == old_value) {
			return _fail("position precondition");
		}
		Object *obj = nodes[id];
		Node *n = Object::cast_to<Node>(obj);
		if (!n || mgr->get_history_id_for_object(n) != history) {
			return _fail("foreign history");
		}
		edits.push_back(Edit{ n, old_value, new_value });
		Dictionary erow = expected[id];
		erow["position"] = new_value;
		expected[id] = erow;
	}
	// Validate the entire batch and expected result before creating the action.
	busy = true;
	_invalidate();
	mgr->create_action_for_history("Mathdot Fixture Position Batch", history, UndoRedo::MERGE_DISABLE, false, true);
	for (const Edit &e : edits) {
		mgr->add_do_property(e.node, SNAME("position"), e.new_value);
		mgr->add_undo_property(e.node, SNAME("position"), e.old_value);
	}
	mgr->commit_action();
	busy = false;
	Dictionary after, nodes_after;
	int after_history = 0;
	if (!_collect(after, nodes_after, after_history) || after_history != history || after != expected) {
		return _fail("committed but postcondition failed", true);
	}
	Dictionary r;
	r["ok"] = true;
	r["committed"] = true;
	r["saved"] = false;
	r["edited_count"] = int(edits.size());
	return r;
}
#endif // TOOLS_ENABLED
