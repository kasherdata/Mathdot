extends SceneTree
# Run with mathdot --headless -s native_probe.gd
func _initialize():
 var o = ClassDB.instantiate("MathdotRouteOracle")
 if o == null:
  push_error("missing MathdotRouteOracle")
  quit(1)
  return
 var f=PackedInt32Array([0,1,1,2,2,3,3,4,4,5])
 var t=PackedInt32Array([1,0,2,1,3,2,4,3,5,4])
 var c=PackedInt64Array([10,10,10,10,10,10,10,10,10,10])
 assert(o.configure(7,f,t,c,PackedInt32Array([0,5,6])))
 assert(o.find_path(4,0).cost==40)
 assert(not o.find_path(6,0).reachable)
 assert(o.set_snapshot(c,PackedInt32Array([5,4]),PackedInt32Array([0,1]),PackedInt64Array([0,1])))
 var r=o.find_path(4,0)
 assert(r.valid and r.reachable and r.cost==10 and r.accelerated)
 assert(r.nodes==PackedInt32Array([4,5,0]))
 assert(r.edge_ids==PackedInt32Array([8,10]))
 assert(not o.set_snapshot(PackedInt64Array([1])))
 assert(o.find_path(4,0).cost==10)
 c[7]=-1
 assert(o.set_snapshot(c))
 assert(not o.find_path(4,0).reachable)
 assert(not o.find_path(-1,0).valid)
 print("Sparse portal route oracle API passed.")
 quit()
