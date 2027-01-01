extends Node3D
const Guide=preload("res://addons/mathdot_hair_motion/hair_guide.gd")
var mannequin: Node3D
var hair: Array=[]
var body: Array=[]
var camera: Camera3D
var clock:=0.0
var static_view:=false
var export_mode:=false
func pose_at(t: float)->Transform3D:
	var stride:=3.0*t*t if t<1 else 3+6*(t-1)-3*pow(t-1,2) if t<2 else 6.0
	var roll:=TAU*(t-2.5) if t>=2.5 and t<3.5 else 0.0
	return Transform3D(Basis(Vector3.UP,.18*sin(t*4))*Basis(Vector3.FORWARD,roll),Vector3(stride,.08*sin(t*9)*clampf((2-t)*2,0,1),.12*sin(t*3)))
func mat(c:Color)->StandardMaterial3D:
	var m:=StandardMaterial3D.new()
	m.albedo_color=c
	m.roughness=.68
	m.cull_mode=BaseMaterial3D.CULL_DISABLED
	return m
func ellipsoid(at:Vector3,radii:Vector3,color:Color)->void:
	var m:=MeshInstance3D.new()
	var s:=SphereMesh.new()
	s.radius=1;s.height=2;s.radial_segments=24;s.rings=16
	s.material=mat(color)
	m.mesh=s;m.position=at;m.scale=radii
	mannequin.add_child(m)
	body.append(m)
func _ready()->void:
	var args:=OS.get_cmdline_user_args()
	export_mode="--export" in args
	static_view="--static" in args
	mannequin=Node3D.new()
	add_child(mannequin)
	ellipsoid(Vector3(0,.12,0),Vector3(.142,.165,.142),Color(.64,.48,.33))
	ellipsoid(Vector3(0,-.09,0),Vector3(.085,.145,.085),Color(.64,.48,.33))
	ellipsoid(Vector3(0,-.34,0),Vector3(.31,.145,.15),Color(.22,.30,.37))
	for i in 9:
		var source:=Path3D.new()
		source.curve=Curve3D.new()
		var offset:float=-.1+.025*i
		var root_z:=sqrt(maxf(0.0,.14*.14-offset*offset-.075*.075))+.003
		for k in 14:
			var t:=float(k)/13
			source.curve.add_point(Vector3(offset*(1+.2*t),.22-.75*t,lerpf(root_z,.24,minf(1,t*5))+.07*sin(t*PI*.8)))
		mannequin.add_child(source)
		var guide=Guide.new()
		guide.enabled=true
		guide.card_width=.036
		guide.round_strand=true
		guide.card_material=mat(Color(.045+.005*i,.016+.003*i,.008))
		guide.wind=Vector3(1.5,0,.5)
		source.add_child(guide)
		hair.append(guide)
	camera=Camera3D.new()
	add_child(camera)
	camera.current=true
	camera.fov=38
	var env:=WorldEnvironment.new()
	env.environment=Environment.new()
	env.environment.background_mode=Environment.BG_COLOR
	env.environment.background_color=Color(.11,.13,.17)
	env.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color=Color(.65,.72,.86)
	env.environment.ambient_light_energy=.55
	add_child(env)
	var sun:=DirectionalLight3D.new()
	sun.rotation_degrees=Vector3(-30,145,0)
	sun.shadow_enabled=true
	sun.light_energy=2.0
	add_child(sun)
	if export_mode:
		_export_frames()
		get_tree().quit()
func _process(delta:float)->void:
	if export_mode:return
	clock=fmod(clock+delta,5)
	mannequin.global_transform=pose_at(clock)
	camera.position=mannequin.position+Vector3(1.7,.45,2.45)
	camera.look_at(mannequin.position+Vector3(0,-.22,0))
	if static_view:
		for guide in hair:
			guide.solver.reset(guide.global_transform)
			guide._update_mesh()
func export_surface(m:MeshInstance3D, color:Color)->Dictionary:
	var a:=m.mesh.surface_get_arrays(0)
	var verts: Array=[]
	var indices=a[Mesh.ARRAY_INDEX]
	for p in a[Mesh.ARRAY_VERTEX]:
		var q:Vector3=m.global_transform*p-mannequin.position
		verts.append([q.x,q.y,q.z])
	if indices==null or indices.is_empty():indices=range(verts.size())
	return {"verts":verts,"indices":Array(indices),"color":[color.r,color.g,color.b]}
func _export_frames()->void:
	var frames: Array=[]
	for tick in range(1,601):
		var t:=tick/120.0
		mannequin.global_transform=pose_at(t)
		for guide in hair:
			guide.solver.wind=guide.wind
			guide.solver.advance(1.0/120,guide.global_transform)
		if tick not in [120,240,390,600]:continue
		var bodies: Array=[]
		var animated: Array=[]
		var static_cards:Array=[]
		for m in body:bodies.append(export_surface(m,m.mesh.surface_get_material(0).albedo_color))
		for guide in hair:
			guide._update_mesh()
			animated.append(export_surface(guide.display,guide.card_material.albedo_color))
			var saved:PackedVector3Array=guide.solver.x.duplicate()
			for i in guide.guide_points.size():guide.solver.x[i]=guide.global_transform*guide.guide_points[i]
			guide._update_mesh()
			static_cards.append(export_surface(guide.display,guide.card_material.albedo_color))
			guide.solver.x=saved
		frames.append({"time":t,"body":bodies,"animated":animated,"static":static_cards})
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://visual_data"))
	var file:=FileAccess.open("res://visual_data/frames.json",FileAccess.WRITE)
	file.store_string(JSON.stringify(frames));file.close()
	print("HAIR VISUAL frames=",frames.size()," actual ribbons=",hair.size())
