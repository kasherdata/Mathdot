extends SceneTree
func _initialize():
	var raw=FileAccess.get_file_as_bytes("res://cases.bin")
	if raw.size()%116!=0:push_error("bad record");quit(1);return
	var solver=MathdotSegmentDistance.new()
	var rows=[]
	for i in range(raw.size()/116):
		var off=i*116
		var p=PackedFloat64Array()
		for j in 12:p.append(raw.decode_double(off+j*8))
		var a=raw.decode_double(off+96);var b=raw.decode_double(off+104);var local=bool(raw.decode_u32(off+112))
		var st=Time.get_ticks_usec()
		var r=solver.query(p,local,a,b)
		rows.append({"result":r,"usec":Time.get_ticks_usec()-st})
	var f=FileAccess.open("res://results.json",FileAccess.WRITE);f.store_string(JSON.stringify(rows,"",true,true));f.close()
	print("NATIVE_SEGMENT_CASES ",rows.size())
	quit()
