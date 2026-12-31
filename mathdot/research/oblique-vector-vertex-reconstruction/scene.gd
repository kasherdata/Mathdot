extends SceneTree
var opts={}
const M=129
const N=128
var manifest={}
func _initialize():call_deferred("go")
func option(k:String,d:String)->String:return str(opts.get(k,d))
func read_image(k:String,suffix:String,fmt:int,w:int,h:int)->Image:
	var path=option("textures","").path_join(k+suffix)
	var data=FileAccess.get_file_as_bytes(path)
	assert(data.size()>0)
	var im=Image.create_from_data(w,h,false,fmt,data)
	assert(im!=null and not im.is_empty() and im.get_data()==data)
	return im
func grid()->ArrayMesh:
	var p=PackedVector3Array()
	var ix=PackedInt32Array()
	for i in M:
		for j in M:
			p.append(Vector3(.44*(float(i)/N-.5),.38*(float(j)/N-.5),0))
	for i in N:
		for j in N:
			var a=i*M+j
			var b=(i+1)*M+j
			var c=b+1
			var d=a+1
			ix.append_array(PackedInt32Array([a,c,b,a,d,c]))
	var arr=[]
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX]=p
	arr[Mesh.ARRAY_INDEX]=ix
	var mesh=ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arr,[],{},Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES)
	mesh.custom_aabb=AABB(Vector3(-.30,-.23,-.02),Vector3(.60,.46,.10))
	var q=mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	assert(q.size()==M*M)
	var max_error=0.0
	for k in q.size():
		var a=Vector2(q[k].x/.44+.5,q[k].y/.38+.5)*128.0
		assert(roundi(a.x)==k/M and roundi(a.y)==k%M)
		max_error=max(max_error,q[k].distance_to(p[k]))
	print(JSON.stringify({"template":true,"format":mesh.surface_get_format(0),"vertices":q.size(),"triangles":ix.size()/3,"max_template_decode_error":max_error,"coordinate_mismatches":0}))
	return mesh
func full(k:String)->ArrayMesh:
	var f=FileAccess.open(option("meshes","").path_join(k+".ref.meshbin"),FileAccess.READ)
	assert(f!=null)
	var nv=f.get_32()
	var nt=f.get_32()
	assert(nv==M*M and nt==32768)
	var p=PackedVector3Array()
	var n=PackedVector3Array()
	var ix=PackedInt32Array()
	var t=PackedFloat32Array()
	for i in nv:p.append(Vector3(f.get_float(),f.get_float(),f.get_float()))
	for i in nv:
		var a=Vector3(f.get_float(),f.get_float(),f.get_float())
		n.append(a)
		var b=a.cross(Vector3.UP if abs(a.y)<.8 else Vector3.RIGHT).normalized()
		t.append_array(PackedFloat32Array([b.x,b.y,b.z,1.0]))
	for i in nt*3:ix.append(f.get_32())
	var arr=[]
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX]=p
	arr[Mesh.ARRAY_NORMAL]=n
	arr[Mesh.ARRAY_TANGENT]=t
	arr[Mesh.ARRAY_INDEX]=ix
	var mesh=ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arr,[],{},Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES)
	var a=mesh.surface_get_arrays(0)
	assert(a[Mesh.ARRAY_VERTEX].size()==nv and a[Mesh.ARRAY_NORMAL].size()==nv)
	var pe=0.0
	var ne=0.0
	for i in nv:
		pe=max(pe,p[i].distance_to(a[Mesh.ARRAY_VERTEX][i]))
		ne=max(ne,rad_to_deg(acos(clamp(n[i].dot(a[Mesh.ARRAY_NORMAL][i].normalized()),-1.0,1.0))))
	print(JSON.stringify({"native":k,"format":mesh.surface_get_format(0),"vertices":nv,"triangles":nt,"position_max":pe,"normal_max_deg_float32":ne}))
	return mesh
