@tool
extends RefCounted
const Contacts=preload("res://foot_contacts.gd")
static func bake(sk:Skeleton3D,clip:Animation,track_root:String,feet_names:PackedStringArray,nominal_speed:float,rate:float=120.0,height_tol:float=0.045,speed_tol:float=0.25,in_place:bool=true,nominal_direction:Vector3=Vector3.FORWARD)->Resource:
 if sk==null or clip==null or feet_names.size()!=2 or rate<15 or rate>240 or clip.length<=0 or clip.length>120 or nominal_speed<0 or nominal_speed>20:return null
 var foot_ids:=PackedInt32Array()
 for n in feet_names:
  var bi:=sk.find_bone(n)
  if bi<0 or bi in foot_ids:return null
  foot_ids.append(bi)
 var bone_count:=sk.get_bone_count()
 if bone_count<2 or bone_count>512:return null
 var lookup:Dictionary={}
 for ti in clip.get_track_count():
  if not clip.track_is_enabled(ti):continue
  var path:=clip.track_get_path(ti)
  if path.get_concatenated_names()!=track_root or path.get_subname_count()!=1:continue
  var bi:=sk.find_bone(path.get_subname(0))
  if bi<0:continue
  var kind:=clip.track_get_type(ti)
  if kind in [Animation.TYPE_POSITION_3D,Animation.TYPE_ROTATION_3D,Animation.TYPE_SCALE_3D]:lookup[Vector2i(bi,kind)]=ti
 var count:=maxi(2,ceili(clip.length*rate))
 var duration:float=clip.length
 var dt:=duration/count
 var positions:Array[PackedVector3Array]=[PackedVector3Array(),PackedVector3Array()]
 var lowest:=PackedFloat64Array([INF,INF])
 for frame in count:
  var time:=frame*dt
  var locals:Array[Transform3D]=[]
  for bi in bone_count:
   var rest:=sk.get_bone_rest(bi)
   var p:=rest.origin
   var q:=rest.basis.orthonormalized().get_rotation_quaternion()
   var scale_v:=rest.basis.get_scale()
   if lookup.has(Vector2i(bi,Animation.TYPE_POSITION_3D)):p=clip.position_track_interpolate(lookup[Vector2i(bi,Animation.TYPE_POSITION_3D)],time)
   if lookup.has(Vector2i(bi,Animation.TYPE_ROTATION_3D)):q=clip.rotation_track_interpolate(lookup[Vector2i(bi,Animation.TYPE_ROTATION_3D)],time)
   if lookup.has(Vector2i(bi,Animation.TYPE_SCALE_3D)):scale_v=clip.scale_track_interpolate(lookup[Vector2i(bi,Animation.TYPE_SCALE_3D)],time)
   locals.append(Transform3D(Basis(q).scaled_local(scale_v),p))
  for side in 2:
   var bone:=foot_ids[side]
   var xf:=locals[bone]
   var par:=sk.get_bone_parent(bone)
   var steps:=0
   while par>=0 and steps<bone_count:
    xf=locals[par]*xf
    par=sk.get_bone_parent(par)
    steps+=1
   if par>=0:return null
   var point:=xf.origin
   if not point.is_finite():return null
   positions[side].append(point)
   lowest[side]=minf(lowest[side],point.y)
 var looping:=clip.loop_mode==Animation.LOOP_LINEAR
 var flags:=PackedByteArray()
 flags.resize(count)
 for side in 2:
  for frame in count:
   var a:=posmod(frame-1,count) if looping else maxi(0,frame-1)
   var b:=posmod(frame+1,count) if looping else mini(count-1,frame+1)
   var span:=2*dt if looping else maxf(dt,(b-a)*dt)
   var v:Vector3=(positions[side][b]-positions[side][a])/span
   if in_place:v+=nominal_direction.normalized()*nominal_speed
   if positions[side][frame].y-lowest[side]<=height_tol and v.length()<=speed_tol:flags[frame]|=1<<side
 var raw:=flags.duplicate()
 if count>2:
  for side in 2:
   for i in count:
    var a:=posmod(i-1,count) if looping else maxi(0,i-1)
    var b:=posmod(i+1,count) if looping else mini(count-1,i+1)
    if (raw[i]&(1<<side))!=0 and (raw[a]&(1<<side))==0 and (raw[b]&(1<<side))==0:flags[i]&=~(1<<side)
 var result:=Contacts.new()
 result.duration=duration
 result.sample_rate=count/duration
 result.looping=looping
 result.nominal_speed=nominal_speed
 result.feet=feet_names
 result.flags=flags
 return result
static func bake_and_save(sk:Skeleton3D,clip:Animation,track_root:String,feet_names:PackedStringArray,nominal_speed:float,path:String,rate:float=120.0,height_tol:float=0.045,speed_tol:float=0.25,in_place:bool=true,nominal_direction:Vector3=Vector3.FORWARD)->int:
 var result:=bake(sk,clip,track_root,feet_names,nominal_speed,rate,height_tol,speed_tol,in_place,nominal_direction)
 if result==null:return ERR_INVALID_DATA
 return ResourceSaver.save(result,path)

