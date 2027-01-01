extends SceneTree
func v(a:Array)->Vector3:return Vector3(a[0],a[1],a[2])
func _initialize():call_deferred("_run")
func _run():
 var j=JSON.parse_string(FileAccess.get_file_as_string("res://cases.json"))
 var body=StaticBody3D.new();var cs=CollisionShape3D.new();body.add_child(cs);root.add_child(body)
 var out=[]
 for i in range(j.size()):
  var r=j[i]
  var a=v(r.a);var b=v(r.b);var p=v(r.p)
  for winding in [false,true]:
   for cyclic in [0,1,2]:
    var tris=PackedVector3Array()
    for k in [0,3]:
     var t=[v(r.tris[k]),v(r.tris[k+1]),v(r.tris[k+2])]
     if winding:t=[t[0],t[2],t[1]]
     for h in range(3):tris.append(t[(h+cyclic)%3])
    var s=ConcavePolygonShape3D.new();s.backface_collision=true;s.set_faces(tris);cs.shape=s
    for transformed in [false,true]:
     body.transform=Transform3D(Basis(Vector3(0,1,0),Vector3(-1,0,0),Vector3(0,0,1)),Vector3(10,-20,30)) if transformed else Transform3D.IDENTITY
     await physics_frame
     await physics_frame
     for reverse in [false,true]:
      var aa=b if reverse else a;var bb=a if reverse else b
      var h0=Geometry3D.segment_intersects_triangle(aa,bb,tris[0],tris[1],tris[2])
      var h1=Geometry3D.segment_intersects_triangle(aa,bb,tris[3],tris[4],tris[5])
      var r0=Geometry3D.ray_intersects_triangle(aa,bb-aa,tris[0],tris[1],tris[2])
      var r1=Geometry3D.ray_intersects_triangle(aa,bb-aa,tris[3],tris[4],tris[5])
      var wa=body.transform*aa;var wb=body.transform*bb
      var inverse_exact=body.transform.affine_inverse()*wa==aa and body.transform.affine_inverse()*wb==bb
      var q=PhysicsRayQueryParameters3D.create(wa,wb);q.hit_back_faces=true
      var ray=root.world_3d.direct_space_state.intersect_ray(q)
      q.hit_back_faces=false
      var front_ray=root.world_3d.direct_space_state.intersect_ray(q)
      var front=Plane(tris[0],tris[1],tris[2]).normal.dot(bb-aa)<0
      out.append({"id":i,"transformed":transformed,"inverse_exact":inverse_exact,"front_expected":front,"front_physics":not front_ray.is_empty(),"winding":winding,"cyclic":cyclic,"reverse":reverse,"seg0":h0!=null,"seg1":h1!=null,"ray0":r0!=null,"ray1":r1!=null,"physics":not ray.is_empty(),"physics_err":0 if ray.is_empty() else ray.position.distance_to(body.transform*p),"seg0_err":0 if h0==null else h0.distance_to(p),"seg1_err":0 if h1==null else h1.distance_to(p)})
 print(JSON.stringify(out))
 quit()
