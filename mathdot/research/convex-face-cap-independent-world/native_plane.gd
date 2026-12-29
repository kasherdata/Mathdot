extends SceneTree
func create_shape(n:int,phase:int)->ConvexPolygonShape3D:
 var p=PackedVector3Array()
 for z in [-0.1,0.1]:
  for k in range(n):
   var a=TAU*((k+phase)%n)/n
   p.append(Vector3(cos(a),sin(a),z))
 var s=ConvexPolygonShape3D.new()
 s.points=p
 return s
func face_poly(s:ConvexPolygonShape3D,sgn:int)->Array:
 var cs=CollisionShape3D.new()
 cs.shape=s
 cs.debug_fill=true
 var mesh=s.get_debug_mesh()
 var arrays=mesh.surface_get_arrays(1)
 var v:PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
 var idx:PackedInt32Array=arrays[Mesh.ARRAY_INDEX]
 if PhysicsServer3D.shape_get_data(s.get_rid())!=v:
  push_error("physics ordering mismatch")
  return []
 var top=[]
 var first=-1
 var last=-1
 for k in range(0,idx.size(),3):
  var a=idx[k];var b=idx[k+1];var c=idx[k+2]
  if absf(v[a].z-.1*sgn)>1e-4 or absf(v[b].z-.1*sgn)>1e-4 or absf(v[c].z-.1*sgn)>1e-4:continue
  if first<0:
   first=a;top.append(v[a]);top.append(v[b])
  elif a!=first or b!=last:
   push_error("bad fan")
   return []
  top.append(v[c]);last=c
 cs.free()
 return top
func _initialize():
 call_deferred("_run")
func _run():
 var found=[]
 var tested=0
 var collapsed=0
 var controls=0
 var bins={}
 for n in [32,64,128,256]:
  var s=create_shape(n,0)
  var face=face_poly(s,1)
  if face.size()<3:continue
  var local_plane=Plane(face[0],face[1],face[2])
  print("hull ",n," face ",face.size()," first3 ",face.slice(0,3)," local normal ",local_plane.normal)
  for p in [0.,1000.,10000.,100000.]:
   for j in range(64):
    var rot=Basis(Vector3.BACK,TAU*j/64.0)
    var xf=Transform3D(rot,Vector3(p,p,0))
    var a=xf*face[0];var b=xf*face[1];var c=xf*face[2]
    var plane=Plane(a,b,c)
    tested+=1
    if plane.normal==Vector3.ZERO:
     collapsed+=1
     var key=str(n)+"/"+str(p)
     if not bins.has(key):
      bins[key]=0
      found.append([s,n,face.size(),j,xf,a,b,c])
     bins[key]+=1
    elif p==0:controls+=1
 print("plane_scan ",tested," zero ",collapsed," local_controls ",controls," bins ",bins)
 for f in found:
  for local in [true,false]:
   var body=StaticBody3D.new()
   var cs=CollisionShape3D.new()
   cs.shape=f[0];body.add_child(cs);root.add_child(body);body.transform=Transform3D(f[4].basis,Vector3.ZERO if local else f[4].origin)
   await physics_frame
   await physics_frame
   var q=PhysicsShapeQueryParameters3D.new()
   q.shape=create_shape(f[1],f[1]/3)
   q.transform=Transform3D(Basis.IDENTITY,body.position+Vector3(0,0,.1))
   var state=root.world_3d.direct_space_state
   var overlapping=state.intersect_shape(q,4).size()>0
   var contacts=state.collide_shape(q,32)
   var bface=face_poly(f[0],1)
   var actual=[body.transform*bface[0],body.transform*bface[1],body.transform*bface[2]]
   var actual_plane=Plane(actual[0],actual[1],actual[2])
   print("local=",local," world_plane_test n=",f[1]," face=",f[2]," j=",f[3]," origin=",body.position," first3=",actual," first3_normal=",actual_plane.normal," overlap=",overlapping," pairs=",contacts.size()/2," raw=",var_to_bytes(actual[0]).hex_encode(),"/",var_to_bytes(actual[1]).hex_encode(),"/",var_to_bytes(actual[2]).hex_encode())
   if not local and f[1]==256 and body.position.x==10000.0:
    var A=[]
    var B=[]
    var BW=[]
    for v in face_poly(q.shape,-1):
     A.append([v.x,-v.y])
    for v in bface:
     var bv=body.transform.basis*v
     B.append([bv.x,-bv.y,-v.z])
     var bw=body.transform*v
     BW.append([bw.x,bw.y,bw.z])
    print(JSON.stringify({"chart_A":A,"chart_B":B,"world_B":BW,"origin":[body.position.x,-body.position.y,0],"old_pairs":contacts.size()/2,"overlap":overlapping}))
   root.remove_child(body);body.queue_free()
   await physics_frame
 quit()
