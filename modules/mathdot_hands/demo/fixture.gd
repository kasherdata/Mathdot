extends RefCounted
const Ref=preload("res://reference.gd")
static func vec(a:Array)->Vector3:return Vector3(a[0],a[1],a[2])
static func fixtures()->Array:
 return JSON.parse_string(FileAccess.get_file_as_string("res://fixtures.json"))
static func lengths(d:int)->Vector3:return Vector3(0.03,0.022,0.018) if d==4 else Vector3(0.04,0.027,0.02)
static func add_bone(sk:Skeleton3D,name:String,p:int,pos:Vector3)->int:
 sk.add_bone(name)
 var id:=sk.get_bone_count()-1
 sk.set_bone_parent(id,p)
 sk.set_bone_rest(id,Transform3D(Basis.IDENTITY,pos))
 sk.set_bone_pose_position(id,pos)
 return id
static func make_skin_mesh(sk:Skeleton3D,parts:Array)->ArrayMesh:
 var mesh:=ArrayMesh.new()
 for group in 2:
  var mat:=StandardMaterial3D.new()
  mat.albedo_color=Color(0.19,0.32,0.47) if group==0 else Color(0.68,0.42,0.25)
  var tool:=SurfaceTool.new()
  tool.begin(Mesh.PRIMITIVE_TRIANGLES)
  for part in parts:
   if part.group!=group:continue
   var m:PrimitiveMesh=part.mesh
   var arr:=m.get_mesh_arrays()
   var v:PackedVector3Array=arr[Mesh.ARRAY_VERTEX]
   var normals:PackedVector3Array=arr[Mesh.ARRAY_NORMAL]
   var ix:PackedInt32Array=arr[Mesh.ARRAY_INDEX]
   var bind:Transform3D=sk.get_bone_global_rest(part.bone)*part.transform
   for i in ix:
    tool.set_normal((bind.basis*normals[i]).normalized())
    tool.set_bones(PackedInt32Array([part.bone,0,0,0]))
    tool.set_weights(PackedFloat32Array([1,0,0,0]))
    tool.add_vertex(bind*v[i])
  tool.index()
  var arrays:=tool.commit_to_arrays()
  var idx:PackedInt32Array=arrays[Mesh.ARRAY_INDEX]
  var lod:=PackedInt32Array()
  for i in range(0,idx.size()-2,6):lod.append_array(PackedInt32Array([idx[i],idx[i+1],idx[i+2]]))
  mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays,[],{8.0:lod})
  mesh.surface_set_material(group,mat)
 return mesh
static func cap(bone:int,length:float,radius:float,group:int)->Dictionary:
 var m:=CapsuleMesh.new()
 m.radius=radius
 m.height=length+2*radius
 m.radial_segments=8
 m.rings=2
 return {"bone":bone,"mesh":m,"group":group,"transform":Transform3D(Basis(Vector3.BACK,-PI/2),Vector3(length/2,0,0))}
static func box(bone:int,size:Vector3,pos:Vector3,group:int)->Dictionary:
 var m:=BoxMesh.new();m.size=size
 return {"bone":bone,"mesh":m,"group":group,"transform":Transform3D(Basis.IDENTITY,pos)}
static func palm(bone:int)->Array:
 var m:=SphereMesh.new();m.radius=0.035;m.height=0.070;m.radial_segments=10;m.rings=5
 # Rounded palm and a connected thumb web, rather than a rectangular block with floating thumb.
 var v:Dictionary={"bone":bone,"mesh":m,"group":1,"transform":Transform3D(Basis.from_scale(Vector3(.72,1,.95)),Vector3(-.002,.032,0))}
 var web:=SphereMesh.new();web.radius=.016;web.height=.032;web.radial_segments=8;web.rings=4
 var w:Dictionary={"bone":bone,"mesh":web,"group":1,"transform":Transform3D(Basis.from_scale(Vector3(.8,1.3,.8)),Vector3(.003,.056,-.022))}
 return [v,w]
