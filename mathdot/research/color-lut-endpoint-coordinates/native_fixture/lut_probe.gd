extends SceneTree
# Research fixture: run on real GPU with project.godot, non-headless.
# godot --path <this-directory> --rendering-method forward_plus --script lut_probe.gd
# Repeat mobile and gl_compatibility separately. No scene or engine patch required.
const SIZE = Vector2i(256, 64)
var viewport: SubViewport
var env: Environment
func _initialize() -> void:
    call_deferred("_run")

func _capture(tex: Texture) -> Image:
    env.adjustment_color_correction = tex
    await process_frame
    await process_frame
    await RenderingServer.frame_post_draw
    return viewport.get_texture().get_image()

func _make_gradient(n: int, floating: bool) -> GradientTexture1D:
    var gradient := Gradient.new()
    gradient.set_color(0, Color.BLACK)
    gradient.set_color(1, Color.WHITE)
    var out := GradientTexture1D.new()
    out.gradient = gradient
    out.width = n
    out.use_hdr = floating
    return out

func _make_cube(dims: Vector3i, center_baked: bool) -> ImageTexture3D:
    var slices: Array[Image] = []
    for z in range(dims.z):
        var img := Image.create_empty(dims.x, dims.y, false, Image.FORMAT_RGBA8)
        for y in range(dims.y):
            for x in range(dims.x):
                var v := Vector3(x, y, z)
                if center_baked:
                    v = (v + Vector3(0.5, 0.5, 0.5)) / Vector3(dims)
                else:
                    v /= Vector3(dims - Vector3i.ONE)
                img.set_pixel(x, y, Color(v.x, v.y, v.z, 1.0))
        slices.append(img)
    var out := ImageTexture3D.new()
    var err := out.create(Image.FORMAT_RGBA8, dims.x, dims.y, dims.z, false, slices)
    if err != OK:
        push_error("LUT creation failed: " + str(err))
        return null
    return out

func _lerp_axis(x: float, n: int, center_baked: bool, fixed: bool, floating: bool) -> float:
    var pos: float = clampf(x * (n - 1) if fixed else x * n - 0.5, 0.0, n - 1)
    var i: int = floori(pos)
    var j: int = mini(i + 1, n - 1)
    var a: float = (i + 0.5) / n if center_baked else float(i) / (n - 1)
    var b: float = (j + 0.5) / n if center_baked else float(j) / (n - 1)
    if not floating:
        a = roundf(a * 255.0) / 255.0
        b = roundf(b * 255.0) / 255.0
    return lerpf(a, b, pos - i)

func _report(name: String, base: Image, actual: Image, dims: Vector3i, center_baked: bool, floating: bool) -> void:
    var raw_sum: float = 0
    var fixed_sum: float = 0
    var change_sum: float = 0
    var raw_max: float = 0
    var fixed_max: float = 0
    var change_max: float = 0
    var count: int = 0
    for y in range(8, SIZE.y - 8):
        for x in range(4, SIZE.x - 4):
            var c := base.get_pixel(x, y)
            var d := actual.get_pixel(x, y)
            var a := Vector3(c.r, c.g, c.b)
            var v := Vector3(d.r, d.g, d.b)
            for k in range(3):
                var rerr: float = absf(v[k]-_lerp_axis(a[k],dims[k],center_baked,false,floating))
                var ferr: float = absf(v[k]-_lerp_axis(a[k],dims[k],center_baked,true,floating))
                var cerr: float = absf(v[k]-a[k])
                raw_sum += rerr
                fixed_sum += ferr
                change_sum += cerr
                raw_max = maxf(raw_max,rerr)
                fixed_max = maxf(fixed_max,ferr)
                change_max = maxf(change_max,cerr)
                count += 1
    print(JSON.stringify({"case":name,"count":count,"raw_mae":raw_sum/count,"raw_max":raw_max,"fixed_mae":fixed_sum/count,"fixed_max":fixed_max,"change_mae":change_sum/count,"change_max":change_max,"actual_format":actual.get_format()}))

