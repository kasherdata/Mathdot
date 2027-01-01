extends Node3D
const Fixture=preload("res://fixture.gd")
const Graph=preload("res://surface_graph.gd")
const Reference=preload("res://liquid_reference.gd")
var graph:RefCounted
var solver:Node
var material:ShaderMaterial
var wet_image:Image
var wet_texture:ImageTexture
var droplets:MultiMesh
var camera:Camera3D
var source:MeshInstance3D
var reference_mode:=false
var t:=0.
var accum:=0.
var active:=true
var record:FileAccess
var args:=OS.get_cmdline_user_args()
var render_us:=0
var render_peak:=0
var count:=0
var effects:=0
var top:int
var pool_cell:int
var wall:int
var max_ticks:=1800
var extraction_us:=0
var upload_us:=0
var initial_mass:=0.0
func _ready():
	reference_mode=args.has("--reference")
	if not reference_mode and not ClassDB.class_exists("MathdotSurfaceLiquids3D"):
		push_error("Native MathdotSurfaceLiquids3D absent; reference must be explicit.");get_tree().quit(2);return
	var fixture:=Fixture.new()
	source=MeshInstance3D.new();source.mesh=fixture.make_geometry();add_child(source)
	graph=Graph.new()
	if not graph.from_scene(self,[source],1,true):
		push_error(graph.error);get_tree().quit(3);return
	print("GRAPH cells=",graph.centers.size()," links=",graph.kinds.size()," drip_links=",graph.kinds.count(2)," vertices=",graph.points.size())
	if reference_mode:solver=Reference.new()
	else:solver=ClassDB.instantiate("MathdotSurfaceLiquids3D")
	add_child(solver);solver.automatic=not reference_mode and not args.has("--manual")
	solver.evaporation_scale=0.0
	if not graph.configure(solver):active=false;push_error("Graph configuration refused");get_tree().quit(4);return
	var overlay:=MeshInstance3D.new();overlay.mesh=graph.overlay()
	wet_image=Image.create_from_data(256,ceili(graph.points.size()/256.0),false,Image.FORMAT_RGBA8,solver.get_vertex_rgba8())
	wet_texture=ImageTexture.create_from_image(wet_image)
	material=ShaderMaterial.new();material.shader=preload("res://liquid.gdshader");material.set_shader_parameter("wet_atlas",wet_texture)
	overlay.material_override=material;overlay.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF;add_child(overlay)
	droplets=MultiMesh.new();droplets.transform_format=MultiMesh.TRANSFORM_3D;droplets.use_colors=true
	var sphere:=SphereMesh.new();sphere.radius=.5;sphere.height=1;sphere.radial_segments=8;sphere.rings=4
	var mat:=StandardMaterial3D.new();mat.vertex_color_use_as_albedo=true;mat.roughness=.14
	sphere.material=mat;droplets.mesh=sphere;droplets.instance_count=512;droplets.visible_instance_count=0
	droplets.custom_aabb=AABB(Vector3(-3,-1,-4),Vector3(6,5,10))
	var mi:=MultiMeshInstance3D.new();mi.multimesh=droplets;add_child(mi)
	var floor_box:=MeshInstance3D.new();var floor_mesh:=BoxMesh.new();floor_mesh.size=Vector3(14,.18,14)
	floor_box.mesh=floor_mesh;floor_box.position.y=-.17
	var floor_mat:=StandardMaterial3D.new();floor_mat.albedo_color=Color(.28,.27,.24);floor_mat.roughness=.92;floor_box.material_override=floor_mat;add_child(floor_box)
	camera=Camera3D.new();camera.fov=40;add_child(camera);camera.current=true
	camera.position=Vector3(3,4.0,4.0) if args.has("--close") else Vector3(7,9,8)
	camera.look_at(Vector3(0,.65,.55))
	var sun:=DirectionalLight3D.new();sun.rotation_degrees=Vector3(-45,-35,0);sun.light_energy=1.4;sun.shadow_enabled=true;add_child(sun)
	var env:=WorldEnvironment.new();env.environment=Environment.new();env.environment.background_mode=Environment.BG_COLOR;env.environment.background_color=Color(.23,.29,.35);env.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR;env.environment.ambient_light_color=Color(.7,.8,.9);env.environment.ambient_light_energy=.75;add_child(env)
	top=graph.nearest_cell(Vector3(0,Fixture.STEPS*Fixture.RISE,Fixture.TOP_Z+.11))
	pool_cell=graph.nearest_cell(Vector3(.65,0,Fixture.TOP_Z+Fixture.STEPS*Fixture.TREAD+1.1))
	wall=graph.nearest_cell(Vector3(.65,2.08,Fixture.TOP_Z+Fixture.STEPS*Fixture.TREAD+1.55))
	if top<0 or pool_cell<0 or wall<0:push_error("Authored source missing");get_tree().quit(5);return
	for a in args:
		if a.begins_with("--record="):
			record=FileAccess.open(a.trim_prefix("--record="),FileAccess.WRITE)
	if record:
		var p:Array=[];var normal:Array=[]
		for v in graph.points:p.append_array([v.x,v.y,v.z])
		for v in graph.normals:normal.append_array([v.x,v.y,v.z])
		record.store_line(JSON.stringify({"points":p,"normals":normal,"tri":Array(graph.tri_vertices),"tags":Array(graph.tags),"camera":[camera.position.x,camera.position.y,camera.position.z],"target":[0,.65,.55],"floor":-.08}))
	solver.snapshot_changed.connect(_update)
	solver.oil_effect_requested.connect(func(_cell,_litres):effects+=1)
	if args.has("--short"):max_ticks=180
	if args.has("--dry"):solver.evaporation_scale=1.0
	_update()
