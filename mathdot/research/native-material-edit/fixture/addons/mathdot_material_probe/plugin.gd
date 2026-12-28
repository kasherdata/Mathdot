@tool
extends EditorPlugin
const PATH="res://mathdot_material_fixture.tscn"
const OTHER="res://other.tscn"
var checks:=0
var failed:=0
var tamper_lamp: OmniLight3D
func _enter_tree()->void:
	call_deferred("_test")
func expect(ok:bool,label:String)->void:
	checks+=1
	if not ok:
		failed+=1
		push_error(label)
func finish()->void:
	print("NATIVE_MATERIAL_EDIT_CHECKS=",checks," FAILED=",failed)
	get_tree().quit(0 if failed==0 else 1)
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
func _tamper_once()->void:
	if is_instance_valid(tamper_lamp):
		tamper_lamp.light_energy=15.0
func op(row:Dictionary,field:String,value:Variant)->Dictionary:
	return {"id":row.id,"field":field,"expected":row[field],"value":value}
func _test()->void:
	if not ClassDB.class_exists("MathdotEditorMaterialEdit"):
		get_tree().quit(1)
		return
	var root=await open_fixture(PATH)
	if root==null:
		get_tree().quit(1)
		return
	var svc=ClassDB.instantiate("MathdotEditorMaterialEdit")
	var target=root.get_node("Target")
	var control=root.get_node("Control")
	var lamp=root.get_node("Lamp")
	var old=target.material_override
	var old_path:String=old.resource_path
	var initial_disk=FileAccess.get_file_as_string(PATH)
	var other_disk=FileAccess.get_file_as_string(OTHER)
	var mgr=EditorInterface.get_editor_undo_redo()
	var h=mgr.get_history_undo_redo(mgr.get_object_history_id(root))
	var s:Dictionary=svc.capture()
	expect(s.get("ok",false) and h!=null,"capture / history")
	if not s.get("ok",false) or h==null:
		finish()
		return
	expect(target.material_override==control.material_override,"shared source resource")
	var tok:String=s.token
	expect(svc.capture().token==tok,"stable token")
	var t:Dictionary=s.nodes.Target
	var l:Dictionary=s.nodes.Lamp
	var hc=h.get_history_count()
	var hv=h.get_version()
	var color:=Color(0.75,0.25,0.5,1)
	var edits=[op(t,"color",color),op(t,"roughness",0.125),op(t,"metallic",0.75),op(l,"energy",2.0)]
	expect(not svc.apply(tok,[edits[0],op(l,"energy",17.0)]).ok,"bad energy refused")
	expect(not svc.apply(tok,[op(t,"roughness",1)]).ok,"int instead of float refused")
	expect(not svc.apply(tok,[op(t,"metallic",NAN)]).ok,"NaN refused")
	expect(not svc.apply(tok,[op(t,"color",Color(2,0,0,1))]).ok,"bad color refused")
	expect(not svc.apply(tok,[op(s.nodes.Control,"color",color)]).ok,"control target refused")
	expect(not svc.apply(tok,[op(t,"roughness",0.125),op(t,"roughness",0.25)]).ok,"duplicate refused")
	expect(target.material_override==old and lamp.light_energy==1.0 and old.roughness==0.5,"invalid batches no mutation")
	expect(h.get_history_count()==hc and h.get_version()==hv,"invalid batches no history edit")
	expect(svc.capture().token==tok,"token unchanged")
	var r:Dictionary=svc.apply(tok,edits)
	expect(r.get("ok",false) and r.get("edited_count",0)==4 and not r.get("saved",true),"four edits commit")
	if not r.get("ok",false):
		print(r)
		finish()
		return
	var changed=target.material_override
	expect(changed!=old and changed.albedo_color==color and changed.roughness==0.125 and changed.metallic==0.75,"copy-on-write target material")
	expect(control.material_override==old and old.albedo_color==Color(0.25,0.5,0.75,1) and old.roughness==0.5 and old.metallic==0.25,"shared original untouched")
	expect(old.resource_path==old_path and changed.resource_path.is_empty(),"original resource path unchanged, replacement unsaved")
	expect(lamp.light_energy==2.0,"light energy exact")
	expect(h.get_history_count()==hc+1 and h.get_version()==hv+1,"one native action")
	expect(not svc.apply(tok,edits).ok,"stale token refused")
	await shortcut("ui_undo")
	expect(target.material_override==old and control.material_override==old and lamp.light_energy==1.0,"stock undo restores original shared reference")
	await shortcut("ui_redo")
	expect(target.material_override==changed and control.material_override==old and lamp.light_energy==2.0,"stock redo restores same replacement")
	s=svc.capture()
	t=s.nodes.Target
	l=s.nodes.Lamp
	lamp.light_energy=3.0
	expect(not svc.apply(s.token,[op(t,"roughness",0.25)]).ok,"external energy change invalidates")
	lamp.light_energy=2.0
	s=svc.capture()
	var stale=s.token
	var other=await open_fixture(OTHER)
	expect(other!=null and not svc.capture().ok,"unrelated scene refused")
	root=await open_fixture(PATH)
	expect(root!=null and not svc.apply(stale,[edits[0]]).ok,"scene switch invalidates")
	target=root.get_node("Target")
	control=root.get_node("Control")
	lamp=root.get_node("Lamp")
	s=svc.capture()
	t=s.nodes.Target
	l=s.nodes.Lamp
	tamper_lamp=lamp
	mgr.history_changed.connect(_tamper_once,CONNECT_ONE_SHOT)
	r=svc.apply(s.token,[op(t,"roughness",0.375),op(l,"energy",4.0)])
	expect(not r.ok and r.get("committed",false) and r.get("rollback_attempted",false) and r.get("rolled_back",false) and r.get("sealed",false),"verified own action rollback")
	expect(target.material_override==changed and control.material_override==old and lamp.light_energy==2.0,"rollback restores shared reference / energy")
	expect(not svc.capture().ok,"sealed after failure")
	expect(FileAccess.get_file_as_string(PATH)==initial_disk and FileAccess.get_file_as_string(OTHER)==other_disk,"scene bytes unchanged")
	svc=null
	finish()
