@tool
extends EditorPlugin

const SCENE := "res://mathdot_owned_scene.tscn"
var checks := 0
var failures: Array[String] = []
var injected_disk_sha := ""

func _enter_tree() -> void:
	call_deferred("_test")

func expect(ok: bool, label: String) -> bool:
	checks += 1
	if not ok:
		failures.append(label)
		push_error("OWNED_SCENE_FAIL " + label)
	return ok

func finish(mode: String) -> void:
	print("MATHDOT_OWNED_SCENE_RESULT=" + JSON.stringify({"mode": mode, "checks": checks, "failures": failures}))
	get_tree().quit(0 if failures.is_empty() else 1)

func _append_owned_scene() -> void:
	var file := FileAccess.open(SCENE, FileAccess.READ_WRITE)
	if file == null:
		push_error("fixture could not open disposable scene for tamper")
		return
	file.seek_end()
	file.store_8(10)
	file.flush()
	file.close()
	injected_disk_sha = FileAccess.get_sha256(SCENE)

func _post_add(child: Node, mode: String) -> void:
	if child.name != &"Prototype":
		return
	if mode == "postcommit_disk":
		_append_owned_scene()
	elif mode == "postcommit_storage":
		var spatial := child.get_node_or_null("World3D") as Node3D
		if spatial != null:
			spatial.rotation = Vector3(0, 0.25, 0)

