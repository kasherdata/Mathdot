extends Node

const LEVELS := {
    "party": "res://scenes/levels/party/party_trial.tscn",
    "town": "res://scenes/levels/act1/hedgewick.tscn",
}

func _ready() -> void:
    process_mode = Node.PROCESS_MODE_ALWAYS
    var args := OS.get_cmdline_user_args()
    if args.size() != 1 or not LEVELS.has(args[0]):
        push_error("Choose the fixed party or town benchmark")
        get_tree().quit(2)
        return
    if not OS.get_user_data_dir().contains("Mathdot ARPG Render Benchmark") or str(ProjectSettings.get_setting("discord/application_id", "")) != "":
        push_error("Benchmark storage/presence isolation not confirmed")
        get_tree().quit(2)
        return
    var kind: String = args[0]
    seed(386124)
    await get_tree().process_frame
    var settings := GameSettings.load_from()
    settings.window_size = Vector2i(1280, 720)
    settings.fullscreen = false
    settings.vsync_mode = DisplayServer.VSYNC_DISABLED
    settings.fps_limit = 0
    settings.background_fps = false
    settings.hdr_output = false
    settings.render_scale = 1.0
    settings.taa = false
    settings.smoothing = 4
    settings.shadow_quality = 3
    settings.ssao_quality = 2
    settings.ssil_quality = 2
    settings.ssr_quality = 2
    settings.texture_filtering = 4
    settings.volumetric_fog = false
    settings.apply()
    SaveGame.pending = null
    var level := (load(LEVELS[kind]) as PackedScene).instantiate()
    if level is LevelHost:
        level.save_path = "user://isolated_render_probe.json"
    add_child(level)
    if kind == "party":
        level.call("set_party_paused", true)
    else:
        get_tree().paused = true
    await get_tree().process_frame
    var active := get_viewport().get_camera_3d()
    if active == null:
        push_error("Game camera missing")
        get_tree().quit(2)
        return
    var camera := Camera3D.new()
    add_child(camera)
    camera.global_transform = active.global_transform
    camera.projection = active.projection
    camera.keep_aspect = active.keep_aspect
    camera.size = active.size
    camera.h_offset = active.h_offset
    camera.v_offset = active.v_offset
    camera.environment = active.environment
    camera.attributes = active.attributes
    camera.cull_mask = active.cull_mask
    camera.fov = active.fov
    camera.near = active.near
    camera.far = active.far
    camera.make_current()
    var initial := camera.global_transform
    var rid := get_viewport().get_viewport_rid()
    RenderingServer.viewport_set_measure_render_time(rid, true)
    var records := []
    for phase in range(3):
        camera.global_transform = initial
        camera.global_position += initial.basis.x * (float(phase) * 2.0 - 2.0)
        for j in range(75):
            await RenderingServer.frame_post_draw
        var png := "user://fixed_" + kind + "_" + str(phase) + ".png"
        var capture_result := get_viewport().get_texture().get_image().save_png(png)
        if capture_result != OK:
            push_error("PNG save failed")
            get_tree().quit(2)
            return
        var samples := []
        for j in range(120):
            await RenderingServer.frame_post_draw
            samples.append({
                "gpu_ms": RenderingServer.viewport_get_measured_render_time_gpu(rid),
                "cpu_ms": RenderingServer.viewport_get_measured_render_time_cpu(rid),
                "objects": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_OBJECTS_IN_FRAME),
                "primitives": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME),
                "draw_calls": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
                "vram_bytes": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED)
            })
        records.append({"phase":phase,"camera":str(camera.global_transform),"samples":samples, "png":png})
    var result := {"scene":kind,"adapter":RenderingServer.get_video_adapter_name(),"renderer":RenderingServer.get_current_rendering_method(),"driver":RenderingServer.get_current_rendering_driver_name(),"size":str(get_viewport().get_visible_rect().size),"records":records}
    var file := FileAccess.open("user://fixed_"+kind+".json",FileAccess.WRITE)
    if file == null:
        get_tree().quit(2)
        return
    file.store_string(JSON.stringify(result))
    file.close()
    print("MATHDOT_REAL_GAME_PROBE=PASS ", kind, " ", result.adapter, " frames=", records.size()*120, " viewport=", result.size)
    camera.queue_free()
    level.queue_free()
    get_tree().paused = false
    for j in range(12):
        await get_tree().process_frame
    get_tree().quit()

