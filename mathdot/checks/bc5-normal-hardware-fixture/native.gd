extends SceneTree
var gpu=false
func _initialize():
	call_deferred("run")
func run():
	gpu=OS.get_cmdline_user_args().has("--gpu-betsy")
	if gpu and DisplayServer.get_name()=="headless":
		push_error("Betsy requested with no display; refusing. Real hardware route needs verbose Betsy receipt.");quit(2);return
	ProjectSettings.set_setting("rendering/textures/vram_compression/compress_with_gpu",gpu)
	var mf=JSON.parse_string(FileAccess.get_file_as_string("res://manifest.json"))
	for name in mf:
		var dir="res://assets/"+name+"/"
		var raw=FileAccess.get_file_as_bytes(dir+"source.rg8")
		var im=Image.create_from_data(128,128,true,Image.FORMAT_RG8,raw)
		if im.is_empty() or im.get_mipmap_count()!=7:
			push_error("Source image mismatch");quit(2);return
		var e=im.compress(Image.COMPRESS_S3TC,Image.COMPRESS_SOURCE_NORMAL)
		if e!=OK or im.get_format()!=Image.FORMAT_RGTC_RG or im.get_data().size()!=int(mf[name].logical_bytes_bc5):
			push_error("Native compression format or size mismatch "+name);quit(3);return
		var fname=dir+("betsy_requested.bc5" if gpu else "godot_cpu.bc5")
		var f=FileAccess.open(fname,FileAccess.WRITE);f.store_buffer(im.get_data());f.close()
		print("NATIVE_COMPRESS ",name," ",im.get_data().size()," ",FileAccess.get_sha256(fname)," GPU_REQUESTED=",gpu," (Betsy proof requires verbose Betsy line; possible CPU fallback)")
	quit(0)
