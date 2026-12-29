extends SceneTree
func Q(v:Array)->Quaternion:return Quaternion(v[0],v[1],v[2],v[3]).normalized()
func _initialize():
 var pairs=JSON.parse_string(FileAccess.get_file_as_string("res://pairs.json"))
 var bad=0
 for i in range(pairs.size()):
  var d=pairs[i]
  var a=Q(d.q0);var b=Q(d.q1);var ap=Q(d.ap);var bp=Q(d.bp)
  var s=Basis.from_scale(Vector3(1.2,-.7,-1.3));var sp=Basis.from_scale(Vector3(1.2,.7,1.3))
  var old=Basis(a.slerp(b,.5))*s
  var can=Basis(ap.slerp(bp,.5))*sp
  var err=maxf(old.x.distance_to(can.x),maxf(old.y.distance_to(can.y),old.z.distance_to(can.z)))
  var ends=maxf((Basis(a)*s).x.distance_to((Basis(ap)*sp).x),(Basis(b)*s).x.distance_to((Basis(bp)*sp).x))
  if err>.001:bad+=1
  print(i," dot=",a.dot(b)," canonical_dot=",ap.dot(bp)," midpoint basis max column difference=",err," endpoint_x_difference=",ends)
 print("divergent ",bad,"/",pairs.size())
 quit()
