extends SceneTree
# Diagnostic only; this script has not been run on a native Mathdot build.
func _initialize():
    call_deferred("_run")

func rgba(c: Color) -> Array:
    return [c.r, c.g, c.b, c.a]

func first_pixel(t: Texture2D):
    if t == null:
        return null
    var image := t.get_image()
    if image == null or image.is_empty():
        return null
    if image.is_compressed():
        image.decompress()
    return rgba(image.get_pixel(0, 0))

func log_material(m: BaseMaterial3D, tag: String):
    print(JSON.stringify({
        "tag": tag, "name": m.resource_name,
        "metallic_uniform": m.get_metallic(), "roughness_uniform": m.get_roughness(),
        "albedo_stored": rgba(m.get_albedo()), "emission_stored": rgba(m.get_emission()),
        "emission_linear": rgba(m.get_emission().srgb_to_linear()),
        "emission_energy": m.get_emission_energy_multiplier(),
        "ao_light_affect": m.get_ao_light_affect(),
        "ao_first_texel": first_pixel(m.get_texture(BaseMaterial3D.TEXTURE_AMBIENT_OCCLUSION)),
        "metallic_first_texel": first_pixel(m.get_texture(BaseMaterial3D.TEXTURE_METALLIC)),
        "roughness_first_texel": first_pixel(m.get_texture(BaseMaterial3D.TEXTURE_ROUGHNESS)),
        "albedo_first_texel": first_pixel(m.get_texture(BaseMaterial3D.TEXTURE_ALBEDO))
    }))

func _run():
    for path in ["res://core.gltf", "res://specgloss.gltf"]:
        var doc := GLTFDocument.new()
        var state := GLTFState.new()
        var err := doc.append_from_file(path, state)
        print("append ", path, " error=", err)
        if err != OK:
            continue
        for mat in state.get_materials():
            if mat is BaseMaterial3D:
                log_material(mat, path + ": state")
        var root := doc.generate_scene(state)
        if root == null:
            continue
        for node in root.find_children("*", "MeshInstance3D", true, false):
            if node.mesh and node.mesh.get_surface_count() > 0:
                var mat = node.get_surface_override_material(0)
                if mat == null:
                    mat = node.mesh.surface_get_material(0)
                if mat is BaseMaterial3D:
                    log_material(mat, str(node.name))
        if path == "res://core.gltf":
            var exp := GLTFDocument.new()
            var exp_state := GLTFState.new()
            var e := exp.append_from_scene(root, exp_state)
            if e == OK:
                var output = "user://mathdot_material_fixture_roundtrip.gltf"
                e = exp.write_to_filesystem(exp_state, output)
                print("export error=", e)
                if e == OK:
                    var json = JSON.parse_string(FileAccess.get_file_as_string(output))
                    if typeof(json) == TYPE_DICTIONARY:
                        for m in json.get("materials", []):
                            if m.has("emissiveFactor"):
                                print("export emission ", m.get("name", ""), " ", m["emissiveFactor"])
                            if m.has("occlusionTexture"):
                                print("export AO ", m.get("name", ""), " ", m["occlusionTexture"])
        root.free()
    quit()
