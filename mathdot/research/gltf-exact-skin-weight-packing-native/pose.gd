extends SceneTree
func collect(n:Node, kind:String)->Node:
	if kind=="mesh" and n is MeshInstance3D:return n
	if kind=="skeleton" and n is Skeleton3D:return n
	for ch in n.get_children():
		var x=collect(ch,kind)
		if x!=null:return x
	return null
func trial(opt:bool, shift:float)->Dictionary:
	var v=SubViewport.new();v.size=Vector2i(512,512);v.own_world_3d=true;v.render_target_update_mode=SubViewport.UPDATE_ALWAYS
	root.add_child(v)
	var env=WorldEnvironment.new();env.environment=Environment.new();env.environment.background_mode=Environment.BG_COLOR;env.environment.background_color=Color(0,0,0)
	v.add_child(env)
	var cam=Camera3D.new();cam.projection=Camera3D.PROJECTION_ORTHOGONAL;cam.size=4.;cam.position=Vector3(shift+.5,.5,5);v.add_child(cam);cam.current=true
	var doc=GLTFDocument.new()
	if opt:doc.set("mathdot_exact_skin_weight_packing",true)
	var state=GLTFState.new()
	var err=doc.append_from_file("res://u16.glb",state)
	if err!=OK:return {"error":err}
	var n=doc.generate_scene(state);v.add_child(n)
	var m:MeshInstance3D=collect(n,"mesh")
	var sk:Skeleton3D=collect(n,"skeleton")
	if m==null or sk==null:return {"error":"missing nodes"}
	sk.keep_volume=false
	var mat=StandardMaterial3D.new();mat.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED;mat.albedo_color=Color(0,1,0);mat.cull_mode=BaseMaterial3D.CULL_DISABLED
	m.material_override=mat
	m.custom_aabb=AABB(Vector3(-5,-5,-5),Vector3(1015,10,10))
	var parents=[]
	for i in sk.get_bone_count():
		parents.append(sk.get_bone_parent(i))
		if sk.get_bone_parent(i)<0:sk.set_bone_pose_position(i,sk.get_bone_pose_position(i)+Vector3(shift,0,0))
	var a=m.mesh.surface_get_arrays(0)
	var sum_codes=0
	for i in 8:sum_codes+=roundi(a[Mesh.ARRAY_WEIGHTS][i]*65535)
	for j in 18:
		await process_frame;await RenderingServer.frame_post_draw
	var im=v.get_texture().get_image()
	var maskcount=0;var xx=0.0;var yy=0.0
	var minx=512;var maxx=-1
	for y in 512:
		for x in 512:
			var c=im.get_pixel(x,y)
			if c.g>.5 and c.r<.3 and c.b<.3:
				maskcount+=1;xx+=x;yy+=y;minx=min(minx,x);maxx=max(maxx,x)
	var r={"opt":opt,"shift":shift,"code_sum":sum_codes,"count":maskcount,"centroid_x":xx/max(1,maskcount),"centroid_y":yy/max(1,maskcount),"min_x":minx,"max_x":maxx,"parents":parents,"keep_volume":sk.keep_volume}
	v.queue_free()
	await process_frame
	return r
func run():
	var rows=[]
	var has_feature=false
	for p in GLTFDocument.new().get_property_list():
		if p.name=="mathdot_exact_skin_weight_packing":has_feature=true
	for enable in [false,true]:
		if enable and not has_feature:continue
		for shift in [0.0,1000.0]:
			rows.append(await trial(enable,shift))
	print("NATIVE_SKIN_GPU ",JSON.stringify({"feature":has_feature,"rows":rows}))
	quit()
func _initialize():
	call_deferred("run")
