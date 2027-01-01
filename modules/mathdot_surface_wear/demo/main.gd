extends Node3D

const WEAR_SHADER = preload("res://wear_material.gdshader")
var camera: Camera3D
var focus := -1
var centers: Array[float] = [-5.1, -1.7, 1.7, 5.1]
var failed := false

func _ready() -> void:
	if not ClassDB.class_exists("MathdotSurfaceWear"):
		push_error("Build Mathdot with the mathdot_surface_wear module first.")
		get_tree().quit(1)
		return
	var world := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.23, 0.28, 0.35)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.65, 0.72, 0.85)
	env.ambient_light_energy = 0.8
	world.environment = env
	add_child(world)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-52,-36,0)
	sun.light_energy = 2.2
	sun.shadow_enabled = true
	add_child(sun)
	var slab := BoxMesh.new()
	slab.size = Vector3(15, 0.25, 7)
	place(slab, standard(Color(0.28,0.29,0.30), 0.0,0.9), Vector3(0,-0.15,0))
	var stone := BoxMesh.new()
	stone.size = Vector3(1.25,1.25,1.25)
	add_pair(stone, 0, 0.625, "Stone", Color(0.40,0.42,0.40), Color(0.77,0.76,0.66), Color(0.13,0.15,0.10), Color(0.34,0.42,0.20), 0.0)
	add_pair(crate_mesh(), 1, 0.0, "Crate", Color(0.31,0.15,0.06), Color(0.78,0.48,0.23), Color(0.07,0.045,0.03), Color(0.53,0.42,0.26), 0.0)
	add_pair(lathe_mesh([[0.0,-0.13],[0.76,-0.13],[0.85,-0.02],[0.78,0.065],[0.40,0.16],[0.0,0.23]],24,true), 2, 0.88, "Shield", Color(0.22,0.25,0.29), Color(0.78,0.81,0.86), Color(0.13,0.09,0.06), Color(0.37,0.33,0.24), 0.85)
	add_pair(lathe_mesh([[0.0,0.0],[0.66,0.0],[0.66,0.16],[0.47,0.16],[0.41,0.34],[0.41,1.9],[0.49,2.0],[0.64,2.0],[0.64,2.16],[0.0,2.16]],16,false), 3, 0.0, "Pillar", Color(0.46,0.42,0.32), Color(0.83,0.76,0.59), Color(0.16,0.12,0.07), Color(0.37,0.43,0.22), 0.0)
	camera = Camera3D.new()
	camera.fov = 40.0
	add_child(camera)
	set_view(-1)
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--close="):
			set_view(clampi(int(arg.get_slice("=",1)),0,3))
	if failed:
		get_tree().quit(1)

func standard(color: Color, metal: float, roughness: float) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.metallic = metal
	material.roughness = roughness
	return material

func place(mesh: Mesh, material: Material, at: Vector3) -> MeshInstance3D:
	var obj := MeshInstance3D.new()
	obj.mesh = mesh
	obj.material_override = material
	obj.position = at
	add_child(obj)
	return obj

func add_pair(mesh: Mesh, slot: int, lift: float, label: String, base: Color, edge: Color, dirt: Color, dust: Color, metal: float) -> void:
	var center := centers[slot]
	var baker = ClassDB.instantiate("MathdotSurfaceWear")
	baker.source_mesh = mesh
	baker.chart_resolution = 32
	baker.bake_distance = 0.24
	baker.crease_degrees = 35.0
	var result = baker.bake()
	baker.free()
	if result == null:
		failed = true
		push_error("Bake failed: " + label)
		return
	# Same source shape and base material: one clean control and one opt-in wear material.
	place(mesh, standard(base, metal, 0.66 if metal == 0 else 0.32), Vector3(center-0.75,lift,0))
	var material := ShaderMaterial.new()
	material.shader = WEAR_SHADER
	material.set_shader_parameter("wear_atlas", result.get_atlas())
	material.set_shader_parameter("bake_distance", result.bake_distance)
	material.set_shader_parameter("base_color",base)
	material.set_shader_parameter("edge_color",edge)
	material.set_shader_parameter("dirt_color",dirt)
	material.set_shader_parameter("dust_color",dust)
	material.set_shader_parameter("base_metallic",metal)
	material.set_shader_parameter("base_roughness",0.66 if metal == 0 else 0.32)
	material.set_shader_parameter("sizes",Vector3(0.085,0.20,0.27))
	place(result.mesh, material, Vector3(center+0.75,lift,0))
	for offset in [-0.75, 0.75]:
		var caption := Label3D.new()
		caption.text = label + (" / clean" if offset < 0 else " / worn")
		caption.position = Vector3(center+offset,0.08,1.35)
		caption.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		caption.pixel_size = 0.004
		caption.font_size = 34
		caption.modulate = Color(0.98,0.95,0.9)
		add_child(caption)

