@tool
extends EditorPlugin

const PATH="res://mathdot_animation_fixture.tscn"
const OTHER="res://other.tscn"
var revision:int=0
var baseline:Dictionary={}
var checks:=0
var failed:=0
var sealed:=false

func _enter_tree()->void:
	call_deferred("_test")

func _invalidate()->void:
	revision+=1
	baseline={}

func _state()->Dictionary:
	var root=EditorInterface.get_edited_scene_root()
	if root==null or root.scene_file_path!=PATH or root.name!="MathdotAnimationFixture" or root.get_child_count()!=2 or root.get_script()!=null or EditorInterface.is_playing_scene():
		return {}
	var s=root.get_node_or_null("Skeleton") as Skeleton3D
	var p=root.get_node_or_null("Player") as AnimationPlayer
	if s==null or p==null or s.get_script()!=null or p.get_script()!=null or s.get_bone_count()!=1 or s.get_bone_name(0)!="Root" or s.get_bone_rest(0)!=Transform3D.IDENTITY or p.is_playing() or p.get_animation_library_list()!=[&""] or p.get_animation_list()!=PackedStringArray(["Control","Rise"]):
		return {}
	var a=p.get_animation("Rise")
	var c=p.get_animation("Control")
	if a==null or c==null or a==c:
		return {}
	var rows=[]
	for clip in [a,c]:
		if not clip.resource_path.begins_with(PATH+"::") or clip.get_script()!=null or clip.length!=1.0 or clip.get_track_count()!=1 or clip.track_get_type(0)!=Animation.TYPE_POSITION_3D or clip.track_get_path(0)!=NodePath("Skeleton:Root") or clip.track_get_key_count(0)!=2 or clip.track_get_key_time(0,0)!=0.0 or clip.track_get_key_time(0,1)!=1.0:
			return {}
		rows.append({"id":clip.get_instance_id(),"first":clip.track_get_key_value(0,0),"last":clip.track_get_key_value(0,1),"path":clip.resource_path})
	return {"root":root.get_instance_id(),"player":p.get_instance_id(),"skeleton":s.get_instance_id(),"library":p.get_animation_library("").get_instance_id(),"clips":rows}

func capture()->Dictionary:
	if sealed:
		return {"ok":false}
	var state=_state()
	if state.is_empty():
		_invalidate()
		return {"ok":false}
	if state!=baseline:
		revision+=1
		baseline=state.duplicate(true)
	return {"ok":true,"revision":revision,"state":baseline.duplicate(true)}

func apply_edit(token:int, op:Variant)->Dictionary:
	if sealed or baseline.is_empty() or token!=revision:
		return {"ok":false,"reason":"stale"}
	var state=_state()
	if state.is_empty() or state!=baseline:
		_invalidate()
		return {"ok":false,"reason":"changed"}
	if typeof(op)!=TYPE_DICTIONARY or op.size()!=3 or not op.has("kind") or not op.has("expected") or not op.has("value") or op.kind!="rise_end_height" or typeof(op.kind)!=TYPE_STRING or typeof(op.expected)!=TYPE_FLOAT or typeof(op.value)!=TYPE_FLOAT:
		return {"ok":false,"reason":"schema"}
	var before:Vector3=state.clips[0].last
	var v:float=op.value
	if not is_finite(v) or v<0.25 or v>2.0 or before.x!=0.0 or before.z!=0.0 or before.y!=op.expected or v==before.y:
		return {"ok":false,"reason":"value"}
	var after:=Vector3(0,v,0)
	if after==before:
		return {"ok":false,"reason":"no change"}
	var p=EditorInterface.get_edited_scene_root().get_node("Player") as AnimationPlayer
	var a=p.get_animation("Rise")
	var mgr=get_undo_redo()
	mgr.create_action("Mathdot Fixed Rise Endpoint",UndoRedo.MERGE_DISABLE,p)
	mgr.add_do_method(a,"track_set_key_value",0,1,after)
	mgr.add_undo_method(a,"track_set_key_value",0,1,before)
	mgr.commit_action()
	var expected=state.duplicate(true)
	expected.clips[0].last=after
	var actual=_state()
	if actual!=expected:
		sealed=true
		_invalidate()
		return {"ok":false,"reason":"postcondition","committed":true,"sealed":true}
	_invalidate()
	return {"ok":true,"committed":true,"saved":false}

