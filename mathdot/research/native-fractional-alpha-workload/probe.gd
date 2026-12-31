extends SceneTree
func _initialize():
	var dir = ProjectSettings.globalize_path("res://")
	var rows = JSON.parse_string(FileAccess.get_file_as_string("res://manifest.json"))
	for row in rows:
		var id = int(row.id)
		var w = int(row.w)
		var h = int(row.h)
		var raw = FileAccess.get_file_as_bytes("res://%d.alpha" % id)
		var r8 = Image.create_from_data(w,h,false,Image.FORMAT_R8,raw)
		var rh = r8.duplicate()
		rh.convert(Image.FORMAT_RH)
		if r8.generate_mipmaps() != OK or rh.generate_mipmaps() != OK:
			printerr("MIP GENERATION FAILED")
			quit(1)
			return
		var f = FileAccess.open("res://%d.r8" % id,FileAccess.WRITE)
		f.store_buffer(r8.get_data())
		f.close()
		f = FileAccess.open("res://%d.rh" % id,FileAccess.WRITE)
		f.store_buffer(rh.get_data())
		f.close()
	print("NATIVE_SCALAR_MASK ",rows.size())
	quit()
