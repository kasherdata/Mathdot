extends SceneTree
func srgb(v:int)->float:
	var x:=float(v)/255.0
	return x/12.92 if x<=0.04045 else pow((x+0.055)/1.055,2.4)
func measure(source:PackedByteArray,data:PackedByteArray,channels:int)->Array[float]:
	var m:Array[float]=[0.,0.,0.,0.]
	for i in range(16):
		var e:=0.0;var l:=0.0
		for k in range(3):
			var x:int=source[3*i+k]
			var y:int=data[channels*i+k]
			e+=(x-y)*(x-y)
			var z:=srgb(x)-srgb(y)
			l+=z*z
		m[0]+=e;m[1]+=l;m[2]=maxf(m[2],e);m[3]=maxf(m[3],l)
	return m
func _initialize()->void:
	var fixture:Dictionary=JSON.parse_string(FileAccess.get_file_as_string("res://cheap.json"))
	var records:=[]
	var rows:=0;var failures:=0;var match_native:=0;var decode_checks:=0
	for row in fixture.rows:
		var source:=PackedByteArray()
		for c in row.input:
			for v in c:
				source.append(int(v))
		var img:=Image.create_from_data(4,4,false,Image.FORMAT_RGB8,source)
		var e:=img.compress(Image.COMPRESS_S3TC,Image.COMPRESS_SOURCE_SRGB)
		if e!=OK or img.get_format()!=Image.FORMAT_DXT1 or img.get_data().size()!=8:
			failures+=1
			continue
		if img.get_data()==PackedByteArray(row.native):match_native+=1
		var decoded_blocks:=[]
		var index:=0
		for mode in ["native","encoded","linear","strict","author"]:
			var data:=PackedByteArray(row[mode])
			var compressed:=Image.create_from_data(4,4,false,Image.FORMAT_DXT1,data)
			var de:=compressed.decompress()
			if de!=OK or not compressed.get_format() in [Image.FORMAT_RGB8,Image.FORMAT_RGBA8]:
				failures+=1
				continue
			var channels:=4 if compressed.get_format()==Image.FORMAT_RGBA8 else 3
			var rgba:=compressed.get_data()
			var m:=measure(source,rgba,channels)
			var colors:=[]
			for i in range(16):
				colors.append([rgba[i*channels],rgba[i*channels+1],rgba[i*channels+2]])
			decoded_blocks.append(colors)
			var expected:Array=row.metrics[index]
			if channels==4:
				for i in range(16):
					if rgba[i*4+3]!=255:failures+=1
			for k in range(4):
				if absf(m[k]-float(expected[k]))>1e-8:
					failures+=1
			decode_checks+=1
			index+=1
		records.append(decoded_blocks)
		rows+=1
	var out:=FileAccess.open("res://cheap_decoded.json",FileAccess.WRITE)
	out.store_string(JSON.stringify(records))
	print("BC1 official rows=",rows," native byte matches=",match_native," decode checks=",decode_checks," failures=",failures)
	quit(0 if failures==0 and match_native==rows else 1)


