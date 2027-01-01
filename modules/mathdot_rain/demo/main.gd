extends Node3D

var rain: MathdotRain
var camera: Camera3D
var wanderer: StaticBody3D
var focus: Node3D
var wet_materials: Array[ShaderMaterial] = []
var clock := 0.0
var paused_camera := false
var readout: Label

func wet_material(color: Color, roughness: float) -> ShaderMaterial:
    var shader := Shader.new()
    # Existing Mathdot wet_ground piece is only consumed through its public API.
    var wet_piece: String = MathdotShaders.get_include("wet_ground").code
    shader.code = "shader_type spatial;\n" + MathdotRain.get_ground_shader_code() + "\n" + wet_piece + """
uniform vec4 base_color : source_color = vec4(0.25, 0.27, 0.25, 1.0);
uniform float base_roughness = 0.85;
varying vec3 world_point;
void vertex() {
    world_point = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}
void fragment() {
    vec3 color = base_color.rgb;
    float rough = base_roughness;
    float shine = 0.5;
    vec3 bumps = vec3(0.5, 0.5, 1.0);
    float wet = mathdot_rain_wetness(world_point);
    float grain = sin(world_point.x * 8.0) * sin(world_point.z * 5.0) * 0.1;
    float local_height = 0.5 + grain;
    mathdot_wet(color, rough, shine, bumps, local_height, wet * 0.55 - 0.08, wet, 0.06, vec3(3.0, 5.0, 8.0));
    vec2 ripple = mathdot_rain_ripple(world_point);
    // Demo slabs are mostly horizontal. For general meshes, transform the
    // world-XZ ripple slope into the material's tangent frame before adding it.
    bumps.xy += ripple * 0.5;
    ALBEDO = color;
    ROUGHNESS = rough;
    SPECULAR = shine;
    NORMAL_MAP = clamp(bumps, vec3(0.0), vec3(1.0));
}
"""
    var mat := ShaderMaterial.new()
    mat.shader = shader
    mat.set_shader_parameter("base_color", color)
    mat.set_shader_parameter("base_roughness", roughness)
    wet_materials.append(mat)
    return mat

func simple_mat(color: Color) -> StandardMaterial3D:
    var m := StandardMaterial3D.new()
    m.albedo_color = color
    return m

func box(at: Vector3, dims: Vector3, material: Material, layer: int = 1, angle := 0.0) -> StaticBody3D:
    var body := StaticBody3D.new()
    body.collision_layer = layer
    body.collision_mask = 0
    var collision := CollisionShape3D.new()
    var shape := BoxShape3D.new()
    shape.size = dims
    collision.shape = shape
    body.add_child(collision)

    var visual := MeshInstance3D.new()
    var mesh := BoxMesh.new()
    mesh.size = dims
    mesh.material = material
    visual.mesh = mesh
    body.add_child(visual)
    add_child(body)
    body.position = at
    body.rotation.z = angle
    return body

func _ready() -> void:
    var env := WorldEnvironment.new()
    env.environment = Environment.new()
    env.environment.background_mode = Environment.BG_COLOR
    env.environment.background_color = Color(0.14, 0.19, 0.26)
    env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
    env.environment.ambient_light_color = Color(0.7, 0.78, 0.88)
    env.environment.ambient_light_energy = 0.45
    add_child(env)

    var light := DirectionalLight3D.new()
    light.rotation_degrees = Vector3(-48, -30, 0)
    light.light_color = Color(0.94, 0.94, 1.0)
    light.light_energy = 0.85
    light.shadow_enabled = true
    add_child(light)

    var yard := wet_material(Color(0.39, 0.34, 0.28), 0.92)
    var stone := wet_material(Color(0.43, 0.44, 0.42), 0.8)
    var tile := wet_material(Color(0.34, 0.19, 0.14), 0.87)
    box(Vector3(0, -0.1, 0), Vector3(34, 0.2, 34), yard)
    # Two tiled stone lanes cross the roof's boundary.
    for i in 16:
        for j in 4:
            box(Vector3(-6.0 + i * 0.8, 0.05, -1.5 + j * 0.8), Vector3(0.77, 0.1, 0.77), stone)
    box(Vector3(-2.6, 3.1, 0.0), Vector3(5.0, 0.22, 5.0), tile)
    for x in [-4.8, -0.4]:
        for z in [-2.2, 2.2]:
            box(Vector3(x, 1.5, z), Vector3(0.42, 3.0, 0.42), stone)

    # Stone semi-circular arch rebuilt from collision-backed segments. No
    # external assets. The open yard and passage show the dry/wet boundary.
    var arch_center := Vector3(3.5, 1.45, 0.1)
    for x in [1.8, 5.2]:
        box(Vector3(x, 0.75, 0.1), Vector3(0.55, 1.5, 1.65), stone)
    for i in 11:
        var a := PI * float(i) / 10.0
        var p := arch_center + Vector3(cos(a) * 1.7, sin(a) * 1.7, 0.0)
        box(p, Vector3(0.61, 0.48, 1.65), stone, 1, a + PI * 0.5)
    # A low moving form stands in exposed rain, then passes below roof/arch.
    wanderer = box(Vector3(0, 0.85, 0), Vector3(0.55, 1.7, 0.55), simple_mat(Color(0.22, 0.39, 0.53)), 2)

    focus = Node3D.new()
    focus.name = "Focus"
    add_child(focus)
    camera = Camera3D.new()
    camera.fov = 40.0
    add_child(camera)
    camera.current = true

    rain = MathdotRain.new()
    rain.name = "Rain"
    rain.follow_target = NodePath("../Focus")
    rain.grid_size = 64
    rain.span = 30.0
    rain.ceiling_y = 12.0
    rain.floor_y = -2.0
    rain.scan_budget = 512
    rain.rain_amount = 0.85
    rain.wet_time = 4.0
    rain.dry_time = 12.0
    rain.streak_width = 0.012
    rain.rain_color = Color(0.65, 0.77, 0.92, 0.48)
    add_child(rain)

    var ui := CanvasLayer.new()
    readout = Label.new()
    readout.position = Vector2(12, 12)
    ui.add_child(readout)
    add_child(ui)
    _update_camera()

func _update_camera() -> void:
    camera.position = focus.position + Vector3(9, 9, 6)
    camera.look_at(focus.position + Vector3(0, 0.5, 0))

func _process(delta: float) -> void:
    clock += delta
    var x := sin(clock * 0.45) * 6.0
    wanderer.position = Vector3(x, 0.85, -0.8)
    if not paused_camera:
        focus.position.x = sin(clock * 0.18) * 3.0
        _update_camera()
    for material in wet_materials:
        rain.update_ground_material(material)
    readout.text = "MathdotRain | Space: pause camera | R: rain/dry | D: closeup\nDepth: %s | wetness %.2f | streak %d | splash %d | drip %d" % ["ready" if rain.is_depth_ready() else "scanning", rain.get_wetness(), rain.get_visible_streaks(), rain.get_visible_splashes(), rain.get_visible_drips()]

func _unhandled_key_input(event: InputEvent) -> void:
    if not event is InputEventKey or not event.is_pressed() or event.is_echo():
        return
    if event.keycode == KEY_SPACE:
        paused_camera = not paused_camera
    elif event.keycode == KEY_R:
        rain.rain_amount = 0.0 if rain.rain_amount > 0.0 else 0.85
    elif event.keycode == KEY_D:
        camera.fov = 25.0 if camera.fov == 40.0 else 40.0

