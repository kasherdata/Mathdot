extends SceneTree
func _initialize():
    call_deferred("_run")
func _run():
    var doc := GLTFDocument.new()
    var state := GLTFState.new()
    var err := doc.append_from_file("res://sampler-roles.gltf",state)
    if err!=OK:
        print("append error=",err)
        quit(1)
        return
    var scene := doc.generate_scene(state)
    if scene==null:
        quit(2)
        return
    for node in scene.find_children("*","MeshInstance3D",true,false):
        var mat=node.get_active_material(0)
        if mat is BaseMaterial3D:
            print("import ",node.name," filter=",mat.texture_filter," repeat=",mat.texture_repeat)
    var exp:=GLTFDocument.new()
    var exported:=GLTFState.new()
    err=exp.append_from_scene(scene,exported)
    if err==OK:
        var path:="user://mathdot_sampler_roundtrip.gltf"
        err=exp.write_to_filesystem(exported,path)
        if err==OK:
            var data=JSON.parse_string(FileAccess.get_file_as_string(path))
            print("samplers ",data.get("samplers",[]))
            print("textures ",data.get("textures",[]))
            print("materials ",data.get("materials",[]))
    scene.free()
    quit()
