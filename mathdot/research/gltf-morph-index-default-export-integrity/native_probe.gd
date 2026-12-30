extends SceneTree
func _initialize():
    call_deferred("_run")
func dump_meshes(scene: Node, label: String):
    for node in scene.find_children("*", "MeshInstance3D", true, false):
        var values := []
        for i in node.mesh.get_blend_shape_count():
            values.append([str(node.mesh.get_blend_shape_name(i)),node.get_blend_shape_value(i)])
        print(label," ",node.name," ",values)
func _run():
    var doc := GLTFDocument.new()
    var state := GLTFState.new()
    var err := doc.append_from_file("res://morph-bindings.gltf", state)
    if err != OK:
        print("append error=",err)
        quit(1)
        return
    var scene := doc.generate_scene(state,30,false,false)
    if scene==null:
        quit(2)
        return
    dump_meshes(scene,"static_before_tree")
    root.add_child(scene)
    for player in scene.find_children("*", "AnimationPlayer", true, false):
        for name in player.get_animation_list():
            if str(name)=="RESET":
                continue
            var anim: Animation = player.get_animation(name)
            for track in anim.get_track_count():
                print("track ",name," ",anim.track_get_path(track)," type=",anim.track_get_type(track)," interpolation=",anim.track_get_interpolation_type(track))
            player.play(name)
            for t in [0.0,0.25,0.5,1.0]:
                player.seek(t,true)
                dump_meshes(scene,str(name)+" t="+str(t))
            player.stop()
    for node in scene.find_children("PartialMixedExport","MeshInstance3D",true,false):
        node.set_blend_shape_value(1,0.8)
    var exp := GLTFDocument.new()
    var exported := GLTFState.new()
    err=exp.append_from_scene(scene,exported)
    if err==OK:
        var path := "user://mathdot_morph_bindings_roundtrip.gltf"
        err=exp.write_to_filesystem(exported,path)
        if err==OK:
            var data=JSON.parse_string(FileAccess.get_file_as_string(path))
            print("exported animations ",data.get("animations",[]))
            print("exported mesh defaults ",data.get("meshes",[]))
    scene.queue_free()
    quit()
