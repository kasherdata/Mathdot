extends SceneTree
func _initialize()->void:
	var d:Dictionary=JSON.parse_string(FileAccess.get_file_as_string("res://native.json"))
	var out:Array=[];var fail:int=0
	for row in d.rows:
		var dec:Array=[]
		for k in ["native","scalar","strict","author"]:
			var img:=Image.create_from_data(4,4,false,Image.FORMAT_DXT5,PackedByteArray(row[k]))
			if img.decompress()!=OK or img.get_format()!=Image.FORMAT_RGBA8 or img.get_data().size()!=64:fail+=1;continue
			dec.append(Array(img.get_data()))
		out.append(dec)
	var f:=FileAccess.open("res://decoded.json",FileAccess.WRITE);f.store_string(JSON.stringify(out));f.close()
	print("native BC3 decode rows ",out.size()," failures ",fail)
	quit(0 if fail==0 else 1)
