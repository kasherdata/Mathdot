extends SceneTree
const Fixture := preload("res://scene_fixture.gd")
var checks: Array[String]=[]
func _initialize() -> void:
	call_deferred("_run")
func _args() -> Dictionary:
	var args: Dictionary={}
	for s in OS.get_cmdline_user_args():
		if s.begins_with("--"):
			var x:=s.trim_prefix("--").split("=",true,1)
			args[x[0]]=x[1] if x.size()>1 else "1"
	return args
func _run() -> void:
	var a:=_args()
	var mode: String=a.get("mode","validate")
	var tier: String=a.get("tier","fine")
	var count:=clampi(int(a.get("count","1")),1,64)
	var attr: bool =a.get("attr","1")=="1"
	var shadow: bool =a.get("shadow","1")=="1"
	var path: String=a.get("out","res://generated/device")
	var mask: bool = a.get("mask","0")=="1"
	if mode=="render" and DisplayServer.get_name()=="headless":
		push_error("Render mode requires the actual target graphics backend and window. Headless is structural validation only.")
		quit(2)
		return
	var fix:=Fixture.new()
	var scene:=fix.make(root,count,attr,shadow,tier)
	if mask: fix.set_mask_mode(scene)
	for name in fix.meshes:
		if fix.meshes[name]==null: checks.append("missing mesh "+name)
	for i in fix.instances.size():
		if fix.instances[i].mesh==null:checks.append("instance mesh missing")
	var view:=root.get_viewport_rid()
	var rec: Array=[]
	if mode=="validate":
		for k in 41:
			var m:=fix.update(k/40.0,tier)
			var center_pixel:=root.get_visible_rect().size*0.5
			var q:=fix.camera.project_position(center_pixel,5.0)
			var p:=fix.camera.unproject_position(q)
			if not q.is_finite() or not p.is_finite(): checks.append("camera projection")
			var ctr:=fix.camera.unproject_position(Vector3.ZERO)
			if not ctr.is_finite() or ctr.distance_to(center_pixel)>1.0: checks.append("camera center")
			if abs(fix.sun.global_basis.z.dot(fix.sun.position.normalized())-1.0)>0.0001:checks.append("sun orientation")
			if m.tiers.values().reduce(func(acc,v):return acc+v,0)!=count:checks.append("tier count")
			rec.append(m)
		var packed:=PackedScene.new()
		if packed.pack(scene)!=OK:checks.append("pack scene")
		var suffix: String = "%s_%d_%s%s%s"%[tier,count,"attr" if attr else "raw","" if shadow else "_noshadow","_mask" if mask else ""]
		var scn_path:="res://generated/scene_%s.tscn"%suffix
		if ResourceSaver.save(packed,scn_path)!=OK:checks.append("save scene")
		var reopened:=ResourceLoader.load(scn_path,"PackedScene",ResourceLoader.CACHE_MODE_IGNORE) as PackedScene
		var node:=reopened.instantiate()
		root.add_child(node)
		if node.get_node_or_null("Camera")==null or node.get_node_or_null("Sun")==null:checks.append("scene reload nodes")
		for k in count:
			var obj:=node.get_node_or_null("Ornament_%03d"%k) as MeshInstance3D
			if obj==null or obj.mesh==null:checks.append("scene reload mesh")
		node.queue_free()
		var fh:=FileAccess.open("res://generated/scene_check_%s.json"%suffix,FileAccess.WRITE)
		fh.store_string(JSON.stringify({"engine":Engine.get_version_info(),"renderer":RenderingServer.get_current_rendering_method(),"display":DisplayServer.get_name(),"tier":tier,"count":count,"attr":attr,"shadow":shadow,"mask":mask,"path":rec,"failures":checks},"\t"))
		print("SCENE_VALIDATION ",tier," ",count," ",checks.size())
		quit(0 if checks.is_empty() else 1)
		return
	if mode!="render":
		quit(3)
		return
	DirAccess.make_dir_recursive_absolute(path)
	RenderingServer.viewport_set_measure_render_time(view,true)
	RenderingServer.set_default_clear_color(Color(0.1,0.11,0.13))
	var frames:=clampi(int(a.get("frames","120")),60,600)
	var capture: bool =a.get("capture","1")=="1"
	for _k in 30:
		await process_frame
		await RenderingServer.frame_post_draw
	var rows:Array=[]
	for k in frames:
		var m:=fix.update(k/float(frames-1),tier)
		var stamp:=Time.get_ticks_usec()
		await process_frame
		await RenderingServer.frame_post_draw
		m["wall_frame_usec"]=Time.get_ticks_usec()-stamp
		m["viewport_cpu_ms"]=RenderingServer.viewport_get_measured_render_time_cpu(view)
		m["viewport_gpu_ms"]=RenderingServer.viewport_get_measured_render_time_gpu(view)
		m["visible_primitives"]=RenderingServer.viewport_get_render_info(view,RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE,RenderingServer.VIEWPORT_RENDER_INFO_PRIMITIVES_IN_FRAME)
		m["shadow_primitives"]=RenderingServer.viewport_get_render_info(view,RenderingServer.VIEWPORT_RENDER_INFO_TYPE_SHADOW,RenderingServer.VIEWPORT_RENDER_INFO_PRIMITIVES_IN_FRAME)
		m["visible_draw_calls"]=RenderingServer.viewport_get_render_info(view,RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE,RenderingServer.VIEWPORT_RENDER_INFO_DRAW_CALLS_IN_FRAME)
		rows.append(m)
		if capture and k in [0,frames/4,frames/2,3*frames/4,frames-1]:
			var im:=root.get_texture().get_image()
			if im==null or im.is_empty():checks.append("capture empty")
			else:im.save_png(path+"/frame_%04d.png"%k)
	var f:=FileAccess.open(path+"/timing.json",FileAccess.WRITE)
	f.store_string(JSON.stringify({"engine":Engine.get_version_info(),"renderer":RenderingServer.get_current_rendering_method(),"driver":RenderingServer.get_current_rendering_driver_name(),"tier":tier,"count":count,"attr":attr,"shadow":shadow,"mask":mask,"frames":rows,"failures":checks},"\t"))
	print("DEVICE_RESULT ",path," ",checks.size())
	quit(0 if checks.is_empty() else 1)
