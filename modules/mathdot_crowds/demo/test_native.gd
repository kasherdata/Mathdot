extends SceneTree
var checks:=0
var fails:=0
func check(test:bool,what:String):
	checks+=1
	if not test:fails+=1;print("FAIL ",what)
func _initialize():
	call_deferred("_run")
func _run():
	if not ClassDB.class_exists("MathdotCrowd3D"):
		print("NATIVE_CLASS_UNAVAILABLE");quit(2);return
	var node:Node3D=ClassDB.instantiate("MathdotCrowd3D")
	get_root().add_child(node);node.automatic=false
	check(node.configure(300,16.0,2026),"native configure")
	check(node.get_count()==300,"300 agents")
	check(not node.configure(300,4.0,2026),"oversize rejection atomic")
	check(node.get_count()==300,"existing preserved")
	for i in 40:
		check(node.advance(1)==1,"manual step")
		var a:PackedFloat32Array=node.get_snapshot(0.0)
		var b:PackedFloat32Array=node.get_snapshot(1.0)
		var c:PackedFloat32Array=node.get_snapshot(.5)
		for j in 300:
			var k:=j*12
			check(absf(c[k]-(a[k]+b[k])*.5)<.0001 and absf(c[k+1]-(a[k+1]+b[k+1])*.5)<.0001,"linear swept interpolation")
		var neg:PackedFloat32Array=node.get_render_buffer(Vector3.ZERO,0,1,false)
		var pos:PackedFloat32Array=node.get_render_buffer(Vector3.ZERO,0,1,true)
		check(neg.size()==6000 and pos.size()==6000,"bulk transform colors custom")
		check(absf(neg[0]+pos[0])<.0001 and absf(neg[2]+pos[2])<.0001,"+Z adapter rotation")
		check(neg[3]==pos[3] and neg[11]==pos[11],"axis convention leaves positions")
	node.automatic=true
	var tick:int=node.get_ticks()
	var deadline:=Time.get_ticks_msec()+5000
	# --fixed-fps headless can simulate 120 frames in a fraction of a real
	# second. Keep the actual worker asynchronous and yield wall time only
	# in this test; do not relax the published-result condition.
	while Time.get_ticks_msec()<deadline and node.get_ticks()<=tick+10:
		await physics_frame
		OS.delay_msec(2)
	print("NATIVE_CROWD_ASYNC start=",tick," end=",node.get_ticks()," pending=",node.is_pending()," dropped=",node.get_dropped_ticks())
	check(node.get_ticks()>tick+10,"actual native worker published results")
	node.queue_free()
	await process_frame
	print("NATIVE_CROWD checks=",checks," failed=",fails)
	quit(fails)
