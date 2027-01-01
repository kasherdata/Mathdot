extends SceneTree
func _initialize()->void:
	var src:=FileAccess.get_file_as_bytes("res://original.rgba")
	var out:=PackedByteArray()
	var enc:=PackedByteArray()
	var fail:int=0
	for i in range(8):
		var img:=Image.create_from_data(32,24,false,Image.FORMAT_RGBA8,src.slice(i*3072,(i+1)*3072))
		img.fix_alpha_edges()
		out.append_array(img.get_data())
		if img.compress(Image.COMPRESS_S3TC,Image.COMPRESS_SOURCE_SRGB)!=OK or img.get_format()!=Image.FORMAT_DXT5 or img.get_data().size()!=768:fail+=1
		enc.append_array(img.get_data())
	for k in ["fixed.rgba","native.bc3"]:
		var f:=FileAccess.open("res://"+k,FileAccess.WRITE);f.store_buffer(out if k=="fixed.rgba" else enc);f.close()
	print("native alpha edge preprocess + BC3 full images 8 fail ",fail)
	quit(0 if fail==0 else 1)
