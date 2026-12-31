extends SceneTree
func _initialize() -> void:
	var failures: Array[String] = []
	var rows: Array = []
	for m in 2:
		for k in ["albedo", "roughness", "metallic", "normal", "height"]:
			var path := "res://generated/%d-%s.png" % [m, k]
			var t := ResourceLoader.load(path, "Texture2D", ResourceLoader.CACHE_MODE_IGNORE) as Texture2D
			if t == null or t.get_width() != 2048 or t.get_height() != 1024:
				failures.append(path)
			else:
				rows.append({"path": path, "class": t.get_class(), "width": t.get_width(), "height": t.get_height()})
	for row in rows:
		print(row)
	print("IMPORT_VERIFY textures=", rows.size(), " failures=", failures.size())
	quit(0 if failures.is_empty() else 1)
