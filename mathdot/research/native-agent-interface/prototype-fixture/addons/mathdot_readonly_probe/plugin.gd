@tool
extends EditorPlugin

const Service = preload("res://scene_snapshot.gd")
var service = Service.new()
var checks = 0
var failed = 0
var switches = 0

func _enter_tree() -> void:
	scene_changed.connect(_on_scene_changed)
	call_deferred("_test")

func _exit_tree() -> void:
	if scene_changed.is_connected(_on_scene_changed):
		scene_changed.disconnect(_on_scene_changed)
	service.invalidate()

func _on_scene_changed(_root: Node) -> void:
	switches += 1
	service.invalidate()

func expect(condition: bool, label: String) -> void:
	checks += 1
	if not condition:
		failed += 1
		push_error(label)

func open_fixture(path: String) -> Node:
	EditorInterface.open_scene_from_path(path)
	for i in range(120):
		await get_tree().process_frame
		var root = EditorInterface.get_edited_scene_root()
		if is_instance_valid(root) and root.scene_file_path == path:
			return root
	return null

func capture() -> Dictionary:
	return service.capture(EditorInterface.get_edited_scene_root())

func _test() -> void:
	var root = await open_fixture("res://fixture_a.tscn")
	if not is_instance_valid(root):
		push_error("could not open scene A")
		get_tree().quit(1)
		return
	expect(capture().ok, "capture actual edited root")
	var first = service.read()
	expect(first.mode == "full" and first.nodes.size() == 26, "exact editor scene node count")
	expect(service.read(first.epoch, first.revision).mode == "unchanged", "independent client polling")
	var second_client = service.read()
	expect(second_client == first, "two clients see same revision")
	var old_path = root.scene_file_path
	var child = root.get_node("Leaf1")
	var old_id = str(child.get_instance_id())
	child.name = "RenamedByFixture"
	expect(capture().revision == first.revision+1, "actual live edit revision")
	var delta = service.read(first.epoch, first.revision)
	expect(delta.mode == "delta" and delta.upserts.size() == 1, "actual editor rename delta")
	if delta.mode == "delta":
		expect(delta.upserts[0].id == old_id and delta.upserts[0].name == "RenamedByFixture", "identity preserved")
	expect(root.scene_file_path == old_path, "service did not save or change scene path")
	child.name = "Leaf1"
	capture()
	var prior = service.read()
	var prev_switches = switches
	var b = await open_fixture("res://fixture_b.tscn")
	expect(is_instance_valid(b), "scene B opened")
	expect(switches > prev_switches and service.read().mode == "unavailable", "scene change invalidates cache")
	expect(capture().ok and service.read(prior.epoch, prior.revision).mode == "full", "other scene full resync")
	var b_epoch = service.epoch()
	var a_again = await open_fixture("res://fixture_a.tscn")
	expect(is_instance_valid(a_again) and capture().ok and service.epoch() != b_epoch, "return scene epoch resync")
	expect(EditorInterface.get_edited_scene_root().get_node("Leaf1").name == "Leaf1", "fixture rename restored")
	print("EDITOR_SNAPSHOT_CHECKS=", checks, " FAILED=", failed, " SCENE_SWITCHES=", switches)
	get_tree().quit(0 if failed == 0 else 1)
