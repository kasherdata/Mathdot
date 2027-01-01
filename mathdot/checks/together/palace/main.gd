extends Node3D
## A small palace hall that needs several of the newest features at once. Arguments after "--":
##   glass=1      MathdotStainedGlass for the three windows, with daylight (0: the windows give only the sun's white light)
##   living=1     plants grow on the robe of the figure
##   shine=1      the lamps mirror themselves in the floor
##   smoke=3      clouds of incense and dust
##   wet=1        water on the floor, and gold leaf and dust on the columns
##   see=1        glass that bends the view, colored panes and a lit veil, one behind the other
##   spell=1      a burning ball of MathdotFire3D hangs in the hall (fly: it crosses the hall at 6 m/s, none: only its glow)
##   cam=hall     hall (default), game (from above) or robe
##   sdfgi=1      bounced light
##   taa=1        temporal anti-aliasing
##   frames=40    frames before the picture, out=FILE saves it and quits
## Everything else is a project setting, see palace_rows() in run.py.
## The glass, the smoke and the figure come from the checks of those features.

const PANE := Vector2(1.5, 3.8)
const SPACING := 2.7
const MIDDLE := 3.0
const CAMS := {
	"hall": [Vector3(9.0, 1.7, 3.5), Vector3(2.2, 1.35, -0.6), 58.0],
	"game": [Vector3(8.6, 9.6, 6.6), Vector3(3.4, 0.3, 0.0), 42.0],
	"robe": [Vector3(6.6, 1.45, 1.9), Vector3(4.6, 1.0, 0.5), 38.0],
}

var a := { "glass": "0", "living": "0", "shine": "1", "smoke": "3", "cam": "hall", "sdfgi": "1", "taa": "1", "frames": "40", "fog": "0.03", "wet": "0", "see": "0", "spell": "0" }
var glass: Node3D
var effects: Node3D
var cast: Node3D
var figure: Dictionary
var time := 0.0
var spell: Node3D


func stone(light: Color, dark: Color, rough: float, scale_: float) -> StandardMaterial3D:
	var noise := FastNoiseLite.new()
	noise.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	noise.frequency = 0.008
	noise.fractal_octaves = 5
	var image := noise.get_seamless_image(512, 512)
	var color := Image.create_empty(512, 512, false, Image.FORMAT_RGB8)
	for y in 512:
		for x in 512:
			var vein := pow(1.0 - absf(image.get_pixel(x, y).r * 2.0 - 1.0), 7.0)
			color.set_pixel(x, y, light.lerp(dark, vein * 0.8))
	color.generate_mipmaps()
	var m := StandardMaterial3D.new()
	m.albedo_texture = ImageTexture.create_from_image(color)
	m.roughness = rough
	m.uv1_triplanar = true
	m.uv1_world_triplanar = true
	m.uv1_scale = Vector3.ONE * scale_
	return m


func box(at: Vector3, size: Vector3, material: Material) -> MeshInstance3D:
	var mesh := BoxMesh.new()
	mesh.size = size
	return put(mesh, at, material)


func put(mesh: Mesh, at: Vector3, material: Material) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.position = at
	node.material_override = material
	add_child(node)
	return node


func column(at: Vector3, radius: float, height: float, material: Material) -> void:
	var mesh := CylinderMesh.new()
	mesh.top_radius = radius * 0.88
	mesh.bottom_radius = radius
	mesh.height = height
	mesh.radial_segments = 32
	put(mesh, at + Vector3(0, height * 0.5, 0), material)


