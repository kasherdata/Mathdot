@tool
extends EditorPlugin
# Drives MathdotOwnedScene in a throwaway project made by test.cjs.

const SCENE := "res://mathdot_owned_scene.tscn"
const MAX_ENTRIES := 64

var checks := 0
var failures: Array[String] = []


func _enter_tree() -> void:
	_test.call_deferred()


func expect(ok: bool, label: String) -> bool:
	checks += 1
	if not ok:
		failures.append(label)
		push_error("OWNED_3D_FAIL " + label)
	return ok


func finish(mode: String) -> void:
	print("MATHDOT_OWNED_3D_RESULT=" + JSON.stringify({"mode": mode, "checks": checks, "failures": failures}))
	get_tree().quit(0 if failures.is_empty() else 1)


func course() -> Array:
	return JSON.parse_string(FileAccess.get_file_as_string("res://course.json")).map(typed)


static func typed(row: Dictionary) -> Dictionary:
	var out := row.duplicate()
	out["parent"] = int(row["parent"])
	for key in ["position", "rotation", "size"]:
		if row.has(key):
			out[key] = Vector3(row[key][0], row[key][1], row[key][2])
	if row.has("color"):
		out["color"] = Color(row["color"][0], row["color"][1], row["color"][2], row["color"][3])
	return out


func index_of(entries: Array, wanted: String) -> int:
	for i in entries.size():
		if entries[i]["name"] == wanted:
			return i
	return -1


func refusals(svc: Object, token: String, entries: Array) -> void:
	# Each row: entry to change, key, new value.
	var bad := [
		["FloorMesh", "size", Vector3(0, 1, 1)],
		["FloorMesh", "size", Vector3(1, 101, 1)],
		["FloorMesh", "size", Vector3(NAN, 1, 1)],
		["FloorMesh", "shape", "prism"],
		["FloorMesh", "shape", &"box"],
		["FloorMesh", "color", Color(1, 1, 1, 0.5)],
		["FloorMesh", "color", Color(2, 1, 1, 1)],
		["FloorMesh", "rotation", Vector3(7, 0, 0)],
		["FloorMesh", "rotation", Vector3(0, INF, 0)],
		["FloorMesh", "position", Vector3(0, 101, 0)],
		["FloorMesh", "material", "res://other.tres"],
		["FloorShape", "shape", "plane"],
		["FloorShape", "parent", 0],
		["BallMesh", "size", Vector3(1, 2, 1)],
		["PlayerMesh", "size", Vector3(1, 0.5, 1)],
		["PlayerMesh", "size", Vector3(1, 2, 0.5)],
		["PillarMesh", "size", Vector3(1, 2, 0.5)],
		["PoolMesh", "size", Vector3(1, 1, 1)],
		["Sun", "color", Color(1, 1, 1, 0)],
		["Eye", "fov", 70.0],
	]
	for change in bad:
		var rows := entries.duplicate(true)
		rows[index_of(rows, change[0])][change[1]] = change[2]
		var reply: Dictionary = svc.apply(token, rows)
		expect(not reply.get("ok", false) and reply.get("reason") == "entry_schema" and not reply.get("sealed", true), "refused " + str(change))
	var lonely := [{"kind": "collision3d", "name": "Alone", "parent": -1, "position": Vector3(), "rotation": Vector3(), "shape": "box", "size": Vector3.ONE}]
	expect(not svc.apply(token, lonely).get("ok", false), "shape without a body refused")
	var many: Array = [{"kind": "group", "name": "Root", "parent": -1}]
	while many.size() < MAX_ENTRIES + 1:
		many.append({"kind": "node3d", "name": "N%d" % many.size(), "parent": 0, "position": Vector3()})
	expect(not svc.apply(token, many).get("ok", false), "65 entries refused")
	expect(svc.capture().get("token", "") == token, "refusals keep the token")


