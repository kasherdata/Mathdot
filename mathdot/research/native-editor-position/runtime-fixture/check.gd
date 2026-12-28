extends SceneTree

func _initialize() -> void:
	if ClassDB.class_exists("MathdotEditorPosition") and ClassDB.can_instantiate("MathdotEditorPosition"):
		push_error("Unexpected runtime editor transaction availability")
		quit(1)
		return
	print("MATHDOT_POSITION_RUNTIME_REFUSAL=PASS")
	quit(0)
