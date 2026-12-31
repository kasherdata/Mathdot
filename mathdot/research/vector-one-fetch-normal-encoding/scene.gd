extends SceneTree
var opts={}
const M=129
func _initialize():call_deferred("go")
func get_opt(k:String,d:String)->String:return str(opts.get(k,d))
func grid()->ArrayMesh:
	var p=PackedVector3Array()
	var ix=PackedInt32Array()
	for i in M:
		for j in M:p.append(Vector3(.44*(float(i)/128-.5),.38*(float(j)/128-.5),0))
	for i in 128:
		for j in 128:
			var a=i*M+j
			var b=a+M
			ix.append_array(PackedInt32Array([a,b+1,b,a,a+1,b+1]))
	var arr=[]
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX]=p
	arr[Mesh.ARRAY_INDEX]=ix
	var mesh=ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arr,[],{},Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES)
	mesh.custom_aabb=AABB(Vector3(-.30,-.23,-.02),Vector3(.60,.46,.10))
	var q=mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	for i in q.size():
		var v=Vector2(q[i].x/.44+.5,q[i].y/.38+.5)*128.0
		assert(roundi(v.x)==i/M and roundi(v.y)==i%M)
	return mesh
func mat(k:String)->ShaderMaterial:
	var dir=get_opt("assets","")
	var path=dir.path_join(k+".fused.json")
	if not FileAccess.file_exists(path):return null
	var d=JSON.parse_string(FileAccess.get_file_as_string(path))
	assert(d.selected.safe)
	var bytes=FileAccess.get_file_as_bytes(dir.path_join(k+".fused.rgba8"))
	assert(bytes.size()==M*M*4 and FileAccess.get_sha256(dir.path_join(k+".fused.rgba8"))==d.sha256)
	var im=Image.create_from_data(M,M,false,Image.FORMAT_RGBA8,bytes)
	assert(im.get_data()==bytes)
	var row=d.row
	var T=int(row.T)
	assert(T>=1 and T<=17)
	var c=FileAccess.get_file_as_string("res://fused.gdshader")
	c=c.replace("chart_bounds[81]","chart_bounds["+str(T*T)+"]")
	c=c.replace("const int pos_bits=20;","const int pos_bits="+str(12 if k=="ornate" else 20)+";")
	c=c.replace("const int normal_u_bits=6;","const int normal_u_bits="+str(int(row.bu))+";")
	c=c.replace("const int normal_v_bits=6;","const int normal_v_bits="+str(int(row.bv))+";")
	c=c.replace("const int chart_size=16;","const int chart_size="+str(max(1,int(row.B)))+";")
	c=c.replace("const int chart_count=9;","const int chart_count="+str(T)+";")
	var chart={"oct":0,"hemioct":1,"lambert":2,"stereo":3}
	c=c.replace("const int chart_type=2;","const int chart_type="+str(chart[row.method])+";")
	var shader=Shader.new()
	shader.code=c
	var m=ShaderMaterial.new()
	m.shader=shader
	m.set_shader_parameter("fused_tex",ImageTexture.create_from_image(im))
	var co=PackedVector2Array()
	for j in 9:co.append(Vector2(d.meta[1+2*j],d.meta[2+2*j]))
	m.set_shader_parameter("coeff",co)
	m.set_shader_parameter("height_scale",float(d.meta[0]))
	m.set_shader_parameter("residual_scale",Vector2(d.meta[19],d.meta[20]))
	var R=d.basis
	for j in 3:m.set_shader_parameter(["axis_x","axis_y","axis_z"][j],Vector3(R[0][j],R[1][j],R[2][j]))
	var ranges=PackedVector4Array()
	for v in d.bounds:ranges.append(Vector4(v[0],v[1],v[2],v[3]))
	assert(ranges.size()==T*T)
	m.set_shader_parameter("chart_bounds",ranges)
	print(JSON.stringify({"kind":k,"actual_texture_bytes":bytes.size(),"bounds_count":T*T,"metadata_bytes":T*T*16+48,"uniform_count":shader.get_shader_uniform_list().size(),"shader_source_sha256":shader.code.sha256_text(),"template_full_triangles":32768}))
	return m
