extends Node3D
const Receiver=preload("res://rope_receiver.gd")
var reference:bool
var lamp:Node3D
var walker:CharacterBody3D
var hanging:Node3D
var camera:Camera3D
var clock:=0.0
var moved:=false
var bumped:=false
var shots:=""
var close:=false
var once:=false
var screenshot_count:=0
func _mat(color:Color,metal:=0.0)->StandardMaterial3D:
	var m:=StandardMaterial3D.new()
	m.albedo_color=color
	m.metallic=metal
	m.roughness=.5
	return m
func _box(pos:Vector3,size:Vector3,mat:Material,parent:Node3D=self)->MeshInstance3D:
	var mesh:=BoxMesh.new()
	mesh.size=size
	var inst:=MeshInstance3D.new()
	inst.mesh=mesh
	inst.material_override=mat
	parent.add_child(inst)
	inst.position=pos
	return inst
func _pillar(pos:Vector3,height:float,mat:Material)->MeshInstance3D:
	return _box(pos+Vector3.UP*height*.5,Vector3(.22,height,.22),mat)
func _rope(A:Vector3,B:Vector3,both:bool,L:float,rad:float,metal:bool,payload_node:Node3D=null)->Node3D:
	var r:=Receiver.new()
	add_child(r)
	r.global_position=A
	r.local_end=B-A
	r.both_ends=both
	r.rope_length=L
	r.radius=rad
	r.chain=metal
	if metal:
		r.material=_mat(Color(.33,.37,.45),.8)
	else:
		var fiber:=ShaderMaterial.new()
		fiber.shader=preload("res://rope_fiber.gdshader")
		r.material=fiber
	r.segments=12 if metal else 16
	if payload_node:
		r.payload=r.get_path_to(payload_node)
		r.contact_mask=2
	if not r.start(reference):
		push_error(r.last_error)
		get_tree().quit(1)
	return r
func _ready()->void:
	var args:=OS.get_cmdline_user_args()
	reference="--reference" in args
	close="--close" in args
	once="--once" in args
	for arg in args:
		if arg.begins_with("--shots="):
			shots=arg.trim_prefix("--shots=")
	var stone:=_mat(Color(.33,.31,.28))
	var wood:=_mat(Color(.31,.18,.09))
	_box(Vector3(0,-.1,0),Vector3(16,.2,8),stone)
	# Original stylized dock/ship rigging, bridge railing, and hanging lantern.
	_box(Vector3(-4.8,.22,0),Vector3(3.1,.45,2.7),wood)
	_pillar(Vector3(-5.5,.45,0),4.0,wood)
	_pillar(Vector3(-3.8,.45,0),3.4,wood)
	_rope(Vector3(-5.5,4.45,0),Vector3(-3.8,3.85,0),true,2.25,.035,false)
	_rope(Vector3(-5.5,4.45,0),Vector3(-6.2,.5,1),true,4.3,.032,false)
	_rope(Vector3(-5.5,4.45,0),Vector3(-4,.5,-1),true,4.7,.032,false)
	_box(Vector3(.0,.45,0),Vector3(4.1,.2,2),wood)
	for i in 3:
		_pillar(Vector3(-2+i*2,.55,.92),1.25,wood)
	for i in 2:
		var A:=Vector3(-2+i*2,1.68,.92)
		_rope(A,A+Vector3(2,0,0),true,2.32,.018,true)
	_pillar(Vector3(4.5,0,0),4,wood)
	_box(Vector3(5.2,3.9,0),Vector3(1.6,.2,.2),wood)
	lamp=Node3D.new()
	add_child(lamp)
	_box(Vector3(0,-.2,0),Vector3(.33,.4,.33),_mat(Color(.68,.37,.1),.3),lamp)
	_box(Vector3(0,-.45,0),Vector3(.43,.12,.43),wood,lamp)
	var light:=OmniLight3D.new()
	lamp.add_child(light)
	light.position=Vector3(0,-.2,0)
	light.light_color=Color(1,.6,.25)
	light.light_energy=2.4
	light.omni_range=5
	hanging=_rope(Vector3(5.85,3.86,0),Vector3.ZERO,false,2.25,.027,true,lamp)
	walker=CharacterBody3D.new()
	add_child(walker)
	walker.position=Vector3(3.4,.9,0)
	walker.collision_layer=2
	walker.collision_mask=0
	var capsule:=CapsuleMesh.new()
	capsule.radius=.31
	capsule.height=1.8
	var walker_mesh:=MeshInstance3D.new()
	walker_mesh.mesh=capsule
	walker_mesh.material_override=_mat(Color(.28,.39,.60))
	walker.add_child(walker_mesh)
	var coll:=CollisionShape3D.new()
	var shape:=CapsuleShape3D.new()
	shape.radius=.31
	shape.height=1.8
	coll.shape=shape
	walker.add_child(coll)
	var env:=WorldEnvironment.new()
	env.environment=Environment.new()
	env.environment.background_mode=Environment.BG_COLOR
	env.environment.background_color=Color(.18,.23,.32)
	env.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color=Color(.53,.57,.66)
	env.environment.ambient_light_energy=.8
	add_child(env)
	var sun:=DirectionalLight3D.new()
	add_child(sun)
	sun.rotation_degrees=Vector3(-50,-35,0)
	sun.light_energy=1.65
	sun.shadow_enabled=true
	camera=Camera3D.new()
	add_child(camera)
	camera.position=Vector3(5.3,3.7,4.3) if close else Vector3(0,7.6,12.0)
	camera.fov=40 if close else 53
	camera.look_at(Vector3(5.2,1.8,0) if close else Vector3(0,1.0,0))
	camera.current=true
func _physics_process(dt:float)->void:
	clock+=dt
	walker.velocity=Vector3(1.5,0,0) if clock<2.4 else Vector3.ZERO
	walker.move_and_slide()
	if clock>1.0 and not moved:
		moved=true
		print("demo: moving walker walks through hanging-link sensor")
	if clock>1.6 and not bumped and is_instance_valid(hanging):
		bumped=true
		# Also exercise explicit game-contact API; sensor independently validated in test.
		print("demo explicit bump accepted: ",hanging.bump(lamp.global_position,Vector3(2,0,0)))
	if not shots.is_empty() and DisplayServer.get_name()!="headless":
		var frame_times:=[.7,1.9,4.5]
		if screenshot_count<frame_times.size() and clock>frame_times[screenshot_count]:
			_capture.call_deferred(screenshot_count)
			screenshot_count+=1
	if once and clock>5.2:
		print("demo complete lamp ",lamp.global_position," rope length ",hanging.solver.get_current_length())
		get_tree().quit()
func _capture(index:int)->void:
	var image:=get_viewport().get_texture().get_image()
	if image and not image.is_empty():
		print("capture ",image.save_png(shots.path_join("rope_%d.png"%index)))
