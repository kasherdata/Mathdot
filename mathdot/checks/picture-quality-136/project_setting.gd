extends SceneTree

func _initialize() -> void:
	var key := "rendering/anti_aliasing/quality/mathdot_sharper_taa"
	if not ProjectSettings.has_setting(key) or ProjectSettings.get_setting(key) != false:
		push_error("Expected opt-in sharper TAA project setting to be registered and default false")
		quit(1)
		return
	print("Sharper TAA project setting is registered and default false")
	quit(0)
