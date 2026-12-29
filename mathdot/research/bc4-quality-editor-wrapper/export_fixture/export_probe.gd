extends Node

func _ready() -> void:
	var editor := OS.has_feature("editor")
	var candidate := ClassDB.class_exists("MathdotBC4Quality")
	var image_positive := ClassDB.class_exists("Image")
	var ref_positive := ClassDB.class_exists("RefCounted")
	print("BC4 EXPORT editor=", editor, " candidate=", candidate, " Image=", image_positive, " RefCounted=", ref_positive)
	get_tree().quit(0 if (not editor and not candidate and image_positive and ref_positive) else 1)
