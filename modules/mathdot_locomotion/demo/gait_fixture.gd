extends RefCounted
const F=preload("res://fixture.gd")
const G=preload("res://gait_reference.gd")
const B=preload("res://contact_baker.gd")
const GAIT_NAMES=["pelvis","spine","thigh_l","shin_l","foot_l","thigh_r","shin_r","foot_r"]
const FOOT_IDS=[9,12]
const SPEEDS=[0.0,1.3,2.7,4.6]
const PERIODS=[1.0,0.9,0.65,0.48]
const STANCES=[1.0,0.42,0.23,0.14]
static func pose(c:int,time:float)->Array[Dictionary]:
 var values:Array[Dictionary]=[]
 for b in F.NAMES.size():
  values.append({"p":F.REST[b],"q":Quaternion.IDENTITY,"s":Vector3.ONE})
 values[0].p=Vector3(0,0.78,0)
 values[1].q=Quaternion(Vector3.UP,0.08*sin(TAU*time/PERIODS[c]))
 for side in 2:
  var hip:=7+side*3
  var phase:=fposmod(time+side*PERIODS[c]*0.5,PERIODS[c])
  var z:=0.0
  var y:=-0.64
  if c!=0:
   var stride:float=SPEEDS[c]*STANCES[c]
   if phase<STANCES[c]:z=-stride/2+SPEEDS[c]*phase
   else:
    var s:float=(phase-STANCES[c])/(PERIODS[c]-STANCES[c])
    z=stride/2*(1-2*s*s*(3-2*s))
    y+=0.14*sin(PI*s)
  var a:Vector3=F.REST[hip]
  var target:=Vector3(a.x,y,z)
  var upper:Vector3=F.REST[hip+1]
  var lower:Vector3=F.REST[hip+2]
  var r:=G.find_knee(a,target,Vector3.FORWARD,upper.length(),lower.length())
  var h:=Quaternion(upper.normalized(),(r.knee-a).normalized())
  var k:=Quaternion(lower.normalized(),(h.inverse()*(r.foot-r.knee)).normalized())
  values[hip].q=h
  values[hip+1].q=k
  values[hip+2].q=(h*k).inverse()
 return values
static func library()->AnimationLibrary:
 var lib:=AnimationLibrary.new()
 for c in 4:
  var clip:=Animation.new()
  clip.length=PERIODS[c]
  clip.loop_mode=Animation.LOOP_LINEAR
  var tracks:Array[PackedInt32Array]=[]
  for b in F.NAMES.size():
   var ids:=PackedInt32Array()
   for typ in [Animation.TYPE_POSITION_3D,Animation.TYPE_ROTATION_3D,Animation.TYPE_SCALE_3D]:
    var tr:=clip.add_track(typ)
    clip.track_set_path(tr,NodePath("Skeleton:"+F.NAMES[b]))
    ids.append(tr)
   tracks.append(ids)
  var count:=ceili(PERIODS[c]*120)
  for f in count+1:
   var t:float=f*PERIODS[c]/count
   var poses:=pose(c,t)
   for b in poses.size():
    clip.position_track_insert_key(tracks[b][0],t,poses[b].p)
    clip.rotation_track_insert_key(tracks[b][1],t,poses[b].q)
    clip.scale_track_insert_key(tracks[b][2],t,poses[b].s)
  lib.add_animation(F.CLIPS[c],clip)
 return lib
static func add_actor(parent:Node,reference:bool,tree_mode:bool,lib:AnimationLibrary,mesh:ArrayMesh=null,skin:Skin=null)->Dictionary:
 var r:=F.add_rig(parent,reference,tree_mode,lib,mesh,skin,PackedStringArray(F.NAMES),true)
 if r.is_empty():return r
 if not r.mod.call("configure_gait",PackedStringArray(GAIT_NAMES)):return {}
 return r
static func metadata(sk:Skeleton3D,lib:AnimationLibrary,c:int)->Resource:
 return B.bake(sk,lib.get_animation(F.CLIPS[c]),"Skeleton",PackedStringArray(["foot_l","foot_r"]),SPEEDS[c],120.0,0.035,0.35,true)

