extends SceneTree
# Future actual GPU fixture: isolated synthetic geometry, no user assets, no save files.
const SIZES = [Vector2i(64,64), Vector2i(65,65), Vector2i(1280,720), Vector2i(1366,768), Vector2i(1920,1080)]
const FRAMES = 18
const SHADER = """
shader_type spatial;
render_mode unshaded, fog_disabled, cull_disabled;
uniform int pattern = 0;
void fragment() {
    float x = SCREEN_UV.x;
    float l = 0.2;
    if (pattern == 0) {
        l = 0.2;
    } else if (pattern == 1) {
        l = x < 0.2 ? 5.2 : 0.2;
    } else if (pattern == 2) {
        l = x >= 0.8 ? 5.2 : 0.2;
    } else if (pattern == 3) {
        l = x >= 0.4 && x < 0.6 ? 5.2 : 0.2;
    }
    ALBEDO = vec3(l);
}
"""
var rows: Array = []
var failures: Array = []
func _initialize() -> void:
    call_deferred("_run")
func draw_frames(n: int) -> void:
    for i in range(n):
        await process_frame
        await RenderingServer.frame_post_draw
func region_mean(img: Image, rx: int, ry: int) -> float:
    var total: float = 0.0
    var n: int = 0
    for y in range(ry-2, ry+3):
        for x in range(rx-2, rx+3):
            total += img.get_pixel(x,y).r
            n += 1
    return total / float(n)
func capture(vp: SubViewport) -> Dictionary:
    var img: Image = vp.get_texture().get_image()
    if img == null or img.is_empty():
        return {}
    var w: int = img.get_width()
    var h: int = img.get_height()
    return {"size":[w,h],"format":img.get_format(),
        "left":region_mean(img,int(w*0.10),int(h*0.5)),
        "right":region_mean(img,int(w*0.90),int(h*0.5)),
        "central":region_mean(img,int(w*0.30),int(h*0.5))}
func _run() -> void:
    if RenderingServer.get_current_rendering_method() != "forward_plus":
        print("REFUSED: requires Forward+ with real GPU")
        quit(2)
        return
    if RenderingServer.get_rendering_device() == null:
        print("REFUSED: requires actual rendering device")
        quit(2)
        return
    for size in SIZES:
        var vp := SubViewport.new()
        vp.size = size
        vp.own_world_3d = true
        vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
        vp.transparent_bg = false
        root.add_child(vp)
        var cam := Camera3D.new()
        cam.projection = Camera3D.PROJECTION_ORTHOGONAL
        cam.size = 2.0
        var env := Environment.new()
        env.background_mode = Environment.BG_COLOR
        env.background_color = Color.BLACK
        env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
        cam.environment = env
        var attrs := CameraAttributesPractical.new()
        attrs.auto_exposure_min_sensitivity = 1.0
        attrs.auto_exposure_max_sensitivity = 80000.0
        attrs.auto_exposure_scale = 0.18
        attrs.auto_exposure_speed = 10.0
        attrs.auto_exposure_enabled = false
        cam.attributes = attrs
        vp.add_child(cam)
        cam.current = true
        var mesh := MeshInstance3D.new()
        var quad := QuadMesh.new()
        quad.size = Vector2(2.02*float(size.x)/float(size.y),2.02)
        mesh.mesh = quad
        mesh.position = Vector3(0,0,-2)
        var mat := ShaderMaterial.new()
        var shader := Shader.new()
        shader.code = SHADER
        mat.shader = shader
        mesh.material_override = mat
        vp.add_child(mesh)
        var row := {"requested_size":[size.x,size.y],"patterns":[]}
        for pattern in range(4):
            mat.set_shader_parameter("pattern", pattern)
            attrs.auto_exposure_enabled = false
            await draw_frames(3)
            var manual := capture(vp)
            # Enabled transition changes native exposure version; same scene and viewport.
            attrs.auto_exposure_enabled = true
            await draw_frames(3)
            var early := capture(vp)
            await draw_frames(FRAMES)
            var late := capture(vp)
            row["patterns"].append({"pattern":pattern,"manual":manual,"auto_early":early,"auto_late":late})
            if manual.is_empty() or early.is_empty() or late.is_empty():
                failures.append({"size":[size.x,size.y],"pattern":pattern,"reason":"empty capture"})
            elif manual["size"] != [size.x,size.y]:
                failures.append({"size":[size.x,size.y],"pattern":pattern,"reason":"unexpected size"})
        rows.append(row)
        vp.queue_free()
        await process_frame
    print("MATHDOT_EXPOSURE_RECEIPT " + JSON.stringify({"backend":RenderingServer.get_current_rendering_method(),"adapter":RenderingServer.get_video_adapter_name(),"rows":rows,"failures":failures}))
    quit(0 if failures.is_empty() else 1)
