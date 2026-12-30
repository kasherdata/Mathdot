extends SceneTree
func _initialize():
	var args=OS.get_cmdline_user_args()
	var path=args[0]
	var out={}
	for k in ["cutout","foliage","needles","checker","sparse","partial"]:
		var maps={}
		for kind in ["plain","preserve"]:
			var im:=Image.load_from_file(path+"/"+k+".png")
			if not im:
				push_error("Missing "+k);quit(2);return
			im.convert(Image.FORMAT_RGBA8)
			var status=im.generate_mipmaps(false,kind=="preserve",0.5)
			if status!=OK:
				push_error("Mip failure");quit(3);return
			var data:=im.get_data()
			var levels=[]
			for l in range(im.get_mipmap_count()+1):
				var n=maxi(1,im.get_width()>>l)
				var off=im.get_mipmap_offset(l)
				var a=[]
				for i in range(n*n):a.append(int(data[off+4*i+3]))
				levels.append(a)
			maps[kind]=levels
			print(k," ",kind," ",levels.size()," levels")
		out[k]=maps
	var f:=FileAccess.open(path+"/native-alpha.json",FileAccess.WRITE)
	f.store_string(JSON.stringify(out));f.close();quit()
