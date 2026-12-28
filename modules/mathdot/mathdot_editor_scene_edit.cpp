#include "mathdot_editor_scene_edit.h"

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
#include <limits>

void MathdotEditorSceneEdit::_bind_methods() {
	ClassDB::bind_method(D_METHOD("capture"), &MathdotEditorSceneEdit::capture);
	ClassDB::bind_method(D_METHOD("apply", "token", "operations"), &MathdotEditorSceneEdit::apply);
}

void MathdotEditorSceneEdit::_invalidate() {
	active_token = String();
	baseline = Dictionary();
}

Dictionary MathdotEditorSceneEdit::_fail(const String &p_reason, bool p_committed) {
	Dictionary r;
	r["ok"] = false;
	r["reason"] = p_reason;
	r["committed"] = p_committed;
	r["saved"] = false;
	return r;
}

bool MathdotEditorSceneEdit::_observe_changes() {
	EditorNode *ed = EditorNode::get_singleton();
	EditorUndoRedoManager *mgr = EditorUndoRedoManager::get_singleton();
	if (!ed || !mgr) {
		return false;
	}
	const Callable cb = callable_mp(this, &MathdotEditorSceneEdit::_invalidate);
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

bool MathdotEditorSceneEdit::_valid_position(const Variant &v) {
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

bool MathdotEditorSceneEdit::_collect(Dictionary &r_records, Dictionary &r_nodes, int &r_history) {
	if (!Engine::get_singleton() || !Engine::get_singleton()->is_editor_hint()) {
		return false;
	}
	EditorInterface *iface = EditorInterface::get_singleton();
	EditorUndoRedoManager *mgr = EditorUndoRedoManager::get_singleton();
	if (!iface || !mgr || !EditorNode::get_singleton() || !EditorRunBar::get_singleton() || iface->is_playing_scene()) {
		return false;
	}
	Node *root = iface->get_edited_scene_root();
	if (!root || root->get_class() != String("Node") || root->get_name() != StringName("MathdotSceneFixture") || root->get_scene_file_path() != String("res://mathdot_scene_fixture.tscn") || root->get_scene_inherited_state().is_valid()) {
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
		if (!n || item.depth > 32 || n->is_queued_for_deletion() || n->is_internal() || n->get_script_instance() || n->is_unique_name_in_owner()) {
			return false;
		}
		if (n != root && (n->get_owner() != root || !n->get_scene_file_path().is_empty() || n->get_scene_instance_state().is_valid() || n->get_scene_inherited_state().is_valid())) {
			return false;
		}
		List<Node::GroupInfo> groups;
		n->get_groups(&groups);
		for (const Node::GroupInfo &g : groups) {
			if (g.persistent) {
				return false;
			}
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
		if (n != root && kind == "Node2D") {
			Node2D *typed = Object::cast_to<Node2D>(n);
			if (!typed || typed->get_material().is_valid()) {
				return false;
			}
			const Transform2D t = typed->get_transform();
			if (!t.is_finite() || t[0] != Vector2(1,0) || t[1] != Vector2(0,1)) {
				return false;
			}
			position = typed->get_position();
			if (!_valid_position(position)) {
				return false;
			}
		} else if (n != root || kind != "Node") {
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

Dictionary MathdotEditorSceneEdit::capture() {
	ERR_FAIL_COND_V(!Thread::is_main_thread(), Dictionary());
	if (busy || sealed) {
		return _fail("busy or sealed");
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

bool MathdotEditorSceneEdit::_valid_name(const String &name){
 if(!name.begins_with("Probe_")||name.length()<7||name.length()>40)return false;
 for(int i=0;i<name.length();++i){char32_t c=name[i];if(!((c>='A'&&c<='Z')||(c>='a'&&c<='z')||(c>='0'&&c<='9')||c=='_'))return false;}
 return true;
}
Dictionary MathdotEditorSceneEdit::apply(const String &p_token,const Array &ops){
 ERR_FAIL_COND_V(!Thread::is_main_thread(),Dictionary());
 if(busy||sealed)return _fail("busy or sealed");
 if(active_token.is_empty()||p_token!=active_token)return _fail("stale token");
 if(ops.is_empty()||ops.size()>16)return _fail("batch bound");
 Dictionary records,nodes;int history=0;
 if(!_collect(records,nodes,history)||records!=baseline){_invalidate();return _fail("scene changed");}
 EditorUndoRedoManager *mgr=EditorUndoRedoManager::get_singleton();
 if(mgr->has_pending_action_for_external_edit()||!mgr->has_history(history))return _fail("editor history unavailable or pending");
 UndoRedo *ur=mgr->get_history_undo_redo(history);
 if(!ur||ur->get_action_level()!=0||ur->get_version()==std::numeric_limits<uint64_t>::max())return _fail("editor history busy or bound");
 const uint64_t before_version=ur->get_version();
 Node *root=EditorInterface::get_singleton()->get_edited_scene_root();const ObjectID root_before=root->get_instance_id();
 auto node_for=[&](const String &id)->Node *{if(!nodes.has(id))return nullptr;Object *obj=nodes[id];return Object::cast_to<Node>(obj);};
 auto name_used=[&](const String &pid,const String &name)->bool{const Array ids=records.keys();for(int i=0;i<ids.size();++i){const Dictionary row=records[ids[i]];if(String(row["parent"])==pid&&String(row["name"])==name)return true;}return false;};
 enum Kind{NONE,CREATE,REMOVE,MOVE};Kind kind=NONE;
 Node *target=nullptr,*old_parent=nullptr,*new_parent=nullptr;
 String target_id,old_pid,new_pid,new_name;int old_index=-1;Vector2 new_position;
 struct PositionEdit{Node *node;Vector2 old_value,new_value;};LocalVector<PositionEdit> positions;
 HashSet<String> seen;Dictionary expected=records.duplicate(true);
 for(int i=0;i<ops.size();++i){
  if(ops[i].get_type()!=Variant::DICTIONARY)return _fail("operation schema");const Dictionary op=ops[i];
  if(!op.has("op")||op["op"].get_type()!=Variant::STRING)return _fail("operation schema");const String verb=op["op"];
  if(verb=="set_position"){
   if(op.size()!=4||!op.has("id")||!op.has("expected")||!op.has("position")||op["id"].get_type()!=Variant::STRING)return _fail("operation schema");
   const String id=op["id"];if(!records.has(id)||seen.has(id))return _fail("unknown or repeated node");seen.insert(id);
   const Dictionary row=records[id];const Variant old=row["position"],next=op["position"],supplied=op["expected"];
   if(old.get_type()!=Variant::VECTOR2||next.get_type()!=Variant::VECTOR2||supplied.get_type()!=Variant::VECTOR2||!_valid_position(old)||!_valid_position(next)||!_valid_position(supplied)||old!=supplied||old==next)return _fail("position precondition");
   Node *n=node_for(id);if(!n||mgr->get_history_id_for_object(n)!=history)return _fail("foreign history");positions.push_back(PositionEdit{n,Vector2(old),Vector2(next)});
   Dictionary erow=expected[id];erow["position"]=next;expected[id]=erow;continue;
  }
  if(kind!=NONE)return _fail("one structural operation per batch");
  if(verb=="create_node2d"){
   if(op.size()!=4||!op.has("parent")||!op.has("name")||!op.has("position")||op["parent"].get_type()!=Variant::STRING||op["name"].get_type()!=Variant::STRING||op["position"].get_type()!=Variant::VECTOR2||!_valid_position(op["position"]))return _fail("create schema");
   new_pid=op["parent"];new_name=op["name"];new_position=op["position"];new_parent=node_for(new_pid);
   if(!new_parent||!_valid_name(new_name)||name_used(new_pid,new_name)||mgr->get_history_id_for_object(new_parent)!=history||records.size()>=512)return _fail("create precondition");
   kind=CREATE;continue;
  }
  if(verb!="remove_leaf"&&verb!="reparent_leaf")return _fail("unknown typed operation");
  const bool moving=verb=="reparent_leaf";
  if(op.size()!=(moving?5:4)||!op.has("id")||!op.has("expected_parent")||!op.has("expected_position")||op["id"].get_type()!=Variant::STRING||op["expected_parent"].get_type()!=Variant::STRING||op["expected_position"].get_type()!=Variant::VECTOR2)return _fail("structural schema");
  target_id=op["id"];if(!records.has(target_id)||seen.has(target_id))return _fail("unknown or repeated node");seen.insert(target_id);
  const Dictionary row=records[target_id];const Variant old=row["position"];old_pid=row["parent"];old_index=int(row["order"]);target=node_for(target_id);old_parent=node_for(old_pid);
  if(!target||target==root||!old_parent||target->get_child_count(true)!=0||target->get_owner()!=root||target->get_parent()!=old_parent||target->get_index(false)!=old_index||old.get_type()!=Variant::VECTOR2||old!=op["expected_position"]||String(op["expected_parent"])!=old_pid||mgr->get_history_id_for_object(target)!=history)return _fail("leaf precondition");
  if(moving){
   if(!op.has("parent")||op["parent"].get_type()!=Variant::STRING)return _fail("reparent schema");new_pid=op["parent"];new_parent=node_for(new_pid);
   if(!new_parent||new_parent==target||new_parent==old_parent||name_used(new_pid,String(row["name"]))||mgr->get_history_id_for_object(new_parent)!=history)return _fail("reparent precondition");
   kind=MOVE;
  }else kind=REMOVE;
  const Array ids=expected.keys();for(int j=0;j<ids.size();++j){const Variant &id=ids[j];Dictionary sibling=expected[id];if(String(sibling["parent"])==old_pid&&int(sibling["order"])>old_index){sibling["order"]=int(sibling["order"])-1;expected[id]=sibling;}}
  if(kind==REMOVE)expected.erase(target_id);else{Dictionary moved=expected[target_id];moved["parent"]=new_pid;moved["order"]=new_parent->get_child_count(false);expected[target_id]=moved;}
 }
 if((!old_pid.is_empty()&&seen.has(old_pid))||(!new_pid.is_empty()&&seen.has(new_pid)))return _fail("position edit on structural parent");
 if(new_parent){int depth=1;for(Node *p=new_parent;p&&p!=root;p=p->get_parent())depth++;if(depth>32)return _fail("new depth limit");}
 if(kind==CREATE){
  Node2D *created=memnew(Node2D);created->set_name(new_name);created->set_position(new_position);
  if(String(created->get_name())!=new_name||created->get_position()!=new_position){memdelete(created);return _fail("detached node validation");}
  target=created;target_id=String::num_uint64(uint64_t(created->get_instance_id()));Dictionary row;row["id"]=target_id;row["parent"]=new_pid;row["order"]=new_parent->get_child_count(false);row["name"]=new_name;row["class"]="Node2D";row["position"]=new_position;expected[target_id]=row;
 }
 const String action="Mathdot Fixture Scene Edit "+active_token;
 busy=true;_invalidate();mgr->create_action_for_history(action,history,UndoRedo::MERGE_DISABLE,false,true);
 if(kind==CREATE){mgr->add_do_method(new_parent,SNAME("add_child"),target,true);mgr->add_do_method(target,SNAME("set_owner"),root);mgr->add_do_reference(target);}
 else if(kind==REMOVE){mgr->add_do_method(old_parent,SNAME("remove_child"),target);}
 else if(kind==MOVE){mgr->add_do_method(old_parent,SNAME("remove_child"),target);mgr->add_do_method(new_parent,SNAME("add_child"),target,true);mgr->add_do_method(target,SNAME("set_owner"),root);}
 for(const PositionEdit &e:positions){mgr->add_do_property(e.node,SNAME("position"),e.new_value);mgr->add_undo_property(e.node,SNAME("position"),e.old_value);}
 if(kind==CREATE){mgr->add_undo_method(new_parent,SNAME("remove_child"),target);}
 else if(kind==REMOVE){mgr->add_undo_method(old_parent,SNAME("add_child"),target,true);mgr->add_undo_method(old_parent,SNAME("move_child"),target,old_index);mgr->add_undo_method(target,SNAME("set_owner"),root);mgr->add_undo_reference(target);}
 else if(kind==MOVE){mgr->add_undo_method(new_parent,SNAME("remove_child"),target);mgr->add_undo_method(old_parent,SNAME("add_child"),target,true);mgr->add_undo_method(old_parent,SNAME("move_child"),target,old_index);mgr->add_undo_method(target,SNAME("set_owner"),root);}
 mgr->commit_action();
 Dictionary after,nodes_after;int ah=0;const bool matches=_collect(after,nodes_after,ah)&&ah==history&&after==expected;
 if(!matches){
  bool attempted=false,restored=false;
  Node *now=EditorInterface::get_singleton()->get_edited_scene_root();
  if(now&&now->get_instance_id()==root_before&&mgr->has_history(history)&&mgr->get_history_id_for_object(now)==history&&!mgr->has_pending_action_for_external_edit()){
   EditorUndoRedoManager::History &h=mgr->get_or_create_history(history);
   if(h.undo_redo&&h.undo_redo->get_action_level()==0&&h.undo_redo->get_version()==before_version+1&&h.undo_redo->get_current_action_name()==action&&!h.undo_stack.is_empty()&&h.undo_stack.back()->get().action_name==action){
    attempted=true;const bool undone=mgr->undo_history(history);Dictionary back,back_nodes;int bh=0;restored=undone&&_collect(back,back_nodes,bh)&&bh==history&&back==records;
   }
  }
  sealed=true;busy=false;_invalidate();Dictionary r=_fail("postcondition failed",true);r["rollback_attempted"]=attempted;r["rolled_back"]=restored;r["sealed"]=true;return r;
 }
 busy=false;Dictionary r;r["ok"]=true;r["committed"]=true;r["saved"]=false;r["edited_count"]=ops.size();if(kind==CREATE)r["created_id"]=target_id;return r;
}
#endif // TOOLS_ENABLED
