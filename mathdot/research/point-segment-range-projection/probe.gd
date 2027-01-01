extends SceneTree
func _initialize():
 var cases = [
 ["ordinary_inside", Vector3(2,3,1),Vector3(0,0,0),Vector3(4,0,0)],
 ["ordinary_before",Vector3(-2,3,1),Vector3(0,0,0),Vector3(4,0,0)],
 ["ordinary_after",Vector3(6,3,1),Vector3(0,0,0),Vector3(4,0,0)],
 ["degenerate",Vector3(1,2,3),Vector3.ZERO,Vector3(1e-12,0,0)],
 ["square_overflow",Vector3(3e19,2e19,0),Vector3.ZERO,Vector3(1e20,0,0)],
 ["square_overflow_small_dot",Vector3(1e10,2e19,0),Vector3.ZERO,Vector3(1e20,0,0)],
 ["dot_overflow_beyond",Vector3(1e20,1e20,0),Vector3.ZERO,Vector3(1e19,1e19,0)],
 ["ratio_overflow_uncapped",Vector3(1e38,3,0),Vector3.ZERO,Vector3(2e-10,0,0)],
 ["difference_overflow", Vector3(0,1e19,0),Vector3(-3e38,0,0),Vector3(3e38,0,0)],
 ["cancellation",Vector3(1e30,-1e30,0),Vector3.ZERO,Vector3(1e19,1e19,0)],
 ["midpoint_cancellation",Vector3(1,3,0),Vector3(-1e30,0,0),Vector3(1e30,0,0)],
 ["threshold_below",Vector3(4e-11,1,0),Vector3.ZERO,Vector3(9e-11,0,0)],
 ["threshold_above",Vector3(4e-11,1,0),Vector3.ZERO,Vector3(11e-11,0,0)]
 ]
 for c in cases:
  var q:Vector3=c[1]
  var a:Vector3=c[2]
  var b:Vector3=c[3]
  var cap=Geometry3D.get_closest_point_to_segment(q,a,b)
  var unc=Geometry3D.get_closest_point_to_segment_uncapped(q,a,b)
  print(c[0]," q=",q," a=",a," b=",b," cap=", cap," unc=", unc," bytes=",var_to_bytes(q).hex_encode(),"/",var_to_bytes(a).hex_encode(),"/",var_to_bytes(b).hex_encode(),"/",var_to_bytes(cap).hex_encode(),"/",var_to_bytes(unc).hex_encode())

 for size in [100.0,1e20]:
  var astar=AStar3D.new()
  astar.add_point(0,Vector3.ZERO)
  astar.add_point(1,Vector3(size,0,0))
  astar.connect_points(0,1)
  var q=Vector3(50,3,0)
  print("astar size=",size," q=",q," closest=",astar.get_closest_position_in_segment(q)," expected=(50,0,0)")
 quit()
