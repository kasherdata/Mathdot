extends SceneTree
const N:=8
var faces:Array[Vector3i]=[]
var checks:=0
var failures:=0
func _initialize()->void:
 call_deferred("run")
func ck(ok:bool,s:String)->void:
 checks+=1
 if not ok:
  failures+=1
  printerr("FAIL ",s)
func arrays(v:PackedVector3Array,i:PackedInt32Array)->Array:
 var a:Array=[]
 a.resize(Mesh.ARRAY_MAX)
 a[Mesh.ARRAY_VERTEX]=v
 a[Mesh.ARRAY_INDEX]=i
 return a
func index_array(fs:Array[Vector3i])->PackedInt32Array:
 var i:=PackedInt32Array()
 for f:Vector3i in fs:
  i.append_array(PackedInt32Array([f.x,f.y,f.z]))
 return i
func shell_faces()->void:
 for j in range(N):
  var k:=(j+1)%N
  faces.append(Vector3i(24,k,j))
  faces.append(Vector3i(25,16+j,16+k))
  for row in range(2):
   var a:=row*N+j
   var b:=row*N+k
   var c:=(row+1)*N+j
   var d:=(row+1)*N+k
   faces.append(Vector3i(a,b,c))
   faces.append(Vector3i(b,d,c))
func body(scale:Vector3)->ArrayMesh:
 var v:=PackedVector3Array()
 var bones:=PackedInt32Array()
 var w:=PackedFloat32Array()
 for row in range(3):
  var y:=(row-1)*.16
  var r:=.2 if row==1 else .16
  for j in range(N):
   var angle:=TAU*j/N
   v.append(Vector3(r*cos(angle),y,r*sin(angle))*scale)
 v.append(Vector3(0,-.30,0)*scale)
 v.append(Vector3(0,.30,0)*scale)
 for p:Vector3 in v:
  var f:=clampf(.5+p.y/(.6*scale.y),.15,.85)
  bones.append_array(PackedInt32Array([0,1,0,0]))
  w.append_array(PackedFloat32Array([1-f,f,0,0]))
 var a:=arrays(v,index_array(faces))
 a[Mesh.ARRAY_BONES]=bones
 a[Mesh.ARRAY_WEIGHTS]=w
 var m:=ArrayMesh.new()
 m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a)
 return m
func regions()->PackedInt32Array:
 var r:=PackedInt32Array()
 r.resize(faces.size())
 r.fill(0)
 return r
func garment(src:ArrayMesh)->Dictionary:
 var sv:PackedVector3Array=src.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
 var gv:=PackedVector3Array()
 var af:=PackedInt32Array()
 var bary:=PackedVector3Array()
 var h:=PackedFloat32Array()
 var reg:=PackedInt32Array()
 var groups:=PackedInt32Array()
 var gf:Array[Vector3i]=[]
 for j in range(2*N):
  for f in range(faces.size()):
   var t:=faces[f]
   var k:=-1
   for s in range(3):
    if t[s]==j: k=s
   if k<0: continue
   var b:=Vector3.ZERO
   b[k]=1.0
   var n:Vector3=(sv[t.z]-sv[t.x]).cross(sv[t.y]-sv[t.x]).normalized()
   gv.append(sv[j]+n*.002)
   af.append(f)
   bary.append(b)
   h.append(.002)
   reg.append(0)
   groups.append(-1)
   break
 for t:Vector3i in faces:
  if maxi(t.x,maxi(t.y,t.z))<2*N: gf.append(t)
 var g:=ArrayMesh.new()
 g.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays(gv,index_array(gf)))
 var rc:Dictionary={"source_face_regions":regions(),"target_face_regions":regions(),"surface_maps":[{"face":af,"bary":bary,"offset":h,"region":reg,"rigid_group":groups}],"rigid_groups":[],"target_bind_map":PackedInt32Array([0,1]),"destination_bind_count":2,"max_influences":4,"max_dropped_mass":.005,"source_match_tolerance":.0001}
 return {"garment":g,"fit_recipe":rc}
# Independent decoded ArrayMesh LBS; no normalization; destination map identity.
func bake(m:ArrayMesh,palette:Array)->ArrayMesh:
 var a:Array=m.surface_get_arrays(0)
 var v:PackedVector3Array=a[Mesh.ARRAY_VERTEX]
 var w:PackedFloat32Array=a[Mesh.ARRAY_WEIGHTS]
 var b:PackedInt32Array=a[Mesh.ARRAY_BONES]
 var out:=PackedVector3Array()
 for i in range(v.size()):
  var p:=Vector3.ZERO
  for k in range(4):
   var tr:Transform3D=palette[b[4*i+k]]
   p+=(tr*v[i])*w[4*i+k]
  out.append(p)
 var o:=ArrayMesh.new()
 o.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays(out,a[Mesh.ARRAY_INDEX]))
 return o
