extends SceneTree
func _initialize() -> void:
    call_deferred("_run")
func vec(v: Vector3) -> Variant:
    if not v.is_finite():
        return null
    return [v.x,v.y,v.z]
func _run() -> void:
    var text: String = FileAccess.get_file_as_string("res://cases.json")
    var data: Variant = JSON.parse_string(text)
    if not data is Array:
        print("REFUSE invalid fixture")
        quit(2)
        return
    var out: Array = []
    var failures: Array = []
    for c in data:
        var st := SurfaceTool.new()
        st.begin(Mesh.PRIMITIVE_TRIANGLES)
        var n: int = c["positions"].size()
        for i in range(n):
            var p: Array = c["positions"][i]
            var uv: Array = c["uv"][i]
            st.set_smooth_group(int(c["groups"][i]))
            st.set_uv(Vector2(uv[0],uv[1]))
            st.add_vertex(Vector3(p[0],p[1],p[2]))
        if c["indexed"]:
            st.index()
        st.generate_normals(c["flip"])
        var arr: Array = st.commit_to_arrays()
        var vs: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
        var ns: PackedVector3Array = arr[Mesh.ARRAY_NORMAL]
        var uvs: PackedVector2Array = arr[Mesh.ARRAY_TEX_UV]
        var idx: PackedInt32Array = PackedInt32Array()
        if arr[Mesh.ARRAY_INDEX] != null:
            idx = arr[Mesh.ARRAY_INDEX]
        var vout: Array = []
        var nout: Array = []
        var uvout: Array = []
        var count: int = idx.size() if not idx.is_empty() else vs.size()
        if count != n or vs.size()!=ns.size() or uvs.size()!=vs.size():
            failures.append([c["id"],"topology count"])
            continue
        for i in range(count):
            var j: int = idx[i] if not idx.is_empty() else i
            vout.append(vec(vs[j]))
            nout.append(vec(ns[j]))
            uvout.append([uvs[j].x,uvs[j].y])
        out.append({"id":c["id"],"positions":vout,"normals":nout,"uv":uvout,"unique_count":vs.size(),"index_count":idx.size()})
    var report := {"version":Engine.get_version_info(),"cases":out,"failures":failures}
    var f := FileAccess.open("res://native_receipt.json",FileAccess.WRITE)
    if f == null:
        print("REFUSE receipt write")
        quit(2)
        return
    f.store_string(JSON.stringify(report,"",true,true))
    f.close()
    print("MATHDOT_NORMAL_RECEIPT cases="+str(out.size())+" failures="+str(failures.size()))
    quit(0 if failures.is_empty() else 1)
