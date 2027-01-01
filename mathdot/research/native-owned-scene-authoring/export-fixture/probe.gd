extends Node

func _ready() -> void:
	var editor_class := ClassDB.class_exists("MathdotOwnedScene")
	var controls := [ClassDB.class_exists("Node"), ClassDB.class_exists("MeshInstance3D"), ClassDB.class_exists("MathdotTriangleBarycentric")]
	var ok := not OS.has_feature("editor") and not editor_class and not controls.has(false)
	print("MATHDOT_OWNED_SCENE_EXPORT_ABSENCE=", JSON.stringify({"editor_feature": OS.has_feature("editor"), "owned_scene_class": editor_class, "positive_controls": controls, "pass": ok}))
	get_tree().quit(0 if ok else 1)
