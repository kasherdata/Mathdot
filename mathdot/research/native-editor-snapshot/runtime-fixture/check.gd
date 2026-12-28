extends SceneTree

func _initialize() -> void:
	if not ClassDB.class_exists("MathdotEditorSnapshot"):
		print("NATIVE_EDITOR_SERVICE_IN_RUNTIME=absent")
		quit(0)
		return
	if not ClassDB.can_instantiate("MathdotEditorSnapshot"):
		print("NATIVE_EDITOR_SERVICE_IN_RUNTIME=not instantiable")
		quit(0)
		return
	# A tools build registers editor API classes even while running a game.
	# They must not expose an editor snapshot outside an actual editor session.
	var service = ClassDB.instantiate("MathdotEditorSnapshot")
	var capture: Dictionary = service.capture()
	var read: Dictionary = service.read()
	var refused: bool = not capture.get("ok", true) and capture.get("reason") == "not an editor session" and read.get("mode") == "unavailable"
	print("NATIVE_EDITOR_SERVICE_IN_RUNTIME=", "refused" if refused else "unexpectedly available")
	quit(0 if refused else 1)
