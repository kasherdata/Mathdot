@tool
extends RefCounted
## The three project settings, next to the engine's own in Rendering > Scaling 3D.

const UPSCALER := preload("upscaler.gd")


static func register() -> void:
	_add(UPSCALER.SETTING_MODE, 0, TYPE_INT, PROPERTY_HINT_ENUM, "Off,AMD FSR 4")
	_add(UPSCALER.SETTING_QUALITY, 1, TYPE_INT, PROPERTY_HINT_ENUM,
			"Native (100%),Quality (67%),Balanced (59%),Performance (50%),Ultra Performance (33%)")
	_add(UPSCALER.SETTING_SHARPNESS, 0.25, TYPE_FLOAT, PROPERTY_HINT_RANGE, "0,1,0.01")


static func _add(name: String, value: Variant, type: int, hint: int, text: String) -> void:
	if not ProjectSettings.has_setting(name):
		ProjectSettings.set_setting(name, value)
	ProjectSettings.set_initial_value(name, value)
	ProjectSettings.set_as_basic(name, true)
	ProjectSettings.add_property_info({"name": name, "type": type, "hint": hint, "hint_string": text})
