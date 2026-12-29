extends SceneTree
func _initialize() -> void:
    call_deferred("_run")
func _run() -> void:
    var out: Array = []
    var s: float = pow(2.0,-24.0)
    for count in [32768,65536,131072]:
        var st := SurfaceTool.new()
        st.begin(Mesh.PRIMITIVE_TRIANGLES)
        for k in range(count):
            st.add_vertex(Vector3.ZERO)
            st.add_vertex(Vector3(s,0,0))
            st.add_vertex(Vector3(0,s,0))
        st.index()
        st.generate_normals()
        var a := st.commit_to_arrays()
        var normals: PackedVector3Array = a[Mesh.ARRAY_NORMAL]
        var idx: PackedInt32Array = a[Mesh.ARRAY_INDEX]
        var ns: Array = []
        for j in range(3):
            var n: Vector3 = normals[idx[j]]
            ns.append([n.x,n.y,n.z] if n.is_finite() else null)
        out.append({"triangles":count,"edge_scale":s,"normals":ns,"index_count":idx.size()})
    print("MATHDOT_VALENCE_RECEIPT "+JSON.stringify({"version":Engine.get_version_info(),"rows":out},"",true,true))
    quit(0)