func _test() -> void:
	var mode: String = ProjectSettings.get_setting("mathdot/owned_authoring/test_mode")
	var id: String = ProjectSettings.get_setting("mathdot/owned_authoring/project_id")
	EditorInterface.open_scene_from_path(SCENE)
	var root: Node = null
	var svc: Object = ClassDB.instantiate("MathdotOwnedScene")
	var first: Dictionary = {}
	var deadline := Time.get_ticks_msec() + 40000
	while Time.get_ticks_msec() < deadline and not first.get("ok", false):
		await get_tree().process_frame
		root = EditorInterface.get_edited_scene_root()
		if is_instance_valid(root) and root.scene_file_path == SCENE:
			first = svc.begin(id)
	if not expect(first.get("ok", false), "claimed: " + str(first)):
		finish(mode)
		return
	var disk := FileAccess.get_sha256(SCENE)
	var entries := course()
	if mode == "full":
		# As many nodes as one transaction may hold.
		var extra := 0
		while entries.size() < MAX_ENTRIES:
			entries.append({"kind": "mesh3d", "name": "Extra%d" % extra, "parent": 0, "position": Vector3(extra * 0.1, 3, 0), "rotation": Vector3(0, extra * 0.1, 0), "shape": ["box", "sphere", "capsule", "cylinder"][extra % 4], "size": Vector3(0.3, 0.3, 0.3), "color": Color(0.1, 0.2, 0.3)})
			extra += 1
	if mode == "save":
		refusals(svc, first.token, entries)
	var history := EditorInterface.get_editor_undo_redo().get_history_undo_redo(EditorInterface.get_editor_undo_redo().get_object_history_id(root))
	var version := history.get_version()
	var applied: Dictionary = svc.apply(first.token, entries)
	if not expect(applied.get("ok", false), "applied: " + str(applied)):
		finish(mode)
		return
	expect(applied.entries == entries and applied.revision == 2, "exact descriptors")
	expect(history.get_version() == version + 1, "one undo step")
	for i in 3:
		await get_tree().process_frame
	expect(svc.capture().get("ok", false), "still intact after three frames")
	var floor_mesh: MeshInstance3D = root.get_node("Course/Floor/FloorMesh")
	var floor_shape: CollisionShape3D = root.get_node("Course/Floor/FloorShape")
	var ramp_shape: CollisionShape3D = root.get_node("Course/Ramp/RampShape")
	expect(floor_mesh.mesh.get_aabb().size.is_equal_approx((floor_shape.shape as BoxShape3D).size), "mesh and shape cover the same box")
	expect(floor_mesh.owner == root and floor_shape.owner == root, "owned by the scene")
	if mode.begins_with("tamper_"):
		match mode:
			"tamper_mesh_size": (floor_mesh.mesh as BoxMesh).size.x += 1
			"tamper_mesh_copy": floor_mesh.mesh = floor_mesh.mesh.duplicate(true)
			"tamper_color": (floor_mesh.mesh as BoxMesh).material.albedo_color = Color.RED
			"tamper_texture": (floor_mesh.mesh as BoxMesh).material.albedo_texture = PlaceholderTexture2D.new()
			"tamper_material_flag": (floor_mesh.mesh as BoxMesh).material.cull_mode = BaseMaterial3D.CULL_DISABLED
			"tamper_override": floor_mesh.material_override = StandardMaterial3D.new()
			"tamper_shape_shared": ramp_shape.shape = floor_shape.shape
			"tamper_shape_gone": floor_shape.shape = null
			"tamper_shape_margin": floor_shape.shape.margin = 0.5
			"tamper_layer": (floor_shape.get_parent() as StaticBody3D).collision_layer = 8
			_: expect(false, "unknown tamper")
		var found: Dictionary = svc.capture()
		expect(not found.get("ok", false) and found.get("sealed", false), "change noticed: " + str(found))
		expect(not svc.save(applied.token).get("ok", false) and not svc.undo(applied.token).get("ok", false), "no save or undo over a change from outside")
		expect(FileAccess.get_sha256(SCENE) == disk, "file untouched")
	elif mode == "undo":
		var node_id := floor_mesh.get_instance_id()
		var undone: Dictionary = svc.undo(applied.token)
		expect(undone.get("ok", false) and root.get_child_count() == 0, "undone: " + str(undone))
		expect(history.get_version() == version and FileAccess.get_sha256(SCENE) == disk, "history and file as before")
		expect(svc.discard(undone.token).get("ok", false), "discarded")
		history.clear_history()
		expect(not is_instance_id_valid(node_id), "clearing the history frees the nodes")
	else:
		var saved: Dictionary = svc.save(applied.token)
		if expect(saved.get("ok", false), "saved: " + str(saved)):
			expect(saved.readback_nodes == entries.size() + 1 and saved.disk_sha256 == FileAccess.get_sha256(SCENE) and saved.disk_sha256 != disk, "file read back")
	finish(mode)
