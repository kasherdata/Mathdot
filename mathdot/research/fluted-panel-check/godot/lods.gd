extends SceneTree
# Godot's own importer class makes its automatic levels of detail for each dense mesh
func _init() -> void:
	var dir := ProjectSettings.globalize_path("res://").path_join("../m/").simplify_path() + "/"
	for f in DirAccess.get_files_at(dir):
		if not f.ends_with(".dense.bin"): continue
		var b := FileAccess.get_file_as_bytes(dir + f)
		var h := b.slice(0, 8).to_int32_array()
		var nv := h[0]; var nt := h[1]; var o := 8
		var p := b.slice(o, o + nv * 12).to_vector3_array(); o += nv * 12
		var n := b.slice(o, o + nv * 12).to_vector3_array(); o += nv * 12
		var uv := b.slice(o, o + nv * 8).to_vector2_array(); o += nv * 8
		var ix := b.slice(o, o + nt * 12).to_int32_array()
		for i in range(0, ix.size(), 3): # Godot's front faces are clockwise
			var t := ix[i + 1]; ix[i + 1] = ix[i + 2]; ix[i + 2] = t
		var a := []; a.resize(Mesh.ARRAY_MAX)
		a[Mesh.ARRAY_VERTEX] = p; a[Mesh.ARRAY_NORMAL] = n; a[Mesh.ARRAY_TEX_UV] = uv; a[Mesh.ARRAY_INDEX] = ix
		var im := ImporterMesh.new()
		im.add_surface(Mesh.PRIMITIVE_TRIANGLES, a)
		im.generate_lods(20.0, 0.0, [])
		for l in im.get_surface_lod_count(0):
			var li := im.get_surface_lod_indices(0, l)
			for i in range(0, li.size(), 3):
				var t := li[i + 1]; li[i + 1] = li[i + 2]; li[i + 2] = t
			var out := PackedByteArray(); out.append_array(PackedInt32Array([nv, li.size() / 3]).to_byte_array())
			out.append_array(b.slice(8, 8 + nv * 32)); out.append_array(li.to_byte_array())
			var g := FileAccess.open(dir + f.replace(".dense.bin", ".godot%d.bin" % (li.size() / 3)), FileAccess.WRITE)
			g.store_buffer(out); g.close()
			print(f, " lod ", l, " tris ", li.size() / 3, " switch-size ", im.get_surface_lod_size(0, l))
	quit()
