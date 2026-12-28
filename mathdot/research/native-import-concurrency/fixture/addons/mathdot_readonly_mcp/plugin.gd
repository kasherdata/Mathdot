@tool
extends EditorPlugin

const ENABLE := "mathdot/agent_bridge/publish_read_only_snapshot"
const SNAP := "res://.godot/mathdot_mcp_snapshot.json"
const TEMP := "res://.godot/mathdot_mcp_snapshot.tmp"
const LOCK := "res://.godot/mathdot_mcp_snapshot.lock"
const IMPORT_STATUS := "res://.godot/mathdot_mcp_import_status.json"
const IMPORT_TMP := "res://.godot/mathdot_mcp_import_status.tmp"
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
var resource_filesystem: EditorFileSystem
var resource_revision := 0
var filesystem_events:=0
var import_started_events:=0
var import_finished_events:=0
var last_reported_count:=0
var import_valid:=true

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
	resource_filesystem=EditorInterface.get_resource_filesystem()
	if is_instance_valid(resource_filesystem):
		resource_filesystem.filesystem_changed.connect(_on_filesystem_changed)
		resource_filesystem.resources_reimporting.connect(_on_resources_reimporting)
		resource_filesystem.resources_reimported.connect(_on_resources_reimported)
	set_process(true)
	call_deferred("_publish")

func _bump_import_revision() -> bool:
	if resource_revision>=9007199254740991:
		import_valid=false
		return false
	resource_revision+=1
	return true

func _on_filesystem_changed() -> void:
	if _bump_import_revision():
		filesystem_events+=1
		_publish_import_status()

func _on_resources_reimporting(_paths: PackedStringArray) -> void:
	if _bump_import_revision():
		import_started_events+=1
		_publish_import_status()

func _on_resources_reimported(paths: PackedStringArray) -> void:
	if paths.size()>1000000:
		import_valid=false
		_publish_import_status()
		return
	if _bump_import_revision():
		import_finished_events+=1
		last_reported_count=paths.size()
		_publish_import_status()

func _exit_tree() -> void:
	_stop_publication()

func _stop_publication() -> void:
	set_process(false)
	if is_instance_valid(resource_filesystem):
		if resource_filesystem.filesystem_changed.is_connected(_on_filesystem_changed):
			resource_filesystem.filesystem_changed.disconnect(_on_filesystem_changed)
		if resource_filesystem.resources_reimporting.is_connected(_on_resources_reimporting):
			resource_filesystem.resources_reimporting.disconnect(_on_resources_reimporting)
		if resource_filesystem.resources_reimported.is_connected(_on_resources_reimported):
			resource_filesystem.resources_reimported.disconnect(_on_resources_reimported)
	resource_filesystem=null
	if owns_lock:
		DirAccess.remove_absolute(ProjectSettings.globalize_path(SNAP))
		DirAccess.remove_absolute(ProjectSettings.globalize_path(TEMP))
		DirAccess.remove_absolute(ProjectSettings.globalize_path(IMPORT_STATUS))
		DirAccess.remove_absolute(ProjectSettings.globalize_path(IMPORT_TMP))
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

func _import_status() -> Variant:
	if not import_valid or not is_instance_valid(resource_filesystem):
		return null
	return {"epoch":generation,"revision":resource_revision,"scanning":resource_filesystem.is_scanning(),"importing":resource_filesystem.is_importing(),"filesystem_events":filesystem_events,"import_started_events":import_started_events,"import_finished_events":import_finished_events,"last_reported_count":last_reported_count}

func _publish_import_status() -> void:
	if not owns_lock or not ProjectSettings.get_setting(ENABLE,false):
		return
	var data: Variant=_import_status()
	if data==null:
		DirAccess.remove_absolute(ProjectSettings.globalize_path(IMPORT_STATUS))
		return
	# A small separate event record, not scene recapture inside an importer signal.
	var payload:=JSON.stringify({"schema":1,"generation":generation,"published_ms":int(Time.get_unix_time_from_system()*1000.0),"imports":data})
	if payload.to_utf8_buffer().size()>4096:
		return
	var f:=FileAccess.open(IMPORT_TMP,FileAccess.WRITE)
	if f==null:
		return
	f.store_string(payload)
	f.flush()
	var err:=f.get_error()
	f.close()
	if err!=OK or DirAccess.rename_absolute(ProjectSettings.globalize_path(IMPORT_TMP),ProjectSettings.globalize_path(IMPORT_STATUS))!=OK:
		DirAccess.remove_absolute(ProjectSettings.globalize_path(IMPORT_TMP))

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
	var import_data: Variant=_import_status()
	_publish_import_status()
	seq += 1
	var payload := JSON.stringify({"schema":1,"enabled":true,"generation":generation,"seq":seq,
		"published_ms":int(Time.get_unix_time_from_system()*1000.0),"scene":scene_data,"scene_delta":last_delta,"runs":run_data,"imports":import_data,"import_event_publication":true})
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