func _ready() -> void:
	for text in OS.get_cmdline_user_args():
		a[text.get_slice("=", 0)] = text.substr(text.find("=") + 1)
	get_viewport().use_taa = a.taa == "1"
	Engine.max_fps = 0
	light_it()
	build()
	windows()
	lamps()
	people()
	if a.see == "1":
		see_through()
	if a.spell != "0":
		throw_spell()
	effects = load("res://smoke.gd").new()
	for i in int(a.smoke):
		effects._smoke(Vector3(1.7 + (i % 3) * 2.7, 0.0, -2.6 - 0.4 * (i % 2) + 5.0 * (i / 3)), i)
	for child in effects.get_children():
		effects.remove_child(child)
		add_child(child)
	var camera := Camera3D.new()
	add_child(camera)
	var c: Array = CAMS[a.cam]
	camera.fov = c[2]
	camera.look_at_from_position(c[0], c[1])
	camera.make_current()
	if a.has("out"):
		for i in int(a.frames):
			await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(a.out)
		get_tree().quit()


func _process(delta: float) -> void:
	time += delta
	cast.time = time
	cast.pose(figure)
	if spell: # The fire makes its lamp a little later than itself.
		var lamp: Light3D = spell.get_child(0) as Light3D if a.spell == "none" else spell.get_child(0).call("get_light")
		if lamp:
			lamp.light_bake_mode = 3 if ClassDB.class_has_integer_constant("Light3D", "BAKE_INSTANT") else 2
	if a.spell == "fly":
		spell.position.x = 1.2 + fmod(time * 6.0, 8.0)


func _exit_tree() -> void:
	glass._camera.free()
	glass.free()
	effects.free()
	cast.free()


func light_it() -> void:
	var sky := ProceduralSkyMaterial.new()
	sky.sky_top_color = Color(0.25, 0.42, 0.72)
	sky.sky_horizon_color = Color(0.72, 0.78, 0.86)
	sky.ground_horizon_color = Color(0.55, 0.52, 0.48)
	sky.ground_bottom_color = Color(0.3, 0.27, 0.22)
	var e := Environment.new()
	e.sky = Sky.new()
	e.sky.sky_material = sky
	e.background_mode = Environment.BG_SKY
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(0.6, 0.65, 0.8)
	e.ambient_light_energy = 0.1 if a.sdfgi == "0" else 0.0
	e.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED if a.sdfgi == "0" else Environment.REFLECTION_SOURCE_BG
	e.tonemap_mode = Environment.TONE_MAPPER_AGX
	e.tonemap_exposure = 1.25
	e.glow_enabled = true
	e.ssr_enabled = true
	e.sdfgi_enabled = a.sdfgi == "1"
	e.sdfgi_use_occlusion = false
	e.sdfgi_cascades = 4
	e.sdfgi_min_cell_size = 0.15
	e.sdfgi_energy = 1.0
	e.volumetric_fog_enabled = float(a.fog) > 0.0
	e.volumetric_fog_density = float(a.fog)
	e.volumetric_fog_anisotropy = 0.35
	e.volumetric_fog_length = 24.0
	e.volumetric_fog_ambient_inject = 0.0
	e.volumetric_fog_sky_affect = 0.0
	var world := WorldEnvironment.new()
	world.environment = e
	add_child(world)
	var sun := DirectionalLight3D.new()
	sun.look_at_from_position(Vector3.ZERO, Vector3(cos(deg_to_rad(33)) * cos(deg_to_rad(16)), -sin(deg_to_rad(33)), cos(deg_to_rad(33)) * sin(deg_to_rad(16))))
	sun.light_energy = 2.2
	sun.light_color = Color(1.0, 0.93, 0.8)
	sun.light_angular_distance = 0.5
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 40.0
	add_child(sun)


