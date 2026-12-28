@tool
extends EditorPlugin
var checks := 0
var failed := 0
const PATH = "res://mathdot_position_fixture.tscn"
func _enter_tree() -> void:
	call_deferred("_test")
func expect(ok: bool, why: String) -> void:
	checks += 1
	if not ok:
		failed += 1
		push_error(why)
func open_fixture(path: String) -> Node:
	EditorInterface.open_scene_from_path(path)
	for i in range(120):
		await get_tree().process_frame
		var root = EditorInterface.get_edited_scene_root()
		if is_instance_valid(root) and root.scene_file_path == path:
			return root
	return null
func shortcut(action: String) -> void:
	var ev := InputEventShortcut.new()
	ev.shortcut = EditorInterface.get_editor_settings().get_shortcut(action)
	EditorInterface.get_base_control().get_viewport().push_input(ev,false)
	await get_tree().process_frame
	await get_tree().process_frame
func _test() -> void:
	if not ClassDB.class_exists("MathdotEditorPosition"):
		get_tree().quit(1)
		return
	var root = await open_fixture(PATH)
	if root == null:
		get_tree().quit(1)
		return
	var a = root.get_node("A")
	var b = root.get_node("B")
	var scene_before = FileAccess.get_file_as_string(PATH)
	var svc = ClassDB.instantiate("MathdotEditorPosition")
	var x: Dictionary = svc.capture()
	expect(x.get("ok",false),"eligible fixture capture")
	if not x.get("ok",false):
		print("POSITION_CHECKS=",checks," FAILED=",failed," reason=",x)
		get_tree().quit(1)
		return
	var mgr = EditorInterface.get_editor_undo_redo()
	var hist = mgr.get_history_undo_redo(mgr.get_object_history_id(root))
	if hist == null:
		push_error("fixture scene history missing")
		get_tree().quit(1)
		return
	var before_n = hist.get_history_count()
	var before_v = hist.get_version()
	var ia = str(a.get_instance_id())
	var ib = str(b.get_instance_id())
	var token: String = x.token
	expect(svc.capture().token == token,"two read clients same token")
	var other_svc = ClassDB.instantiate("MathdotEditorPosition")
	var other_token: String = other_svc.capture().token
	expect(other_token != token,"independent client token")
	var p0=Vector2(1,2)
	var q0=Vector3(3,4,5)
	var p1=Vector2(12,13)
	var q1=Vector3(14,15,16)
	var invalid=[{"id":ia,"expected":p0,"position":p1},{"id":ib,"expected":q0,"position":Vector2(9,9)}]
	var r: Dictionary=svc.apply(token,invalid)
	expect(not r.ok and not r.committed,"invalid second rejected before commit")
	expect(a.position==p0 and b.position==q0,"no partial changes")
	expect(hist.get_history_count()==before_n and hist.get_version()==before_v,"invalid no history edit")
	expect(svc.capture().token==token,"invalid request did not alter token")
	var edit=[{"id":ia,"expected":p0,"position":p1},{"id":ib,"expected":q0,"position":q1}]
	r=svc.apply(token,edit)
	expect(r.ok and r.committed and not r.saved and r.edited_count==2,"two node batch committed unsaved")
	expect(a.position==p1 and b.position==q1,"exact post values")
	expect(hist.get_current_action_name()=="Mathdot Fixture Position Batch" and hist.get_version()==before_v+1,"one scene action")
	expect(hist.get_history_count()==before_n+1,"one entry")
	expect(not svc.apply(token,edit).ok,"stale collaborator refused")
	expect(not other_svc.apply(other_token,edit).ok,"independent client cannot replay stale edit")
	expect(FileAccess.get_file_as_string(PATH)==scene_before,"no automatic persistence")
	var before_undo: String=svc.capture().token
	await shortcut("ui_undo")
	expect(a.position==p0 and b.position==q0,"stock editor undo exact both")
	expect(hist.get_version()==before_v,"stock undo version")
	expect(not svc.apply(before_undo,edit).ok,"undo invalidates token")
	await shortcut("ui_redo")
	expect(a.position==p1 and b.position==q1,"stock editor redo exact both")
	expect(hist.get_version()==before_v+1,"stock redo version")
	var live: String=svc.capture().token
	a.position=Vector2(20,21)
	expect(not svc.apply(live,[{"id":ib,"expected":q1,"position":q0}]).ok,"direct position change stale even without history")
	expect(b.position==q1,"stale request no other edit")
	a.position=p1
	expect(FileAccess.get_file_as_string(PATH)==scene_before,"undo/redo/draft no automatic save")
	var before_switch: String=svc.capture().token
	var other=await open_fixture("res://other.tscn")
	expect(other!=null and not svc.capture().ok,"other scene ineligible")
	root=await open_fixture(PATH)
	expect(root!=null and not svc.apply(before_switch,edit).ok,"scene switch stale token")
	svc=null
	other_svc=null
	print("POSITION_CHECKS=",checks," FAILED=",failed)
	get_tree().quit(0 if failed==0 else 1)
