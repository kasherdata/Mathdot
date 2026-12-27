extends SceneTree
const ClearSky = preload("clear_sky.gd")

func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size()!=1:
		printerr("Pass a new output directory.")
		quit(1)
		return
	var out: String = args[0]
	if DirAccess.dir_exists_absolute(out) or DirAccess.make_dir_recursive_absolute(out)!=OK:
		printerr("Output directory must be new.")
		quit(1)
		return
	var metadata: Array = []
	for s in [-11.0,-5.5,-1.5,0.5,9.5,45.0,90.0]:
		var e:=deg_to_rad(s)
		var az:=deg_to_rad(37.0)
		var direction:=Vector3(cos(e)*cos(az),sin(e),cos(e)*sin(az))
		var sample:=ClearSky.sample(direction)
		if sample.is_empty():
			quit(2)
			return
		var id:=metadata.size()
		for part in ["air","haze"]:
			var image:Image=sample[part]
			var f:=FileAccess.open(out.path_join("%s-%s.bin" % [id,part]),FileAccess.WRITE)
			if f==null:
				quit(3)
				return
			f.store_buffer(image.get_data())
			f.close()
		var normalized:Vector3=sample.sun_dir
		metadata.append({"elevation":s,"direction":[normalized.x,normalized.y,normalized.z]})
	var f:=FileAccess.open(out.path_join("samples.json"),FileAccess.WRITE)
	if f==null:
		quit(4)
		return
	f.store_string(JSON.stringify(metadata))
	f.close()
	print("Exported ",metadata.size()," Godot-produced RGBF image pairs")
	quit(0)
