@tool
extends EditorPlugin
const FILES := ["res://ordinary.obj", "res://near_parallel.obj", "res://near_parallel_compressed.obj", "res://near_directions.obj", "res://near_directions_compressed.obj"]
var start_msec := 0
var stable_msec := -1
func _enter_tree() -> void:
	start_msec = Time.get_ticks_msec()
	set_process(true)
func _process(_delta: float) -> void:
	var now := Time.get_ticks_msec()
	if now - start_msec > 90000:
		push_error("OBJ_FIXTURE_IMPORT_TIMEOUT")
		set_process(false)
		get_tree().quit(2)
		return
	var fs := EditorInterface.get_resource_filesystem()
	if fs == null or fs.is_scanning():
		stable_msec = -1
		return
	for path in FILES:
		var config := ConfigFile.new()
		if config.load(path + ".import") != OK:
			stable_msec = -1
			return
		var remap: String = config.get_value("remap", "path", "")
		if remap.is_empty() or not FileAccess.file_exists(remap):
			stable_msec = -1
			return
	if stable_msec < 0:
		stable_msec = now
	if now - stable_msec >= 1500 and now - start_msec >= 3000:
		print("OBJ_FIXTURE_IMPORT_READY")
		set_process(false)
		get_tree().quit(0)
