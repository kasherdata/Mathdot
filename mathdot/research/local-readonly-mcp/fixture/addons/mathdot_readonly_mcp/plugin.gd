@tool
extends EditorPlugin

const ENABLE := "mathdot/agent_bridge/publish_read_only_snapshot"
const SNAP := "res://.godot/mathdot_mcp_snapshot.json"
const TEMP := "res://.godot/mathdot_mcp_snapshot.tmp"
const LOCK := "res://.godot/mathdot_mcp_snapshot.lock"
const LIMIT := 2 * 1024 * 1024

var scene_service
var run_service
var owns_lock := false
var generation := ""
var seq := 0
var elapsed := 0.0
var prior_epoch := ""
var prior_revision := -1
var last_delta: Variant = null

func _enter_tree() -> void:
	set_process(false)
	if not ProjectSettings.get_setting(ENABLE, false):
		return
	if not ClassDB.class_exists("MathdotEditorSnapshot") or not ClassDB.class_exists("MathdotEditorRunSnapshot"):
		push_warning("Mathdot native snapshot classes are unavailable.")
		return
	if not ClassDB.can_instantiate("MathdotEditorSnapshot") or not ClassDB.can_instantiate("MathdotEditorRunSnapshot"):
		return
	# A second editor or stale crash lock fails closed. Never steal a lock.
	if DirAccess.make_dir_absolute(ProjectSettings.globalize_path(LOCK)) != OK:
		push_warning("Mathdot snapshot publisher lock unavailable. Use one authorized editor.")
		return
	owns_lock = true
	var nonce := Crypto.new().generate_random_bytes(16)
	if nonce.size() != 16:
		_stop_publication()
		return
	generation = nonce.hex_encode()
	scene_service = ClassDB.instantiate("MathdotEditorSnapshot")
	run_service = ClassDB.instantiate("MathdotEditorRunSnapshot")
	if not is_instance_valid(scene_service) or not is_instance_valid(run_service):
		_stop_publication()
		return
	set_process(true)
	call_deferred("_publish")

func _exit_tree() -> void:
	_stop_publication()

func _stop_publication() -> void:
	set_process(false)
	if owns_lock:
		DirAccess.remove_absolute(ProjectSettings.globalize_path(SNAP))
		DirAccess.remove_absolute(ProjectSettings.globalize_path(TEMP))
		DirAccess.remove_absolute(ProjectSettings.globalize_path(LOCK))
		owns_lock = false
	scene_service = null
	run_service = null

func _process(delta: float) -> void:
	if not ProjectSettings.get_setting(ENABLE, false):
		_stop_publication()
		return
	elapsed += delta
	if elapsed >= .5:
		elapsed = 0.0
		_publish()

func _publish() -> void:
	if not owns_lock or not ProjectSettings.get_setting(ENABLE, false):
		_stop_publication()
		return
	if seq >= 9007199254740991:
		_stop_publication()
		return
	var scene_data: Variant = null
	var run_data: Variant = null
	var captured: Dictionary = scene_service.capture()
	if captured.get("ok",false):
		var current: Dictionary = scene_service.read()
		if current.get("mode","") == "full":
			scene_data = current
			if current.epoch != prior_epoch:
				last_delta = null
			elif current.revision != prior_revision:
				var possible: Dictionary = scene_service.read(prior_epoch,prior_revision)
				last_delta = possible if possible.get("mode","") == "delta" else null
			prior_epoch = current.epoch
			prior_revision = current.revision
	else:
		prior_epoch = ""
		prior_revision = -1
		last_delta = null
	if scene_data == null:
		last_delta = null
	var observed: Dictionary = run_service.capture()
	if observed.get("ok",false):
		run_data = observed
	seq += 1
	var payload := JSON.stringify({"schema":1,"enabled":true,"generation":generation,"seq":seq,
		"published_ms":int(Time.get_unix_time_from_system()*1000.0),"scene":scene_data,"scene_delta":last_delta,"runs":run_data})
	if payload.to_utf8_buffer().size() > LIMIT:
		# Fail closed; don't leave a current-looking previous snapshot.
		DirAccess.remove_absolute(ProjectSettings.globalize_path(SNAP))
		return
	var file := FileAccess.open(TEMP,FileAccess.WRITE)
	if file == null:
		return
	file.store_string(payload)
	file.flush()
	var write_error := file.get_error()
	file.close()
	if write_error != OK:
		DirAccess.remove_absolute(ProjectSettings.globalize_path(TEMP))
		return
	# Same directory atomic rename where platform supports replacement;
	# if replacement is unavailable or races a reader, old heartbeat expires.
	if DirAccess.rename_absolute(ProjectSettings.globalize_path(TEMP),ProjectSettings.globalize_path(SNAP)) != OK:
		DirAccess.remove_absolute(ProjectSettings.globalize_path(TEMP))
