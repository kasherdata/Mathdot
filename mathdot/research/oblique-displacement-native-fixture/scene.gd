extends SceneTree
const KINDS=["ornate","ornate_chip"]
const METHODS=["ref","global","chart","vector12","vector_budget","svd_budget","native_budget","meshopt_q16"]
var assets=""
var mode="validate"
var kind="ornate"
var method="global"
var camera_id=0
var pose=0.0
var copies=1
var frames=120
var target_dir=""
func _initialize():
	call_deferred("go")
func vec(f:FileAccess)->Vector3:
	return Vector3(f.get_float(),f.get_float(),f.get_float())
func read_mesh(k:String,m:String)->ArrayMesh:
	var f=FileAccess.open(assets.path_join(k+"."+m+".meshbin"),FileAccess.READ)
	assert(f!=null)
	var nv=f.get_32()
	var nt=f.get_32()
	assert(nv>0 and nv<=16641 and nt>0 and nt<=32768)
	assert(f.get_length()==8+nv*24+nt*12)
	var p=PackedVector3Array()
	var n=PackedVector3Array()
	var ix=PackedInt32Array()
	p.resize(nv)
	n.resize(nv)
	ix.resize(nt*3)
	for i in nv:
		p[i]=vec(f)
		assert(p[i].is_finite())
	for i in nv:
		n[i]=vec(f)
		assert(n[i].is_finite() and abs(n[i].length()-1.0)<0.001)
	for i in nt*3:
		ix[i]=f.get_32()
		assert(ix[i]>=0 and ix[i]<nv)
	var a=[]
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX]=p
	a[Mesh.ARRAY_NORMAL]=n
	a[Mesh.ARRAY_INDEX]=ix
	var mesh=ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a)
	assert(mesh.get_surface_count()==1)
	assert(mesh.surface_get_array_len(0)==nv and mesh.surface_get_array_index_len(0)==3*nt)
	var b=mesh.get_aabb()
	for q in p:
		assert(q.x>=b.position.x-1e-6 and q.y>=b.position.y-1e-6 and q.z>=b.position.z-1e-6)
		assert(q.x<=b.end.x+1e-6 and q.y<=b.end.y+1e-6 and q.z<=b.end.z+1e-6)
	return mesh
func go():
	for s in OS.get_cmdline_user_args():
		var x=s.split("=",true,1)
		if x.size()!=2:
			continue
		match x[0]:
			"assets": assets=x[1]
			"mode": mode=x[1]
			"kind": kind=x[1]
			"method": method=x[1]
			"camera": camera_id=int(x[1])
			"pose": pose=float(x[1])
			"copies": copies=int(x[1])
			"frames": frames=int(x[1])
			"out": target_dir=x[1]
	assert(assets!="" and KINDS.has(kind) and METHODS.has(method))
	assert(camera_id>=0 and camera_id<4 and pose>=0 and pose<=1 and copies>=1 and copies<=576 and frames>=1 and frames<=600)
	if mode=="validate":
		for k in KINDS:
			for m in METHODS:
				var mesh=read_mesh(k,m)
				var a=mesh.surface_get_arrays(0)
				var row={"kind":k,"method":m,"vertices":mesh.surface_get_array_len(0),"triangles":mesh.surface_get_array_index_len(0)/3,"surface_format":mesh.surface_get_format(0),"aabb":str(mesh.get_aabb()),"expanded_bytes_no_header":24*mesh.surface_get_array_len(0)+12*mesh.surface_get_array_index_len(0)}
				if target_dir!="":
					var path=target_dir.path_join(k+"."+m+".res")
					assert(ResourceSaver.save(mesh,path)==OK)
					var loaded=ResourceLoader.load(path) as ArrayMesh
					assert(loaded!=null and loaded.surface_get_array_len(0)==mesh.surface_get_array_len(0) and loaded.surface_get_array_index_len(0)==mesh.surface_get_array_index_len(0))
					row["resource_file_bytes"]=FileAccess.get_file_as_bytes(path).size()
				print(JSON.stringify(row))
		quit()
		return
	var scene=Node3D.new()
	root.add_child(scene)
	root.size=Vector2i(384,384)
	var mat=StandardMaterial3D.new()
	mat.albedo_color=Color(.7,.62,.47)
	mat.roughness=.28
	mat.metallic=.2
	mat.cull_mode=BaseMaterial3D.CULL_DISABLED
	var mesh=read_mesh(kind,method)
	var side=ceili(sqrt(float(copies)))
	var panels:Array[MeshInstance3D]=[]
	for i in copies:
		var inst=MeshInstance3D.new()
		inst.mesh=mesh
		inst.material_override=mat
		scene.add_child(inst)
		inst.position=Vector3((i%side)*.56,(i/side)*.50,0)
		panels.append(inst)
	var light=DirectionalLight3D.new()
	scene.add_child(light)
	light.rotation_degrees=Vector3(-30,-20,0)
	light.light_energy=1.5
	var env=WorldEnvironment.new()
	env.environment=Environment.new()
	env.environment.background_mode=Environment.BG_COLOR
	env.environment.background_color=Color(.05,.05,.05)
	env.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color=Color(.4,.4,.4)
	env.environment.ambient_light_energy=.3
	scene.add_child(env)
	var cam=Camera3D.new()
	scene.add_child(cam)
	cam.current=true
	cam.fov=rad_to_deg(2.0*atan(192.0/300.0))
	cam.near=.03
	cam.far=100
	var dirs=[Vector3(.08,-.12,.79),Vector3(.72,.15,.19),Vector3(-.70,.12,.14),Vector3(.48,-.55,.04)]
	var center=Vector3((side-1)*.28,(side-1)*.25,.015)
	for i in 12+frames:
		var t=pose if mode=="shot" else float(i%120)/119.0
		var aa=.17*sin(TAU*t)
		var rot=Basis(Vector3.UP,aa)
		var shear=Basis(Vector3(1,0,0),Vector3(.07*t,1,0),Vector3(0,.03*t,.95+.1*t))
		for panel in panels:
			panel.basis=rot*shear
		cam.position=center+dirs[camera_id].rotated(Vector3(0,0,1),.22*sin(TAU*t))*max(1.0,side*.8)
		cam.look_at(center,Vector3(0,0,1))
		await process_frame
		await RenderingServer.frame_post_draw
		if i>=12 and mode=="bench":
			print(JSON.stringify({"frame":i-12,"fps":Performance.get_monitor(Performance.TIME_FPS),"draw_calls":Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME),"primitives":Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME),"video_mem":Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED),"buffer_mem":Performance.get_monitor(Performance.RENDER_BUFFER_MEM_USED)}))
	if mode=="shot":
		assert(target_dir!="")
		assert(root.get_texture().get_image().save_png(target_dir.path_join(kind+"."+method+"."+str(camera_id)+"."+str(pose)+".png"))==OK)
	quit()
