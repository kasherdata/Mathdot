@tool
extends EditorExportPlugin
## The engine puts the plugin and AMD's two files beside an exported game by itself. AMD asks that its license
## goes wherever those files go.


var _wanted := false


func _get_name() -> String:
	return "MathdotUpscaler"


func _export_begin(features: PackedStringArray, _is_debug: bool, _path: String, _flags: int) -> void:
	_wanted = features.has("windows") and features.has("x86_64")
	if not _wanted:
		return
	var here := (get_script() as Script).resource_path.get_base_dir()
	add_shared_object(here.path_join("AMD_FSR_LICENSE.md"), PackedStringArray(), "")
	for file: String in ["mathdot_upscaler.dll", "amd_fidelityfx_loader_dx12.dll", "amd_fidelityfx_upscaler_dx12.dll"]:
		if not FileAccess.file_exists(here.path_join("bin").path_join(file)):
			push_warning("Upscaler: %s is missing in the add-on's bin folder, so this game can't use FSR 4." % file)


func _export_file(path: String, _type: String, _features: PackedStringArray) -> void:
	if path.ends_with("/upscaler.gdextension"):
		_wanted = false # found


func _export_end() -> void:
	if _wanted:
		push_error("Upscaler: this export leaves the add-on out, so the game can't use FSR 4 and falls back to FSR 2.2. "
				+ "In the export preset's Resources tab, choose \"Export all resources\", and don't exclude addons/mathdot_upscaler.")