func _test() -> void:
	var mode: String = ProjectSettings.get_setting("mathdot/owned_authoring/test_mode")
	var id: String = ProjectSettings.get_setting("mathdot/owned_authoring/project_id")
	if not expect(ClassDB.class_exists("MathdotOwnedScene"), "native editor class exists"):
		finish(mode)
		return
	EditorInterface.open_scene_from_path(SCENE)
	var scene_root: Node = null
	var deadline := Time.get_ticks_msec() + 30000
	while Time.get_ticks_msec() < deadline:
		await get_tree().process_frame
		var candidate := EditorInterface.get_edited_scene_root()
		var fs := EditorInterface.get_resource_filesystem()
		if is_instance_valid(candidate) and candidate.scene_file_path == SCENE and not fs.is_scanning():
			scene_root = candidate
			break
	if not expect(scene_root != null, "blank root opened"):
		finish(mode)
		return
	var svc = ClassDB.instantiate("MathdotOwnedScene")
	var disk_before := FileAccess.get_sha256(SCENE)
	if mode == "disabled":
		var refused: Dictionary = svc.begin(id)
		expect(not refused.get("ok", false) and refused.get("reason", "") == "project_not_opted_in", "default disabled refusal")
		expect(scene_root.get_child_count() == 0 and FileAccess.get_sha256(SCENE) == disk_before, "disabled leaves source unchanged")
		finish(mode)
		return
	var wrong: Dictionary = svc.begin("0".repeat(32))
	expect(not wrong.get("ok", false), "wrong project id refused")
	var initial: Dictionary = svc.begin(id)
	while not initial.get("ok", false) and initial.get("reason", "") == "editor_busy_or_ineligible" and Time.get_ticks_msec() < deadline:
		await get_tree().process_frame
		initial = svc.begin(id)
	if not expect(initial.get("ok", false), "claimed explicit project: " + str(initial)):
		finish(mode)
		return
	var token: String = initial.token
	expect(initial.project_id == id and initial.phase == "blank" and initial.revision == 1 and initial.disk_sha256 == disk_before, "blank revision and disk pinned")
	var second = ClassDB.instantiate("MathdotOwnedScene")
	expect(not second.begin(id).get("ok", false), "second local owner refused")
	expect(svc.capture().get("token", "") == token, "capture does not rotate revision")
	if mode == "tamper":
		var foreign := Node2D.new()
		foreign.name = "Foreign"
		scene_root.add_child(foreign)
		foreign.owner = scene_root
		var stale: Dictionary = svc.capture()
		expect(not stale.get("ok", false) and stale.get("sealed", false), "external tree change sealed")
		expect(not svc.save(token).get("ok", false) and FileAccess.get_sha256(SCENE) == disk_before, "tamper cannot save")
		finish(mode)
		return
	if mode == "disk_tamper":
		_append_owned_scene()
		var rejected: Dictionary = svc.capture()
		expect(not injected_disk_sha.is_empty() and injected_disk_sha != disk_before, "fixture changed only disposable disk")
		expect(not rejected.get("ok", false) and rejected.get("sealed", false), "external disk change seals capture")
		expect(not svc.save(token).get("ok", false) and FileAccess.get_sha256(SCENE) == injected_disk_sha, "disk tamper refuses overwrite")
		finish(mode)
		return
	var mgr := EditorInterface.get_editor_undo_redo()
	var hist := mgr.get_history_undo_redo(mgr.get_object_history_id(scene_root))
	if not expect(hist != null, "native scene history"):
		finish(mode)
		return
	var count_before: int = hist.get_history_count()
	var version_before: int = hist.get_version()
	if mode == "history_tamper":
		mgr.create_action("Trusted fixture external action", UndoRedo.MERGE_DISABLE, scene_root)
		mgr.add_do_property(scene_root, &"process_mode", Node.PROCESS_MODE_DISABLED)
		mgr.add_undo_property(scene_root, &"process_mode", Node.PROCESS_MODE_INHERIT)
		mgr.commit_action()
		var rejected: Dictionary = svc.capture()
		expect(hist.get_version() == version_before + 1, "external action changed history")
		expect(not rejected.get("ok", false) and rejected.get("sealed", false), "external history change seals capture")
		expect(not svc.save(token).get("ok", false) and FileAccess.get_sha256(SCENE) == disk_before, "history tamper refuses save")
		finish(mode)
		return
	var entries: Array = [
		{"kind":"group", "name":"Prototype", "parent":-1},
		{"kind":"node2d", "name":"World2D", "parent":0, "position":Vector2(10,20)},
		{"kind":"rect2d", "name":"Wall", "parent":1, "position":Vector2(3,4), "size":Vector2(40,20), "color":Color(0.3,0.7,0.8,1)},
		{"kind":"node3d", "name":"World3D", "parent":0, "position":Vector3(1,2,3)},
		{"kind":"control", "name":"Menu", "parent":0, "position":Vector2(10,10), "size":Vector2(320,220)},
		{"kind":"label", "name":"Title", "parent":4, "position":Vector2(8,8), "size":Vector2(250,60), "text":"Coin Corridor"},
		{"kind":"color_rect", "name":"Badge", "parent":4, "position":Vector2(8,70), "size":Vector2(100,40), "color":Color(0.9,0.6,0.1,1)},
		{"kind":"button", "name":"Start", "parent":4, "position":Vector2(8,120), "size":Vector2(160,50), "text":"START"}
	]
	var invalid: Array = entries.duplicate(true)
	invalid[1]["extra"] = true
	expect(not svc.apply(token, invalid).get("ok", false), "unknown field refused")
	invalid = entries.duplicate(true)
	invalid[2]["position"] = Vector2(NAN, 0)
	expect(not svc.apply(token, invalid).get("ok", false), "nonfinite position refused")
	invalid = entries.duplicate(true)
	invalid[2]["parent"] = 4
	expect(not svc.apply(token, invalid).get("ok", false), "forward parent refused")
	invalid = entries.duplicate(true)
	invalid[3]["name"] = "World2D"
	expect(not svc.apply(token, invalid).get("ok", false), "duplicate sibling refused")
	invalid = entries.duplicate(true)
	invalid[2]["kind"] = "ArbitraryType"
	expect(not svc.apply(token, invalid).get("ok", false), "unknown type refused")
	expect(scene_root.get_child_count() == 0 and hist.get_history_count() == count_before and hist.get_version() == version_before and FileAccess.get_sha256(SCENE) == disk_before, "refusals leave blank bytes/history unchanged")
	expect(svc.capture().get("token", "") == token, "refusals preserve valid token")
	if mode in ["postcommit_disk", "postcommit_storage"]:
		scene_root.child_entered_tree.connect(_post_add.bind(mode), CONNECT_ONE_SHOT)
	var applied: Dictionary = svc.apply(token, entries)
	if mode == "postcommit_disk":
		expect(not applied.get("ok", false) and applied.get("sealed", false) and applied.get("commit_attempted", false), "postcommit external disk seals")
		expect(not applied.get("rolled_back", true), "external disk change prevents rollback")
		expect(not injected_disk_sha.is_empty() and injected_disk_sha != disk_before and FileAccess.get_sha256(SCENE) == injected_disk_sha, "preserve external disk write")
		expect(not svc.undo(token).get("ok", false) and not svc.save(token).get("ok", false), "postcommit disk sealed")
		finish(mode)
		return
	if mode == "postcommit_storage":
		expect(not applied.get("ok", false) and applied.get("sealed", false) and applied.get("commit_attempted", false), "postcommit untracked mutation refused")
		expect(applied.get("rolled_back", false) and scene_root.get_child_count() == 0 and hist.get_version() == version_before, "own exact action rolled back to blank")
		expect(FileAccess.get_sha256(SCENE) == disk_before, "rollback leaves disk unchanged")
		finish(mode)
		return
	if not expect(applied.get("ok", false), "compound committed: " + str(applied)):
		finish(mode)
		return
	var next_token: String = applied.token
	expect(applied.committed and not applied.saved and applied.entries == entries and applied.revision == 2 and next_token != token, "new revision and exact typed descriptors")
	expect(scene_root.get_child_count() == 1 and hist.get_history_count() == count_before + 1 and hist.get_version() == version_before + 1, "one native undo action")
	var group := scene_root.get_node_or_null("Prototype")
	expect(group != null and group.owner == scene_root, "compound ownership")
	var wall := scene_root.get_node_or_null("Prototype/World2D/Wall") as Polygon2D
	expect(wall != null and wall.owner == scene_root and wall.position == Vector2(3,4) and wall.polygon.size() == 4 and wall.color == Color(0.3,0.7,0.8,1), "native rectangle readback")
	var spatial := scene_root.get_node_or_null("Prototype/World3D") as Node3D
	expect(spatial != null and spatial.position == Vector3(1,2,3), "native 3D position")
	var text_node := scene_root.get_node_or_null("Prototype/Menu/Title") as Label
	expect(text_node != null and text_node.text == "Coin Corridor" and text_node.owner == scene_root, "native label readback")
	var btn := scene_root.get_node_or_null("Prototype/Menu/Start") as Button
	expect(btn != null and btn.text == "START", "native button visual only")
	await get_tree().process_frame
	await get_tree().process_frame
	var live: Dictionary = svc.capture()
	expect(live.get("ok", false) and live.get("token", "") == next_token, "post-layout native readback")
	expect(not svc.apply(token, entries).get("ok", false), "stale proposal refused")
	expect(FileAccess.get_sha256(SCENE) == disk_before, "apply did not save")
	if mode in ["tamper_rotation", "tamper_visibility", "tamper_layout", "tamper_root", "tamper_resource"]:
		var stable_version: int = hist.get_version()
		var stable_count: int = hist.get_history_count()
		match mode:
			"tamper_rotation": spatial.rotation = Vector3(0,0.25,0)
			"tamper_visibility": text_node.visible = false
			"tamper_layout": btn.mouse_filter = Control.MOUSE_FILTER_IGNORE
			"tamper_root": scene_root.process_mode = Node.PROCESS_MODE_DISABLED
			"tamper_resource": wall.material = CanvasItemMaterial.new()
		expect(hist.get_version() == stable_version and hist.get_history_count() == stable_count, "direct native setter did not make undo action")
		var found: Dictionary = svc.capture()
		expect(not found.get("ok", false) and found.get("sealed", false), "non-descriptor storage or resource change seals")
		expect(not svc.undo(next_token).get("ok", false) and not svc.save(next_token).get("ok", false) and not svc.discard(next_token).get("ok", false), "sealed session refuses undo/save/discard")
		var still_changed := false
		match mode:
			"tamper_rotation": still_changed = is_equal_approx(spatial.rotation.y, 0.25)
			"tamper_visibility": still_changed = not text_node.visible
			"tamper_layout": still_changed = btn.mouse_filter == Control.MOUSE_FILTER_IGNORE
			"tamper_root": still_changed = scene_root.process_mode == Node.PROCESS_MODE_DISABLED
			"tamper_resource": still_changed = wall.material != null
		expect(still_changed and scene_root.get_child_count() == 1 and FileAccess.get_sha256(SCENE) == disk_before, "foreign mutation preserved, no disk write")
		finish(mode)
		return
	if mode == "undo":
		var undone: Dictionary = svc.undo(next_token)
		if expect(undone.get("ok", false), "own native undo: " + str(undone)):
			expect(undone.phase == "undone" and undone.revision == 3 and scene_root.get_child_count() == 0, "undo restores blank root")
			expect(hist.get_version() == version_before and hist.get_history_count() == count_before + 1, "undo restores original version; normal redo retained")
			expect(FileAccess.get_sha256(SCENE) == disk_before, "undo disk untouched")
			expect(not svc.undo(next_token).get("ok", false), "stale undo refused")
			var discarded: Dictionary = svc.discard(undone.token)
			expect(discarded.get("ok", false) and discarded.get("discarded", false), "discard seals own session")
	else:
		var saved: Dictionary = svc.save(next_token)
		if expect(saved.get("ok", false), "terminal save and readback: " + str(saved)):
			expect(saved.saved and saved.terminal and saved.readback_nodes == entries.size() + 1 and saved.revision == 3, "saved native graph count")
			expect(saved.disk_sha256 == FileAccess.get_sha256(SCENE) and saved.disk_sha256 != disk_before, "verified changed disk digest")
			expect(not svc.capture().get("ok", false) and not svc.save(next_token).get("ok", false), "terminal saved session refuses further mutation")
	# Editor process must exit cleanly; host separately checks status/diagnostics.
	finish(mode)
