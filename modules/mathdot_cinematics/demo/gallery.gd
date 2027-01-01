extends Node3D
const Ref=preload("reference.gd")
const People=preload("people.gd")
var director:Node3D
var people:Node3D
var prior:Camera3D
var mode:="tavern";var capture:=false;var ref:=false;var plus:=false
var env:WorldEnvironment;var sun:DirectionalLight3D
var shots:Array=[]
var step:=0;var timer:=0.0;var heads:Array[NodePath]=[]
func _ready():
	var args:=OS.get_cmdline_user_args()
	mode="noon" if "--noon" in args else "moon" if "--moon" in args else "tavern"
	ref="--reference" in args;capture="--capture" in args;plus="--plus-z" in args
	env=WorldEnvironment.new();env.environment=Environment.new();add_child(env)
	var e:=env.environment;e.background_mode=Environment.BG_COLOR
	e.background_color=Color(.18,.25,.34) if mode=="noon" else Color(.023,.030,.053) if mode=="moon" else Color(.026,.019,.016)
	e.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR;e.ambient_light_color=Color(.76,.82,1) if mode!="tavern" else Color(1,.68,.39)
	e.ambient_light_energy=.38 if mode=="noon" else .13 if mode=="moon" else .12
	sun=DirectionalLight3D.new();add_child(sun);sun.rotation_degrees=Vector3(-54,-35,0);sun.light_energy=2.2 if mode=="noon" else .34 if mode=="moon" else 0
	sun.light_color=Color(1,.92,.78) if mode=="noon" else Color(.45,.62,1)
	people=People.new();add_child(people);people.room(mode)
	var a:Node3D=people.person(Vector3(-.85,0,0),-PI/2,0,plus)
	var b:Node3D=people.person(Vector3(.85,0,0),PI/2,1,plus)
	prior=Camera3D.new();add_child(prior);prior.position=Vector3(0,6,13);prior.fov=40;prior.look_at(Vector3(0,1,0));prior.make_current()
	if ClassDB.class_exists("MathdotConversationDirector3D"):director=ClassDB.instantiate("MathdotConversationDirector3D")
	elif ref:director=Ref.new()
	else:push_error("Native class required");get_tree().quit(1);return
	add_child(director)
	heads=[director.get_path_to(a),director.get_path_to(b)];director.head_paths=heads;director.manual=true;director.positive_z=plus
	director.light_tint=Color(1,.92,.78) if mode=="noon" else Color(.45,.65,1) if mode=="moon" else Color(1,.59,.32)
	director.source_direction=Vector3(.5,.9,-.6) if mode!="tavern" else Vector3(0,.55,-1)
	director.fill_energy=.28 if mode=="noon" else .45 if mode=="moon" else .75
	if not director.begin():push_error("Begin failed");get_tree().quit(1);return
func v(a:Vector3)->Array:return [a.x,a.y,a.z]
func record(label:String,camera:Camera3D):
	var lamps:Array=[]
	for l in director.get_children(true):
		if l is OmniLight3D:
			lamps.append({"pos":v(l.global_position),"color":[l.light_color.r,l.light_color.g,l.light_color.b],"energy":l.light_energy if l.visible else 0,"radius":l.omni_range})
	if mode=="tavern":lamps.append({"pos":[0,2.1,-1.4],"color":[1,.56,.27],"energy":2.2,"radius":6.5})
	var b:=camera.global_basis
	shots.append({"label":label,"style":director.get_shot_style(),"visibility":director.get_visible_fraction(),"camera":v(camera.global_position),"basis":[v(b.x),v(b.y),v(b.z)],"fov":camera.fov,"lights":lamps})
func _physics_process(dt:float):
	if director==null or not director.is_active():return
	if step==0 and capture and shots.is_empty():record("14m establishing before lights",prior)
	director.advance_seconds(dt);timer+=dt
	if timer<.8:return
	timer=0
	if capture:record(["wide","two-shot","OTS","close","reverse close","gentle drift"][mini(step,5)],director.get_camera())
	step+=1
	match step:
		1:director.set_speaker(0,.12)
		2:director.set_speaker(0,.5)
		3:director.set_speaker(0,.95)
		4:director.set_speaker(1,.95)
		5:pass
		6:
			if capture:
				var e:=env.environment;var data={"mode":mode,"ambient":e.ambient_light_energy,"ambient_color":[e.ambient_light_color.r,e.ambient_light_color.g,e.ambient_light_color.b],"background":[e.background_color.r,e.background_color.g,e.background_color.b],"sun_dir":v(sun.global_basis.z),"sun_energy":sun.light_energy,"sun_color":[sun.light_color.r,sun.light_color.g,sun.light_color.b],"meshes":people.mesh_capture(),"shots":shots}
				var file:=FileAccess.open("user://cinematic_"+mode+".json",FileAccess.WRITE);file.store_string(JSON.stringify(data));file.close()
				print("CINEMA_CAPTURE ",mode," shots=",shots.size()," last visibility=",director.get_visible_fraction());get_tree().quit(0)
			else:step=0;director.set_speaker(0,0)
