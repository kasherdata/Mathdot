extends SceneTree
func _initialize():
    call_deferred("_run")
func _run():
    var doc := GLTFDocument.new()
    var state := GLTFState.new()
    var err := doc.append_from_file("res://camera-color.gltf", state)
    if err != OK:
        print("append error=", err)
        quit(1)
        return
    var scene := doc.generate_scene(state)
    if scene == null:
        quit(2)
        return
    for cam in scene.find_children("*", "Camera3D", true, false):
        print("camera ", cam.name, " size=", cam.size, " fov=",cam.fov, " aspect_mode=",cam.keep_aspect)
    for node in scene.find_children("*", "MeshInstance3D", true, false):
        var mat = node.get_active_material(0)
        if mat is BaseMaterial3D:
            print("material ", mat.albedo_color, " emission=", mat.emission)
    for light in scene.find_children("*", "Light3D", true, false):
        print("light color ",light.light_color)
    for player in scene.find_children("*", "AnimationPlayer", true, false):
        for name in player.get_animation_list():
            var anim: Animation = player.get_animation(name)
            for track in anim.get_track_count():
                var values := []
                for key in anim.track_get_key_count(track):
                    values.append(str(anim.track_get_key_value(track,key)))
                print("track ",name," ",anim.track_get_path(track)," values=",values)
    var exp := GLTFDocument.new()
    var exported := GLTFState.new()
    err = exp.append_from_scene(scene, exported)
    if err == OK:
        var path := "user://mathdot_camera_color_roundtrip.gltf"
        err = exp.write_to_filesystem(exported, path)
        if err == OK:
            var data=JSON.parse_string(FileAccess.get_file_as_string(path))
            print("camera exports ", data.get("cameras", []))
            print("animation exports ", data.get("animations", []))
    scene.free()
    quit()
