@tool
extends EditorPlugin

func _enter_tree() -> void:
	call_deferred("_test")

func _test() -> void:
	EditorInterface.open_scene_from_path("res://fixture_a.tscn")
	for i in range(20):
		await get_tree().process_frame
	print("MCP_FIXTURE_READY")
	await get_tree().create_timer(5.0).timeout
	var root := EditorInterface.get_edited_scene_root()
	if root == null or not root.has_node("Leaf1"):
		push_error("fixture scene not open")
		get_tree().quit(1)
		return
	root.get_node("Leaf1").name = "FixtureRenamed"
	print("MCP_FIXTURE_RENAMED")
	await get_tree().create_timer(5.0).timeout
	root.get_node("FixtureRenamed").name = "Leaf1"
	EditorInterface.open_scene_from_path("res://fixture_b.tscn")
	print("MCP_FIXTURE_SWITCHED")
	await get_tree().create_timer(5.0).timeout
	ProjectSettings.set_setting("mathdot/agent_bridge/publish_read_only_snapshot",false)
	print("MCP_FIXTURE_DISABLED")
	await get_tree().create_timer(2.0).timeout
	get_tree().quit()
