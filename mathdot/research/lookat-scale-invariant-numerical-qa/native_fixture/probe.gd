extends SceneTree
func _initialize() -> void:
    call_deferred("_run")
func v(a: Array) -> Vector3:
    return Vector3(a[0],a[1],a[2])
func js(x: Vector3) -> Variant:
    return [x.x,x.y,x.z] if x.is_finite() else null
func bs(b: Basis) -> Dictionary:
    var d: float = b.determinant()
    return {"columns":[js(b.x),js(b.y),js(b.z)],"det":d if is_finite(d) else null}
func _run() -> void:
    var data: Variant = JSON.parse_string(FileAccess.get_file_as_string("res://cases.json"))
    if not data is Array:
        quit(2)
        return
    var rows: Array = []
    for c in data:
        var t: Vector3 = v(c["target"])
        var u: Vector3 = v(c["up"])
        var f: bool = c["front"]
        var b: Basis = Basis.looking_at(t,u,f)
        var row := {"id":c["id"],"target":js(t),"up":js(u),"basis":bs(b)}
        if c["caller"]:
            var tr := Transform3D(Basis.IDENTITY,Vector3.ZERO).looking_at(t,u,f)
            row["transform"] = bs(tr.basis)
            # Native Node3D caller scale preservation check; isolated empty node, no scene/game.
            var node := Node3D.new()
            root.add_child(node)
            node.scale=Vector3(2,3,4)
            node.look_at_from_position(Vector3.ZERO,t,u,f)
            row["node"] = bs(node.global_transform.basis)
            row["node_scale"] = js(node.scale)
            node.free()
        rows.append(row)
    var o:=FileAccess.open("res://native_receipt.json",FileAccess.WRITE)
    if o==null:
        quit(2)
        return
    o.store_string(JSON.stringify({"version":Engine.get_version_info(),"rows":rows},"",true,true))
    o.close()
    print("MATHDOT_LOOKAT_RECEIPT rows="+str(rows.size()))
    quit(0)
