extends SceneTree
func _initialize():
	var rows=JSON.parse_string(FileAccess.get_file_as_string("res://manifest.json"))
	for row in rows:
		var n=int(row.id)
		var raw=FileAccess.get_file_as_bytes("res://%d.alpha"%n)
		var im=MathdotCoverageMask.prepare_linear(raw,int(row.w),int(row.h))
		if im==null or im.get_format()!=Image.FORMAT_RH:
			push_error("Native fractional API failed");quit(1);return
		var f=FileAccess.open("res://%d.newrh"%n,FileAccess.WRITE)
		f.store_buffer(im.get_data());f.close()
	print("NATIVE_FRACTIONAL_ACTUAL_MASKS ",rows.size())
	quit()
