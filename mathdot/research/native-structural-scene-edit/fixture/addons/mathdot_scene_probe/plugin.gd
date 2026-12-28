@tool
extends EditorPlugin
const PATH="res://mathdot_scene_fixture.tscn"
const OTHER="res://other.tscn"
var checks:=0
var failed:=0
var tamper_node: Node2D
func _enter_tree()->void:
	call_deferred("_test")
func expect(ok:bool,label:String)->void:
	checks+=1
	if not ok:
		failed+=1
		push_error(label)
func open_fixture(path:String)->Node:
	EditorInterface.open_scene_from_path(path)
	for i in range(120):
		await get_tree().process_frame
		var r=EditorInterface.get_edited_scene_root()
		if is_instance_valid(r) and r.scene_file_path==path:
			return r
	return null
func shortcut(action:String)->void:
	var ev:=InputEventShortcut.new()
	ev.shortcut=EditorInterface.get_editor_settings().get_shortcut(action)
	EditorInterface.get_base_control().get_viewport().push_input(ev,false)
	await get_tree().process_frame
	await get_tree().process_frame
func id(n:Node)->String:
	return str(n.get_instance_id())
func _tamper_once()->void:
	if is_instance_valid(tamper_node):
		tamper_node.position=Vector2(999,999)
func finish()->void:
	print("NATIVE_SCENE_EDIT_CHECKS=",checks," FAILED=",failed)
	get_tree().quit(0 if failed==0 else 1)
