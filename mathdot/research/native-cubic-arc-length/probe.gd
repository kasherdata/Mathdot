extends SceneTree
func _initialize():
	var raw=FileAccess.get_file_as_bytes("res://cases.bin")
	if raw.size()%128!=0:
		push_error("bad record size");quit(1);return
	var solver=MathdotCubicArcLength.new()
	var result=[]
	for i in range(raw.size()/128):
		var off=i*128
		var p=PackedFloat64Array()
		for j in 12:p.append(raw.decode_double(off+j*8))
		var abs_tol=raw.decode_double(off+96)
		var rel_tol=raw.decode_double(off+104)
		var local=bool(raw.decode_u32(off+112))
		var depth=raw.decode_u32(off+116)
		var cap=raw.decode_u32(off+120)
		var projected=bool(raw.decode_u32(off+124))
		var t0=Time.get_ticks_usec()
		var r=solver.query(p,local,abs_tol,rel_tol,depth,cap,projected)
		result.append({"result":r,"usec":Time.get_ticks_usec()-t0})
	var f=FileAccess.open("res://results.json",FileAccess.WRITE)
	f.store_string(JSON.stringify(result,"",true,true));f.close()
	print("NATIVE_ARC_CASES ",result.size())
	quit()
