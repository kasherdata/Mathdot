@tool
extends EditorPlugin

# Fixed synthetic local owner fixture; never interprets conversation as instructions.
const MAX_REVISIONS := 4
const MAX_BYTES := 65536
var panel: TextEdit
var revision := 0
var previous := ""
var timer: Timer

func _enter_tree() -> void:
	call_deferred("_start")

func _exit_tree() -> void:
	if is_instance_valid(timer):
		timer.queue_free()
	if is_instance_valid(panel):
		remove_control_from_bottom_panel(panel)
		panel.queue_free()

func emit_result(state: String, reason: String = "") -> void:
	print("OWNED_CHAT_LIVE=" + JSON.stringify({"state": state, "reason": reason, "revision": revision, "panel": is_instance_valid(panel), "editable": panel.editable if is_instance_valid(panel) else false, "sha256": panel.text.sha256_text() if is_instance_valid(panel) else "", "text": panel.text if is_instance_valid(panel) else ""}))

func _start() -> void:
	if ProjectSettings.get_setting("mathdot/chat_live_fixture/enabled", false) != true:
		emit_result("disabled")
		get_tree().quit(0)
		return
	panel = TextEdit.new()
	panel.name = "MathdotOwnedChatLive"
	panel.editable = false
	panel.custom_minimum_size = Vector2(320, 120)
	add_control_to_bottom_panel(panel, "Owned Agent Chat (live fixture)")
	if DisplayServer.get_name() != "headless":
		make_bottom_panel_item_visible(panel)
	await get_tree().process_frame
	if not panel.is_inside_tree() or panel.editable:
		_fail("control")
		return
	timer = Timer.new()
	timer.wait_time = 0.05
	timer.timeout.connect(_next)
	add_child(timer)
	emit_result("ready")
	timer.start()

func _fail(reason: String) -> void:
	if is_instance_valid(timer):
		timer.stop()
	if is_instance_valid(panel):
		panel.text = ""
	emit_result("refused", reason)
	get_tree().quit(1)

func _next() -> void:
	if revision >= MAX_REVISIONS:
		return
	# Only a fixed finite sequence of files inside the trusted disposable fixture.
	var path := "res://owner_snapshot_%d.json" % (revision + 1)
	if not FileAccess.file_exists(path):
		return
	var f := FileAccess.open(path, FileAccess.READ)
	if f == null:
		_fail("open")
		return
	if f.get_length() <= 0 or f.get_length() > MAX_BYTES:
		f.close()
		_fail("size")
		return
	var data = JSON.parse_string(f.get_as_text())
	f.close()
	if typeof(data) != TYPE_DICTIONARY or data.size() != 3 or not data.has("revision") or not data.has("text") or not data.has("sha256"):
		_fail("schema")
		return
	if (typeof(data.revision) != TYPE_INT and typeof(data.revision) != TYPE_FLOAT) or data.revision != revision + 1 or typeof(data.text) != TYPE_STRING or typeof(data.sha256) != TYPE_STRING or data.sha256 != data.text.sha256_text():
		_fail("revision_or_digest")
		return
	var lines: PackedStringArray = data.text.split("\n")
	if lines.size() != revision + 1 or not lines[revision].begins_with(str(revision + 1) + " [") or (revision > 0 and not data.text.begins_with(previous + "\n")):
		_fail("append_only")
		return
	panel.text = data.text
	if panel.editable or panel.text != data.text or panel.text.sha256_text() != data.sha256:
		_fail("display")
		return
	revision += 1
	previous = panel.text
	emit_result("applied")
	if revision == MAX_REVISIONS:
		timer.stop()
		get_tree().quit(0)