func _physics_process(dt:float):
	if not active or solver==null:return
	t+=dt
	# 9 litres main stairway flow over 1 second; harmless colored wall potion and other material swatches.
	if t<=1.:solver.pour(top,2,9.*dt)
	if t>=.3 and t<1.3:solver.pour(wall,3,1.5*dt)
	if t>.1 and t-dt<=.1:
		solver.pour(pool_cell,1,.25)
		var c:int=graph.nearest_cell(Vector3(-.65,0,1.4))
		if c>=0:solver.pour(c,0,.2)
		var red:int=graph.nearest_cell(Vector3(-.78,0,2.15))
		if red>=0:solver.pour(red,4,.14)
	if t>2 and t-dt<=2:solver.request_oil_effect(pool_cell)
	# Explicit foot transport only; no collision or game player motion.
	if t>6.0 and t<12.0 and int(t*5)!=int((t-dt)*5):
		var c:int=graph.nearest_cell(Vector3(.6,0,1.6+(t-8)*.12))
		if c>=0:solver.foot_contact(0,c,.18,.55)
	if not solver.automatic:
		accum+=dt
		while accum+1e-8>=1.0/30.0:
			solver.advance(1);accum-=1.0/30.0
	if args.has("--once") and solver.get_ticks()>=max_ticks:
		active=false
		var ledger:PackedFloat64Array=solver.get_ledger()
		var depth:PackedFloat64Array=solver.get_volumes()
		var pool:=0.;var error:=0.
		for i in graph.centers.size():
			if graph.centers[i].y<.09:pool+=depth[i*5+2]
		for k in 5:
			var a:=k*5
			if ledger[a]>0:error=maxf(error,absf(ledger[a]-ledger[a+1]-ledger[a+2]-ledger[a+3]-ledger[a+4])/ledger[a])
		print("DEMO ticks=",solver.get_ticks()," rain_pool_fraction=",pool/maxf(ledger[10],1e-9)," max_ledger_error=",error," oil_event=",effects," renderer_mean_ms=",float(render_us)/maxi(count,1)/1000.," peak_ms=",render_peak/1000.," reference_extraction_mean_ms=",float(extraction_us)/maxi(count,1)/1000.," upload_mean_ms=",float(upload_us)/maxi(count,1)/1000.)
		if record:record.close()
		droplets.mesh=null
		get_tree().quit(0 if error<.02 else 1)
func _update():
	var start:=Time.get_ticks_usec()
	var bytes:PackedByteArray=solver.get_vertex_rgba8()
	var drops:PackedFloat32Array=solver.get_drips()
	var split:=Time.get_ticks_usec()
	extraction_us+=split-start
	# One texture update; real native worker computes vertex colors.
	wet_image.set_data(256,ceili(graph.points.size()/256.0),false,Image.FORMAT_RGBA8,bytes)
	wet_texture.update(wet_image)
	var nd:=mini(512,drops.size()/7)
	var buffer:=PackedFloat32Array();buffer.resize(512*16)
	for i in nd:
		var j:=i*7;var b:=i*16
		var d:=drops[j+3]*2.0
		buffer[b]=d;buffer[b+3]=drops[j]
		buffer[b+5]=d;buffer[b+7]=drops[j+1]
		buffer[b+10]=d;buffer[b+11]=drops[j+2]
		buffer[b+12]=drops[j+4];buffer[b+13]=drops[j+5];buffer[b+14]=drops[j+6];buffer[b+15]=1
	droplets.buffer=buffer;droplets.visible_instance_count=nd
	var finished:=Time.get_ticks_usec();upload_us+=finished-split
	var cost:=finished-start;render_us+=cost;render_peak=maxi(render_peak,cost);count+=1
	if record and solver.get_ticks()%3==0:
		record.store_line(JSON.stringify({"tick":solver.get_ticks(),"wet":Marshalls.raw_to_base64(bytes),"drops":Array(drops)}))
