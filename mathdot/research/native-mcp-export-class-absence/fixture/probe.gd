extends Node

func _ready() -> void:
    var names := ["MathdotEditorPosition", "MathdotEditorSnapshot", "MathdotEditorRunSnapshot", "MathdotEditorMaterialEdit", "MathdotEditorSceneEdit"]
    var entries := {}
    var ok := not OS.has_feature("editor") and ClassDB.class_exists("Node") and ClassDB.class_exists("MeshInstance3D")
    for class_name_str in names:
        var exists := ClassDB.class_exists(class_name_str)
        entries[class_name_str] = exists
        ok = ok and not exists
    print("MATHDOT_EXPORTED_CLASS_ABSENCE=", JSON.stringify({"editor_feature": OS.has_feature("editor"), "positive_controls": [ClassDB.class_exists("Node"), ClassDB.class_exists("MeshInstance3D")], "editor_classes": entries, "pass": ok}))
    get_tree().quit(0 if ok else 1)
