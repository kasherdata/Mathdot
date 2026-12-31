extends SceneTree
func _initialize() -> void:
	_run.call_deferred()
func _run() -> void:
	var args:=OS.get_cmdline_user_args()
	if args.size()!=2 or MathdotFace3Probe.real_bits()!=32:
		push_error("Require 32-bit real_t and input/output paths"); quit(2); return
	var src:=FileAccess.open(args[0],FileAccess.READ)
	if src==null or src.get_length()<4:
		quit(2); return
	var count:=src.get_32()
	if count<1 or count>100000 or src.get_length()!=4+48*count:
		quit(2); return
	var q:=PackedVector3Array(); q.resize(4*count)
	for i in q.size(): q[i]=Vector3(src.get_float(),src.get_float(),src.get_float())
	var result:=MathdotFace3Probe.closest_points(q)
	if result.size()!=4*count:
		quit(2); return
	var dest:=FileAccess.open(args[1],FileAccess.WRITE)
	if dest==null:
		quit(2); return
	dest.store_32(32); dest.store_32(count)
	for v in result: dest.store_double(v)
	dest.close()
	print("NATIVE_FACE3 records=",count)
	quit()
