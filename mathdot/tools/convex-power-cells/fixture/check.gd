extends SceneTree
func _initialize():
    var data = JSON.parse_string(FileAccess.get_file_as_string("res://example_output.json"))
    assert(data.cells.size() == 8)
    var cells = 0
    var indices = 0
    for c in data.cells:
        var a = PackedVector3Array()
        for v in c.vertices:
            a.append(Vector3(v[0], v[1], v[2]))
        var ix = PackedInt32Array()
        for t in c.triangles:
            # JSON mathematical outward normal is CCW, Godot front faces clockwise.
            ix.append(int(t[0]))
            ix.append(int(t[2]))
            ix.append(int(t[1]))
        var arrays = []
        arrays.resize(Mesh.ARRAY_MAX)
        arrays[Mesh.ARRAY_VERTEX] = a
        arrays[Mesh.ARRAY_INDEX] = ix
        var mesh = ArrayMesh.new()
        mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
        assert(mesh.get_surface_count() == 1)
        assert(mesh.surface_get_array_len(0) == a.size())
        assert(mesh.surface_get_array_index_len(0) == ix.size())
        var shape = ConvexPolygonShape3D.new()
        shape.points = a
        assert(shape.points.size() == a.size())
        assert(mesh.create_convex_shape(true, false) != null)
        indices += ix.size()
        cells += 1
    print("PASS mesh/convex shape native creation: cells=", cells, ", indices=", indices)
    quit()
