extends SceneTree
# Isolated native Image BPTC encoder/decode, no graphics device needed.
func _initialize()->void:
	var roots:=OS.get_cmdline_user_args()
	if roots.size()!=1:
		quit(2)
		return
	var root:=roots[0]
	var manifest: Variant=JSON.parse_string(FileAccess.get_file_as_string(root+"/manifest.json"))
	if not manifest is Array:
		quit(2)
		return
	var bad:=0
	var total:=0
	for item in manifest:
		var name: String=item[0]
		var w: int=int(item[1])
		var raw:=FileAccess.get_file_as_bytes(root+"/"+name+".rgba")
		if raw.size()!=w*w*4:
			bad+=1
			continue
		var img:=Image.create_from_data(w,w,false,Image.FORMAT_RGBA8,raw)
		var err:=img.compress(Image.COMPRESS_BPTC,Image.COMPRESS_SOURCE_GENERIC)
		if err!=OK or img.get_format()!=Image.FORMAT_BPTC_RGBA:
			bad+=1
			print("CODEC_FAIL ",name," ",err," ",img.get_format())
			continue
		var bytes:=img.get_data()
		var expect:=ceili(float(w)/4.0)*ceili(float(w)/4.0)*16
		if bytes.size()!=expect:
			bad+=1
			print("BYTES_FAIL ",name," ",bytes.size()," ",expect)
			continue
		var f:=FileAccess.open(root+"/"+name+".bc7",FileAccess.WRITE)
		if not f:
			bad+=1
			continue
		f.store_buffer(bytes)
		f.close()
		total+=bytes.size()
		if img.decompress()!=OK:
			bad+=1
			print("DECODE_FAIL ",name)
			continue
		img.convert(Image.FORMAT_RGBA8)
		var d:=FileAccess.open(root+"/"+name+".decoded",FileAccess.WRITE)
		if not d:
			bad+=1
			continue
		d.store_buffer(img.get_data())
		d.close()
	print("NATIVE_BC7_CODEC ",manifest.size()," bad ",bad," packed bytes ",total)
	quit(0 if bad==0 else 1)
