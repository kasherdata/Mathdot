extends SceneTree
# Standalone native script wrapper, not engine code. Uses existing Basis for ordinary/held paths.
func _initialize() -> void:
    call_deferred("_run")
func v(a: Array) -> Vector3:
    return Vector3(a[0],a[1],a[2])
func js(x: Vector3) -> Variant:
    return [x.x,x.y,x.z] if x.is_finite() else null
func bs(b: Basis) -> Dictionary:
    var d: float = b.determinant()
    return {"columns":[js(b.x),js(b.y),js(b.z)],"det":d if is_finite(d) else null}
func arr(x: Vector3) -> PackedFloat64Array:
    return PackedFloat64Array([float(x.x),float(x.y),float(x.z)])
func cross64(a: PackedFloat64Array,b: PackedFloat64Array) -> PackedFloat64Array:
    return PackedFloat64Array([a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]])
func norm64(a: PackedFloat64Array) -> float:
    var m: float = maxf(absf(a[0]),maxf(absf(a[1]),absf(a[2])))
    if m==0.0:return 0.0
    return m*sqrt(pow(a[0]/m,2.0)+pow(a[1]/m,2.0)+pow(a[2]/m,2.0))
func unit64(a: PackedFloat64Array, s: float=1.0) -> PackedFloat64Array:
    var n: float = norm64(a)
    if n==0.0:return PackedFloat64Array([0.0,0.0,0.0])
    return PackedFloat64Array([s*a[0]/n,s*a[1]/n,s*a[2]/n])
func castv(a: PackedFloat64Array) -> Vector3:
    return Vector3(a[0],a[1],a[2])
func valid(b: Basis) -> bool:
    if not b.x.is_finite() or not b.y.is_finite() or not b.z.is_finite():return false
    return absf(b.x.length_squared()-1.0)<=0.00001 and absf(b.y.length_squared()-1.0)<=0.00001 and absf(b.z.length_squared()-1.0)<=0.00001 and absf(b.x.dot(b.y))<=0.00001 and absf(b.x.dot(b.z))<=0.00001 and absf(b.y.dot(b.z))<=0.00001 and absf(b.determinant()-1.0)<=0.00001
func maxdiff(a: Basis,b: Basis) -> float:
    var x: Vector3=(a.x-b.x).abs()
    var y: Vector3=(a.y-b.y).abs()
    var z: Vector3=(a.z-b.z).abs()
    return maxf(maxf(x.x,maxf(x.y,x.z)),maxf(maxf(y.x,maxf(y.y,y.z)),maxf(z.x,maxf(z.y,z.z))))
func guarded(t: Vector3,u: Vector3,front: bool) -> Dictionary:
    var old: Basis = Basis.looking_at(t,u,front)
    if t.is_zero_approx() or u.is_zero_approx() or not t.is_finite() or not u.is_finite():
        return {"basis":old,"changed":false,"held":true}
    var z0: Vector3=t.normalized()*(1.0 if front else -1.0)
    var x0: Vector3=u.cross(z0)
    var risk: bool=x0.is_zero_approx() or not x0.is_finite() or not z0.is_normalized() or not valid(old)
    if not risk:
        return {"basis":old,"changed":false,"held":false}
    var td: PackedFloat64Array=arr(t)
    var ud: PackedFloat64Array=arr(u)
    var cr: PackedFloat64Array=cross64(ud,td)
    var sin_angle: float=norm64(cr)/(norm64(td)*norm64(ud))
    if not is_finite(sin_angle) or sin_angle<=0.00004:
        return {"basis":old,"changed":false,"held":true}
    var s: float=1.0 if front else -1.0
    var zd: PackedFloat64Array=unit64(td,s)
    var xd: PackedFloat64Array=unit64(cr,s)
    var yd: PackedFloat64Array=unit64(cross64(zd,xd))
    xd=unit64(cross64(yd,zd))
    var b:=Basis(castv(xd),castv(yd),castv(zd))
    if not valid(b):
        return {"basis":old,"changed":false,"held":true}
    if valid(old) and maxdiff(old,b)<=0.00001:
        return {"basis":old,"changed":false,"held":false}
    return {"basis":b,"changed":true,"held":false}
func _run() -> void:
    var data: Variant=JSON.parse_string(FileAccess.get_file_as_string("res://cases.json"))
    if not data is Array:
        quit(2)
        return
    var rows: Array=[]
    for c in data:
        var t: Vector3=v(c["target"])
        var u: Vector3=v(c["up"])
        var f: bool=c["front"]
        var g: Dictionary=guarded(t,u,f)
        var b: Basis=g["basis"]
        var r: Dictionary={"id":c["id"],"basis":bs(b),"changed":g["changed"],"held":g["held"]}
        if c["caller"]:
            var node:=Node3D.new()
            root.add_child(node)
            node.scale=Vector3(2,3,4)
            if g["changed"]:
                # Emulate current Node3D caller after guarded Basis; no production edit.
                var original_scale: Vector3=node.scale
                node.global_transform=Transform3D(b,Vector3.ZERO)
                node.scale=original_scale
            else:
                node.look_at_from_position(Vector3.ZERO,t,u,f)
            r["node"]=bs(node.global_transform.basis)
            r["node_scale"]=js(node.scale)
            node.free()
        rows.append(r)
    var o:=FileAccess.open("res://candidate_receipt.json",FileAccess.WRITE)
    if o==null:
        quit(2)
        return
    o.store_string(JSON.stringify({"version":Engine.get_version_info(),"rows":rows},"",true,true))
    o.close()
    print("MATHDOT_LOOKAT_CANDIDATE_RECEIPT rows="+str(rows.size()))
    quit(0)
