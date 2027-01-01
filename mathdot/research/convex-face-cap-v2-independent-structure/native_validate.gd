extends SceneTree
func v(p:Array)->Vector3:return Vector3(p[0],p[1],p[2])
func face(ps:Array)->Array:
 var P=[]
 for p in ps:P.append(v(p))
 return P
func edge_planes(P:Array,normal:Vector3)->Array:
 var q=[]
 for i in range(P.size()):
  var n=(P[i]-P[(i+1)%P.size()]).cross(normal).normalized()
  q.append(Plane(n,P[i]))
 return q
func _initialize():
 var records=JSON.parse_string(FileAccess.get_file_as_string("res://native_validate_input.json"))
 var checked=0
 var fails=0
 var min_depth=INF
 var min_clearance=INF
 for r in records:
  var A=face(r.A);var B=face(r.B);var axis=v(r.axis)
  var pa=Plane(A[0],A[1],A[2]);var pb=Plane(B[0],B[1],B[2])
  if pa.normal!=v(r.planeA) or pa.d!=Vector3(r.planeA[3],0,0).x or pb.normal!=v(r.planeB) or pb.d!=Vector3(r.planeB[3],0,0).x:
   fails+=1
  var ea=edge_planes(A,pa.normal);var eb=edge_planes(B,pb.normal)
  for q in r.pairs:
   var a=v(q[0]);var b=v(q[1]);checked+=1
   var dep=axis.dot(b)-axis.dot(a)
   min_depth=minf(min_depth,dep)
   if pa.distance_to(a)!=0 or pb.distance_to(b)!=0 or (a-pb.normal*pb.distance_to(a))!=b or not axis.dot(a)<axis.dot(b) or pb.normal.dot(b-a)<=0:fails+=1
   for pl in ea:
    var d=pl.distance_to(a);min_clearance=minf(min_clearance,-d)
    if d>=0 or pl.normal==Vector3.ZERO:fails+=1
   for pl in eb:
    var da=pl.distance_to(a);var db=pl.distance_to(b);min_clearance=minf(min_clearance,-da);min_clearance=minf(min_clearance,-db)
    if da>=0 or db>=0 or pl.normal==Vector3.ZERO:fails+=1
 print("actual native Plane/Vector3 arithmetic faces=",records.size()," pairs=",checked," failures=",fails," min_depth=",min_depth," min_edge_clearance=",min_clearance)
 quit(0 if fails==0 else 1)
