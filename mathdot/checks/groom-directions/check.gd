extends SceneTree
func _initialize() -> void:
	if not ClassDB.class_exists("MathdotGroom"):
		push_error("MathdotGroom unavailable")
		quit(2)
		return
	var args := OS.get_cmdline_user_args()
	if args.size() != 2:
		quit(3)
		return
	var input: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(args[0]))
	var v := PackedVector3Array()
	for p in input.vertices:
		v.append(Vector3(p[0],p[1],p[2]))
	var d := PackedVector3Array()
	for p in input.directions:
		d.append(Vector3(p[0],p[1],p[2]))
	var start := Time.get_ticks_usec()
	var result: Dictionary = ClassDB.class_call_static("MathdotGroom","solve",v,PackedInt32Array(input.triangles),PackedInt32Array(input.strokes),d)
	result["elapsed_us"] = Time.get_ticks_usec()-start
	if result.get("ok",false):
		var output := []
		for p: Vector3 in result.directions:
			output.append([p.x,p.y,p.z])
		result.directions = output
	var out := FileAccess.open(args[1],FileAccess.WRITE)
	out.store_string(JSON.stringify(result))
	out.close()
	quit(0 if result.get("ok",false) else 1)
