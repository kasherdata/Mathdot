extends SceneTree
func _initialize()->void:
	if ClassDB.class_exists("MathdotEditorMaterialEdit"):
		var service=ClassDB.instantiate("MathdotEditorMaterialEdit")
		if service!=null:
			var a:Dictionary=service.capture()
			var b:Dictionary=service.apply("not-a-token",[{"id":"0","field":"energy","expected":1.0,"value":2.0}])
			var good=not a.get("ok",false) and not b.get("ok",false) and not b.get("committed",true)
			print("MATERIAL_EDIT_RUNTIME_REFUSED=",good)
			quit(0 if good else 1)
			return
	print("MATERIAL_EDIT_RUNTIME_NOT_INSTANTIABLE")
	quit(0)
