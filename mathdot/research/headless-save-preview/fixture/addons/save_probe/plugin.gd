@tool
extends EditorPlugin

const SCENE="res://scene.tscn"
var checks:=0
var failures:=0
func _enter_tree() -> void:
	call_deferred("_test")
func expect(ok: bool, label: String) -> void:
	checks+=1
	if not ok:
		failures+=1
		push_error(label)
func _test() -> void:
	EditorInterface.open_scene_from_path(SCENE)
	var root: Node
	for i in range(240):
		await get_tree().process_frame
		var selected=EditorInterface.get_edited_scene_root()
		if selected!=null and selected.scene_file_path==SCENE:
			root=selected
			break
	if root==null:
		get_tree().quit(1)
		return
	var child=root.get_node("Marker")
	expect(child.position==Vector3(1,2,3),"fixture initial transform")
	var before=FileAccess.get_file_as_string(SCENE)
	child.position=Vector3(4,5,6)
	expect(FileAccess.get_file_as_string(SCENE)==before,"before explicit save unchanged")
	EditorInterface.save_scene()
	expect(FileAccess.get_file_as_string(SCENE)!=before,"explicit save persists bytes")
	var packed=ResourceLoader.load(SCENE,"PackedScene",ResourceLoader.CACHE_MODE_IGNORE)
	var copy=packed.instantiate() if packed else null
	expect(copy!=null and copy.get_node("Marker").position==Vector3(4,5,6),"saved transform loads without resource cache")
	if copy:
		copy.free()
	print("HEADLESS_SAVE_CHECKS=",checks," FAILED=",failures)
	get_tree().quit(0 if failures==0 else 1)
