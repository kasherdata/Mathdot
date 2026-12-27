extends SceneTree

func _initialize() -> void:
	var key := "rendering/global_illumination/sdfgi/mathdot_correct_directions"
	if not ProjectSettings.has_setting(key) or ProjectSettings.get_setting(key) != false:
		push_error("Expected opt-in SDFGI correction project setting to be registered and default false")
		quit(1)
		return
	print("SDFGI correction project setting is registered and default false")
	quit(0)