func ordinary_mat(k:String)->ShaderMaterial:
	var dir=get_opt("assets","")
	var d=JSON.parse_string(FileAccess.get_file_as_string(dir.path_join(k+".ordinary.json")))
	var path=dir.path_join(k+".ordinary.rgba16")
	var b=FileAccess.get_file_as_bytes(path)
	assert(b.size()==M*M*8 and FileAccess.get_sha256(path)==d.sha256)
	var im=Image.create_from_data(M,M,false,Image.FORMAT_RGBA16,b)
	assert(im.get_data()==b)
	var m=ShaderMaterial.new()
	m.shader=load("res://ordinary.gdshader")
	m.set_shader_parameter("direct_tex",ImageTexture.create_from_image(im))
	m.set_shader_parameter("vector_scale",Vector3(d.scale[0],d.scale[1],d.scale[2]))
	print(JSON.stringify({"ordinary":k,"actual_texture_bytes":b.size(),"uniform_count":m.shader.get_shader_uniform_list().size()}))
	return m
func go():
	for a in OS.get_cmdline_user_args():
		var p=a.split("=",true,1)
		if p.size()==2:opts[p[0]]=p[1]
	var mesh=grid()
	var mats={}
	if get_opt("action","validate")=="validate":
		for k in ["ornate","ornate_chip"]:
			var m=mat(k)
			var ordinary=ordinary_mat(k)
			if m==null:print("REFUSE ",k," no selected safe fused candidate")
		quit()
		return
	var k=get_opt("kind","ornate")
	assert(k in ["ornate","ornate_chip"])
	var active=ordinary_mat(k) if get_opt("baseline","0")=="1" else mat(k)
	assert(active!=null)
	mats[k]=active
	var scene=Node3D.new()
	root.add_child(scene)
	root.size=Vector2i(384,384)
	var count=int(get_opt("copies","1"))
	assert(count>=1 and count<=576)
	var side=ceili(sqrt(count))
	for i in count:
		var inst=MeshInstance3D.new()
		inst.mesh=mesh
		inst.material_override=mats[k]
		scene.add_child(inst)
		inst.position=Vector3((i%side)*.56,(i/side)*.50,0)
	var light=DirectionalLight3D.new()
	scene.add_child(light)
	light.rotation_degrees=Vector3(-30,-20,0)
	light.shadow_enabled=get_opt("shadow","1")=="1"
	light.light_energy=1.5
	if light.shadow_enabled:
		var receiver=MeshInstance3D.new()
		var plane=PlaneMesh.new()
		plane.size=Vector2(side*.8,side*.8)
		receiver.mesh=plane
		receiver.rotation.x=PI/2.0
		receiver.position=Vector3((side-1)*.28,(side-1)*.25,-.065)
		var rm=StandardMaterial3D.new()
		rm.albedo_color=Color(.45,.45,.45)
		rm.cull_mode=BaseMaterial3D.CULL_DISABLED
		receiver.material_override=rm
		scene.add_child(receiver)
	var cam=Camera3D.new()
	scene.add_child(cam)
	cam.current=true
	cam.fov=rad_to_deg(2.0*atan(192.0/300.0))
	cam.near=.03
	var center=Vector3((side-1)*.28,(side-1)*.25,.015)
	var dirs=[Vector3(.08,-.12,.79),Vector3(.72,.15,.19),Vector3(-.70,.12,.14),Vector3(.48,-.55,.04)]
	var view=int(get_opt("view","0"))
	assert(view>=0 and view<4)
	for i in 120:
		cam.position=center+dirs[view].rotated(Vector3(0,0,1),.22*sin(TAU*float(i)/119))*max(1.0,side*.8)
		cam.look_at(center,Vector3(0,0,1))
		await process_frame
		await RenderingServer.frame_post_draw
		print(JSON.stringify({"frame":i,"fps":Performance.get_monitor(Performance.TIME_FPS),"primitives":Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME),"buffer":Performance.get_monitor(Performance.RENDER_BUFFER_MEM_USED),"texture":Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED)}))
		if i in [0,39,79,119]:
			assert(root.get_texture().get_image().save_png(get_opt("out","").path_join(k+(".ordinary." if get_opt("baseline","0")=="1" else ".fused.")+str(view)+"."+str(i)+".png"))==OK)
	quit()
