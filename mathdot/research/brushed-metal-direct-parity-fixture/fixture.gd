extends SceneTree
const SHA = preload("res://direct.gdshader")
const F0 = Color(0.94,0.66,0.27)
func _initialize():
    call_deferred("run_fixture")
func run_fixture():
    var world = Node3D.new()
    root.add_child(world)
    var env = WorldEnvironment.new()
    env.environment = Environment.new()
    env.environment.background_mode = Environment.BG_COLOR
    env.environment.background_color = Color(0.025,0.025,0.025)
    env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
    env.environment.ambient_light_color = Color(0,0,0)
    env.environment.ambient_light_energy = 0.0
    env.environment.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
    world.add_child(env)
    var cam = Camera3D.new()
    cam.projection = Camera3D.PROJECTION_ORTHOGONAL
    cam.size = 12.0
    world.add_child(cam)
    cam.position = Vector3(0,0,6)
    cam.look_at(Vector3.ZERO,Vector3.UP)
    cam.current = true
    var obj = MeshInstance3D.new()
    var mesh = SphereMesh.new()
    mesh.radius = 0.56
    mesh.height = 1.12
    mesh.radial_segments = 64
    mesh.rings = 32
    obj.mesh = mesh
    world.add_child(obj)
    var light1 = DirectionalLight3D.new()
    var light2 = DirectionalLight3D.new()
    world.add_child(light1)
    world.add_child(light2)
    for l in [light1,light2]:
        l.light_angular_distance = 0
        l.shadow_enabled = false
        l.light_energy = 0.55
    light1.light_color = Color(1.0,0.75,0.42)
    light2.light_color = Color(0.35,0.65,1.0)
    var dirs = [[Vector3(-0.65,0.2,0.74),Vector3(0.6,-0.25,0.76)],
                [Vector3(-0.20,0.7,0.65),Vector3(0.8,0.1,0.45)]]
    var raw = JSON.parse_string(FileAccess.get_file_as_string("res://table.json"))
    assert(raw.rows.size()==3)
    var img = Image.create_empty(128,3,false,Image.FORMAT_RGBAF)
    for j in range(3):
        assert(raw.rows[j].size()==128)
        for i in range(128):
            var v = raw.rows[j][i]
            img.set_pixel(i,j,Color(v[0],v[1],v[2],v[3]))
    var table_tex = ImageTexture.create_from_image(img)
    var args = OS.get_cmdline_user_args()
    var validate = "--validate" in args
    var output = "user://brushed-parity"
    if "--output" in args:
        output = args[args.find("--output")+1]
    if not validate:
        DirAccess.make_dir_recursive_absolute(output)
    var rows = [[0.72,0.0],[0.72,0.8],[0.80,0.8]]
    var count = 0
    for j in range(3):
        for l in range(2):
            light1.look_at(-dirs[l][0].normalized(),Vector3.UP)
            light2.look_at(-dirs[l][1].normalized(),Vector3.UP)
            # Native material always constructed and captured FIRST.
            var native = StandardMaterial3D.new()
            native.albedo_color = F0.linear_to_srgb()
            native.metallic = 1.0
            native.roughness = rows[j][0]
            native.diffuse_mode = BaseMaterial3D.DIFFUSE_LAMBERT
            native.specular_mode = BaseMaterial3D.SPECULAR_SCHLICK_GGX
            native.anisotropy_enabled = rows[j][1] > 0.01
            native.anisotropy = rows[j][1]
            obj.material_override = native
            for m in range(3):
                if m > 0:
                    var sh = ShaderMaterial.new()
                    sh.shader = SHA
                    sh.set_shader_parameter("energy_rows",table_tex)
                    sh.set_shader_parameter("f0_color",Vector3(F0.r,F0.g,F0.b))
                    sh.set_shader_parameter("rough_setting",rows[j][0])
                    sh.set_shader_parameter("aniso_setting",rows[j][1])
                    sh.set_shader_parameter("row_v",(j+0.5)/3.0)
                    sh.set_shader_parameter("candidate",m==2)
                    obj.material_override=sh
                var name = "mat%d-light%d-mode%d"%[j,l,m]
                print(name)
                count+=1
                if not validate:
                    await process_frame
                    await process_frame
                    await RenderingServer.frame_post_draw
                    assert(root.get_texture().get_image().save_png(output.path_join(name+".png"))==OK)
    print("PASS ",count," scene-state rows, validation_only=",validate)
    quit()
