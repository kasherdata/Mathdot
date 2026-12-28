extends Node
const Budget = preload("res://budget.gd")
var controller = Budget.new()
var portrait: SubViewport
var back_view: SubViewport
var label: Label
var mannequin: Node3D
var camera: Camera3D
var background_objects: Array[MeshInstance3D] = []
var enabled := false
var bench := false
var level := 0
var frame := 0
var samples := 0
var missed := 0
var cut_side := false
var mode_button: Button
var motion := true
var requested_vrs := false

func _ready() -> void:
	var back := ColorRect.new()
	back.color = Color(0.07, 0.11, 0.15)
	back.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(back)
	var title := Label.new()
	title.text = "Character Focus | opt-in isolated portrait laboratory"
	title.position = Vector2(24, 20)
	title.add_theme_font_size_override("font_size",22)
	add_child(title)
	portrait = SubViewport.new()
	portrait.size = Vector2i(640, 480)
	portrait.own_world_3d = true
	portrait.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	portrait.scaling_3d_mode = Viewport.SCALING_3D_MODE_BILINEAR
	portrait.scaling_3d_scale=1.0
	add_child(portrait)
	var display := TextureRect.new()
	display.texture = portrait.get_texture()
	display.position = Vector2(24, 66)
	display.size = Vector2(640, 480)
	add_child(display)
	var world := Node3D.new()
	portrait.add_child(world)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.15, 0.19, 0.27)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.6, 0.7, 0.85)
	env.environment.ambient_light_energy = 0.35
	world.add_child(env)
	mannequin = Node3D.new()
	world.add_child(mannequin)
	piece(Vector3(0, 0.65, 0), Vector3(0.87, 1.35, 0.45), Color(0.24, 0.48, 0.61))
	piece(Vector3(0, 1.63, 0), Vector3(0.53, 0.69, 0.52), Color(0.83, 0.66, 0.49))
	for side in [-1, 1]:
		piece(Vector3(side*0.13, 1.7, 0.24), Vector3(0.09, 0.06, 0.04), Color(0.07, 0.1, 0.15))
		piece(Vector3(side*0.59, 0.65, 0), Vector3(0.28, 1.1, 0.27), Color(0.26, 0.51, 0.65))
	for i in range(25):
		var angle := float(i) * TAU / 25.0
		piece(Vector3(0.24*cos(angle), 1.94, 0.23*sin(angle)), Vector3(0.075, 0.22, 0.075), Color(0.12, 0.08, 0.05))
	for i in range(14):
		piece(Vector3((i%7-3)*0.1, 0.4+0.13*floor(i/7.0), 0.20), Vector3(0.046, 0.046, 0.046), Color(0.95, 0.7, 0.24))
	camera = Camera3D.new()
	camera.position = Vector3(2.0, 1.35, 4.3)
	world.add_child(camera)
	camera.look_at(Vector3(0, 1.1, 0))
	camera.current = true
	var key := DirectionalLight3D.new()
	world.add_child(key)
	key.rotation_degrees = Vector3(-35, -25, 0)
	key.light_energy = 2.1
	key.shadow_enabled=true
	build_background()
	mode_button = Button.new()
	mode_button.text = "Focus: OFF (baseline)"
	mode_button.position = Vector2(24, 570)
	add_child(mode_button)
	mode_button.pressed.connect(toggle_focus)
	var cut := Button.new()
	cut.text = "Camera cut"
	cut.position = Vector2(250, 570)
	add_child(cut)
	cut.pressed.connect(camera_cut)
	var benchmark := Button.new()
	benchmark.text = "Toggle timed A/B (600 frames)"
	benchmark.position = Vector2(380, 570)
	add_child(benchmark)
	benchmark.pressed.connect(func(): bench = not bench; frame = 0; samples = 0; missed = 0)
	var stop_motion := CheckButton.new()
	stop_motion.text="Rotate portrait"
	stop_motion.button_pressed=true
	stop_motion.position=Vector2(690,570)
	add_child(stop_motion)
	stop_motion.toggled.connect(func(on): motion=on)
	label = Label.new()
	label.position = Vector2(24, 620)
	add_child(label)
	var vrs=CheckBox.new()
	vrs.text="Request 2×2 shading in separate background (if supported)"
	vrs.position=Vector2(24,682)
	add_child(vrs)
	var map=Image.create(40,60,false,Image.FORMAT_RGB8)
	map.fill(Color(85.0/255.0,85.0/255.0,0.0))
	back_view.vrs_texture=ImageTexture.create_from_image(map)
	vrs.toggled.connect(func(on):
		requested_vrs=on
		back_view.vrs_mode=Viewport.VRS_TEXTURE if on else Viewport.VRS_DISABLED
		reset())
	RenderingServer.viewport_set_measure_render_time(portrait.get_viewport_rid(), true)
	RenderingServer.viewport_set_measure_render_time(back_view.get_viewport_rid(), true)
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
	if DisplayServer.get_name()=="headless":print("FOCUS_HEADLESS_READY baseline=1.0, no GPU claim")

