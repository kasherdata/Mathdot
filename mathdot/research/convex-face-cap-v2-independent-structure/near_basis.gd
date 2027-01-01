extends SceneTree
var half_height=0.05
func create_shape(n:int,phase:int)->ConvexPolygonShape3D:
 var p=PackedVector3Array()
 for z in [-half_height,half_height]:
  for k in range(n):
   var i=(k+phase)%n
   var a=TAU*i/n
   p.append(Vector3(cos(a),sin(a),z))
 var s=ConvexPolygonShape3D.new()
 s.points=p
 return s
func face_polygon(s:ConvexPolygonShape3D,sgn:int)->Array:
 var cs=CollisionShape3D.new()
 cs.shape=s
 cs.debug_fill=true
 var mesh=s.get_debug_mesh()
 var a=mesh.surface_get_arrays(1)
 var verts:PackedVector3Array=a[Mesh.ARRAY_VERTEX]
 var idx:PackedInt32Array=a[Mesh.ARRAY_INDEX]
 var physics_verts:PackedVector3Array=PhysicsServer3D.shape_get_data(s.get_rid())
 if physics_verts!=verts:
  push_error("debug fan vertex array differs from actual physics hull ordered vertex array")
  quit(2)
  return []
 var poly=[]
 var first=-1
 var last=-1
 for k in range(0,idx.size(),3):
  var x=idx[k]
  var y=idx[k+1]
  var z=idx[k+2]
  if absf(verts[x].z-sgn*half_height)>0.0001 or absf(verts[y].z-sgn*half_height)>0.0001 or absf(verts[z].z-sgn*half_height)>0.0001: continue
  if first<0:
   first=x
   poly.append([verts[x].x,verts[x].y])
   poly.append([verts[y].x,verts[y].y])
  elif x!=first or y!=last:
   push_error("not a single ordered fan")
   quit(2)
   return []
  poly.append([verts[z].x,verts[z].y])
  last=z
 cs.free()
 return poly
# Source-compatible debug triangulated fans plus actual native world arithmetic.
# No claim of direct instrumented get_supports or callback status.
func v3(v:Vector3)->Array:
 return [v.x,v.y,v.z]
func basis_rows(b:Basis)->Array:
 return [v3(b.x),v3(b.y),v3(b.z)]
func full_mesh(s:ConvexPolygonShape3D,n:int)->Dictionary:
 var cs=CollisionShape3D.new()
 cs.shape=s
 cs.debug_fill=true
 var mesh=s.get_debug_mesh()
 var arr=mesh.surface_get_arrays(1)
 var verts:PackedVector3Array=arr[Mesh.ARRAY_VERTEX]
 var idx:PackedInt32Array=arr[Mesh.ARRAY_INDEX]
 if PhysicsServer3D.shape_get_data(s.get_rid())!=verts:
  push_error("actual physics hull order mismatch")
  quit(2)
  return {}
 var faces=[]
 var current=[]
 var plane=Plane()
 for k in range(0,idx.size(),3):
  var x=idx[k]
  var y=idx[k+1]
  var z=idx[k+2]
  if x<0 or y<0 or z<0 or x>=verts.size() or y>=verts.size() or z>=verts.size():
   push_error("invalid debug fan index")
   quit(2)
   return {}
  if not current.is_empty() and x==current[0] and y==current[-1] and absf(plane.distance_to(verts[z]))<0.00001:
   current.append(z)
  else:
   if not current.is_empty(): faces.append(current)
   current=[x,y,z]
   plane=Plane(verts[x],verts[y],verts[z])
 if not current.is_empty(): faces.append(current)
 cs.free()
 var num_indices=0
 for face in faces:
  num_indices+=face.size()
 if verts.size()!=2*n or faces.size()!=n+2 or num_indices!=6*n:
  push_error("unexpected full hull fan reconstruction: "+str([n,verts.size(),faces.size(),num_indices]))
  quit(2)
  return {}
 return {"verts":verts,"faces":faces,"V":verts.size(),"F":faces.size(),"I":num_indices}
