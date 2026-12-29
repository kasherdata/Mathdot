extends Node

func _ready() -> void:
	var ok := not OS.has_feature("editor") and not ClassDB.class_exists("MathdotSkinWeightBalance") and ClassDB.class_exists("ArrayMesh") and ClassDB.class_exists("RefCounted")
	print("Skin weight balance export absent=", ok)
	get_tree().quit(0 if ok else 1)
