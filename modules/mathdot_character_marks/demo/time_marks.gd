extends SceneTree
# Graphics card time of 30 running characters without marks and with five marks
# plus water on each. Needs a real graphics card and a window:
#   GODOT --path . --script res://time_marks.gd -- [--overlay] [--close]
const DATA := preload("character_mark_data.gd")
const FIX := preload("fixture.gd")

func _initialize()->void:
	_run.call_deferred()

func _measure(crowd:Array,fixture:Object)->Array:
	var gpu:=[]
	var cpu:=[]
	for i in 240:
		for c in crowd:
			fixture.animate(c,i/60.0)
		await process_frame
		if i>=60:
			gpu.append(RenderingServer.viewport_get_measured_render_time_gpu(root.get_viewport_rid()))
			cpu.append(root.get_process_delta_time()*1000.0)
	gpu.sort()
	cpu.sort()
	return [gpu[gpu.size()/2],cpu[cpu.size()/2]]

func _run()->void:
	var args:=OS.get_cmdline_user_args()
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	RenderingServer.viewport_set_measure_render_time(root.get_viewport_rid(),true)
	var fixture:=FIX.new()
	var source:ArrayMesh=fixture.make_source()
	if "--overlay" in args:
		for s in source.get_surface_count():
			source.surface_set_material(s,StandardMaterial3D.new())
	var data:=DATA.new()
	if not data.prepare(source):
		push_error(data.last_error)
		quit(1)
		return
	var sun:=DirectionalLight3D.new()
	sun.rotation_degrees=Vector3(-48,-34,0)
	sun.shadow_enabled=true
	root.add_child(sun)
	var camera:=Camera3D.new()
	camera.fov=40
	root.add_child(camera)
	camera.look_at_from_position(Vector3(0,8.4,11.5)*(0.35 if "--close" in args else 1.0),Vector3(0,0.85,0))
	var crowd:=[]
	for i in 30:
		crowd.append(fixture.add_character(root,data,Vector3((i%6-2.5)*1.1,0,(i/6-2)*1.2)))
	var clean:Array=await _measure(crowd,fixture)
	for kind in 5:
		for c in crowd:
			if c.receiver.add_splash(c.mesh.global_transform*Vector3(-0.3+kind*0.15,1.25,0.25),0.3,Vector3(0,0,-1),kind)<0:
				push_error(c.receiver.last_error)
	for c in crowd:
		c.receiver.soak_below(0.5)
	var marked:Array=await _measure(crowd,fixture)
	var total:=0
	for c in crowd:
		total+=c.receiver.get_stamp_count()
	print("TIME 30 characters, ",total," marks, overlay=",crowd[0].receiver.uses_overlay(),": graphics card ",snappedf(clean[0],0.001)," -> ",snappedf(marked[0],0.001)," ms, whole frame ",snappedf(clean[1],0.01)," -> ",snappedf(marked[1],0.01)," ms")
	root.get_texture().get_image().save_png("user://time_marks.png")
	for c in crowd:
		c.receiver.detach()
		c.root.queue_free()
	await process_frame
	await process_frame
	quit()
