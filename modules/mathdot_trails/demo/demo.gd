extends Node3D

var trails: Array[Node3D] = []
var blades: Array[MeshInstance3D] = []
var time := 0.0
var next_sample: Array[float] = [0.0,0.0,0.0,0.0]
var centers: Array[Vector3] = [Vector3(-3,1.4,-3),Vector3(3,1.4,-3),Vector3(-3,1.4,0),Vector3(3,1.4,0)]
var rates: Array[int] = [30,120,30,120]
var speeds: Array[float] = [1.5,1.5,7.0,7.0]

func _ready() -> void:
	var camera := Camera3D.new()
	add_child(camera)
	camera.position = Vector3(0,11,13.2)
	camera.look_at(Vector3(0,0,0))
	camera.fov = 42
	camera.current = true
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.018,0.024,0.035)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.42,0.47,0.56)
	env.environment.ambient_light_energy = 0.5
	add_child(env)
	var sun := DirectionalLight3D.new()
	add_child(sun)
	sun.rotation_degrees = Vector3(-50,30,0)
	sun.light_energy = 0.6
	var floor_mesh := BoxMesh.new()
	floor_mesh.size = Vector3(15,0.12,12)
	add_mesh(floor_mesh,Vector3(0,-0.08,0),Color(0.12,0.16,0.2))
	if not ClassDB.class_exists("MathdotWeaponTrail3D"):
		push_error("Mathdot Trails module not built")
		return
	for i in range(4):
		var trail: Node3D = ClassDB.instantiate("MathdotWeaponTrail3D")
		add_child(trail)
		trail.set_process(false)
		trail.set_lifetime(0.7 if i<2 else 0.32)
		trail.set_color(Color(0.15,0.85,1.0,0.72) if i<2 else Color(1.0,0.35,0.08,0.78))
		trails.append(trail)
		var bm := BoxMesh.new()
		bm.size = Vector3(0.06,1.14,0.09)
		blades.append(add_mesh(bm,centers[i],Color(0.75,0.8,0.88)))
		add_label("%s | %d Hz" % ["slow" if i<2 else "fast",rates[i]],centers[i]+Vector3(0,1.6,0))
	var points := PackedVector3Array()
	for i in range(5):
		var p := Vector3(-4+2*i,0.65,3+0.45*sin(i*2.1))
		points.push_back(p)
		var mesh := SphereMesh.new()
		mesh.radius = 0.2
		mesh.height = 0.4
		add_mesh(mesh,p,Color(0.18,0.35,0.62))
	var bolt: Node3D = ClassDB.instantiate("MathdotLightning3D")
	add_child(bolt)
	bolt.set_points(points)
	bolt.set_seed(48)
	bolt.set_color(Color(0.35,0.7,1,0.95))
	bolt.set_branch_count(2)
	bolt.set_segments(11)
	bolt.set_width(0.075)
	bolt.set_light_count(4)
	add_label("Seeded lightning | 5 targets | 4 pooled lights",Vector3(0,1.8,3))

func add_mesh(resource: Mesh,p: Vector3,c: Color) -> MeshInstance3D:
	var instance := MeshInstance3D.new()
	instance.mesh = resource
	var mat := StandardMaterial3D.new()
	mat.albedo_color = c
	instance.material_override = mat
	add_child(instance)
	instance.position = p
	return instance

func add_label(caption: String,p: Vector3) -> void:
	var label := Label3D.new()
	label.text = caption
	label.font_size = 42
	label.pixel_size = 0.013
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	label.no_depth_test = true
	add_child(label)
	label.position = p

func _process(delta: float) -> void:
	time += delta
	for i in range(trails.size()):
		while next_sample[i] <= time:
			var angle := speeds[i]*next_sample[i]
			var d := Vector3(cos(angle),0.22*sin(angle*0.8),sin(angle)).normalized()
			trails[i].sample_blade(centers[i]+d*0.25,centers[i]+d*1.4,next_sample[i])
			next_sample[i] += 1.0/rates[i]
		var axis := Vector3(cos(speeds[i]*time),0.22*sin(speeds[i]*time*0.8),sin(speeds[i]*time)).normalized()
		blades[i].position = centers[i]+axis*0.825
		blades[i].basis = Basis(Quaternion(Vector3.UP,axis))
