extends SceneTree
const F=preload("res://fixture.gd")
var checks:int=0
var fail:int=0
var captures:Dictionary={}
var maxerr:float=0
var maxwrist:float=0
var max_contact:float=0
var min_contact:float=1e9
func check(b:bool,s:String)->void:
 checks+=1
 if not b:
  fail+=1
  if fail<12:printerr("FAIL ",s)
func record(r:Dictionary,id:int)->void:
 captures[id]=F.capture(r)
# Independent closest point: plane projection when inside triangle, otherwise segment minima.
func closest_distance(p:Vector3,vertices:PackedVector3Array)->float:
 var best:=INF
 for k in range(0,vertices.size(),3):
  var a:=vertices[k];var b:=vertices[k+1];var c:=vertices[k+2];var n:Vector3=(b-a).cross(c-a).normalized()
  var plane:=p-n*n.dot(p-a)
  if n.dot((b-a).cross(plane-a))>=-1e-9 and n.dot((c-b).cross(plane-b))>=-1e-9 and n.dot((a-c).cross(plane-c))>=-1e-9:best=minf(best,p.distance_to(plane))
  else:
   for e in [[a,b],[b,c],[c,a]]:best=minf(best,p.distance_to(Geometry3D.get_closest_point_to_segment(p,e[0],e[1])))
 return best
func _initialize()->void:call_deferred("run")
func run()->void:
 var reference:bool="--reference" in OS.get_cmdline_user_args()
 var data:=F.fixtures()
 var roster:Array=[]
 for i in 10:
  var r:=F.add_rig(root,reference,data[i])
  if r.is_empty():printerr("Native class unavailable or setup failed");quit(2);return
  r.actor.position=Vector3(i*2,0,0)
  if i%2:
   r.actor.scale=Vector3(1.07,.95,1.03)
   r.actor.rotation.y=PI
  r.mod.modification_processed.connect(record.bind(r,i))
  roster.append(r)
 for frame in 90:
  captures.clear()
  for r in roster:
   var before:Transform3D=r.actor.transform
   F.move(r,frame/60.0)
   check(before==r.actor.transform,"actor transform untouched")
  await process_frame;await process_frame
  for i in roster.size():
   check(captures.has(i),"callback")
   if not captures.has(i):continue
   var r:Dictionary=roster[i];var out:Dictionary=captures[i]
   var triangles:PackedVector3Array=r.shape.get_faces()
   check(out.bad==0,"wrist reachable")
   for s in 2:
    var target:Transform3D=r.objects[s].transform
    var wrist:Transform3D=out.poses[r.ids[s].arm[2]]
    var we:float=(wrist.origin-target.origin).length()
    maxwrist=maxf(maxwrist,we);check(we<0.00005,"wrist anchor")
    for d in 5:
     var local:Vector3=F.vec(data[i].digits[d].base)
     var angles:Vector3=F.vec(data[i].digits[d].angles)
     var seg:Vector3=F.lengths(d)
     var theta:float=0
     var points:Array=out.points[s][d]
     check((target.affine_inverse()*points[0]-local).length()<.00005,"actual base")
     for k in 3:
      theta+=angles[k]
      local+=Vector3(cos(theta),sin(theta)*(1 if d<4 else -1),0)*seg[k]
      var e:float=(target.affine_inverse()*points[k+1]-local).length()
      maxerr=maxf(maxerr,e);check(e<.00008,"actual joint FK vs baked capsule")
     if frame in [0,45,89]:
      var pad:Vector3=target.affine_inverse()*points[3]
      var dist:=closest_distance(pad,triangles)-.0045
      max_contact=maxf(max_contact,absf(dist));min_contact=minf(min_contact,dist)
      check(absf(dist)<.00301,"independent actual mesh pad contact")
 for r in roster:r.actor.queue_free()
 await process_frame
 var seed:=F.add_rig(root,reference,data[0]);roster=[seed]
 for k in range(1,50):roster.append(F.add_rig(root,reference,data[0],seed.mesh.mesh,seed.mesh.skin))
 var t0:=Time.get_ticks_usec()
 for frame in 10:
  for r in roster:F.move(r,frame/60.0)
  await process_frame;await process_frame
 var ms:float=(Time.get_ticks_usec()-t0)/1000.0
 for r in roster:check(r.mod.call("get_unreachable_mask")==0,"50 crowd")
 F.move(seed,0,true);await process_frame;await process_frame
 check(seed.mod.call("get_unreachable_mask")&2!=0,"impossible refused")
 print("reference=",reference," checks=",checks," failed=",fail," max posed FK m=",maxerr," max wrist m=",maxwrist," independent actual mesh pad m=",max_contact," signed pad proxy min=",min_contact," 50x10 deferred wall ms=",ms)
 for r in roster:r.actor.queue_free()
 await process_frame
 quit(0 if fail==0 else 1)
