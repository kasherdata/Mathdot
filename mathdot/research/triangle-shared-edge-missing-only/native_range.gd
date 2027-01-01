extends SceneTree
func _initialize():
 var T=[Vector3(0,0,0),Vector3(1,0,0),Vector3(0,1,0)]
 var cases=[
 ["on_start",Vector3(.25,.25,0),Vector3(.25,.25,1),T],
 ["at_end",Vector3(.25,.25,-1),Vector3(.25,.25,0),T],
 ["beyond_segment",Vector3(.25,.25,-2),Vector3(.25,.25,-1),T],
 ["below_t_cutoff",Vector3(.25,.25,-pow(2.,-20)),Vector3(.25,.25,1-pow(2.,-20)),T],
 ["above_t_cutoff",Vector3(.25,.25,-pow(2.,-12)),Vector3(.25,.25,1-pow(2.,-12)),T],
 ["closed_edge",Vector3(.5,.5,-1),Vector3(.5,.5,1),T],
 ["outside_triangle",Vector3(.75,.75,-1),Vector3(.75,.75,1),T],
 ["zero_direction",Vector3(.25,.25,-1),Vector3(.25,.25,-1),T],
 ["parallel",Vector3(.25,.25,-1),Vector3(.75,.25,-1),T],
 ["degenerate_triangle",Vector3(.25,.25,-1),Vector3(.25,.25,1),[Vector3.ZERO,Vector3.RIGHT,Vector3(2,0,0)]]
 ]
 for c in cases:
  var a=c[1];var b=c[2];var t=c[3]
  var s=Geometry3D.segment_intersects_triangle(a,b,t[0],t[1],t[2])
  var r=Geometry3D.ray_intersects_triangle(a,b-a,t[0],t[1],t[2])
  print(c[0]," segment=",s," ray=",r)
 quit()
