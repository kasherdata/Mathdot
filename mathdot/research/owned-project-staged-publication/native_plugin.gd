@tool
extends EditorPlugin
const SCENE = "res://mathdot_owned_scene.tscn"
func _enter_tree() -> void:
	call_deferred("_run")
func finish(ok: bool, receipt: Dictionary = {}) -> void:
	print("P0_ARTIFACT_NATIVE=" + JSON.stringify({"ok":ok,"receipt":receipt}))
	get_tree().quit(0 if ok else 1)
func _run() -> void:
	if not ClassDB.class_exists("MathdotOwnedScene"):
		finish(false)
		return
	var id: String = ProjectSettings.get_setting("mathdot/owned_authoring/project_id")
	EditorInterface.open_scene_from_path(SCENE)
	var deadline := Time.get_ticks_msec()+30000
	var svc = ClassDB.instantiate("MathdotOwnedScene")
	var started: Dictionary = {}
	while Time.get_ticks_msec()<deadline:
		await get_tree().process_frame
		var root := EditorInterface.get_edited_scene_root()
		if root != null and root.scene_file_path == SCENE and not EditorInterface.get_resource_filesystem().is_scanning():
			started = svc.begin(id)
			if started.get("ok",false):
				break
			if started.get("reason","") != "editor_busy_or_ineligible":
				finish(false)
				return
	if not started.get("ok",false) or started.get("revision") != 1:
		finish(false)
		return
	var entries: Array = [{"kind":"group","name":"Prototype","parent":-1},{"kind":"node2d","name":"Plane","parent":0,"position":Vector2(10,-20)},{"kind":"node3d","name":"Space","parent":0,"position":Vector3(1,-2,3)}]
	var applied: Dictionary = svc.apply(started.token,entries)
	if not applied.get("ok",false) or applied.get("revision") != 2 or applied.get("entries") != entries:
		finish(false)
		return
	await get_tree().process_frame
	await get_tree().process_frame
	var saved: Dictionary = svc.save(applied.token)
	if not saved.get("ok",false) or not saved.get("terminal",false) or saved.get("entries") != entries:
		finish(false)
		return
	# Convert actual native typed descriptor values, not expected substitutes.
	for item in saved.entries:
		if item.has("position"):
			var v = item.position
			if typeof(v)==TYPE_VECTOR2:
				item.position=[v.x,v.y]
			elif typeof(v)==TYPE_VECTOR3:
				item.position=[v.x,v.y,v.z]
			else:
				finish(false)
				return
	finish(true,saved)