func expect(ok:bool,label:String)->void:
	checks+=1
	if not ok:
		failed+=1
		push_error(label)

func open_fixture(path:String)->Node:
	EditorInterface.open_scene_from_path(path)
	for i in range(160):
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

func finish()->void:
	print("NATIVE_ANIMATION_EDIT_CHECKS=",checks," FAILED=",failed)
	get_tree().quit(0 if failed==0 else 1)

func _test()->void:
	var root=await open_fixture(PATH)
	if root==null:
		expect(false,"open fixture")
		finish()
		return
	var mgr=get_undo_redo()
	mgr.history_changed.connect(_invalidate)
	mgr.version_changed.connect(_invalidate)
	var p=root.get_node("Player") as AnimationPlayer
	var h=mgr.get_history_undo_redo(mgr.get_object_history_id(root))
	var s=capture()
	expect(s.ok and h!=null,"capture")
	if not s.ok or h==null:
		finish()
		return
	var disk=FileAccess.get_file_as_string(PATH)
	var other_disk=FileAccess.get_file_as_string(OTHER)
	var a=p.get_animation("Rise")
	var c=p.get_animation("Control")
	var old_state=s.state
	var ver=h.get_version()
	var count=h.get_history_count()
	var tok=s.revision
	expect(capture().revision==tok,"stable revision")
	var op={"kind":"rise_end_height","expected":1.0,"value":1.5}
	expect(not apply_edit(tok,{"kind":"other","expected":1.0,"value":1.5}).ok,"unknown operation refused")
	expect(not apply_edit(tok,{"kind":"rise_end_height","expected":1.0,"value":2}).ok,"integer refused")
	expect(not apply_edit(tok,{"kind":"rise_end_height","expected":1.0,"value":NAN}).ok,"NaN refused")
	expect(not apply_edit(tok,{"kind":"rise_end_height","expected":1.0,"value":3.0}).ok,"bounds")
	expect(not apply_edit(tok,{"kind":"rise_end_height","expected":0.5,"value":1.5}).ok,"wrong old value")
	expect(not apply_edit(tok,{"kind":"rise_end_height","expected":1.0,"value":1.0}).ok,"no change")
	expect(_state()==old_state and h.get_version()==ver and h.get_history_count()==count,"invalid edits no state/history change")
	var r=apply_edit(tok,op)
	expect(r.ok and r.committed and not r.saved,"accepted native action")
	expect(a.track_get_key_value(0,1)==Vector3(0,1.5,0),"endpoint changed")
	expect(a.position_track_interpolate(0,0.5)==Vector3(0,0.75,0),"actual native midpoint")
	expect(c.get_instance_id()==old_state.clips[1].id and c.track_get_key_value(0,1)==Vector3(1,0,0),"separate clip untouched")
	expect(h.get_version()==ver+1 and h.get_history_count()==count+1,"one history action")
	expect(not apply_edit(tok,op).ok,"stale revision refused")
	await shortcut("ui_undo")
	expect(_state()==old_state,"stock undo exact projection")
	await shortcut("ui_redo")
	expect(a.track_get_key_value(0,1)==Vector3(0,1.5,0),"stock redo")
	s=capture()
	a.track_set_key_value(0,1,Vector3(0,1.75,0))
	expect(not apply_edit(s.revision,{"kind":"rise_end_height","expected":1.5,"value":2.0}).ok,"external edit conflict")
	a.track_set_key_value(0,1,Vector3(0,1.5,0))
	var other=await open_fixture(OTHER)
	expect(other!=null and not capture().ok,"unrelated scene refused")
	expect(FileAccess.get_file_as_string(PATH)==disk and FileAccess.get_file_as_string(OTHER)==other_disk,"scene bytes unchanged")
	finish()