func build() -> void:
	var wall := stone(Color(0.72, 0.65, 0.54), Color(0.52, 0.43, 0.33), 0.75, 0.35)
	var marble := stone(Color(0.7, 0.66, 0.6), Color(0.3, 0.22, 0.17), 0.14, 0.3)
	var dark := stone(Color(0.34, 0.14, 0.11), Color(0.6, 0.42, 0.3), 0.3, 0.5)
	if a.wet == "1":
		wet(marble, dark)
	var half := SPACING * 1.5 + 1.0
	box(Vector3(5, -0.25, 0), Vector3(11, 0.5, half * 2.0 + 1.0), marble)
	var hides: Array[MeshInstance3D] = [box(Vector3(5, 6.25, 0), Vector3(11, 0.5, half * 2.0 + 1.0), wall)]
	for side: float in [-1.0, 1.0]:
		hides.append(box(Vector3(5, 3, side * (half + 0.25)), Vector3(11, 6, 0.5), wall))
		for x: float in [2.4, 5.6, 8.8]:
			column(Vector3(x, 0, side * (half - 0.45)), 0.24, 6.0, dark)
	hides.append(box(Vector3(10.75, 3, 0), Vector3(0.5, 6, half * 2.0), wall))
	if a.cam == "game": # As games do: what stands between the camera and the hall only keeps its shadow.
		for i: int in [0, 2, 3]:
			hides[i].cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	# The wall with the windows.
	box(Vector3(-0.2, (MIDDLE - PANE.y * 0.5) * 0.5, 0), Vector3(0.4, MIDDLE - PANE.y * 0.5, half * 2.0), wall)
	box(Vector3(-0.2, (MIDDLE + PANE.y * 0.5 + 6.0) * 0.5, 0), Vector3(0.4, 6.0 - MIDDLE - PANE.y * 0.5, half * 2.0), wall)
	for i in 4:
		var from := -half if i == 0 else (i - 2) * SPACING + PANE.x * 0.5
		var to := half if i == 3 else (i - 1) * SPACING - PANE.x * 0.5
		box(Vector3(-0.2, MIDDLE, (from + to) * 0.5), Vector3(0.4, PANE.y, to - from), wall)


func windows() -> void:
	glass = load("res://glass.gd").new()
	var picture := ImageTexture.create_from_image(glass._draw_glass())
	var place := Transform3D(Basis(Vector3(0, 0, -1), Vector3.UP, Vector3(1, 0, 0)), Vector3(-0.35, MIDDLE, 0))
	for i in 3:
		var look := StandardMaterial3D.new()
		look.albedo_color = Color.BLACK
		look.emission_enabled = true
		look.emission_texture = picture
		look.emission_energy_multiplier = 1.6
		var quad := QuadMesh.new()
		quad.size = PANE
		var pane := put(quad, Vector3.ZERO, look)
		pane.transform = place.translated(Vector3(0, 0, (i - 1) * SPACING))
		pane.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if a.glass == "1":
		var node: Node3D = ClassDB.instantiate("MathdotStainedGlass")
		node.texture = picture
		node.size = PANE
		node.columns = 3
		node.spacing = SPACING
		node.height_above_floor = MIDDLE
		node.wall_depth = 0.35
		node.fog_energy = 3.0
		node.follow_daylight = true
		node.transform = place
		add_child(node)


func lamps() -> void:
	var gold := StandardMaterial3D.new()
	gold.albedo_color = Color(0.85, 0.6, 0.25)
	gold.metallic = 1.0
	gold.roughness = 0.3
	for at: Vector3 in [Vector3(3.2, 0, -2.7), Vector3(6.4, 0, -2.9), Vector3(1.6, 0, 2.9), Vector3(5.4, 0, 3.3)]:
		column(at, 0.035, 1.48, gold)
		var ball := SphereMesh.new()
		ball.radius = 0.14
		ball.height = 0.28
		var glow := StandardMaterial3D.new()
		glow.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		glow.albedo_color = Color(2.2, 1.35, 0.6)
		glow.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA # Keeps it out of screen-space reflections.
		put(ball, at + Vector3(0, 1.6, 0), glow).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var lamp := OmniLight3D.new()
		lamp.position = at + Vector3(0, 1.6, 0)
		lamp.light_color = Color(1.0, 0.68, 0.36)
		lamp.light_energy = 0.45
		lamp.light_size = 0.14
		lamp.light_specular = 1.0 if a.shine == "1" else 0.0
		lamp.omni_range = 7.0
		add_child(lamp)
	# A soft panel of light at the far end, such as a screen of white silk.
	var panel := AreaLight3D.new()
	panel.position = Vector3(7.6, 2.0, -4.6)
	panel.rotation_degrees.y = 180.0
	panel.area_size = Vector2(1.6, 2.4)
	panel.light_color = Color(1.0, 0.86, 0.7)
	panel.light_energy = 0.4
	panel.area_range = 8.0
	add_child(panel)
	var silk := StandardMaterial3D.new()
	silk.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	silk.albedo_color = Color(1.0, 0.82, 0.62)
	var quad := QuadMesh.new()
	quad.size = Vector2(1.6, 2.4)
	put(quad, Vector3(7.6, 2.0, -4.62), silk).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func people() -> void:
	cast = load("res://living.gd").new()
	cast.args = { "living": a.living }
	figure = cast.make_figure(Vector3.ZERO)
	cast.pose(figure)
	var root: Node3D = figure.root
	cast.remove_child(root)
	var place := Node3D.new()
	place.position = Vector3(4.6, 0, 0.5)
	place.rotation_degrees.y = 60.0
	add_child(place)
	place.add_child(root)
	if figure.has("living"):
		figure.living.grow(40.0)


