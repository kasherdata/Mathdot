extends Node3D

var marks: MathdotGroundMarks
var walker: MeshInstance3D
var camera: Camera3D
var elapsed := 0.0
var next_foot := 0.0
var left := true
var cast_spell := false
var paused := false
var close_up := false
var label: Label

func _ready() -> void:
    var env := WorldEnvironment.new()
    env.environment = Environment.new()
    env.environment.background_mode = Environment.BG_COLOR
    env.environment.background_color = Color(0.37, 0.46, 0.52)
    env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
    env.environment.ambient_light_color = Color(0.8, 0.85, 1.0)
    env.environment.ambient_light_energy = 0.5
    add_child(env)
    var sun := DirectionalLight3D.new()
    add_child(sun)
    sun.rotation_degrees = Vector3(-48, -28, 0)
    sun.shadow_enabled = true

    marks = MathdotGroundMarks.new()
    marks.resolution = 1024
    marks.footprint_half_life = 12.0
    marks.grass_half_life = 5.0
    marks.scorch_half_life = 18.0
    marks.wet_half_life = 12.0
    add_child(marks)

    var capsule := CapsuleMesh.new()
    capsule.radius = 0.23
    capsule.height = 1.65
    walker = MeshInstance3D.new()
    walker.mesh = capsule
    var clothing := StandardMaterial3D.new()
    clothing.albedo_color = Color(0.21, 0.31, 0.51)
    walker.material_override = clothing
    add_child(walker)
    walker.position = Vector3(-10.0, 0.825, 0.0)
    marks.follow_target = marks.get_path_to(walker)
    marks.register_character(walker, 0.40, 1.0, 0.12)

    var common := MathdotGroundMarks.get_shader_include().code
    var ground_shader := Shader.new()
    ground_shader.code = "shader_type spatial;\n" + common + """
varying vec3 world_at;
void vertex() {
    world_at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}
void fragment() {
    vec4 marks = mathdot_marks_values(world_at.xz);
    float grass = smoothstep(-0.4, 0.4, -world_at.x);
    vec3 mud = vec3(0.28, 0.17, 0.09);
    vec3 lawn = vec3(0.19, 0.30, 0.08);
    vec3 base = mix(mud, lawn, grass);
    base *= 1.0 + 0.065 * sin(world_at.x * 31.0) * sin(world_at.z * 23.0);
    base *= 1.0 - 0.28 * marks.r - 0.18 * marks.g;
    base = mix(base, vec3(0.034, 0.019, 0.010), marks.b * 0.94);
    ALBEDO = base * mix(1.0, 0.54, marks.a);
    ROUGHNESS = mix(0.89, 0.24, marks.a);
    vec3 normal_world = mathdot_marks_dent_normal(world_at.xz, 0.035);
    NORMAL = normalize((VIEW_MATRIX * vec4(normal_world, 0.0)).xyz);
}
"""
    var ground_material := ShaderMaterial.new()
    ground_material.shader = ground_shader
    var surface := MeshInstance3D.new()
    var plane := PlaneMesh.new()
    plane.size = Vector2(80, 24)
    surface.mesh = plane
    surface.material_override = ground_material
    add_child(surface)
    marks.bind_material(ground_material)
    
    var blade_shader := Shader.new()
    blade_shader.code = "shader_type spatial; render_mode cull_disabled;\n" + common + "\n" + MathdotShaders.get_include("bending_grass").code + """
void vertex() {
    vec3 root_world = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
    vec2 wind = vec2(0.10 * sin(TIME * 1.3 + root_world.x), 0.08);
    wind = mathdot_marks_bend_wind(root_world.xz, inverse(MODEL_MATRIX), wind, 1.2);
    mathdot_bend(VERTEX, NORMAL, TANGENT, 0.42, wind);
}
void fragment() {
    ALBEDO = vec3(0.11, 0.29, 0.046);
    ROUGHNESS = 0.95;
}
"""
    var blade_material := ShaderMaterial.new()
    blade_material.shader = blade_shader
    marks.bind_material(blade_material)
    var ribbon := QuadMesh.new()
    ribbon.size = Vector2(0.09, 0.42)
    ribbon.center_offset = Vector3(0.0, 0.21, 0.0)
    ribbon.subdivide_depth = 4
    var blades := MultiMesh.new()
    blades.transform_format = MultiMesh.TRANSFORM_3D
    blades.mesh = ribbon
    blades.instance_count = 3200
    var rng := RandomNumberGenerator.new()
    rng.seed = 3841
    for i in blades.instance_count:
        var transform := Transform3D(Basis(Vector3.UP, rng.randf_range(-PI, PI)),
            Vector3(rng.randf_range(-17.0, -0.45), 0.0, rng.randf_range(-5.0, 5.0)))
        blades.set_instance_transform(i, transform)
    var field := MultiMeshInstance3D.new()
    field.multimesh = blades
    field.material_override = blade_material
    field.extra_cull_margin = 0.5
    add_child(field)
    
    camera = Camera3D.new()
    add_child(camera)
    camera.current = true
    camera.fov = 44
    var layer := CanvasLayer.new()
    add_child(layer)
    label = Label.new()
    label.position = Vector2(18, 14)
    layer.add_child(label)
    label.text = "Persistent ground marks | Space: pause/resume walking | C: toggle close view | R: restart"
    marks.add_round_mark(Vector3(6, 0, 1.6), MathdotGroundMarks.WET, 1.25)
    marks.refresh()

func _process(delta: float) -> void:
    if not paused:
        elapsed += delta
        var progress := minf(elapsed * 1.7, 20)
        walker.position = Vector3(-10.0 + progress, 0.825, 0.3 * sin(progress * 0.4))
        while next_foot <= progress and next_foot < 20.0:
            var point := Vector3(-10.0 + next_foot, 0.0, 0.3 * sin(next_foot * 0.4) + (0.105 if left else -0.105))
            marks.add_footprint(point, Vector2(1, 0.12 * cos(next_foot * 0.4)), left, 0.22, 0.35)
            left = not left
            next_foot += 0.41
        if not cast_spell and progress >= 13.0:
            cast_spell = true
            marks.add_round_mark(Vector3(3.8, 0, -1.2), MathdotGroundMarks.SCORCH, 1.6)
            marks.add_round_mark(Vector3(4.6, 0, -0.6), MathdotGroundMarks.SCORCH, 0.8, 0.8)
    var center := walker.position + Vector3(0, -0.825, 0)
    camera.position = center + (Vector3(2.5, 3.7, 2.5) if close_up else Vector3(0, 10.8, 8.9))
    camera.look_at(center)

func _input(event: InputEvent) -> void:
    if event is InputEventKey and event.pressed and not event.echo:
        if event.keycode == KEY_SPACE:
            paused = not paused
        elif event.keycode == KEY_C:
            close_up = not close_up
        elif event.keycode == KEY_R:
            get_tree().reload_current_scene()
