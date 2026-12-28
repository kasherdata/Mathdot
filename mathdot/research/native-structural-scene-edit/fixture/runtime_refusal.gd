extends SceneTree
func _initialize() -> void:
	var s=ClassDB.instantiate("MathdotEditorSceneEdit") if ClassDB.class_exists("MathdotEditorSceneEdit") else null
	if s==null:
		print("SCENE_EDIT_RUNTIME_NOT_INSTANTIABLE")
		quit(0)
		return
	var a:Dictionary=s.capture()
	var b:Dictionary=s.apply("not-a-token",[{"op":"create_node2d","parent":"0","name":"Probe_Test","position":Vector2.ZERO}])
	var good=not a.get("ok",false) and not b.get("ok",false) and not b.get("committed",true)
	print("SCENE_EDIT_RUNTIME_REFUSED=",good)
	quit(0 if good else 1)
