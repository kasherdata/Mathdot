extends SceneTree
func _initialize():
    call_deferred("_run")

func _run():
    print("physical=", ProjectSettings.get_setting("rendering/lights_and_shadows/use_physical_light_units"))
    var doc := GLTFDocument.new()
    var state := GLTFState.new()
    var err := doc.append_from_file("res://punctual.gltf", state)
    if err != OK:
        print("append error=", err)
        quit(1)
        return
    var root := doc.generate_scene(state)
    if root == null:
        quit(2)
        return
    for node in root.find_children("*", "Light3D", true, false):
        print(JSON.stringify({"name": str(node.name), "type": node.get_class(), "energy": node.get_param(Light3D.PARAM_ENERGY), "intensity": node.get_param(Light3D.PARAM_INTENSITY), "range": node.get_param(Light3D.PARAM_RANGE), "angle_degrees": node.get_param(Light3D.PARAM_SPOT_ANGLE), "angle_attenuation": node.get_param(Light3D.PARAM_SPOT_ATTENUATION)}))
    for player in root.find_children("*", "AnimationPlayer", true, false):
        for name in player.get_animation_list():
            var anim: Animation = player.get_animation(name)
            for track in anim.get_track_count():
                var values := []
                for key in anim.track_get_key_count(track):
                    values.append(anim.track_get_key_value(track,key))
                print(JSON.stringify({"track":str(anim.track_get_path(track)), "values":values}))
    var exp := GLTFDocument.new()
    var exported := GLTFState.new()
    err = exp.append_from_scene(root, exported)
    if err == OK:
        var path := "user://mathdot_punctual_roundtrip.gltf"
        err = exp.write_to_filesystem(exported, path)
        if err == OK:
            var data = JSON.parse_string(FileAccess.get_file_as_string(path))
            print(JSON.stringify(data.get("extensions", {})))
            print(JSON.stringify(data.get("animations", [])))
    root.free()
    quit()
