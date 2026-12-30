extends SceneTree
# Diagnostic only, not executed in this research lane.
func _initialize():
    call_deferred("_run")

func coords(p: PackedVector2Array) -> Array:
    var out := []
    for q in p:
        out.append([q.x, q.y])
    return out

func v3(v: Vector3) -> Array:
    return [v.x, v.y, v.z]

func _run():
    var doc := GLTFDocument.new()
    var state := GLTFState.new()
    var err := doc.append_from_file("res://uv-bindings.gltf", state, GLTFDocument.IMPORT_FLAG_GENERATE_TANGENT_ARRAYS)
    print("append error=", err)
    if err != OK:
        quit(1)
        return
    var root := doc.generate_scene(state)
    if root == null:
        quit(2)
        return
    for node in root.find_children("*", "MeshInstance3D", true, false):
        if node.mesh == null or node.mesh.get_surface_count() == 0:
            continue
        var arr = node.mesh.surface_get_arrays(0)
        var mat = node.get_surface_override_material(0)
        if mat == null:
            mat = node.mesh.surface_get_material(0)
        if mat is BaseMaterial3D:
            print(JSON.stringify({
                "name": str(node.name),
                "material": mat.resource_name,
                "primary_uv": coords(arr[Mesh.ARRAY_TEX_UV]) if arr[Mesh.ARRAY_TEX_UV] != null else [],
                "secondary_uv": coords(arr[Mesh.ARRAY_TEX_UV2]) if arr[Mesh.ARRAY_TEX_UV2] != null else [],
                "ao_uv2": mat.get_flag(BaseMaterial3D.FLAG_AO_ON_UV2),
                "emission_uv2": mat.get_flag(BaseMaterial3D.FLAG_EMISSION_ON_UV2),
                "uv1_offset": v3(mat.get_uv1_offset()), "uv1_scale": v3(mat.get_uv1_scale()),
                "uv2_offset": v3(mat.get_uv2_offset()), "uv2_scale": v3(mat.get_uv2_scale())
            }))
    for player in root.find_children("*", "AnimationPlayer", true, false):
        for name in player.get_animation_list():
            var anim: Animation = player.get_animation(name)
            for track in anim.get_track_count():
                print("track ", name, " path=", anim.track_get_path(track))
    var exp := GLTFDocument.new()
    var exported := GLTFState.new()
    err = exp.append_from_scene(root, exported)
    if err == OK:
        var path := "user://mathdot_uv_binding_roundtrip.gltf"
        err = exp.write_to_filesystem(exported, path)
        print("export error=", err)
        if err == OK:
            var json = JSON.parse_string(FileAccess.get_file_as_string(path))
            if typeof(json) == TYPE_DICTIONARY:
                for mat in json.get("materials", []):
                    var pbr = mat.get("pbrMetallicRoughness", {})
                    print(JSON.stringify({"name": mat.get("name", ""),
                        "base": pbr.get("baseColorTexture", {}),
                        "mr": pbr.get("metallicRoughnessTexture", {}),
                        "normal": mat.get("normalTexture", {}),
                        "ao": mat.get("occlusionTexture", {}),
                        "emission": mat.get("emissiveTexture", {})}))
    root.free()
    quit()
