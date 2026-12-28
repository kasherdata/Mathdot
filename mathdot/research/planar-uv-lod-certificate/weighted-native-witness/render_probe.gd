extends SceneTree
var viewport:SubViewport
var mi:MeshInstance3D
var mat:StandardMaterial3D
func mesh_for(row:Dictionary,inds:Array)->ArrayMesh:
	var a=[];a.resize(Mesh.ARRAY_MAX)
	var ps=PackedVector3Array();var uv=PackedVector2Array();var norms=PackedVector3Array()
	for p in row.positions:ps.append(Vector3(p[0],p[1],p[2]));norms.append(Vector3(0,0,1))
	for q in row.uvs:uv.append(Vector2(q[0],q[1]))
	a[Mesh.ARRAY_VERTEX]=ps;a[Mesh.ARRAY_NORMAL]=norms;a[Mesh.ARRAY_TEX_UV]=uv;a[Mesh.ARRAY_INDEX]=PackedInt32Array(inds)
	var m=ArrayMesh.new();m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a)
	return m
func capture(row:Dictionary,inds:Array,name:String)->void:
	mi.mesh=mesh_for(row,inds)
	for i in 5:
		await process_frame;await RenderingServer.frame_post_draw
	var im=viewport.get_texture().get_image()
	if im.save_png("res://"+name+".png")!=OK:push_error("capture failed")
func run():
	var list=JSON.parse_string(FileAccess.get_file_as_string("res://weighted-dump.json"))
	var rows={}
	for row in list:rows[row.family]=row
	viewport=SubViewport.new();viewport.size=Vector2i(512,512);viewport.own_world_3d=true;viewport.render_target_update_mode=SubViewport.UPDATE_ALWAYS
	root.add_child(viewport)
	var env=WorldEnvironment.new();env.environment=Environment.new();env.environment.background_mode=Environment.BG_COLOR;env.environment.background_color=Color.BLACK;viewport.add_child(env)
	var cam=Camera3D.new();cam.projection=Camera3D.PROJECTION_ORTHOGONAL;cam.size=34.;cam.position=Vector3(16,16,50);viewport.add_child(cam);cam.current=true
	mi=MeshInstance3D.new();viewport.add_child(mi)
	mat=StandardMaterial3D.new();mat.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED;mat.cull_mode=BaseMaterial3D.CULL_DISABLED;mat.texture_filter=BaseMaterial3D.TEXTURE_FILTER_LINEAR
	mi.material_override=mat
	for c in [["localized",1,"1.0"],["smooth",2,"4.0"],["high_freq",3,"1.0"],["diagonal",3,"1.0"]]:
		var family:String=c[0];var li:int=c[1];var weight:String=c[2]
		var old:Dictionary=rows[family+"_baseline"];var new:Dictionary=rows[family+"_uv_"+weight]
		if old.lods[li].indices.size()!=new.lods[li].indices.size():push_error("unmatched triangle counts");quit(1);return
		for typ in ["checker","smooth"]:
			mat.albedo_texture=ImageTexture.create_from_image(Image.load_from_file("res://"+typ+".png"))
			await capture(old,old.base_indices,family+"-"+typ+"-full")
			await capture(old,old.lods[li].indices,family+"-"+typ+"-old")
			await capture(new,new.lods[li].indices,family+"-"+typ+"-new")
	print("UV_GPU_PAIRED captures=24")
	quit()
func _initialize():call_deferred("run")
