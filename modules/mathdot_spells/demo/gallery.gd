extends Node3D
const Spell=preload("spell_fx.gd")
var spells:Array=[]
var mode:="day"
var reference:=false
var capture:=false
var selected:=-1
var output:Array=[]
var sun:DirectionalLight3D
var env:WorldEnvironment
var timer:=0.0
func _ready():
	var args:=OS.get_cmdline_user_args()
	reference="--reference" in args;capture="--capture" in args
	if "--night" in args:mode="night"
	elif "--dungeon" in args:mode="dungeon"
	for arg in args:
		if arg.begins_with("--kind="):selected=int(arg.substr(7))
	env=WorldEnvironment.new();env.environment=Environment.new();add_child(env)
	env.environment.background_mode=Environment.BG_COLOR
	env.environment.background_color=Color(.12,.19,.28) if mode=="day" else Color(.015,.025,.04)
	env.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color=Color(.75,.8,.86) if mode=="day" else Color(.2,.24,.32)
	env.environment.ambient_light_energy=.55 if mode=="day" else .12
	env.environment.glow_enabled=true
	sun=DirectionalLight3D.new();add_child(sun);sun.rotation_degrees=Vector3(-45,-25,0)
	sun.light_color=Color(1,.95,.85) if mode=="day" else Color(.5,.65,1)
	sun.light_energy=2.0 if mode=="day" else .12 if mode=="night" else 0.0
	var floor_mat:=StandardMaterial3D.new();floor_mat.albedo_color=Color(.33,.34,.36);floor_mat.roughness=.85
	var indices:Array=range(12) if selected<0 else [selected]
	for i in indices:
		var origin:=Vector3.ZERO if selected>=0 else Vector3((i%4-1.5)*4.5,0,(floori(i/4.0)-1)*4.0)
		var plane:=PlaneMesh.new();plane.size=Vector2(4.2,3.8)
		plane.subdivide_width=14;plane.subdivide_depth=14
		var floor_mesh:=MeshInstance3D.new();floor_mesh.mesh=plane;floor_mesh.material_override=floor_mat;add_child(floor_mesh);floor_mesh.position=origin
		if mode=="dungeon":
			var wall:=MeshInstance3D.new();var box:=BoxMesh.new();box.size=Vector3(4.2,2,.2);wall.mesh=box
			wall.material_override=floor_mat;add_child(wall);wall.position=origin+Vector3(0,1,-1.8)
		var marker:=MeshInstance3D.new();var pillar:=CylinderMesh.new();pillar.height=.65;pillar.top_radius=.2;pillar.bottom_radius=.25
		marker.mesh=pillar;marker.material_override=floor_mat;add_child(marker);marker.position=origin+Vector3(1.0,.325,.4)
		var s:=Spell.new();s.kind=i;s.quality=2;s.allow_reference=reference
		s.cast_shadows=("--shadows" in args);s.position=origin;add_child(s)
		if not s.prepare() or not s.start_spell(i+17,.35,.2,.16,.75,true):
			push_error(s.last_error);get_tree().quit(1);return
		spells.append(s)
		var label:=Label3D.new();label.text=Spell.NAMES[i];label.position=origin+Vector3(0,1.7,.15);label.pixel_size=.004;label.billboard=BaseMaterial3D.BILLBOARD_ENABLED;add_child(label)
	# Gallery viewing; single-kind demo follows a 14m camera or close-up.
	var camera:=Camera3D.new();add_child(camera)
	var dist:=3.0 if "--close" in args else 14.0
	camera.position=Vector3(dist*.85,dist*.5,dist*.52) if selected==2 else Vector3(0,dist*.5,dist);camera.look_at(Vector3(0,.65,0));camera.current=true;camera.fov=40
	if capture:
		capture_samples()
	else:
		set_process(true)

func capture_samples():
	var last:=0.0
	for target in [.2,.46,.63,.95]:
		for s in spells:s.advance_seconds(target-last)
		last=target
		var records:Array=[]
		for s in spells:
			var l:OmniLight3D=s.timing.get_spell_light()
			var t:Transform3D=s.body.transform
			var entry={"kind":s.kind,"name":Spell.NAMES[s.kind],"color":[l.light_color.r,l.light_color.g,l.light_color.b],"phase":s.timing.get_phase(),"progress":s.timing.get_progress(),"elapsed":s.timing.get_elapsed(),"alpha":s.timing.get_alpha(),"energy":l.light_energy,"energy_ratio":s.timing.get_current_energy()/s.light_energy,"radius":l.omni_range,"light_position":[l.position.x,l.position.y,l.position.z],"basis":[Array([t.basis.x.x,t.basis.x.y,t.basis.x.z]),Array([t.basis.y.x,t.basis.y.y,t.basis.y.z]),Array([t.basis.z.x,t.basis.z.y,t.basis.z.z])]}
			if target==.2:
				var a=s.body.mesh.surface_get_arrays(0)
				entry.points=[]
				for p in a[Mesh.ARRAY_VERTEX]:entry.points.append([p.x,p.y,p.z])
				entry.colors=[]
				for c in a[Mesh.ARRAY_COLOR]:entry.colors.append([c.r,c.g,c.b,c.a])
				entry.pivots=Array(a[Mesh.ARRAY_CUSTOM0]);entry.indices=Array(a[Mesh.ARRAY_INDEX])
			records.append(entry)
		output.append({"time":target,"spells":records})
	var data={"mode":mode,"reference":reference,"ambient_energy":env.environment.ambient_light_energy,"sun_energy":sun.light_energy,"samples":output}
	var file:=FileAccess.open("user://mathdot_spells_"+mode+".json",FileAccess.WRITE)
	file.store_string(JSON.stringify(data));file.close()
	print("GALLERY ",mode," captures=",output.size()," spells=",spells.size())
	for s in spells:
		s.stop_spell();s.body.mesh=null
		if s.overlay:s.overlay.mesh=null
	get_tree().quit(0)
func _process(dt:float):
	timer+=dt
	for s in spells:
		if s.active:s.advance_seconds(dt)
	if timer>2.2:
		timer=0
		for s in spells:s.start_spell(s.kind+17,.35,.2,.16,.75,true)