static func add_rig(parent:Node,reference:bool,data:Dictionary,shared_mesh:ArrayMesh=null,shared_skin:Skin=null,visual:bool=true)->Dictionary:
 var actor:=Node3D.new();parent.add_child(actor)
 var sk:=Skeleton3D.new();actor.add_child(sk)
 sk.modifier_callback_mode_process=Skeleton3D.MODIFIER_CALLBACK_MODE_PROCESS_MANUAL
 var torso:=add_bone(sk,"torso",-1,Vector3(0,1.2,0))
 var parts:Array=[box(torso,Vector3(.30,.40,.20),Vector3(0,.10,0),0),box(torso,Vector3(.18,.22,.18),Vector3(0,.43,0),1)]
 var pelvis:=add_bone(sk,"pelvis",torso,Vector3(0,-.28,0))
 parts.append(box(pelvis,Vector3(.28,.17,.19),Vector3.ZERO,0))
 for leg in 2:
  var l:=add_bone(sk,"thigh%d"%leg,pelvis,Vector3(-.075+.15*leg,-.05,0))
  parts.append(box(l,Vector3(.115,.40,.13),Vector3(0,-.20,0),0))
  var knee:=add_bone(sk,"shin%d"%leg,l,Vector3(0,-.40,0))
  parts.append(box(knee,Vector3(.10,.38,.11),Vector3(0,-.19,0),0))
  var foot:=add_bone(sk,"shoe%d"%leg,knee,Vector3(0,-.38,0))
  parts.append(box(foot,Vector3(.12,.08,.21),Vector3(0,0,.055),0))
 var ids:Array=[]
 for side in 2:
  var b0:=add_bone(sk,"upper%d"%side,torso,Vector3(-.18+.36*side,.23,0))
  var b1:=add_bone(sk,"lower%d"%side,b0,Vector3(.30,0,0))
  var b2:=add_bone(sk,"wrist%d"%side,b1,Vector3(.28,0,0))
  parts.append(cap(b0,.30,.035,0));parts.append(cap(b1,.28,.027,1));parts.append_array(palm(b2))
  var fingers:Array=[]
  for digit in 5:
   var base:=vec(data.digits[digit].base)
   var lengths_v:=lengths(digit)
   var j0:=add_bone(sk,"finger%d_%d_0"%[side,digit],b2,base)
   var j1:=add_bone(sk,"finger%d_%d_1"%[side,digit],j0,Vector3(lengths_v.x,0,0))
   var j2:=add_bone(sk,"finger%d_%d_2"%[side,digit],j1,Vector3(lengths_v.y,0,0))
   var tip:=add_bone(sk,"tip%d_%d"%[side,digit],j2,Vector3(lengths_v.z,0,0))
   parts.append(cap(j0,lengths_v.x,.0045,1));parts.append(cap(j1,lengths_v.y,.0045,1));parts.append(cap(j2,lengths_v.z,.0045,1))
   fingers.append([j0,j1,j2,tip])
  ids.append({"arm":[b0,b1,b2],"fingers":fingers})
 var mod:SkeletonModifier3D
 if reference:mod=Ref.new()
 elif ClassDB.class_exists("MathdotHands3D"):mod=ClassDB.instantiate("MathdotHands3D") as SkeletonModifier3D
 else:actor.queue_free();return {}
 sk.add_child(mod)
 for side in 2:
  var arm_names:=PackedStringArray()
  for b in ids[side].arm:arm_names.append(sk.get_bone_name(b))
  if not mod.call("configure_arm",side,arm_names,Vector3(0,-1,1)):return {}
  for digit in 5:
   var bones:=PackedStringArray()
   for i in 3:bones.append(sk.get_bone_name(ids[side].fingers[digit][i]))
   var axis:=Vector3.BACK if digit<4 else Vector3.FORWARD
   if not mod.call("configure_digit",side,digit,bones,PackedVector3Array([axis,axis,axis]),vec(data.digits[digit].angles)):return {}
 var mesh_instance:=MeshInstance3D.new();actor.add_child(mesh_instance)
 if visual:
  mesh_instance.mesh=make_skin_mesh(sk,parts) if shared_mesh==null else shared_mesh
  mesh_instance.skin=sk.create_skin_from_rest_transforms() if shared_skin==null else shared_skin
  mesh_instance.skeleton=mesh_instance.get_path_to(sk)
 var shape:=ArrayMesh.new();var t:=SurfaceTool.new();t.begin(Mesh.PRIMITIVE_TRIANGLES)
 for a in data.triangles:t.add_vertex(vec(a))
 t.generate_normals();t.commit(shape)
 var material:=StandardMaterial3D.new();material.albedo_color=Color(.26,.37,.45);material.cull_mode=BaseMaterial3D.CULL_DISABLED
 shape.surface_set_material(0,material)
 var objects:Array=[]
 for side in 2:
  var object:=MeshInstance3D.new();actor.add_child(object);object.mesh=shape;objects.append(object)
 return {"actor":actor,"sk":sk,"mod":mod,"ids":ids,"parts":parts,"mesh":mesh_instance,"shape":shape,"objects":objects,"data":data}
static func move(r:Dictionary,t:float,impossible:bool=false)->Array:
 var sk:Skeleton3D=r.sk
 for side in 2:
  var ids:Array=r.ids[side].arm
  # Simulated underlying attack animation: changing upper and lower poses.
  sk.set_bone_pose_rotation(ids[0],Quaternion(Vector3.BACK,.30*sin(t*3+side)))
  sk.set_bone_pose_rotation(ids[1],Quaternion(Vector3.UP,.45*cos(t*3+side)))
  var root_pose:=Transform3D(Basis(Vector3.UP,.18*sin(t)),Vector3(.045,1.24+.06*sin(t*2),.39+.04*cos(t*2)))
  var target:=root_pose*Transform3D(Basis(Vector3.UP,side*PI),Vector3(-.155+.31*side,0,0))
  if impossible and side==1:target.origin.z+=3
  r.objects[side].transform=target
  r.mod.call("set_grip_target",side,r.actor.global_transform*target)
 var raw:Array=[]
 for b in sk.get_bone_count():raw.append(sk.get_bone_global_pose(b))
 sk.advance(1.0/60)
 return raw
static func capture(r:Dictionary)->Dictionary:
 var sk:Skeleton3D=r.sk;var points:Array=[]
 for side in 2:
  var row:Array=[]
  for digit in 5:
   var finger:Array=[]
   for b in r.ids[side].fingers[digit]:finger.append(sk.get_bone_global_pose(b).origin)
   row.append(finger)
  points.append(row)
 var poses:Array=[]
 for b in sk.get_bone_count():poses.append(sk.get_bone_global_pose(b))
 return {"points":points,"poses":poses,"bad":r.mod.call("get_unreachable_mask")}
