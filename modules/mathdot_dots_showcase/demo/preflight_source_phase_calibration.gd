extends SceneTree
const P=preload("res://source_phase_relief.gd")
func _initialize()->void:
	var manifest:Variant=JSON.parse_string(FileAccess.get_file_as_string("res://polyhaven_assets.json"))
	if not manifest is Array:
		push_error("Missing public asset manifest");quit(2);return
	var accepted:=0
	for row in [["clay_roof_tiles_02",1.5,.10,.10],["rough_plaster_brick_04",2.,.12,.035]]:
		var name:String=row[0]
		var maps:Dictionary={}
		for entry:Dictionary in manifest:
			if entry.get("asset")!=name or entry.get("kind")!="texture":continue
			var path:="res://assets/"+str(entry.path)
			if FileAccess.get_sha256(path)!=str(entry.sha256):
				push_error("Source phase manifest hash mismatch "+path);quit(2);return
			maps[entry.role]=path
		if maps.size()!=5:
			push_error("Incomplete source phase manifest "+name);quit(2);return
		var h:=Image.load_from_file(maps.disp)
		var n:=Image.load_from_file(maps.nor_gl)
		var cal:=P.calibrate(h,n,row[1],row[2],row[3])
		cal.erase("source")
		print("SOURCE_PHASE_PREFLIGHT ",name," ",cal)
		if cal.ok:accepted+=1
	print("SOURCE_PHASE_PREFLIGHT accepted=",accepted," of 2; actual render and identity check remain pending.")
	quit(0 if accepted>0 else 3)
