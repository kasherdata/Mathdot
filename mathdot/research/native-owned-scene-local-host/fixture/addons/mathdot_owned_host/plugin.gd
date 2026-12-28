@tool
extends EditorPlugin

const Adapter = preload("res://addons/mathdot_owned_host/adapter.gd")
const SCENE := "res://mathdot_owned_scene.tscn"
var checks := 0
var failures: Array[String] = []
var owner_id := ""
var project_id := ""
var host = null

func _enter_tree() -> void:
	call_deferred("_test")

func expect(ok: bool, label: String) -> bool:
	checks += 1
	if not ok:
		failures.append(label)
		push_error("OWNED_HOST_FAIL " + label)
	return ok

func finish(mode: String) -> void:
	print("MATHDOT_OWNED_HOST_RESULT=" + JSON.stringify({"mode": mode, "checks": checks, "failures": failures}))
	get_tree().quit(0 if failures.is_empty() else 1)

func request(op: String, revision: int = 0, entries: Array = []) -> Dictionary:
	var d := {"owner_id": owner_id, "project_id": project_id, "operation": op}
	if op != "status":
		d["expected_revision"] = revision
	if op == "apply":
		d["entries"] = entries
	return d

func good(result: Dictionary, phase: String, revision: int) -> bool:
	return result.get("ok", false) and result.get("phase", "") == phase and result.get("revision", -1) == revision and not result.has("token") and not result.has("owner_id")

func denied(d: Dictionary, reason: String) -> bool:
	return not d.get("ok", false) and d.get("reason", "") == reason and not d.has("token")

# JSON numbers do not carry Godot's Variant INT/FLOAT distinction. Require
# exact field set/order and exact numeric values; no numeric tolerance.
func _same_entries(expected: Array, actual: Variant) -> bool:
	if typeof(actual) != TYPE_ARRAY or actual.size() != expected.size():
		return false
	for i in expected.size():
		var a: Dictionary = expected[i]
		var b = actual[i]
		if typeof(b) != TYPE_DICTIONARY or a.size() != b.size():
			return false
		for k in a:
			if not b.has(k):
				return false
			if k in ["position", "size", "color"]:
				if typeof(b[k]) != TYPE_ARRAY or a[k].size() != b[k].size():
					return false
				for j in a[k].size():
					var value: Variant = b[k][j]
					if typeof(value) not in [TYPE_INT, TYPE_FLOAT] or not is_finite(float(value)) or float(value) != float(a[k][j]):
						return false
			elif k == "parent":
				var value: Variant = b[k]
				if typeof(value) not in [TYPE_INT, TYPE_FLOAT] or not is_finite(float(value)) or float(value) != float(a[k]):
					return false
			elif typeof(b[k]) != TYPE_STRING or b[k] != a[k]:
				return false
	return true

