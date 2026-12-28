extends SceneTree

func _initialize() -> void:
	for name in ["MathdotEditorSnapshot", "MathdotEditorRunSnapshot"]:
		if ClassDB.class_exists(name) and ClassDB.can_instantiate(name):
			push_error("Unexpected runtime editor class " + name)
			quit(1)
			return
	print("NATIVE_EDITOR_SNAPSHOT_AND_RUN_OBSERVER_RUNTIME_REFUSAL=PASS")
	quit(0)
