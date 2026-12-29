extends SceneTree
func _initialize()->void:
	var data:Dictionary=JSON.parse_string(FileAccess.get_file_as_string("res://native.json"))
	var out:Array=[]
	var fail:int=0
	for row in data.rows:
		var raw:=PackedByteArray()
		for i in range(16):raw.append_array(PackedByteArray([row.x[i],row.y[i]]))
		var img:=Image.create_from_data(4,4,false,Image.FORMAT_RG8,raw)
		if img.compress(Image.COMPRESS_S3TC,Image.COMPRESS_SOURCE_GENERIC)!=OK or img.get_format()!=Image.FORMAT_RGTC_RG or img.get_data().size()!=16:
			fail+=1
			continue
		if img.get_data()!=PackedByteArray(row.native):fail+=1
		var decoded:Array=[]
		for k in ["native","scalar","joint","strict"]:
			var ci:=Image.create_from_data(4,4,false,Image.FORMAT_RGTC_RG,PackedByteArray(row[k]))
			if ci.decompress()!=OK or ci.get_format()!=Image.FORMAT_RG8 or ci.get_data().size()!=32:
				fail+=1
				continue
			decoded.append(Array(ci.get_data()))
		out.append(decoded)
	var f:=FileAccess.open("res://decoded.json",FileAccess.WRITE)
	f.store_string(JSON.stringify(out))
	print("BC5 native rows=",out.size()," failures=",fail)
	quit(0 if fail==0 else 1)
