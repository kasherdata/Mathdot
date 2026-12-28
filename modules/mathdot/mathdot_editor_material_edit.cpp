#include "mathdot_editor_material_edit.h"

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
#include "scene/3d/mesh_instance_3d.h"
#include "scene/3d/light_3d.h"
#include "scene/3d/node_3d.h"
#include "scene/resources/material.h"
#include "scene/resources/packed_scene.h"
#include <limits>

void MathdotEditorMaterialEdit::_bind_methods() {
	ClassDB::bind_method(D_METHOD("capture"), &MathdotEditorMaterialEdit::capture);
	ClassDB::bind_method(D_METHOD("apply", "token", "operations"), &MathdotEditorMaterialEdit::apply);
}

void MathdotEditorMaterialEdit::_invalidate() {
	active_token = String();
	baseline = Dictionary();
}

Dictionary MathdotEditorMaterialEdit::_fail(const String &p_reason, bool p_committed) {
	Dictionary r;
	r["ok"] = false;
	r["reason"] = p_reason;
	r["committed"] = p_committed;
	r["saved"] = false;
	return r;
}

bool MathdotEditorMaterialEdit::_observe_changes() {
	EditorNode *ed = EditorNode::get_singleton();
	EditorUndoRedoManager *mgr = EditorUndoRedoManager::get_singleton();
	if (!ed || !mgr) {
		return false;
	}
	const Callable cb = callable_mp(this, &MathdotEditorMaterialEdit::_invalidate);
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


static bool valid_unit(float f) {
	return Math::is_finite(f) && f >= 0 && f <= 1;
}
static bool valid_color(const Color &c) {
	return valid_unit(c.r) && valid_unit(c.g) && valid_unit(c.b) && valid_unit(c.a);
}
static Dictionary mat_record(const Ref<StandardMaterial3D> &m) {
	Dictionary row;
	row["material_id"]=String::num_uint64(uint64_t(m->get_instance_id()));
	row["material_path"]=m->get_path();
	row["color"]=m->get_albedo();
	row["roughness"]=m->get_roughness();
	row["metallic"]=m->get_metallic();
	return row;
}
bool MathdotEditorMaterialEdit::_collect(Dictionary &r_records, Dictionary &r_nodes, int &r_history) {
	if (!Engine::get_singleton() || !Engine::get_singleton()->is_editor_hint()) return false;
	EditorInterface *iface=EditorInterface::get_singleton();
	EditorUndoRedoManager *mgr=EditorUndoRedoManager::get_singleton();
	if (!iface || !mgr || !EditorNode::get_singleton() || !EditorRunBar::get_singleton() || iface->is_playing_scene()) return false;
	Node *root=iface->get_edited_scene_root();
	if (!root || root->get_class()!=String("Node3D") || root->get_name()!=StringName("MathdotMaterialFixture") ||
		root->get_scene_file_path()!=String("res://mathdot_material_fixture.tscn") || root->get_scene_inherited_state().is_valid() ||
		root->get_child_count(true)!=3 || root->get_child_count(false)!=3 || root->get_script_instance() || root->is_queued_for_deletion()) return false;
	r_records["root_id"]=String::num_uint64(uint64_t(root->get_instance_id()));
	for (int i=0;i<3;i++) {
		Node *n=root->get_child(i,false);
		String key=i==0?"Target":i==1?"Control":"Lamp";
		if(!n || n->get_name()!=StringName(key) || n->get_owner()!=root || n->is_queued_for_deletion() ||
			n->is_internal() || n->get_script_instance() || n->get_child_count(true)!=0 ||
			!n->get_scene_file_path().is_empty() || n->get_scene_instance_state().is_valid() ||
			n->get_scene_inherited_state().is_valid() || n->is_unique_name_in_owner()) return false;
		List<Object::Connection> con;
		n->get_all_signal_connections(&con);
		for(const Object::Connection &c:con) if(c.flags & Object::CONNECT_PERSIST) return false;
		if(n->get_persistent_group_count()!=0) return false;
		Dictionary row;
		if(i<2) {
			MeshInstance3D *mesh=Object::cast_to<MeshInstance3D>(n);
			if(!mesh || n->get_class()!=String("MeshInstance3D")) return false;
			Ref<StandardMaterial3D> m=mesh->get_material_override();
			if(m.is_null() || m->get_class()!=String("StandardMaterial3D") || m->get_script_instance() ||
				(!m->get_path().is_empty() && !m->get_path().begins_with("res://mathdot_material_fixture.tscn::")) ||
				!valid_color(m->get_albedo()) || !valid_unit(m->get_roughness()) || !valid_unit(m->get_metallic())) return false;
			row=mat_record(m);
		} else {
			OmniLight3D *light=Object::cast_to<OmniLight3D>(n);
			if(!light || n->get_class()!=String("OmniLight3D")) return false;
			float e=light->get_param(Light3D::PARAM_ENERGY);
			if(!Math::is_finite(e) || e<0 || e>16) return false;
			row["energy"]=e;
		}
		row["id"]=String::num_uint64(uint64_t(n->get_instance_id()));
		r_records[key]=row;
		r_nodes[key]=n;
	}
	r_history=mgr->get_history_id_for_object(root);
	return r_history>0;
}
Dictionary MathdotEditorMaterialEdit::capture() {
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
	r["nodes"] = baseline.duplicate(true);
	return r;
}


Dictionary MathdotEditorMaterialEdit::apply(const String &p_token,const Array &ops) {
	ERR_FAIL_COND_V(!Thread::is_main_thread(),Dictionary());
	if(busy||sealed) return _fail("busy or sealed");
	if(active_token.is_empty()||p_token!=active_token) return _fail("stale token");
	if(ops.is_empty()||ops.size()>4) return _fail("batch bound");
	Dictionary records,nodes;
	int history=0;
	if(!_collect(records,nodes,history)||records!=baseline){_invalidate();return _fail("scene changed");}
	EditorUndoRedoManager *mgr=EditorUndoRedoManager::get_singleton();
	if(mgr->has_pending_action_for_external_edit()||!mgr->has_history(history)) return _fail("editor history unavailable or pending");
	UndoRedo *ur=mgr->get_history_undo_redo(history);
	if(!ur||ur->get_action_level()!=0||ur->get_version()==std::numeric_limits<uint64_t>::max()) return _fail("editor history busy or bound");
	const uint64_t before_version=ur->get_version();
	Node *root=EditorInterface::get_singleton()->get_edited_scene_root();
	const ObjectID root_before=root->get_instance_id();
	Object *mo=nodes["Target"], *lo=nodes["Lamp"];
	MeshInstance3D *mesh=Object::cast_to<MeshInstance3D>(mo);
	OmniLight3D *light=Object::cast_to<OmniLight3D>(lo);
	if(!mesh||!light||mgr->get_history_id_for_object(mesh)!=history||mgr->get_history_id_for_object(light)!=history) return _fail("foreign history");
	Ref<StandardMaterial3D> old_mat=mesh->get_material_override();
	Dictionary target=Dictionary(records["Target"]).duplicate(true), lamp=Dictionary(records["Lamp"]).duplicate(true);
	Dictionary expected=records.duplicate(true);
	HashSet<String> seen;
	bool material=false, energy=false;
	for(int i=0;i<ops.size();i++){
		if(ops[i].get_type()!=Variant::DICTIONARY)return _fail("schema");
		Dictionary op=ops[i];
		if(op.size()!=4||!op.has("field")||!op.has("id")||!op.has("expected")||!op.has("value")||op["field"].get_type()!=Variant::STRING||op["id"].get_type()!=Variant::STRING)return _fail("schema");
		String field=op["field"];
		if(seen.has(field))return _fail("repeated field");
		seen.insert(field);
		bool lit=field=="energy";
		if(!lit && field!="color"&&field!="roughness"&&field!="metallic")return _fail("unknown field");
		Dictionary row=lit?lamp:target;
		if(op["id"]!=row["id"] || op["expected"]!=row[field])return _fail("stale field precondition");
		Variant val=op["value"];
		if(field=="color"){
			if(val.get_type()!=Variant::COLOR||op["expected"].get_type()!=Variant::COLOR||!valid_color(Color(val)))return _fail("invalid color");
		}else{
			if(val.get_type()!=Variant::FLOAT||op["expected"].get_type()!=Variant::FLOAT)return _fail("numeric type");
			double d=val;
			if(!Math::is_finite(d)||d<0||d>(lit?16:1))return _fail("numeric range");
			val=float(d); // canonicalize to storage precision before comparison.
		}
		if(val==row[field])return _fail("no change");
		if(lit){lamp[field]=val;energy=true;}else{target[field]=val;material=true;}
	}
	Ref<StandardMaterial3D> replacement;
	if(material){
		replacement=old_mat->duplicate(false);
		if(replacement.is_null()||replacement==old_mat||!replacement->get_path().is_empty())return _fail("material duplication refused");
		replacement->set_albedo(target["color"]);
		replacement->set_roughness(target["roughness"]);
		replacement->set_metallic(target["metallic"]);
		Dictionary check=mat_record(replacement);
		for(const String &key : {String("color"),String("roughness"),String("metallic")}) if(check[key]!=target[key])return _fail("material canonicalization failed");
		target["material_id"]=check["material_id"];
		target["material_path"]=check["material_path"];
	}
	expected["Target"]=target;expected["Lamp"]=lamp;
	const String action="Mathdot Fixture Material Edit "+active_token;
	busy=true;_invalidate();
	mgr->create_action_for_history(action,history,UndoRedo::MERGE_DISABLE,false,true);
	if(material){
		mgr->add_do_property(mesh,SNAME("material_override"),replacement);
		mgr->add_undo_property(mesh,SNAME("material_override"),old_mat);
	}
	if(energy){
		mgr->add_do_property(light,SNAME("light_energy"),lamp["energy"]);
		Dictionary old_lamp=records["Lamp"];
		mgr->add_undo_property(light,SNAME("light_energy"),old_lamp["energy"]);
	}
	mgr->commit_action();
	Dictionary after,after_nodes;
	int ah=0;
	if(!_collect(after,after_nodes,ah)||ah!=history||after!=expected){
		bool attempted=false,restored=false;
		Node *now=EditorInterface::get_singleton()->get_edited_scene_root();
		if(now&&now->get_instance_id()==root_before&&mgr->has_history(history)&&mgr->get_history_id_for_object(now)==history&&!mgr->has_pending_action_for_external_edit()){
			EditorUndoRedoManager::History &h=mgr->get_or_create_history(history);
			if(h.undo_redo&&h.undo_redo->get_action_level()==0&&h.undo_redo->get_version()==before_version+1&&h.undo_redo->get_current_action_name()==action&&!h.undo_stack.is_empty()&&h.undo_stack.back()->get().action_name==action){
				attempted=true;const bool undone=mgr->undo_history(history);Dictionary back,back_nodes;int bh=0;
				restored=undone&&_collect(back,back_nodes,bh)&&bh==history&&back==records;
			}
		}
		sealed=true;busy=false;_invalidate();
		Dictionary r=_fail("postcondition failed",true);r["rollback_attempted"]=attempted;r["rolled_back"]=restored;r["sealed"]=true;return r;
	}
	busy=false;
	Dictionary r;r["ok"]=true;r["committed"]=true;r["saved"]=false;r["edited_count"]=ops.size();return r;
}
#endif
