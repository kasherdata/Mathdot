extends SceneTree
func _initialize():
	ProjectSettings.set_setting("rendering/textures/vram_compression/compress_with_gpu",false)
	var m=JSON.parse_string(FileAccess.get_file_as_string("res://manifest.json"))
	for name in m:
		var p="res://assets/"+name+"/"
		var b=FileAccess.get_file_as_bytes(p+"source.rgba");var n=int(m[name].n)
		var im=Image.create_from_data(n,n,true,Image.FORMAT_RGBA8,b)
		if im.is_empty():push_error("Source image invalid");quit(2);return
		var e=im.compress(Image.COMPRESS_BPTC,Image.COMPRESS_SOURCE_GENERIC)
		if e!=OK or im.get_format()!=Image.FORMAT_BPTC_RGBA:push_error("Native BPTC unavailable "+name+" "+str(e)+" "+str(im.get_format()));quit(3);return
		var f=FileAccess.open(p+"godot.bc7",FileAccess.WRITE);f.store_buffer(im.get_data());f.close()
		print(name," ",im.get_data().size()," ",FileAccess.get_sha256(p+"godot.bc7"))
	quit(0)