func add_tri(tool: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, n: Vector3) -> void:
	if (c-a).cross(b-a).dot(n) < 0:
		var tmp := b
		b = c
		c = tmp
	if (c-a).cross(b-a).length_squared() < 0.0000000001:
		return
	for p in [a,b,c]:
		tool.set_normal(n)
		tool.add_vertex(p)

func quad(tool: SurfaceTool, a: Vector3,b: Vector3,c: Vector3,d: Vector3,n: Vector3) -> void:
	add_tri(tool,a,b,c,n)
	add_tri(tool,a,c,d,n)

func crate_mesh() -> ArrayMesh:
	# Closed crate with a recessed front on +Z. Concave inner wall joins are real geometry.
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	var a := 0.64
	var h := 1.25
	var z := 0.55
	var r := 0.45
	var y0 := 0.18
	var y1 := 1.07
	var inn := z-0.10
	quad(tool,Vector3(-a,0,-z),Vector3(-a,h,-z),Vector3(a,h,-z),Vector3(a,0,-z),Vector3.BACK * -1)
	quad(tool,Vector3(-a,0,-z),Vector3(-a,0,z),Vector3(-a,h,z),Vector3(-a,h,-z),Vector3.LEFT)
	quad(tool,Vector3(a,0,-z),Vector3(a,h,-z),Vector3(a,h,z),Vector3(a,0,z),Vector3.RIGHT)
	quad(tool,Vector3(-a,0,-z),Vector3(a,0,-z),Vector3(a,0,z),Vector3(-a,0,z),Vector3.DOWN)
	quad(tool,Vector3(-a,h,-z),Vector3(-a,h,z),Vector3(a,h,z),Vector3(a,h,-z),Vector3.UP)
	# Four front trapezoids: matching edge endpoints at outer and inner rings.
	var o := [Vector3(-a,0,z),Vector3(a,0,z),Vector3(a,h,z),Vector3(-a,h,z)]
	var i := [Vector3(-r,y0,z),Vector3(r,y0,z),Vector3(r,y1,z),Vector3(-r,y1,z)]
	var j := [Vector3(-r,y0,inn),Vector3(r,y0,inn),Vector3(r,y1,inn),Vector3(-r,y1,inn)]
	var normals := [Vector3.UP,Vector3.LEFT,Vector3.DOWN,Vector3.RIGHT]
	for k in range(4):
		var k1 := (k+1)%4
		quad(tool,o[k],o[k1],i[k1],i[k],Vector3.BACK)
		quad(tool,i[k],i[k1],j[k1],j[k],normals[k])
	quad(tool,j[0],j[1],j[2],j[3],Vector3.BACK)
	return tool.commit()

func lathe_mesh(profile: Array, segments: int, rotate: bool) -> ArrayMesh:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	var basis := Basis(Vector3.RIGHT, PI/2) if rotate else Basis.IDENTITY
	for ring in range(profile.size()-1):
		var r0: float = profile[ring][0]
		var y0: float = profile[ring][1]
		var r1: float = profile[ring+1][0]
		var y1: float = profile[ring+1][1]
		for i in range(segments):
			var t0 := TAU * i / segments
			# Modulo ensures the seam coordinates are bit-identical when welded.
			var t1 := TAU * ((i+1)%segments) / segments
			var a := basis*Vector3(r0*cos(t0),y0,r0*sin(t0))
			var b := basis*Vector3(r0*cos(t1),y0,r0*sin(t1))
			var c := basis*Vector3(r1*cos(t1),y1,r1*sin(t1))
			var d := basis*Vector3(r1*cos(t0),y1,r1*sin(t0))
			var mid := TAU * (float(i)+0.5)/segments
			var normal := basis*Vector3((y1-y0)*cos(mid),-(r1-r0),(y1-y0)*sin(mid)).normalized()
			quad(tool,a,b,c,d,normal)
	return tool.commit()

func set_view(index: int) -> void:
	focus = index
	if index < 0:
		camera.position = Vector3(0,9.4,11.2)
		camera.look_at(Vector3(0,1.0,0))
	else:
		camera.position = Vector3(centers[index],3.0,3.7)
		camera.look_at(Vector3(centers[index],0.9,0))

func _unhandled_key_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_C and camera != null:
		set_view((focus+2)%5-1)
