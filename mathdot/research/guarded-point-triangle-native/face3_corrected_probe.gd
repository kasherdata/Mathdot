extends SceneTree
func _initialize():
	call_deferred("run")
func run():
	var args:=OS.get_cmdline_user_args()
	if args.size()!=2 or not ClassDB.class_exists("MathdotTriangleDistance"):
		quit(2);return
	var f:=FileAccess.open(args[0],FileAccess.READ)
	if f==null:
		quit(2);return
	var count:=f.get_32()
	if count<1 or count>100000 or f.get_length()!=4+48*count:
		quit(2);return
	var tool=ClassDB.instantiate("MathdotTriangleDistance")
	var out:Array=[]
	for i in count:
		var v:=PackedFloat64Array()
		for j in 12:v.append(f.get_float())
		var p:=PackedFloat64Array()
		for j in [9,10,11,0,1,2,3,4,5,6,7,8]:p.append(v[j])
		var r:Dictionary=tool.query(p,1e-11,1e-8)
		var a:Dictionary={"ok":r.get("ok",false),"status":r.get("status","missing"),"feature":r.get("feature","missing")}
		if a.ok:
			a["exp"]=r.scale_exp;a["lo"]=r.normalized_squared_lower;a["hi"]=r.normalized_squared_upper;a["dl"]=r.normalized_distance_lower;a["dh"]=r.normalized_distance_upper
		out.append(a)
	var q:=FileAccess.open(args[1],FileAccess.WRITE)
	q.store_string(JSON.stringify(out,"",false,true));q.close()
	print("FACE3_CORRECTED_QUERY_COUNT=",out.size())
	quit(0)