func _test() -> void:
	var mode: String = ProjectSettings.get_setting("mathdot/owned_authoring/test_mode")
	owner_id = ProjectSettings.get_setting("mathdot/owned_authoring/host_owner_id")
	project_id = ProjectSettings.get_setting("mathdot/owned_authoring/project_id")
	if not expect(ClassDB.class_exists("MathdotOwnedScene"), "native editor class exists"):
		finish(mode)
		return
	EditorInterface.open_scene_from_path(SCENE)
	var root: Node = null
	var deadline := Time.get_ticks_msec() + 30000
	while Time.get_ticks_msec() < deadline:
		await get_tree().process_frame
		var candidate := EditorInterface.get_edited_scene_root()
		var fs := EditorInterface.get_resource_filesystem()
		if is_instance_valid(candidate) and candidate.scene_file_path == SCENE and not fs.is_scanning():
			root = candidate
			break
	if not expect(root != null, "blank root opened"):
		finish(mode)
		return
	var before := FileAccess.get_sha256(SCENE)
	host = Adapter.new()
	expect(denied(host.dispatch(request("status")), "host_not_configured"), "no operation before trusted setup")
	if mode == "disabled":
		expect(denied(host.configure(owner_id, project_id), "host_not_opted_in"), "host opt-in disabled even when native is enabled")
		expect(root.get_child_count() == 0 and FileAccess.get_sha256(SCENE) == before, "disabled unchanged")
		finish(mode)
		return
	expect(denied(host.configure("0".repeat(32), project_id), "host_not_opted_in"), "wrong trusted identity refused")
	if not expect(good(host.configure(owner_id, project_id), "new", 0), "trusted configure"):
		finish(mode)
		return
	expect(denied(host.configure(owner_id, project_id), "configuration_refused"), "cannot reconfigure")
	var wrong := request("status")
	wrong["owner_id"] = "f".repeat(32)
	expect(denied(host.dispatch(wrong), "ownership_refused"), "wrong request owner refused")
	wrong = request("status")
	wrong["project_id"] = "f".repeat(32)
	expect(denied(host.dispatch(wrong), "ownership_refused"), "wrong request project refused")
	expect(good(host.dispatch(request("status")), "new", 0), "status before native begin")
	var worker := Thread.new()
	if expect(worker.start(host.dispatch.bind(request("status"))) == OK, "worker launched"):
		var worker_result: Variant = worker.wait_to_finish()
		expect(typeof(worker_result) == TYPE_DICTIONARY and denied(worker_result, "main_thread_required"), "worker request refused before state access")
	expect(denied(host.dispatch(request("begin", 1)), "stale_revision"), "wrong initial revision")
	wrong = request("begin")
	wrong["path"] = "res://other.tscn"
	expect(denied(host.dispatch(wrong), "request_schema"), "arbitrary path refused")
	var first: Dictionary = host.dispatch(request("begin"))
	while not first.get("ok", false) and first.get("reason", "") == "editor_busy_or_ineligible" and Time.get_ticks_msec() < deadline:
		await get_tree().process_frame
		first = host.dispatch(request("begin"))
	if not expect(good(first, "blank", 1) and first.get("native_revision") == 1 and first.get("live_verified"), "native claim and revision"):
		finish(mode)
		return
	var second = Adapter.new()
	expect(good(second.configure(owner_id, project_id), "new", 0), "second local wrapper constructed")
	expect(not second.dispatch(request("begin")).get("ok", false), "native exclusive claim refuses second host")
	expect(good(host.dispatch(request("capture", 1)), "blank", 1), "capture no rotation")
	expect(good(host.dispatch(request("status")), "blank", 1), "live status no rotation")
	var mgr := EditorInterface.get_editor_undo_redo()
	var hist := mgr.get_history_undo_redo(mgr.get_object_history_id(root))
	if not expect(hist != null, "native scene history"):
		finish(mode)
		return
	var count: int = hist.get_history_count()
	var version: int = hist.get_version()
	if mode == "tamper":
		var foreign := Node2D.new()
		foreign.name = "Foreign"
		root.add_child(foreign)
		foreign.owner = root
		var refusal: Dictionary = host.dispatch(request("status"))
		expect(not refusal.get("ok", false) and refusal.get("phase") == "sealed", "tamper status seals")
		expect(good(host.dispatch(request("status")), "sealed", 2), "terminal status after tamper")
		expect(denied(host.dispatch(request("save", 2)), "wrong_phase"), "tamper cannot save")
		expect(FileAccess.get_sha256(SCENE) == before, "tamper never persisted")
		finish(mode)
		return
	var entries: Array = [
		{"kind":"group","name":"Prototype","parent":-1},
		{"kind":"node2d","name":"World2D","parent":0,"position":[10,20]},
		{"kind":"rect2d","name":"Wall","parent":1,"position":[3,4],"size":[40,20],"color":[0.25,0.5,0.75,1]},
		{"kind":"node3d","name":"World3D","parent":0,"position":[1,2,3]},
		{"kind":"control","name":"Menu","parent":0,"position":[10,10],"size":[320,220]},
		{"kind":"label","name":"Title","parent":4,"position":[8,8],"size":[250,60],"text":"Coin Corridor"},
		{"kind":"color_rect","name":"Badge","parent":4,"position":[8,70],"size":[100,40],"color":[0.5,0.25,0.75,1]},
		{"kind":"button","name":"Start","parent":4,"position":[8,120],"size":[160,50],"text":"START"}
	]
	var malformed: Array = entries.duplicate(true)
	malformed[2]["position"] = [NAN, 0]
	expect(denied(host.dispatch(request("apply", 1, malformed)), "entry_schema"), "nonfinite refused")
	malformed = entries.duplicate(true)
	malformed[2]["position"] = [0, 0, 0]
	expect(denied(host.dispatch(request("apply", 1, malformed)), "entry_schema"), "bad vector refused")
	malformed = entries.duplicate(true)
	malformed[2]["kind"] = "Object"
	expect(denied(host.dispatch(request("apply", 1, malformed)), "entry_schema"), "arbitrary type refused")
	malformed = entries.duplicate(true)
	malformed[2]["resource_path"] = "res://other.tres"
	expect(denied(host.dispatch(request("apply", 1, malformed)), "entry_schema"), "resource field refused")
	malformed = entries.duplicate(true)
	malformed[2]["parent"] = 1.5
	expect(denied(host.dispatch(request("apply", 1, malformed)), "entry_schema"), "fractional parent refused")
	malformed = entries.duplicate(true)
	malformed[2]["parent"] = 4
	expect(denied(host.dispatch(request("apply", 1, malformed)), "entry_schema"), "forward parent refused")
	malformed = entries.duplicate(true)
	malformed[2]["position"] = [10000, 0]
	expect(denied(host.dispatch(request("apply", 1, malformed)), "entry_schema"), "coordinate limit")
	malformed = entries.duplicate(true)
	malformed[5]["text"] = "line\nbreak"
	expect(denied(host.dispatch(request("apply", 1, malformed)), "entry_schema"), "control character refused")
	malformed = entries.duplicate(true)
	malformed[3]["name"] = "World2D"
	expect(not host.dispatch(request("apply", 1, malformed)).get("ok", false), "native sibling conflict refused")
	expect(denied(host.dispatch(request("apply", 0, entries)), "stale_revision"), "stale apply refused")
	expect(denied(host.dispatch(request("evaluate", 1)), "operation_refused"), "unknown operation refused")
	expect(root.get_child_count() == 0 and hist.get_history_count() == count and hist.get_version() == version and FileAccess.get_sha256(SCENE) == before, "refusal did not mutate")
	# Round trip through JSON, whose numeric values may be decoded as floats.
	var wire = JSON.parse_string(JSON.stringify(request("apply", 1, entries)))
	var applied: Dictionary = host.dispatch(wire)
	if not expect(good(applied, "applied", 2) and applied.get("native_revision") == 2, "one native compound accepted"):
		finish(mode)
		return
	expect(_same_entries(entries, applied.get("entries")), "exact JSON-safe full typed descriptor readback")
	expect(root.get_child_count() == 1 and hist.get_history_count() == count + 1 and hist.get_version() == version + 1, "exactly one editor undo action")
	var label := root.get_node_or_null("Prototype/Menu/Title") as Label
	expect(label != null and label.text == "Coin Corridor" and label.owner == root, "native node readback")
	expect(FileAccess.get_sha256(SCENE) == before, "apply never writes disk")
	expect(denied(host.dispatch(request("save", 1)), "stale_revision"), "old revision cannot save")
	await get_tree().process_frame
	await get_tree().process_frame
	var live: Dictionary = host.dispatch(request("capture", 2))
	expect(good(live, "applied", 2) and _same_entries(entries, live.get("entries")) and live.get("live_verified"), "post-layout native capture")
	if mode == "undo":
		var undone: Dictionary = host.dispatch(request("undo", 2))
		expect(good(undone, "undone", 3) and root.get_child_count() == 0, "native undo blank")
		expect(denied(host.dispatch(request("undo", 2)), "stale_revision"), "stale undo refused")
		var discarded: Dictionary = host.dispatch(request("discard", 3))
		expect(good(discarded, "sealed", 4) and discarded.get("discarded"), "discard terminal revision increments")
		expect(good(host.dispatch(request("status")), "sealed", 4), "terminal status")
		expect(FileAccess.get_sha256(SCENE) == before, "undo/discard never writes")
	elif mode == "discard":
		var discarded: Dictionary = host.dispatch(request("discard", 2))
		expect(good(discarded, "sealed", 3) and discarded.get("discarded") and root.get_child_count() == 0, "discard applied native undo")
		expect(FileAccess.get_sha256(SCENE) == before, "discard never writes")
	else:
		var saved: Dictionary = host.dispatch(request("save", 2))
		expect(good(saved, "saved", 3) and saved.get("saved") and saved.get("readback_nodes") == entries.size() + 1, "save fixed owned scene and native readback")
		expect(saved.get("disk_sha256") == FileAccess.get_sha256(SCENE) and FileAccess.get_sha256(SCENE) != before, "saved digest verified")
		expect(good(host.dispatch(request("status")), "saved", 3), "saved receipt status")
		expect(not host.dispatch(request("status")).get("live_verified"), "terminal receipt is not live capture")
		expect(denied(host.dispatch(request("save", 3)), "wrong_phase"), "terminal save refused")
	finish(mode)
