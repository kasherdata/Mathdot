extends SceneTree
func _initialize():
	var dir=DirAccess.open("res://payloads")
	for file in dir.get_files():
		if not file.ends_with("-source.rg8"):
			continue
		var raw=FileAccess.get_file_as_bytes("res://payloads/"+file)
		var out=PackedByteArray()
		var n=32
		var offset=0
		while n>0:
			var size=n*n*2
			# RG8 preserves the exact reference channels; pad dimensions <4 by edge replication.
			var p=maxi(4,n)
			var padded=PackedByteArray()
			padded.resize(p*p*2)
			for y in range(p):
				for x in range(p):
					var s=offset+2*(mini(n-1,y)*n+mini(n-1,x))
					var d=2*(y*p+x)
					padded[d]=raw[s]
					padded[d+1]=raw[s+1]
			var im=Image.create_from_data(p,p,false,Image.FORMAT_RG8,padded)
			var e=im.compress(Image.COMPRESS_S3TC,Image.COMPRESS_SOURCE_NORMAL)
			if e!=OK or im.get_format()!=Image.FORMAT_RGTC_RG or im.get_data().size()!=p*p:
				push_error("Native compression unsupported or format mismatch: "+file+" n="+str(n)+" fmt="+str(im.get_format())+" err="+str(e))
				quit(2)
				return
			out.append_array(im.get_data())
			offset+=size
			n=n/2
		var f=FileAccess.open("res://payloads/"+file.replace("-source.rg8","-godot.bc5"),FileAccess.WRITE)
		f.store_buffer(out)
		print(file, " ", out.size())
	quit(0)
