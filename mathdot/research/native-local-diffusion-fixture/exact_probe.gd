extends SceneTree
func _initialize():
	call_deferred("run")
func run():
	if not ClassDB.class_exists("MathdotLocalDiffusion"):
		printerr("missing native solver");quit(2);return
	var raw=JSON.parse_string(FileAccess.get_file_as_string("res://exact_input.json"))
	if not raw is Array:
		printerr("bad input");quit(2);return
	var out:Array=[]
	for c in raw:
		var solver=ClassDB.instantiate("MathdotLocalDiffusion")
		var ok=solver.configure(PackedInt32Array(c.rows),PackedInt32Array(c.col),PackedFloat64Array(c.w),PackedFloat64Array(c.mass),c.tau)
		var result:Dictionary=solver.solve(PackedFloat64Array(c.rhs),c.tol,false) if ok else {"ok":false,"error":"configuration refused"}
		if result.get("ok",false):
			out.append({"ok":true,"route":result.route,"solution":Array(result.solution),"error_bound":result.error_bound})
		else:
			out.append({"ok":false,"error":result.get("error","unknown")})
	var f:=FileAccess.open("res://exact_output.json",FileAccess.WRITE)
	f.store_string(JSON.stringify(out,"",false,true));f.close()
	print("EXACT_DIFFUSION_OUTPUT=",out.size())
	quit(0)
