extends SceneTree
func make_shape(n:int,phase:int)->ConvexPolygonShape3D:
 var v=PackedVector3Array()
 for z in [-.1,.1]:
  for i in range(n):
   var t=TAU*((i+phase)%n)/n
   v.append(Vector3(cos(t),sin(t),z))
 var s=ConvexPolygonShape3D.new();s.points=v
 return s
func _initialize():
 call_deferred("_run")
func _run():
 var records=[]
 for n in [16,17,32,64,128,256,257]:
  var s=make_shape(n,0)
  var b=StaticBody3D.new()
  var cs=CollisionShape3D.new();cs.shape=s;b.add_child(cs);root.add_child(b)
  var qshape=make_shape(n,n/3)
  await physics_frame
  await physics_frame
  var tests=[]
  for j in [0,7,19]:
   var rot=Basis(Vector3.BACK,TAU*j/32.)
   for dz in [.05,.2,.20001,.19999,.3]:
    tests.append(["parallel",rot,Vector3(0,0,dz),0.])
   for ang in [.005,.015,.03]:
    var tilted=Basis(Vector3.RIGHT,ang)*rot
    tests.append(["tilt",tilted,Vector3(.025,.025,.05),0.])
   tests.append(["margin",rot,Vector3(0,0,.205),.01])
   tests.append(["outside_lateral",rot,Vector3(2.05,0,.05),0.])
   tests.append(["near_lateral",rot,Vector3(1.99,0,.05),0.])
  if n<=64:
   tests.append(["nonuniform",Basis.from_scale(Vector3(1.,.9,1.)),Vector3(0,0,.05),0.])
   tests.append(["reflection",Basis.from_scale(Vector3(-1.,1.,1.)),Vector3(0,0,.05),0.])
  for t in tests:
   var q=PhysicsShapeQueryParameters3D.new();q.shape=qshape;q.transform=Transform3D(t[1],t[2]);q.margin=t[3]
   var state=root.world_3d.direct_space_state
   var intersects=state.intersect_shape(q,4).size()>0
   var contacts=state.collide_shape(q,32)
   var capped=state.collide_shape(q,1)
   var finite=true
   for p in contacts:finite=finite and p.is_finite()
   records.append({"n":n,"kind":t[0],"z":t[2].z,"margin":t[3],"hit":intersects,"pairs":contacts.size()/2,"capped":capped.size()/2,"finite":finite})
  root.remove_child(b);b.queue_free()
  await physics_frame
 print(JSON.stringify(records))
 quit()
