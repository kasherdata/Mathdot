extends SceneTree
const SHADER = preload("res://receiver.gdshader")
func mesh_at(mesh: Mesh, pos: Vector3, mat: Material, casts: bool) -> MeshInstance3D:
    var n = MeshInstance3D.new()
    n.mesh = mesh
    n.position = pos
    n.material_override = mat
    n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if casts else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    return n

func _initialize():
    call_deferred("run_fixture")

func run_fixture():
    var world = Node3D.new()
    root.add_child(world)
    var env = WorldEnvironment.new()
    env.environment = Environment.new()
    env.environment.background_mode = Environment.BG_COLOR
    env.environment.background_color = Color(0,0,0)
    env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
    env.environment.ambient_light_color = Color(0,0,0)
    env.environment.ambient_light_energy = 0.0
    world.add_child(env)
    var camera = Camera3D.new()
    camera.projection = Camera3D.PROJECTION_ORTHOGONAL
    camera.size = 8.0
    camera.position = Vector3(0, 5, 0)
    world.add_child(camera)
    camera.look_at(Vector3.ZERO, Vector3(0,0,-1))
    camera.current = true
    var floor_mesh = PlaneMesh.new()
    floor_mesh.size = Vector2(12,12)
    var floor_mat = ShaderMaterial.new()
    floor_mat.shader = SHADER
    var floor_node = mesh_at(floor_mesh,Vector3.ZERO,floor_mat,false)
    world.add_child(floor_node)
    var native_clear = StandardMaterial3D.new()
    native_clear.albedo_color = Color(0.6,0.6,0.6).linear_to_srgb()
    native_clear.diffuse_mode = BaseMaterial3D.DIFFUSE_LAMBERT
    native_clear.specular_mode = BaseMaterial3D.SPECULAR_DISABLED
    native_clear.roughness = 1.0
    # Actual glass mesh, shadow OFF. Opaque native shadow must not duplicate the modeled filter.
    # The acceptance camera omits it via render layer 2; the physical panel is present.
    var glass_mat = StandardMaterial3D.new()
    glass_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
    glass_mat.albedo_color = Color(0.2,0.35,0.7,0.1)
    var glass_mesh = PlaneMesh.new()
    glass_mesh.size = Vector2(3,3)
    var glass = mesh_at(glass_mesh,Vector3(0,2,0),glass_mat,false)
    glass.layers = 2
    world.add_child(glass)
    camera.cull_mask = 1
    # A real native shadow-only opaque blocker, remains in native shadow caster list.
    var blocker_mesh = BoxMesh.new()
    blocker_mesh.size = Vector3(0.55,0.08,0.72)
    var blocker = mesh_at(blocker_mesh,Vector3(0.35,1.0,-0.2),StandardMaterial3D.new(),true)
    blocker.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
    world.add_child(blocker)
    var sun = DirectionalLight3D.new()
    sun.shadow_enabled = true
    sun.directional_shadow_max_distance = 20.0
    sun.light_angular_distance = 0.0
    world.add_child(sun)
    # Single directional light by construction. No colored fake lamp or emissive receiver.
    var args = OS.get_cmdline_user_args()
    var validate = "--validate" in args
    var out = "user://sun-fixture"
    if "--output" in args:
        out = args[args.find("--output")+1]
    if not validate:
        DirAccess.make_dir_recursive_absolute(out)
    var rows = [
        ["native_clear",Vector3(0.35,1.0,0.18),Color.WHITE,1.0,false,false,0.0,1],
        ["clear",Vector3(0.35,1.0,0.18),Color.WHITE,1.0,false,false,0.0,1],
        ["colored",Vector3(0.35,1.0,0.18),Color.WHITE,1.0,true,false,0.0,1],
        ["color_blocker",Vector3(0.35,1.0,0.18),Color.WHITE,1.0,true,true,0.0,1],
        ["clear_blocker",Vector3(0.35,1.0,0.18),Color.WHITE,1.0,false,true,0.0,1],
        ["rotated_clear",Vector3(-0.44,1.0,0.27),Color.WHITE,1.0,false,false,0.0,1],
        ["warm_clear",Vector3(-0.44,1.0,0.27),Color(1.0,0.57,0.22),1.0,false,false,0.0,1],
        ["dim_clear",Vector3(-0.44,1.0,0.27),Color.WHITE,0.25,false,false,0.0,1],
        ["rotated",Vector3(-0.44,1.0,0.27),Color.WHITE,1.0,true,false,0.0,1],
        ["warm",Vector3(-0.44,1.0,0.27),Color(1.0,0.57,0.22),1.0,true,false,0.0,1],
        ["dim",Vector3(-0.44,1.0,0.27),Color.WHITE,0.25,true,false,0.0,1],
        ["off",Vector3(-0.44,1.0,0.27),Color.WHITE,0.0,true,false,0.0,1],
        ["tiny16",Vector3(0.35,1.0,0.18),Color.WHITE,1.0,true,false,0.25,16],
        ["tiny64",Vector3(0.35,1.0,0.18),Color.WHITE,1.0,true,false,0.25,64],
        ["wide16",Vector3(0.35,1.0,0.18),Color.WHITE,1.0,true,false,3.0,16],
        ["wide64",Vector3(0.35,1.0,0.18),Color.WHITE,1.0,true,false,3.0,64]
    ]
    assert(world.get_children().filter(func(n): return n is DirectionalLight3D).size() == 1)
    assert(glass.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF)
    assert(blocker.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY)
    for row in rows:
        floor_node.material_override = native_clear if row[0] == "native_clear" else floor_mat
        sun.look_at(-Vector3(row[1]).normalized(),Vector3(0,0,1))
        sun.light_color = row[2]
        sun.light_energy = row[3]
        floor_mat.set_shader_parameter("enabled",row[4])
        blocker.visible = row[5]
        sun.light_angular_distance = row[6]
        # SOURCE metadata is the actual sun node property; no independent angular proxy.
        floor_mat.set_shader_parameter("disk_radius",tan(deg_to_rad(sun.light_angular_distance)))
        floor_mat.set_shader_parameter("sample_count",row[7])
        assert(sun.global_basis.z.dot(Vector3(row[1]).normalized()) > 0.99999)
        assert(not row[5] or row[6] == 0.0)
        print("ROW ",row[0]," toward sun ",sun.global_basis.z," energy ",sun.light_energy)
        if not validate:
            await process_frame
            await process_frame
            await RenderingServer.frame_post_draw
            var image = root.get_texture().get_image()
            assert(image.save_png(out.path_join(row[0]+".png")) == OK)
    print("PASS ",rows.size()," scene state rows; validation only=",validate)
    quit()
