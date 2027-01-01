extends Node3D
const DATA := preload("character_mark_data.gd")
const FIX := preload("fixture.gd")
var fixture := FIX.new()
var character := {}
var clean := {}
var camera:Camera3D
var label:Label
var time:=0.0
var phase:=0
var screenshot_dir:=""
var stopped:=false

func _terrain()->void:
	var floor_mesh:=MeshInstance3D.new()
	var plane:=PlaneMesh.new()
	plane.size=Vector2(25,25)
	floor_mesh.mesh=plane
	var mat:=StandardMaterial3D.new()
	mat.albedo_color=Color(0.29,0.33,0.20)
	mat.roughness=0.91
	floor_mesh.material_override=mat
	add_child(floor_mesh)
	var water:=MeshInstance3D.new()
	var pool:=PlaneMesh.new()
	pool.size=Vector2(3.2,2.3)
	water.mesh=pool
	water.position=Vector3(-0.8,0.46,0)
	var water_mat:=StandardMaterial3D.new()
	water_mat.albedo_color=Color(0.13,0.35,0.37,0.31)
	water_mat.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
	water_mat.roughness=0.16
	water.material_override=water_mat
	add_child(water)

func _ready()->void:
	var reference:= "--reference" in OS.get_cmdline_user_args()
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--shots="):
			screenshot_dir=arg.substr(8)
	_terrain()
	var light:=DirectionalLight3D.new()
	light.rotation_degrees=Vector3(-48,-34,0)
	light.light_energy=1.2
	light.shadow_enabled=true
	add_child(light)
	var env:=WorldEnvironment.new()
	env.environment=Environment.new()
	env.environment.background_mode=Environment.BG_COLOR
	env.environment.background_color=Color(0.45,0.56,0.65)
	env.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color=Color(0.72,0.79,0.90)
	env.environment.ambient_light_energy=0.62
	add_child(env)
	var d:=DATA.new()
	if not d.prepare(fixture.make_source(),reference):
		push_error(d.last_error)
		get_tree().quit(1)
		return
	character=fixture.add_character(self,d,Vector3(-0.8,0,0),reference)
	clean=fixture.add_character(self,d,Vector3(1.0,0,0),reference)
	if not character.ok or not clean.ok:
		push_error(character.receiver.last_error+" / "+clean.receiver.last_error)
		get_tree().quit(1)
		return
	character.receiver.dry_half_life=2.2
	character.receiver.mark_result.connect(func(id:int,ok:bool,why:String):print("mark ",id," accepted=",ok," ",why))
	camera=Camera3D.new()
	add_child(camera)
	camera.fov=40
	camera.position=Vector3(0,8.4,11.5) # ~14 m from center.
	camera.look_at(Vector3(0,0.85,0))
	camera.current=true
	if "--close" in OS.get_cmdline_user_args():
		camera.position=Vector3(0,2.1,4.0)
		camera.look_at(Vector3(0,0.92,0))
	var layer:=CanvasLayer.new()
	add_child(layer)
	label=Label.new()
	label.position=Vector2(24,24)
	label.add_theme_font_size_override("font_size",24)
	label.text="Character marks  •  Left: active  |  Right: clean control"
	layer.add_child(label)

func _capture(name:String)->void:
	if screenshot_dir.is_empty():
		return
	await RenderingServer.frame_post_draw
	var image:=get_viewport().get_texture().get_image()
	if image!=null and not image.is_empty():
		var err:=image.save_png(screenshot_dir.path_join(name+".png"))
		print("Screenshot ",name," result=",err)

func _process(delta:float)->void:
	if character.is_empty() or not character.ok or stopped:
		return
	time+=minf(delta,0.1)
	fixture.animate(character,time)
	fixture.animate(clean,time)
	if time>=0.9 and phase==0:
		phase=1
		# Impact arrives from above/front-left onto clothed body.
		var id:int=character.receiver.add_splash(Vector3(-1.05,1.25,0.22),0.36,Vector3(0.55,-0.2,-1),character.receiver.Kind.MUD)
		if id<0:
			push_error(character.receiver.last_error)
		label.text="Running character  •  Mud splash from the left"
	elif time>=2.2 and phase==1:
		phase=2
		_capture("01_splash")
		var id:int=character.receiver.soak_below(0.48)
		if id<0:
			push_error(character.receiver.last_error)
		label.text="Knee-deep water  •  Wetness saved on the moving mesh"
	elif time>=3.2 and phase==2:
		phase=3
		_capture("02_wading")
		character.root.position.z=-1.65
		clean.root.position.z=-1.65
		label.text="Leaving water  •  Wetness dries, mud remains"
	elif time>=7.0 and phase==3:
		phase=4
		_capture("03_drying")
		if not screenshot_dir.is_empty() or "--once" in OS.get_cmdline_user_args():
			stopped=true
			get_tree().create_timer(0.25).timeout.connect(_finish_demo)
	elif time>=10.0 and phase==4:
		character.receiver.wash()
		character.root.position.z=0
		clean.root.position.z=0
		time=0
		phase=0


func _finish_demo()->void:
	character.receiver.detach()
	clean.receiver.detach()
	character.mesh.mesh=null
	clean.mesh.mesh=null
	await get_tree().process_frame
	await get_tree().process_frame
	get_tree().quit()
