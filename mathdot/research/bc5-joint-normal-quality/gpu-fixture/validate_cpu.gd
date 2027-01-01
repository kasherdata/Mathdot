extends SceneTree
func _initialize()->void:
	var data:Dictionary=JSON.parse_string(FileAccess.get_file_as_string("res://fixture.json"))
	var fail:int=0
	for item in data.images:
		var img:=Image.create_from_data(32,24,false,Image.FORMAT_RG8,PackedByteArray(item.raw))
		if img.compress(Image.COMPRESS_S3TC,Image.COMPRESS_SOURCE_GENERIC)!=OK or img.get_format()!=Image.FORMAT_RGTC_RG or img.get_data()!=PackedByteArray(item.native):
			fail+=1
		for v in ["native","scalar","strict","guarded_scalar","hybrid"]:
			var ci:=Image.create_from_data(32,24,false,Image.FORMAT_RGTC_RG,PackedByteArray(item[v]))
			if ci.decompress()!=OK or ci.get_format()!=Image.FORMAT_RG8 or ci.get_data().size()!=1536:fail+=1
	print("whole image native CPU parity ", data.images.size()," failures ",fail)
	quit(0 if fail==0 else 1)
