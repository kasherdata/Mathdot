extends RefCounted
const OUT := "res://generated/"
const NAMES := ["fine","mid","low","qem_mid","qem_low","official_nearest_mid","official_nearest_low"]
const FOV := 35.0
var meshes: Dictionary = {}
var instances: Array[MeshInstance3D] = []
var camera: Camera3D
var sun: DirectionalLight3D
var world: WorldEnvironment
var selected: Array[String] = []
var center := Vector3.ZERO
var many := 1
var compressed := true

func load_mesh(name: String, use_compress: bool) -> ArrayMesh:
	var suffix := "_attr" if use_compress or name.begins_with("official_") else "_raw"
	var m := load(OUT+name+suffix+".res") as ArrayMesh
	return m

func coords(az: float, el: float) -> Vector3:
	var a:=deg_to_rad(az)
	var e:=deg_to_rad(el)
	return Vector3(cos(e)*cos(a),sin(e),-cos(e)*sin(a))

func make(parent: Node, count: int, use_compress: bool, shadow: bool, tier: String) -> Node3D:
	many=count
	compressed=use_compress
	for name in NAMES:
		meshes[name]=load_mesh(name,use_compress)
	var n:=Node3D.new()
	n.name="OpenworkLOD"
	parent.add_child(n)
	world=WorldEnvironment.new()
	world.name="World"
	var env:=Environment.new()
	var sky:=Sky.new()
	var sky_material:=ProceduralSkyMaterial.new()
	sky_material.sky_top_color=Color(0.15,0.21,0.34)
	sky_material.sky_horizon_color=Color(0.56,0.62,0.7)
	sky_material.ground_bottom_color=Color(0.06,0.05,0.04)
	sky_material.ground_horizon_color=Color(0.35,0.30,0.26)
	sky.sky_material=sky_material
	env.sky=sky
	env.background_mode=Environment.BG_SKY
	env.ambient_light_source=Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy=0.35
	env.reflected_light_source=Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode=Environment.TONE_MAPPER_FILMIC
	world.environment=env
	n.add_child(world)
	world.owner=n
	var cols:=int(ceil(sqrt(float(count))))
	for i in count:
		var obj:=MeshInstance3D.new()
		obj.name="Ornament_%03d"%i
		obj.mesh=meshes[tier if tier!="auto" else "fine"]
		obj.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		obj.position=Vector3((i%cols-(cols-1)*0.5)*2.5,0.0,(i/cols-(cols-1)*0.5)*2.5)
		obj.rotation.y=0.17*float(i%7)
		n.add_child(obj)
		obj.owner=n
		instances.append(obj)
		selected.append(tier if tier!="auto" else "fine")
	var ground:=MeshInstance3D.new()
	ground.name="ShadowReceiver"
	var plane:=PlaneMesh.new()
	plane.size=Vector2(48,48)
	var gm:=StandardMaterial3D.new()
	gm.albedo_color=Color(0.20,0.21,0.24)
	gm.roughness=0.85
	plane.material=gm
	ground.mesh=plane
	ground.position.y=-1.18
	n.add_child(ground)
	ground.owner=n
	sun=DirectionalLight3D.new()
	sun.name="Sun"
	sun.light_energy=2.2
	sun.shadow_enabled=shadow
	sun.directional_shadow_max_distance=60.0
	n.add_child(sun)
	sun.owner=n
	camera=Camera3D.new()
	camera.name="Camera"
	camera.fov=FOV
	camera.near=0.10
	camera.far=180.0
	n.add_child(camera)
	camera.owner=n
	camera.current=true
	update(0.0,tier)
	return n

func set_mask_mode(scene: Node3D) -> void:
	# Separate silhouettes, same mesh/camera transforms; no shadow receiver or sky.
	var mask_material:=StandardMaterial3D.new()
	mask_material.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	mask_material.albedo_color=Color.WHITE
	mask_material.cull_mode=BaseMaterial3D.CULL_BACK
	for obj in instances:
		obj.material_override=mask_material
	scene.get_node("ShadowReceiver").visible=false
	sun.visible=false
	var e:=world.environment
	e.background_mode=Environment.BG_COLOR
	e.background_color=Color.BLACK
	e.tonemap_mode=Environment.TONE_MAPPER_LINEAR
	e.ambient_light_source=Environment.AMBIENT_SOURCE_DISABLED
	e.reflected_light_source=Environment.REFLECTION_SOURCE_DISABLED

func choose(d: float, prev: String) -> String:
	# Delayed abrupt authored thresholds, with directional hysteresis. Example only, not universal optimization.
	if prev=="fine":
		return "mid" if d>=9.0 else "fine"
	if prev=="low":
		return "mid" if d<=14.5 else "low"
	if d<=8.5: return "fine"
	if d>=15.0: return "low"
	return "mid"

func update(t: float, tier: String) -> Dictionary:
	var d:=4.4+13.0*pow(sin(PI*t),2)
	var scale:=maxf(1.0,sqrt(float(many))*0.75)
	camera.position=coords(11.0+154.0*t,10.0+25.0*sin(TAU*t+0.1))*d*scale
	camera.look_at(center,Vector3.UP)
	sun.position=coords(28.0+215.0*t,21.0+25.0*pow(sin(PI*t*1.9),2))*20.0
	sun.look_at(center,Vector3.UP)
	var counts: Dictionary = {}
	for i in instances.size():
		if tier=="auto":
			var dist:=camera.global_position.distance_to(instances[i].global_position)
			var name:=choose(dist,selected[i])
			if name!=selected[i]:
				instances[i].mesh=meshes[name]
				selected[i]=name
		counts[selected[i]]=int(counts.get(selected[i],0))+1
	return {"camera_distance":camera.position.length(),"camera":[camera.position.x,camera.position.y,camera.position.z],"sun":[sun.position.x,sun.position.y,sun.position.z],"tiers":counts}
