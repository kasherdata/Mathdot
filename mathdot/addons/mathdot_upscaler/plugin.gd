@tool
extends EditorPlugin
## Adds the settings, the `Upscaler` node every game script can use, and AMD's license to exported games.

const SETTINGS := preload("settings.gd")

var _export := preload("export.gd").new()


func _enable_plugin() -> void:
	add_autoload_singleton("Upscaler", (get_script() as Script).resource_path.get_base_dir().path_join("upscaler.gd"))


func _disable_plugin() -> void:
	remove_autoload_singleton("Upscaler")


func _enter_tree() -> void:
	SETTINGS.register()
	add_export_plugin(_export)


func _exit_tree() -> void:
	remove_export_plugin(_export)
