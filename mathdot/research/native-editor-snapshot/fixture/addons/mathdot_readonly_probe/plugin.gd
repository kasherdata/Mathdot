@tool
extends EditorPlugin

var service
var checks := 0
var failed := 0
var switches := 0

func _enter_tree() -> void:
	scene_changed.connect(_on_scene_changed)
	call_deferred("_test")

func _on_scene_changed(_root: Node) -> void:
	switches += 1

func expect(condition: bool, label: String) -> void:
	checks += 1
	if not condition:
		failed += 1
		push_error(label)

func open_fixture(path: String) -> Node:
	EditorInterface.open_scene_from_path(path)
	for i in range(120):
		await get_tree().process_frame
		var root := EditorInterface.get_edited_scene_root()
		if is_instance_valid(root) and root.scene_file_path == path:
			return root
	return null

func capture() -> Dictionary:
	return service.capture()

func record_map(records: Array) -> Dictionary:
	var result := {}
	for record in records:
		result[record.id] = record
	return result

func expected(root: Node) -> Dictionary:
	var records := {}
	var pending: Array[Node] = [root]
	while not pending.is_empty():
		var node: Node = pending.pop_back()
		var id := str(node.get_instance_id())
		records[id] = {
			"id": id,
			"parent": "" if node == root else str(node.get_parent().get_instance_id()),
			"order": 0 if node == root else node.get_index(),
			"name": str(node.name),
			"class": node.get_class()
		}
		for child in node.get_children(false):
			pending.push_back(child)
	return records

func _test() -> void:
	if not ClassDB.class_exists("MathdotEditorSnapshot"):
		push_error("native class absent")
		get_tree().quit(1)
		return
	service = ClassDB.instantiate("MathdotEditorSnapshot")
	var root := await open_fixture("res://fixture_a.tscn")
	if not is_instance_valid(root):
		push_error("could not open scene A")
		get_tree().quit(1)
		return
	expect(service.read().mode == "unavailable", "not captured")
	expect(capture().ok, "capture actual editor scene")
	var first: Dictionary = service.read()
	expect(first.mode == "full" and first.nodes.size() == 26, "exact editor scene node count")
	expect(record_map(first.nodes) == expected(root), "independent tree comparison")
	expect(capture().revision == first.revision, "unchanged capture stable revision")
	expect(service.read(first.epoch, first.revision).mode == "unchanged", "same revision no payload")
	expect(service.read() == first, "independent client receives same revision")
	var another = ClassDB.instantiate("MathdotEditorSnapshot")
	expect(another.capture().ok and another.read().epoch != first.epoch, "independent instance nonce")
	var copy: Dictionary = service.read()
	copy.nodes[0].name = "external caller corruption"
	expect(service.read() == first, "returned records cannot mutate service state")
	var child := root.get_node("Leaf1")
	var id := str(child.get_instance_id())
	child.name = "RenamedByFixture"
	expect(capture().revision == first.revision + 1, "live edit revision")
	var delta: Dictionary = service.read(first.epoch, first.revision)
	expect(delta.mode == "delta" and delta.upserts.size() == 1, "rename delta")
	if delta.mode == "delta":
		expect(delta.upserts[0].id == id and delta.upserts[0].name == "RenamedByFixture", "same identity")
		var original: Dictionary = service.read(first.epoch, first.revision)
		delta.upserts[0].name = "caller corruption"
		expect(service.read(first.epoch, first.revision) == original, "delta isolated from caller")
	var before_move: Dictionary = service.read()
	root.move_child(child, 3)
	expect(capture().revision == before_move.revision + 1, "sibling reorder revision")
	expect(record_map(service.read().nodes) == expected(root), "reordered record comparison")
	expect(service.read(first.epoch, first.revision).mode == "full", "old revision full resync")
	root.move_child(child, 1)
	child.name = "Leaf1"
	expect(capture().ok, "restore original order and name")
	var baseline: Dictionary = service.read()
	var extra := Node.new()
	extra.name = "TransientFixture"
	root.add_child(extra)
	expect(capture().ok, "insert")
	var added: Dictionary = service.read(baseline.epoch, baseline.revision)
	expect(added.mode == "delta" and added.upserts.size() == 1 and added.removed.is_empty(), "insert delta")
	var inserted: Dictionary = service.read()
	var removed_id := str(extra.get_instance_id())
	root.remove_child(extra)
	extra.free()
	expect(capture().ok, "delete")
	var removal: Dictionary = service.read(inserted.epoch, inserted.revision)
	expect(removal.mode == "delta" and removal.removed == [removed_id] and removal.upserts.is_empty(), "delete delta")
	expect(record_map(service.read().nodes) == expected(root), "after removal comparison")
	var too_deep := Node.new()
	root.add_child(too_deep)
	var cursor := too_deep
	for i in range(128):
		var branch := Node.new()
		cursor.add_child(branch)
		cursor = branch
	var previous: Dictionary = service.read()
	expect(not capture().ok and service.read().mode == "unavailable", "depth cap fail closed")
	root.remove_child(too_deep)
	too_deep.free()
	expect(capture().ok and service.read().epoch != previous.epoch, "recover with new epoch")
	var oversized := Node.new()
	root.add_child(oversized)
	for i in range(4096):
		var branch := Node.new()
		oversized.add_child(branch)
	expect(not capture().ok and service.read().mode == "unavailable", "node cap fail closed")
	root.remove_child(oversized)
	oversized.free()
	expect(capture().ok and record_map(service.read().nodes) == expected(root), "recover after cap")
	var long_name := Node.new()
	long_name.name = "a".repeat(257)
	root.add_child(long_name)
	expect(not capture().ok and service.read().mode == "unavailable", "field byte cap fail closed")
	root.remove_child(long_name)
	long_name.free()
	expect(capture().ok, "recover after name cap")
	var large_response := Node.new()
	root.add_child(large_response)
	for i in range(3400):
		var leaf := Node.new()
		leaf.name = "b".repeat(248) + str(i)
		large_response.add_child(leaf)
	var limited: Dictionary = capture()
	expect(not limited.ok and limited.reason == "response byte limit" and service.read().mode == "unavailable", "response cap fail closed")
	root.remove_child(large_response)
	large_response.free()
	expect(capture().ok and record_map(service.read().nodes) == expected(root), "recover after response cap")
	var prior: Dictionary = service.read()
	var prev_switches := switches
	var b := await open_fixture("res://fixture_b.tscn")
	expect(is_instance_valid(b), "scene B opened")
	expect(switches > prev_switches and service.read().mode == "unavailable", "scene switch invalidates cache")
	expect(capture().ok and service.read(prior.epoch, prior.revision).mode == "full", "other scene full resync")
	expect(record_map(service.read().nodes) == expected(b), "scene B comparison")
	var b_epoch: String = service.read().epoch
	var a_again := await open_fixture("res://fixture_a.tscn")
	expect(is_instance_valid(a_again) and capture().ok and service.read().epoch != b_epoch, "return scene new epoch")
	expect(a_again.get_node("Leaf1").name == "Leaf1" and a_again.get_node("Leaf1").get_index() == 1, "fixture restored")
	another = null
	service = null
	print("NATIVE_EDITOR_SNAPSHOT_CHECKS=", checks, " FAILED=", failed, " SCENE_SWITCHES=", switches)
	get_tree().quit(0 if failed == 0 else 1)
