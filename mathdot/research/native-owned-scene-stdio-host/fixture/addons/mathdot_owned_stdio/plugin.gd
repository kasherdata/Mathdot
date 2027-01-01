@tool
extends EditorPlugin

const Adapter = preload("res://addons/mathdot_owned_stdio/adapter.gd")
const SCENE := "res://mathdot_owned_scene.tscn"
const MAILBOX := "res://.mathdot_owned_mailbox"
const REQUEST := "res://.mathdot_owned_mailbox/request.json"
const STOP := "res://.mathdot_owned_mailbox/stop"
const MAX_BYTES := 65536
var host = null
var session_id := ""
var sequence := 0
var fixture_ready := false
var deadline_ms := 0
var directory: DirAccess

func _enter_tree() -> void:
	set_process(false)
	call_deferred("_start")

func _fail(label: String) -> void:
	fixture_ready = false
	set_process(false)
	push_error("OWNED_STDIO_FIXTURE " + label)
	get_tree().quit(1)

func _fixed_write(temporary: String, target: String, value: Dictionary) -> bool:
	# Names supplied only by two constant internal call sites, never request fields.
	if directory.file_exists(temporary) or directory.file_exists(target):
		return false
	var data := JSON.stringify(value)
	if data.to_utf8_buffer().size() > MAX_BYTES:
		return false
	var f := FileAccess.open(MAILBOX + "/" + temporary, FileAccess.WRITE)
	if f == null:
		return false
	f.store_string(data)
	f.flush()
	var error := f.get_error()
	f.close()
	if error != OK:
		return false
	return directory.rename(temporary, target) == OK

func _start() -> void:
	var flag: Variant = ProjectSettings.get_setting("mathdot/owned_authoring/stdio_enabled", false)
	if typeof(flag) != TYPE_BOOL or not flag or not Engine.is_editor_hint():
		_fail("not opted in")
		return
	session_id = ProjectSettings.get_setting("mathdot/owned_authoring/stdio_session_id", "")
	if session_id.length() != 32:
		_fail("bad launcher session")
		return
	directory = DirAccess.open(MAILBOX)
	if directory == null:
		_fail("fixed mailbox absent")
		return
	EditorInterface.open_scene_from_path(SCENE)
	var deadline := Time.get_ticks_msec() + 30000
	var root: Node = null
	while Time.get_ticks_msec() < deadline:
		await get_tree().process_frame
		var candidate := EditorInterface.get_edited_scene_root()
		var fs := EditorInterface.get_resource_filesystem()
		if is_instance_valid(candidate) and candidate.scene_file_path == SCENE and not fs.is_scanning():
			root = candidate
			break
	if root == null:
		_fail("fixed scene unavailable")
		return
	host = Adapter.new()
	var configured: Dictionary = host.configure(ProjectSettings.get_setting("mathdot/owned_authoring/host_owner_id", ""), ProjectSettings.get_setting("mathdot/owned_authoring/project_id", ""))
	if not configured.get("ok", false):
		_fail("host configuration refused")
		return
	if not _fixed_write("ready.tmp", "ready.json", {"session": session_id, "ready": true}):
		_fail("ready receipt unavailable")
		return
	fixture_ready = true
	deadline_ms = Time.get_ticks_msec() + 600000
	set_process(true)

func _process(_delta: float) -> void:
	if not fixture_ready:
		return
	if Time.get_ticks_msec() >= deadline_ms:
		_fail("fixture lifetime exceeded")
		return
	# Fixed launcher lifecycle sentinel; never exposed as an MCP operation.
	if FileAccess.file_exists(STOP):
		fixture_ready = false
		set_process(false)
		get_tree().quit(0)
		return
	if not FileAccess.file_exists(REQUEST):
		return
	if directory.file_exists("response.json") or directory.file_exists("response.tmp"):
		_fail("unconsumed response")
		return
	var f := FileAccess.open(REQUEST, FileAccess.READ)
	if f == null or f.get_length() == 0 or f.get_length() > MAX_BYTES:
		_fail("invalid request size")
		return
	var message: Variant = JSON.parse_string(f.get_as_text())
	f.close()
	if typeof(message) != TYPE_DICTIONARY or message.size() != 3 or message.get("session") != session_id or typeof(message.get("request")) != TYPE_DICTIONARY:
		_fail("invalid mailbox envelope")
		return
	var seq: Variant = message.get("sequence")
	if typeof(seq) not in [TYPE_INT, TYPE_FLOAT] or not is_finite(float(seq)) or float(seq) != float(sequence + 1) or sequence >= 64:
		_fail("invalid mailbox sequence")
		return
	sequence += 1
	var result: Dictionary = host.dispatch(message["request"])
	if result.has("token"):
		_fail("native token must not leave adapter")
		return
	# Delete consumed slot first; launcher waits on response file, not slot absence.
	if directory.remove("request.json") != OK or not _fixed_write("response.tmp", "response.json", {"session": session_id, "sequence": sequence, "result": result}):
		_fail("response receipt unavailable")