func _test()->void:
	if not ClassDB.class_exists("MathdotEditorSceneEdit"):
		get_tree().quit(1)
		return
	var root=await open_fixture(PATH)
	if root==null:
		get_tree().quit(1)
		return
	var svc=ClassDB.instantiate("MathdotEditorSceneEdit")
	var mgr=EditorInterface.get_editor_undo_redo()
	var h=mgr.get_history_undo_redo(mgr.get_object_history_id(root))
	var left=root.get_node("Left")
	var right=root.get_node("Right")
	var leaf=left.get_node("Leaf")
	var sibling=left.get_node("Sibling")
	var independent=root.get_node("Independent")
	var initial_disk=FileAccess.get_file_as_string(PATH)
	var other_disk=FileAccess.get_file_as_string(OTHER)
	var initial:Dictionary=svc.capture()
	expect(initial.get("ok",false),"eligible scene")
	if not initial.get("ok",false) or h==null:
		finish()
		return
	var token:String=initial.token
	var before_count=h.get_history_count()
	var before_version=h.get_version()
	expect(svc.capture().token==token,"shared revision")
	var new_op={"op":"create_node2d","parent":id(right),"name":"Probe_New","position":Vector2(5,6)}
	var bad_pos={"op":"set_position","id":id(independent),"expected":Vector2(99,99),"position":Vector2(7,8)}
	var r:Dictionary=svc.apply(token,[new_op,bad_pos])
	expect(not r.ok and not r.committed,"invalid second op preflight")
	expect(not right.has_node("Probe_New") and independent.position==Vector2(0,8),"no partial create or position")
	expect(h.get_history_count()==before_count and h.get_version()==before_version,"invalid batch history unchanged")
	expect(svc.capture().token==token,"invalid batch token unchanged")
	var good_pos={"op":"set_position","id":id(independent),"expected":Vector2(0,8),"position":Vector2(7,8)}
	r=svc.apply(token,[new_op,good_pos])
	expect(r.get("ok",false) and r.get("committed",false) and not r.get("saved",true),"create plus position unsaved")
	if not r.get("ok",false):
		print(r)
		finish()
		return
	var created=right.get_node("Probe_New")
	var created_id=id(created)
	expect(created_id==r.created_id and created.owner==root and created.position==Vector2(5,6) and created.get_index()==1,"created exact Node2D owner/order/position")
	expect(independent.position==Vector2(7,8),"second edit exact")
	expect(h.get_history_count()==before_count+1 and h.get_version()==before_version+1,"one native scene action")
	expect(not svc.apply(token,[new_op]).ok,"stale collaborator rejected")
	await shortcut("ui_undo")
	expect(not right.has_node("Probe_New") and independent.position==Vector2(0,8),"stock undo restores both")
	await shortcut("ui_redo")
	expect(right.has_node("Probe_New") and id(right.get_node("Probe_New"))==created_id and independent.position==Vector2(7,8),"stock redo stable id and values")
	var live:String=svc.capture().token
	var hc=h.get_history_count()
	var hv=h.get_version()
	expect(not svc.apply(live,[{"op":"create_node2d","parent":id(right),"name":"Probe_Conflict","position":Vector2.ZERO}]).ok,"name collision refused")
	expect(not svc.apply(live,[{"op":"remove_leaf","id":id(left),"expected_parent":id(root),"expected_position":left.position}]).ok,"nonleaf remove refused")
	expect(h.get_history_count()==hc and h.get_version()==hv,"rejections no history edit")
	var leaf_id=id(leaf)
	r=svc.apply(live,[{"op":"reparent_leaf","id":leaf_id,"expected_parent":id(left),"parent":id(right),"expected_position":Vector2(1,2)}])
	expect(r.get("ok",false),"reparent committed")
	if not r.get("ok",false):
		print(r)
		finish()
		return
	expect(leaf.get_parent()==right and leaf.owner==root and leaf.position==Vector2(1,2) and leaf.get_index()==2 and sibling.get_index()==0,"local reparent exact and sibling shifts")
	expect(leaf.global_position==Vector2(-4,2),"local preserve explicit global change")
	await shortcut("ui_undo")
	expect(leaf.get_parent()==left and leaf.get_index()==0 and sibling.get_index()==1 and leaf.owner==root,"reparent undo exact")
	await shortcut("ui_redo")
	expect(leaf.get_parent()==right and leaf.get_index()==2 and sibling.get_index()==0,"reparent redo exact")
	var removal_token:String=svc.capture().token
	r=svc.apply(removal_token,[{"op":"remove_leaf","id":created_id,"expected_parent":id(right),"expected_position":Vector2(5,6)}])
	expect(r.get("ok",false) and not right.has_node("Probe_New") and leaf.get_index()==1,"remove leaf exact and shifted order")
	await shortcut("ui_undo")
	expect(right.has_node("Probe_New") and id(right.get_node("Probe_New"))==created_id and right.get_node("Probe_New").owner==root and leaf.get_index()==2,"remove undo stable id/owner/order")
	await shortcut("ui_redo")
	expect(not right.has_node("Probe_New") and leaf.get_index()==1,"remove redo exact")
	var conflict_token:String=svc.capture().token
	independent.position=Vector2(9,9)
	expect(not svc.apply(conflict_token,[{"op":"set_position","id":leaf_id,"expected":leaf.position,"position":Vector2(2,3)}]).ok and leaf.position==Vector2(1,2),"direct external change conflict")
	independent.position=Vector2(7,8)
	var scene_token:String=svc.capture().token
	var other=await open_fixture(OTHER)
	expect(other!=null and not svc.capture().ok and other.get_node("Protected").position==Vector2(17,19),"unrelated scene ineligible unchanged")
	root=await open_fixture(PATH)
	expect(root!=null and not svc.apply(scene_token,[good_pos]).ok,"scene switch token stale")
	independent=root.get_node("Independent")
	var rollback_token:String=svc.capture().token
	tamper_node=independent
	mgr.history_changed.connect(_tamper_once,CONNECT_ONE_SHOT)
	r=svc.apply(rollback_token,[{"op":"set_position","id":id(independent),"expected":Vector2(7,8),"position":Vector2(11,12)}])
	expect(not r.ok and r.get("committed",false) and r.get("rollback_attempted",false) and r.get("rolled_back",false) and r.get("sealed",false),"verified exact own-action rollback after injected postcondition failure")
	expect(independent.position==Vector2(7,8),"rollback restores exact baseline")
	expect(not svc.capture().ok,"faulted service sealed")
	expect(FileAccess.get_file_as_string(PATH)==initial_disk and FileAccess.get_file_as_string(OTHER)==other_disk,"edited and unrelated disk bytes unchanged")
	svc=null
	finish()
