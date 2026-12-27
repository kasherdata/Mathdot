extends SceneTree

func _initialize() -> void:
	var key := "rendering/lights_and_shadows/positional_shadow/correct_spot_softness"
	if not ProjectSettings.has_setting(key) or ProjectSettings.get_setting(key) != false:
		push_error("Expected opt-in spot softness project setting to be registered and default false")
		quit(1)
		return
	print("Correct spot softness project setting is registered and default false")
	quit(0)