func material(k:String,mode:int)->ShaderMaterial:
	var row=manifest[k]
	var m=ShaderMaterial.new()
	m.shader=Shader.new()
	var src=FileAccess.get_file_as_string("res://vertex.gdshader")
	m.shader.code=src.replace("uniform int mode=0;", "const int mode="+str(mode)+";").replace("uniform int bits_per_vertex=12;", "const int bits_per_vertex="+str(int(row.bits))+";")
	assert(m.shader!=null)
	if mode==0 or mode==1:
		m.set_shader_parameter("packed_tex",ImageTexture.create_from_image(read_image(k,".packed.rgba8",Image.FORMAT_RGBA8,256,int(row.packed.bytes)/1024)))
	if mode==4 or mode==5:
		m.set_shader_parameter("packed_tex",ImageTexture.create_from_image(read_image(k,".regular",Image.FORMAT_RG8 if int(row.bits)==12 else Image.FORMAT_RGBA8,M,M)))
	if mode==1 or mode==5:
		m.set_shader_parameter("normal_tex",ImageTexture.create_from_image(read_image(k,".normal.rg8",Image.FORMAT_RG8,M,M)))
	if mode==2:
		m.set_shader_parameter("direct_tex",ImageTexture.create_from_image(read_image(k,".direct.rgba_half",Image.FORMAT_RGBAH,M,M)))
	var c=PackedVector2Array()
	for v in row.coeff:c.append(Vector2(v[0],v[1]))
	m.set_shader_parameter("coeff",c)
	m.set_shader_parameter("height_scale",float(row.scale))
	m.set_shader_parameter("residual_scale",Vector2(row.residual_scale[0],row.residual_scale[1]))
	return m
func go():
	for s in OS.get_cmdline_user_args():
		var v=s.split("=",true,1)
		if v.size()==2:opts[v[0]]=v[1]
	var rows=JSON.parse_string(FileAccess.get_file_as_string(option("textures","").path_join("manifest.json")))
	assert(rows is Array)
	for r in rows:manifest[r.kind]=r
	var template=grid()
	if option("action","validate")=="validate":
		var dir=option("out","")
		assert(dir!="")
		var path=dir.path_join("template.res")
		assert(ResourceSaver.save(template,path)==OK)
		print(JSON.stringify({"template_res_bytes":FileAccess.get_file_as_bytes(path).size()}))
		for k in ["ornate","ornate_chip"]:
			var mesh=full(k)
			var m=material(k,0)
			for md in [1,2,3,4,5]:
				var mm=material(k,md)
				assert(mm.shader.code.contains("normal_at"))
			assert(m.shader.code.contains("normal_at"))
			var p=dir.path_join(k+".native.res")
			assert(ResourceSaver.save(mesh,p)==OK)
			print(JSON.stringify({"native_res_bytes":FileAccess.get_file_as_bytes(p).size(),"kind":k,"uniforms_reported":m.shader.get_shader_uniform_list().size(),"dummy_renderer":RenderingServer.get_current_rendering_method()}))
		quit()
		return
	var mode=int(option("mode","0"))
	var k=option("kind","ornate")
	var count=int(option("copies","1"))
	assert(mode>=0 and mode<=5 and count>=1 and count<=576 and (manifest.has(k) or k=="mixed"))
	var scene=Node3D.new()
	root.add_child(scene)
	root.size=Vector2i(384,384)
	var mesh_by_kind={}
	var mat_by_kind={}
	var kinds=["ornate","ornate_chip"] if k=="mixed" else [k]
	assert(k!="mixed" or count>=2)
	for kk in kinds:
		mesh_by_kind[kk]=full(kk) if mode==3 else template
		mat_by_kind[kk]=material(kk,mode)
	var side=ceili(sqrt(count))
	for i in count:
		var inst=MeshInstance3D.new()
		var kk=kinds[i%kinds.size()]
		inst.mesh=mesh_by_kind[kk]
		inst.material_override=mat_by_kind[kk]
		scene.add_child(inst)
		inst.position=Vector3((i%side)*.56,(i/side)*.50,0)
	var light=DirectionalLight3D.new()
	scene.add_child(light)
	light.rotation_degrees=Vector3(-30,-20,0)
	light.shadow_enabled=option("shadow","1")=="1"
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
	var view=int(option("view","0"))
	assert(view>=0 and view<4)
	for i in range(120):
		cam.position=center+dirs[view].rotated(Vector3(0,0,1),.22*sin(TAU*float(i)/119))*max(1.0,side*.8)
		cam.look_at(center,Vector3(0,0,1))
		await process_frame
		await RenderingServer.frame_post_draw
		print(JSON.stringify({"frame":i,"fps":Performance.get_monitor(Performance.TIME_FPS),"primitives":Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME),"buffer":Performance.get_monitor(Performance.RENDER_BUFFER_MEM_USED),"texture":Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED)}))
		if i in [0,39,79,119]:
			assert(root.get_texture().get_image().save_png(option("out","").path_join(k+"."+str(mode)+"."+str(view)+"."+str(i)+".png"))==OK)
	quit()