func _run() -> void:
    if DisplayServer.get_name().to_lower() == "headless":
        printerr("This test requires actual GPU viewport rendering, not a dummy headless renderer.")
        quit(2)
        return
    viewport = SubViewport.new()
    viewport.size = SIZE
    viewport.own_world_3d = true
    viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
    viewport.msaa_3d = Viewport.MSAA_DISABLED
    viewport.screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED
    viewport.use_debanding = false
    root.add_child(viewport)
    var cam := Camera3D.new()
    cam.projection = Camera3D.PROJECTION_ORTHOGONAL
    cam.size = 2.0
    cam.position = Vector3(0,0,4)
    viewport.add_child(cam)
    cam.current = true
    env = Environment.new()
    env.background_mode = Environment.BG_COLOR
    env.background_color = Color.BLACK
    env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
    env.adjustment_enabled = true
    env.adjustment_brightness = 1.0
    env.adjustment_contrast = 1.0
    env.adjustment_saturation = 1.0
    var world := WorldEnvironment.new()
    world.environment = env
    viewport.add_child(world)
    var plane := MeshInstance3D.new()
    var quad := QuadMesh.new()
    quad.size = Vector2(8.0,2.0)
    plane.mesh = quad
    var mat := ShaderMaterial.new()
    var shader := Shader.new()
    shader.code = """
shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled;
vec3 decode_srgb(vec3 x) {
    return mix(x/12.92,pow((x+0.055)/1.055,vec3(2.4)),step(vec3(0.04045),x));
}
void fragment(){
    vec3 s=vec3(UV.x,UV.y,1.0-UV.x);
    ALBEDO=OUTPUT_IS_SRGB?s:decode_srgb(s);
}
"""
    mat.shader = shader
    plane.material_override = mat
    viewport.add_child(plane)
    var base: Image = await _capture(null)
    if base == null or base.is_empty():
        push_error("Empty viewport capture")
        quit(3)
        return
    # Verify usable no-LUT plateau/ramp rather than accepting a blank or incorrectly framed image.
    if absf(base.get_pixel(16,32).r-base.get_pixel(240,32).r)<0.7:
        push_error("Invalid baseline gradient; check viewport camera/color output")
        quit(4)
        return
    for n in [2,17,33,256]:
        var grad := _make_gradient(n,false)
        await process_frame
        var im: Image = await _capture(grad)
        var baked: Image = grad.get_image()
        var bake_max: float = 0.0
        for i in range(n):
            bake_max = maxf(bake_max,absf(baked.get_pixel(i,0).r-roundf(float(i)/(n-1)*255.0)/255.0))
        print(JSON.stringify({"case":"gradient_bake_"+str(n),"max_expected_endpoint_difference":bake_max}))
        _report("gradient_u8_"+str(n),base,im,Vector3i(n,n,n),false,false)
    # FP32 gradient R/G/B encode mismatch can expose separate linear-output transfer ordering.
    var fp := _make_gradient(33,true)
    var fi: Image = await _capture(fp)
    _report("gradient_fp32_33",base,fi,Vector3i(33,33,33),false,true)
    for dims in [Vector3i(17,17,17),Vector3i(33,33,33),Vector3i(7,17,33)]:
        var cube := _make_cube(dims,false)
        if cube == null:
            quit(5)
            return
        var im: Image = await _capture(cube)
        _report("endpoint_cube_"+str(dims),base,im,dims,false,false)
    var center := _make_cube(Vector3i(17,17,17),true)
    var ci: Image = await _capture(center)
    _report("legacy_center_cube_17",base,ci,Vector3i(17,17,17),true,false)
    print("Observe raw-vs-corrected errors; do not treat fixture output as GPU pass unless baseline and color encoding checked.")
    quit()
