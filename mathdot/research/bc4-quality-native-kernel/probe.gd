extends SceneTree
func _initialize() -> void:
	var path = OS.get_cmdline_user_args()[0]
	var data = JSON.parse_string(FileAccess.get_file_as_string(path))
	var rows = []
	var failures = 0
	for row in data.rows:
		var src = PackedByteArray(row.input)
		var img = Image.create_from_data(4, 4, false, Image.FORMAT_R8, src)
		var err = img.compress(Image.COMPRESS_S3TC, Image.COMPRESS_SOURCE_GENERIC)
		if err != OK or img.get_format() != Image.FORMAT_RGTC_R or img.get_data().size() != 8:
			failures += 1
			continue
		var enc = Array(img.get_data())
		var dec = []
		for k in ["native", "local", "exact"]:
			var bytes = PackedByteArray(enc if k == "native" else row[k])
			var ci = Image.create_from_data(4, 4, false, Image.FORMAT_RGTC_R, bytes)
			var de = ci.decompress()
			if de != OK or ci.get_format() != Image.FORMAT_R8 or ci.get_data().size() != 16:
				failures += 1
				continue
			dec.append(Array(ci.get_data()))
		rows.append({"encoded":enc,"decoded":dec})
	var out = {"failures":failures,"rows":rows}
	var f = FileAccess.open(OS.get_cmdline_user_args()[1],FileAccess.WRITE)
	f.store_string(JSON.stringify(out))
	print("BC4 official native rows=",rows.size()," failures=",failures)
	quit(0 if failures == 0 else 1)