func run()->void:
 if not ClassDB.class_exists("MathdotOutfitFitting") or not ClassDB.class_exists("MathdotOutfitRestQA"):
  quit(2)
  return
 var fit:Object=ClassDB.instantiate("MathdotOutfitFitting")
 var qa:Object=ClassDB.instantiate("MathdotOutfitRestQA")
 shell_faces()
 var src:=body(Vector3.ONE)
 var cloth:=garment(src)
 var original:PackedVector3Array=cloth.garment.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
 ck(faces.size()==48 and original.size()==16 and cloth.garment.surface_get_array_index_len(0)==48,"connected curved belt geometry")
 var q:Dictionary={"body_face_regions":regions(),"body_gap":.005,"layer_gap":.005,"chart_gap":.005,"match_tolerance":.0001}
 var poses:Array=[]
 for a in [-6.0,6.0]:
  poses.append([Transform3D(Basis(Vector3.FORWARD,deg_to_rad(a)),Vector3.ZERO),Transform3D(Basis(Vector3.FORWARD,deg_to_rad(-a)),Vector3.ZERO)])
 var proposal:Dictionary={"step_m":.002,"max_addition_m":.04,"max_candidates":24,"max_audits":64,"pose_transforms":poses}
 var scales:Array[Vector3]=[Vector3.ONE,Vector3(.95,1.04,1.06),Vector3(1.1,.96,1.03),Vector3(.88,1.08,.95),Vector3(1.12,1.1,.9)]
 var baseline_clear:=0
 var repaired:=0
 var improved:=0
 for s:Vector3 in scales:
  var tgt:=body(s)
  var orig:PackedVector3Array=tgt.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
  var plain:Dictionary=fit.call("fit",src,tgt,cloth.garment,cloth.fit_recipe)
  ck(plain.get("ok",false),"ordinary direct Stage1 transfer")
  if not plain.get("ok",false): continue
  var pa:Dictionary=qa.call("audit",tgt,[{"mesh":plain.mesh}],q)
  var before:bool=pa.get("ok",false)
  for p:Array in poses:
   var ar:Dictionary=qa.call("audit_pose_geometry",bake(tgt,p),[{"mesh":bake(plain.mesh,p)}],q)
   before=before and ar.get("ok",false)
  if before: baseline_clear+=1
  var out:Dictionary=fit.call("fit_layered",src,tgt,[cloth],q,proposal)
  print("CURVED_CASE scale=",s," baseline_clear=",before," repaired=",out.get("ok",false)," offset=",out.get("offset_additions",[])," reason=",out.get("reason",""))
  if out.get("ok",false):
   repaired+=1
   if not before: improved+=1
   var meshes:Array=out.meshes
   ck(meshes.size()==1 and out.pose_count==2 and out.pose_cpu_lbs_only,"single layer with two distinct articulated poses")
   if meshes.size()!=1: continue
   var gm:ArrayMesh=meshes[0]
   var av:Dictionary=qa.call("audit",tgt,[{"mesh":gm}],q)
   ck(av.get("ok",false),"actual rest re-audit")
   for p:Array in poses:
    var bv:Dictionary=qa.call("audit_pose_geometry",bake(tgt,p),[{"mesh":bake(gm,p)}],q)
    ck(bv.get("ok",false),"actual independently baked articulated re-audit")
   ck(gm.surface_get_arrays(0)[Mesh.ARRAY_INDEX]==cloth.garment.surface_get_arrays(0)[Mesh.ARRAY_INDEX],"same authored connected topology")
  else:
   ck(out.has("reason") and not out.has("mesh") and not out.has("meshes"),"failed case exposes no partial geometry")
  ck(tgt.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]==orig,"body unchanged")
 ck(cloth.garment.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]==original,"garment unchanged")
 ck(repaired>0 and improved>0,"at least one strict articulated improvement over direct transfer")
 print("OUTFIT_STAGE2_CURVED_NATIVE checks=",checks," failures=",failures," baseline=",baseline_clear," repaired=",repaired," improved=",improved," scope=five-curved-controls-only")
 quit(0 if failures==0 else 1)
