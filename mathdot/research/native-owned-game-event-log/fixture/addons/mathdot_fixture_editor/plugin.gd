@tool
extends EditorPlugin

const PATH = "res://mathdot_position_fixture.tscn"
var checks := 0
var failed := 0
func _enter_tree() -> void:
	call_deferred("_test")
func expect(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		failed += 1
		push_error(label)
func wait_root() -> Node:
	for i in range(240):
		await get_tree().process_frame
		var root := EditorInterface.get_edited_scene_root()
		if root and root.scene_file_path == PATH:
			return root
	return null
func _test() -> void:
	if not ClassDB.class_exists("MathdotEditorPosition"):
		get_tree().quit(1)
		return
	EditorInterface.open_scene_from_path(PATH)
	var root := await wait_root()
	if root == null:
		get_tree().quit(1)
		return
	var a = root.get_node("A")
	var b = root.get_node("B")
	var request_file := FileAccess.open("res://.godot/mathdot_fixture_edit.json",FileAccess.READ)
	if request_file == null or request_file.get_length()>1024:
		push_error("explicit disposable fixture edit request required")
		get_tree().quit(2)
		return
	var request = JSON.parse_string(request_file.get_as_text())
	request_file.close()
	if typeof(request)!=TYPE_DICTIONARY or request.size()!=3 or request.get("schema")!=1 or typeof(request.get("expected_x")) not in [TYPE_INT,TYPE_FLOAT] or typeof(request.get("new_x")) not in [TYPE_INT,TYPE_FLOAT]:
		push_error("invalid fixture edit schema")
		get_tree().quit(2)
		return
	if not is_finite(request.expected_x) or not is_finite(request.new_x) or request.expected_x<0 or request.expected_x>60 or request.new_x<0 or request.new_x>60 or request.expected_x!=floorf(request.expected_x) or request.new_x!=floorf(request.new_x) or request.expected_x==request.new_x:
		push_error("invalid fixture edit values")
		get_tree().quit(2)
		return
	var old_pos=Vector2(request.expected_x,0)
	var new_pos=Vector2(request.new_x,0)
	var before := FileAccess.get_file_as_string(PATH)
	expect(a.position==old_pos and b.position==Vector3(40,0,0),"expected fixture anchors")
	var service = ClassDB.instantiate("MathdotEditorPosition")
	var snapshot: Dictionary = service.capture()
	expect(snapshot.get("ok",false),"eligible native typed fixture")
	if not snapshot.get("ok",false):
		print("EDIT_FIXTURE_CHECKS=",checks," FAILED=",failed)
		get_tree().quit(1)
		return
	var result: Dictionary=service.apply(snapshot.token,[{"id":str(a.get_instance_id()),"expected":old_pos,"position":new_pos}])
	expect(result.ok and result.committed and not result.saved,"native typed edit, unsaved")
	expect(a.position==new_pos and b.position==Vector3(40,0,0),"only pickup anchor changed")
	expect(FileAccess.get_file_as_string(PATH)==before,"not saved implicitly")
	# Explicit persistence of the disposable authorized synthetic fixture only.
	EditorInterface.save_scene()
	var after := FileAccess.get_file_as_string(PATH)
	expect(after!=before,"actual fixture bytes changed after explicit save")
	var disk_scene = ResourceLoader.load(PATH,"PackedScene",ResourceLoader.CACHE_MODE_IGNORE)
	var disk_root = disk_scene.instantiate() if disk_scene else null
	expect(disk_root!=null and disk_root.get_node("A").position==new_pos and disk_root.get_node("B").position==Vector3(40,0,0),"actual saved fixture loaded from disk without cache")
	if disk_root:
		disk_root.free()
	print("EDIT_FIXTURE_CHECKS=",checks," FAILED=",failed)
	get_tree().quit(0 if failed==0 else 1)