func selected_face(md:Dictionary,normal:Vector3)->Dictionary:
 var verts:PackedVector3Array=md.verts
 var first_max=-1
 var best=0.0
 var work=0
 var upper:int=md.V+md.F+md.I
 if md.V>4096 or md.F>8192 or md.I>65536 or upper>65536:
  push_error("whole-mesh reselection budget")
  quit(2)
  return {}
 for i in range(verts.size()):
  work+=1
  var x=normal.dot(verts[i])
  if i==0 or x>best:
   first_max=i
   best=x
 for i in range(md.faces.size()):
  work+=1
  var face:Array=md.faces[i]
  var p=Plane(verts[face[0]],verts[face[1]],verts[face[2]])
  if p.normal.dot(normal)>0.9998:
   for idx in face:
    work+=1
    if idx==first_max:
     if work>upper:
      push_error("reselection count exceeds bound")
      quit(2)
      return {}
     return {"face":face,"face_id":i,"first_max":first_max,"local_plane":v3(p.normal),"reselect_work":work}
 push_error("selected face not reconstructed")
 quit(2)
 return {}
func face_world(md:Dictionary,sel:Dictionary,xf:Transform3D)->Dictionary:
 var verts:PackedVector3Array=md.verts
 var face:Array=sel.face
 var prefix=[]
 var world=[]
 var native_world=[]
 for j in range(mini(16,face.size())):
  prefix.append(v3(xf*verts[face[j]]))
 for idx in face:
  var v=xf*verts[idx]
  native_world.append(v)
  world.append(v3(v))
 var p=Plane(native_world[0],native_world[1],native_world[2])
 return {"world":world,"prefix":prefix,"plane":[p.normal.x,p.normal.y,p.normal.z,p.d],"face_id":sel.face_id,"first_max":sel.first_max,"local_plane":sel.local_plane,"reselect_work":sel.reselect_work,"count":face.size(),"V":md.V,"F":md.F,"I":md.I,"basis":basis_rows(xf.basis),"origin":v3(xf.origin)}

func _initialize():call_deferred("_run")
func _run():
 var n=32
 var shape=create_shape(n,0)
 var body=StaticBody3D.new()
 var cs=CollisionShape3D.new();cs.shape=shape;body.add_child(cs);root.add_child(body)
 var md=full_mesh(shape,n)
 var rot=Basis(Vector3(0,0,1),TAU*3/36.0)
 var cases=[
 ["ordinary",rot,0.],
 ["tiny_nonuniform",Basis(rot.x*(1.+pow(2.,-21)),rot.y,rot.z),0.],
 ["tiny_xy_shear",Basis(rot.x+rot.y*pow(2.,-21),rot.y,rot.z),0.],
 ["tiny_z_shear",Basis(rot.x+Vector3(0,0,pow(2.,-22)),rot.y,rot.z),10.],
 ["large_nonuniform",Basis(rot.x*1.01,rot.y,rot.z),0.],
 ]
 var rec=[]
 for t in cases:
  body.position=Vector3(40,0,t[2])
  await physics_frame
  await physics_frame
  var q=PhysicsShapeQueryParameters3D.new();q.shape=shape;q.transform=Transform3D(t[1],body.position+Vector3(0,0,.05))
  var state=root.world_3d.direct_space_state
  var overlap=state.intersect_shape(q,4).size()>0
  var contacts=state.collide_shape(q,32)
  var axis=Vector3(0,0,1)
  var sa=selected_face(md,(q.transform.basis.transposed()*(-axis)).normalized());var sb=selected_face(md,axis)
  var wa=face_world(md,sa,q.transform);var wb=face_world(md,sb,body.transform)
  rec.append({"name":t[0],"hit":overlap,"pairs":contacts.size()/2,"axis":v3(axis),"A":wa,"B":wb,"margin":q.margin,"shape_A":"convex","shape_B":"convex","feature_A":"face","feature_B":"face","precision":"F32","with_margin":false})
 print(JSON.stringify(rec))
 quit()