## A cloudy picture, from 0 to 1, with a hard or soft edge.
func patches(number: int, sharp: float) -> ImageTexture:
	var noise := FastNoiseLite.new()
	noise.seed = number
	noise.frequency = 0.01
	var image := noise.get_seamless_image(256, 256)
	for y in 256:
		for x in 256:
			var v := clampf((image.get_pixel(x, y).r - 0.5) * sharp + 0.55, 0.0, 1.0)
			image.set_pixel(x, y, Color(v, v, v))
	image.generate_mipmaps()
	return ImageTexture.create_from_image(image)


## Set by name, so that older engines can open this scene too.
func wet(ground: StandardMaterial3D, pillar: StandardMaterial3D) -> void:
	ground.roughness = 0.45
	ground.set("film_enabled", true)
	ground.set("film_ior", 1.333)
	ground.set("film_roughness", 0.02)
	ground.set("film_texture", patches(3, 6.0))
	pillar.set("leaf_enabled", true)
	pillar.set("leaf_texture", patches(5, 8.0))
	pillar.set("dust_enabled", true)
	pillar.set("dust_density", 0.25)
	pillar.set("dust_texture", patches(7, 2.0))


func see_through() -> void:
	var bent := StandardMaterial3D.new()
	bent.albedo_color = Color(0.9, 0.97, 1.0, 0.25)
	bent.roughness = 0.05
	bent.refraction_enabled = true
	bent.refraction_scale = 0.06
	var ball := SphereMesh.new()
	ball.radius = 0.3
	ball.height = 0.6
	put(ball, Vector3(5.85, 1.3, 2.5), bent)
	for i in 3:
		var pane := StandardMaterial3D.new()
		pane.albedo_color = [Color(0.9, 0.25, 0.15, 0.45), Color(0.15, 0.5, 0.9, 0.45), Color(0.95, 0.75, 0.2, 0.45)][i]
		pane.roughness = 0.1
		pane.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		pane.cull_mode = BaseMaterial3D.CULL_DISABLED
		var quad := QuadMesh.new()
		quad.size = Vector2(0.9, 1.7)
		var node := put(quad, Vector3(5.7, 0.95, 0.25), pane)
		node.rotation_degrees.y = 30.0 + i * 60.0 # They cut through each other.
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func throw_spell() -> void:
	spell = Node3D.new()
	spell.position = Vector3(5.0, 1.5, -1.5)
	add_child(spell)
	if a.spell == "none":
		var lamp := OmniLight3D.new()
		lamp.light_color = Color(1.0, 0.45, 0.15)
		lamp.light_energy = 3.0
		lamp.omni_range = 7.0
		lamp.shadow_enabled = true
		spell.add_child(lamp)
		return
	spell.add_child(ClassDB.instantiate("MathdotFire3D"))
	var fire: Node3D = spell.get_child(0)
	fire.call("apply_preset", 2)
	fire.set("light_energy", 3.0)
	fire.set("light_range", 7.0)
