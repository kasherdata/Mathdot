extends Node3D
## A soft, gray half ball that is pressed slowly against a glass plate, for comparison with reference/ball.py.
##
## figure=ball    starts this instead of the person
## cam=NAME       side (default), glass (through the plate) or both
## cell=X         size of the usual cells, 0.0252 if left out, as in a person
## fine=X, skin=X, soft=X, film=FOLDER, moves=FILE, from=, to=, every=   as in main.gd. softness 1 is 700 pascals

const RADIUS := 0.065
var args := {}
var flesh: Node
var skeleton: Skeleton3D
var glass: Node3D
var look: ShaderMaterial
var time := 0.0
var frame := 0
var saved := 0
var moves: FileAccess


func value(key: String, otherwise: String) -> String:
	return args.get(key, otherwise)


## Distance of the glass from the flat back of the half ball.
func plate(t: float) -> float:
	return 0.067 - 0.027 * (smoothstep(0.3, 2.0, t) - smoothstep(3.0, 4.2, t))


func make_mesh() -> ArrayMesh:
	# A half ball on a round holder. Rings from the tip to the holder's back.
	var around := 48
	var rings: Array[Vector3] = [] # Radius, place along the axis, and whether it is soft.
	for i in 17:
		rings.append(Vector3(RADIUS * sin(i * PI / 32), RADIUS * cos(i * PI / 32), 1))
	for i in 8:
		rings.append(Vector3(RADIUS, -0.001 - 0.01 * i, 0))
	for i in 5:
		rings.append(Vector3(RADIUS * (0.8 - 0.2 * i), -0.071, 0))
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for ring in rings.size():
		for j in around + 1:
			var way := Vector3(cos(TAU * j / around), sin(TAU * j / around), 0)
			var at := way * rings[ring].x + Vector3(0, 0, rings[ring].y)
			tool.set_normal((at.normalized() if ring < 17 else way) if ring < 25 else Vector3.FORWARD)
			tool.set_uv(Vector2(at.x, at.y if ring < 17 else at.z))
			tool.set_color(Color.WHITE if ring < 17 else Color(0.25, 0.25, 0.27))
			tool.set_bones([1 if rings[ring].z > 0.5 else 0, 0, 0, 0])
			tool.set_weights([1, 0, 0, 0])
			tool.add_vertex(at)
	for ring in rings.size() - 1:
		for j in around:
			var a := ring * (around + 1) + j
			for k in [a, a + around + 1, a + around + 2, a, a + around + 2, a + 1]:
				tool.add_index(k)
	return tool.commit()


func _ready() -> void:
	for one in OS.get_cmdline_user_args():
		var pair := one.split("=", true, 1)
		args[pair[0]] = pair[1] if pair.size() > 1 else "1"
	skeleton = Skeleton3D.new()
	skeleton.add_bone("Holder")
	skeleton.add_bone("Ball")
	skeleton.set_bone_parent(1, 0)
	add_child(skeleton)
	var skin := MeshInstance3D.new()
	skin.mesh = make_mesh()
	var shader := Shader.new()
	shader.code = "shader_type spatial; render_mode cull_disabled; varying vec3 c; varying float z; uniform float glass; void vertex() { c = COLOR.rgb; z = (MODEL_MATRIX * vec4(VERTEX, 1.0)).z; }