func piece(pos: Vector3, scl: Vector3, col: Color) -> void:
	var mesh := MeshInstance3D.new()
	mesh.mesh = SphereMesh.new()
	mesh.position = pos
	mesh.scale = scl
	var mat := StandardMaterial3D.new()
	mat.albedo_color = col
	mat.roughness = 0.55
	mesh.material_override = mat
	mannequin.add_child(mesh)

func build_background()->void:
	back_view=SubViewport.new()
	back_view.size=Vector2i(320,480)
	back_view.own_world_3d=true
	back_view.render_target_update_mode=SubViewport.UPDATE_ALWAYS
	add_child(back_view)
	var display=TextureRect.new()
	display.texture=back_view.get_texture()
	display.position=Vector2(690,66)
	display.size=Vector2(320,480)
	add_child(display)
	var world=Node3D.new()
	back_view.add_child(world)
	var env=WorldEnvironment.new()
	env.environment=Environment.new()
	env.environment.background_mode=Environment.BG_COLOR
	env.environment.background_color=Color(.10,.14,.20)
	env.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color=Color(.65,.70,.83)
	env.environment.ambient_light_energy=.45
	world.add_child(env)
	var cam=Camera3D.new()
	world.add_child(cam)
	cam.position=Vector3(10,10,18)
	cam.look_at(Vector3(0,0,0))
	cam.current=true
	var sun=DirectionalLight3D.new()
	world.add_child(sun);sun.rotation_degrees=Vector3(-45,-25,0);sun.shadow_enabled=true;sun.light_energy=2
	var sphere=SphereMesh.new()
	sphere.radial_segments=32;sphere.rings=16
	var mat=StandardMaterial3D.new()
	mat.albedo_color=Color(.3,.5,.6)
	mat.roughness=.4
	for i in range(320):
		var x=i%16
		var z=int(i/16.0)
		var m=MeshInstance3D.new();m.mesh=sphere;m.material_override=mat
		m.position=Vector3((x-7.5)*.65,sin(i*.37)*.5,(z-9.5)*.65)
		m.scale=Vector3.ONE*.65
		world.add_child(m);background_objects.append(m)
		m.visible=i<120
	var caption=Label.new()
	caption.position=Vector2(690,45)
	caption.text="Separate background workload"
	add_child(caption)
	var load_slider=HSlider.new()
	load_slider.position=Vector2(690,550);load_slider.size=Vector2(320,18)
	load_slider.min_value=0;load_slider.max_value=320;load_slider.step=16;load_slider.value=120
	add_child(load_slider)
	load_slider.value_changed.connect(func(value):
		for i in background_objects.size():background_objects[i].visible=i<int(value)
		reset())

func reset() -> void:
	controller.reset()
	set_level(0)

func toggle_focus() -> void:
	enabled = not enabled
	mode_button.text = "Focus: AUTO" if enabled else "Focus: OFF (baseline)"
	reset()

func camera_cut() -> void:
	cut_side = not cut_side
	camera.position.x = -2.0 if cut_side else 2.0
	camera.look_at(Vector3(0, 1.1, 0))
	reset()

func set_level(k: int) -> void:
	if k != level:
		level = k
		portrait.scaling_3d_scale = Budget.SCALES[k]

func _process(delta: float) -> void:
	frame += 1
	if motion:mannequin.rotate_y(delta * 0.2)
	if bench and frame%600 == 1:
		if samples > 0:
			print("A/B ", "focus" if enabled else "baseline", ": ", missed, "/", samples, " GPU budget misses (warmup excluded)")
		toggle_focus()
		samples = 0
		missed = 0
	var p := RenderingServer.viewport_get_measured_render_time_gpu(portrait.get_viewport_rid())
	var b := RenderingServer.viewport_get_measured_render_time_gpu(back_view.get_viewport_rid())
	var r := RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid())
	if p <= 0.0 or b<=0.0 or r <= 0.0 or not is_finite(p+b+r):
		controller.reset()
		set_level(0)
		label.text = "GPU timings unavailable; safe baseline. No CPU time substitution."
		return
	var total := p+b+r
	var elapsed_frames=frame%600
	if not bench or elapsed_frames>30:
		samples += 1
		if total > Budget.TARGET: missed += 1
	set_level(controller.observe(p,total,enabled))
	label.text = "Portrait %.2fx | measured viewport GPU sum %.2f ms | target %.2f ms | spare %.2f ms\nTiming samples %d; budget misses %d; stability %d/12. Separate test viewport, not in-world composition." % [Budget.SCALES[level], total, Budget.TARGET, Budget.TARGET-total, samples, missed, controller.stable]
