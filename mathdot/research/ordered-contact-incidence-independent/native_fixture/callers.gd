extends SceneTree
# Additional ordinary caller baseline controls; no engine instrumentation/patch.
func _initialize() -> void:
    call_deferred("_run")
func hull() -> ConvexPolygonShape3D:
    var s:=ConvexPolygonShape3D.new()
    s.points=PackedVector3Array([Vector3(0.3,0,0),Vector3(0.3,0.3,0),Vector3(-0.3,0,0.3),Vector3(-0.3,0.3,-0.3)])
    return s
func coords(v: Vector3) -> Array:
    return [v.x,v.y,v.z]
func _run() -> void:
    var shape:=hull()
    var ground:=StaticBody3D.new()
    var gs:=CollisionShape3D.new()
    var plane:=WorldBoundaryShape3D.new()
    plane.plane=Plane(Vector3.UP,0)
    gs.shape=plane
    ground.add_child(gs)
    root.add_child(ground)
    await physics_frame
    await physics_frame
    var rows: Array=[]
    var fails:int=0
    for j in range(16):
        var b:=Basis(Vector3(0.3,0.8,0.4).normalized(),j*0.29)
        for y in [-0.6,0.1,1.2]:
            var q:=PhysicsShapeQueryParameters3D.new()
            q.shape=shape
            q.transform=Transform3D(b,Vector3(0,y,0))
            var coll: PackedVector3Array=root.world_3d.direct_space_state.collide_shape(q,16)
            var overlap: bool=not root.world_3d.direct_space_state.intersect_shape(q,16).is_empty()
            if y==-0.6 and (not overlap or coll.is_empty()):fails+=1
            if y==1.2 and (overlap or not coll.is_empty()):fails+=1
            var contact: Array=[]
            for v in coll:
                if not v.is_finite():fails+=1
                contact.append(coords(v))
            rows.append({"mode":"world_boundary_contact","rotation":j,"y":y,"overlap":overlap,"contacts":contact})
        var q:=PhysicsShapeQueryParameters3D.new()
        q.shape=shape
        q.transform=Transform3D(b,Vector3(0,1.8,0))
        q.motion=Vector3(0,-3,0)
        var fraction: PackedFloat32Array=root.world_3d.direct_space_state.cast_motion(q)
        if fraction.size()!=2 or not is_finite(fraction[0]) or not is_finite(fraction[1]) or fraction[0]>fraction[1]:fails+=1
        rows.append({"mode":"world_boundary_cast_motion","rotation":j,"fractions":Array(fraction)})
    ground.free()
    await physics_frame
    # Ordinary rigid-body continuous collision setting; result-only diagnostic (actual branch not instrumented).
    var wall:=StaticBody3D.new()
    var ws:=CollisionShape3D.new()
    var box:=BoxShape3D.new()
    box.size=Vector3(0.15,5,5)
    ws.shape=box
    wall.add_child(ws)
    root.add_child(wall)
    var rb:=RigidBody3D.new()
    rb.gravity_scale=0
    rb.linear_damp_mode=RigidBody3D.DAMP_MODE_REPLACE
    rb.linear_damp=0
    rb.lock_rotation=true
    rb.continuous_cd=true
    var cs:=CollisionShape3D.new()
    cs.shape=shape
    rb.add_child(cs)
    rb.position=Vector3(-3,0,0)
    rb.linear_velocity=Vector3(180,0,0)
    root.add_child(rb)
    for i in range(8):
        await physics_frame
        rows.append({"mode":"continuous_cd_body","frame":i,"position":coords(rb.position),"velocity":coords(rb.linear_velocity)})
        if not rb.position.is_finite() or not rb.linear_velocity.is_finite():fails+=1
    rb.free()
    wall.free()
    print("MATHDOT_CONTACT_CALLERS "+JSON.stringify({"version":Engine.get_version_info(),"rows":rows,"failures":fails},"",true,true))
    quit(0 if fails==0 else 1)
