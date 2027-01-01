extends SceneTree

func _initialize() -> void:
	var names := OS.get_cmdline_user_args()
	if names.is_empty():
		quit(1)
		return
	for n in names:
		if not ClassDB.class_exists(n) or not ClassDB.can_instantiate(n):
			push_error("Missing or uninstantiable native class: " + n)
			quit(1)
			return
	if "MathdotCharacterImport" in names:
		var adapter = ClassDB.instantiate("MathdotCharacterImport")
		var r = adapter.call("reduce_influences", PackedInt32Array([2, 3]), PackedFloat32Array([0.75, 0.25]), 1)
		if not r.get("ok", false) or r.bones != PackedInt32Array([2]) or not is_equal_approx(r.weights[0], 1.0):
			push_error("Native weight reduction failed")
			quit(1)
			return
	print("CLASSDB_OK ", names.size())
	quit(0)