void fragment() { vec2 q = UV / 0.0108 + 0.5; vec2 w = fwidth(q); vec2 i = 2.0 * (abs(fract((q - 0.5 * w) * 0.5) - 0.5) - abs(fract((q + 0.5 * w) * 0.5) - 0.5)) / w;
ALBEDO = c.r > 0.9 ? vec3(mix(0.30, 0.55, 0.5 - 0.5 * i.x * i.y)) : c; ALBEDO = mix(ALBEDO, ALBEDO * vec3(1.5, 1.05, 0.6), smoothstep(0.002, 0.0012, glass - z)); ROUGHNESS = 0.55; }"
	var material := ShaderMaterial.new()
	material.shader = shader
	look = material
	skin.material_override = material
	skeleton.add_child(skin)
	skin.skeleton = NodePath("..")
	skin.skin = skeleton.create_skin_from_rest_transforms()
	glass = Node3D.new()
	add_child(glass)
	var shape := CollisionShape3D.new()
	shape.shape = BoxShape3D.new()
	shape.shape.size = Vector3(0.3, 0.3, 0.02)
	shape.position.z = 0.01
	var body := StaticBody3D.new()
	body.add_child(shape)
	glass.add_child(body)
	var pane := MeshInstance3D.new()
	pane.mesh = BoxMesh.new()
	pane.mesh.size = Vector3(0.22, 0.20, 0.006)
	pane.position.z = 0.0031
	var clear := StandardMaterial3D.new()
	clear.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	clear.albedo_color = Color(0.6, 0.85, 0.9, 0.16)
	clear.roughness = 0.05
	pane.material_override = clear
	pane.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	glass.add_child(pane)
	glass.position.z = plate(0)
	if value("show", "soft") != "stiff":
		flesh = ClassDB.instantiate("MathdotFlesh3D")
		flesh.bone_parts = {"Ball": "neck", "Holder": "firm"}
		flesh.cell_size = float(value("cell", "0.0252"))
		flesh.touch_cell_size = float(value("fine", "0"))
		flesh.touch_skin_size = float(value("skin", "0.004"))
		flesh.steps_scale = float(value("steps", "1"))
		flesh.softness = float(value("soft", "1")) * 4000.0 / 700.0 / 5.0
		flesh.softness_neck = 5.0
		flesh.touch_itself = false
		flesh.set_saving(true)
		skeleton.add_child(flesh)
		flesh.colliders = [flesh.get_path_to(shape)] as Array[NodePath]

	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-50, -35, 0)
	sun.light_energy = 1.4
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 2.0
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	add_child(sun)
	var fill := DirectionalLight3D.new()
	fill.rotation_degrees = Vector3(-10, 60, 0)
	fill.light_energy = 0.35
	add_child(fill)
	var world := WorldEnvironment.new()
	world.environment = Environment.new()
	world.environment.background_mode = Environment.BG_COLOR
	world.environment.background_color = Color(0.13, 0.145, 0.17)
	world.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	world.environment.ambient_light_color = Color(0.7, 0.75, 0.8)
	world.environment.ambient_light_energy = 0.6
	world.environment.tonemap_mode = Environment.TONE_MAPPER_AGX
	add_child(world)
	var row := HBoxContainer.new()
	row.set_anchors_preset(Control.PRESET_FULL_RECT)
	row.add_theme_constant_override("separation", 0)
	add_child(row)
	var cam := value("cam", "both")
	for which: String in (["side", "glass"] if cam == "both" else [cam]):
		var box := SubViewportContainer.new()
		box.stretch = true
		box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		box.size_flags_vertical = Control.SIZE_EXPAND_FILL
		row.add_child(box)
		var view := SubViewport.new()
		view.msaa_3d = Viewport.MSAA_4X
		view.world_3d = get_viewport().world_3d
		box.add_child(view)
		var eye := Camera3D.new()
		eye.fov = 16
		eye.near = 0.01
		view.add_child(eye)
		eye.look_at_from_position(Vector3(0.75, 0.12, 0.05) if which == "side" else Vector3(0.1, 0.1, 0.8), Vector3(0, 0, 0.02))
	get_viewport().disable_3d = true
	if args.has("moves"):
		moves = FileAccess.open(args.moves, FileAccess.WRITE)
	if args.has("film"):
		DirAccess.make_dir_recursive_absolute(args.film)


func _process(delta: float) -> void:
	time += delta
	frame += 1
	glass.position.z = plate(time)
	look.set_shader_parameter("glass", glass.position.z) # What touches the glass is drawn a little warmer.
	if frame == 3 and flesh:
		print(flesh.get_info())
	if moves and frame > 1:
		var now: PackedVector3Array = flesh.get_saved_moves()
		if frame == 4:
			var at: PackedVector3Array = flesh.get_cage_points()
			moves.store_32(at.size())
			moves.store_buffer(at.to_byte_array())
		if frame >= 4 and now.size() > 0:
			moves.store_buffer(now.to_byte_array())
	if args.has("film"):
		save_picture.call_deferred(time)
	if time > float(value("to", "5")):
		get_tree().quit()


func save_picture(at: float) -> void:
	await RenderingServer.frame_post_draw
	if at < float(value("from", "0")) or frame % int(value("every", "1")) != 0:
		return
	get_viewport().get_texture().get_image().save_jpg("%s/%04d.jpg" % [args.film, saved], 0.93)
	saved += 1
