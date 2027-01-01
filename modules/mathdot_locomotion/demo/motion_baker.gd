@tool
extends RefCounted
const Table=preload("res://motion_table.gd")
const Contact=preload("res://contact_baker.gd")
const D=24
const HORIZONS=[0.2,0.4,0.6]
static func track_map(sk:Skeleton3D,clip:Animation,track_root:String)->Dictionary:
 var lookup:Dictionary={}
 for i in clip.get_track_count():
  if not clip.track_is_enabled(i):continue
  var path:=clip.track_get_path(i)
  if str(path.get_concatenated_names())!=track_root or path.get_subname_count()!=1:continue
  var b:=sk.find_bone(path.get_subname(0))
  var typ:=clip.track_get_type(i)
  if b>=0 and typ in [Animation.TYPE_POSITION_3D,Animation.TYPE_ROTATION_3D,Animation.TYPE_SCALE_3D]:lookup[Vector2i(b,typ)]=i
 return lookup
static func pose(sk:Skeleton3D,clip:Animation,lookup:Dictionary,time:float,ids:PackedInt32Array)->Array[Vector3]:
 var locals:Array[Transform3D]=[]
 for bone in sk.get_bone_count():
  var rest:=sk.get_bone_rest(bone)
  var p:=rest.origin
  var q:=rest.basis.orthonormalized().get_rotation_quaternion()
  var scale_v:=rest.basis.get_scale()
  if lookup.has(Vector2i(bone,Animation.TYPE_POSITION_3D)):p=clip.position_track_interpolate(lookup[Vector2i(bone,Animation.TYPE_POSITION_3D)],time)
  if lookup.has(Vector2i(bone,Animation.TYPE_ROTATION_3D)):q=clip.rotation_track_interpolate(lookup[Vector2i(bone,Animation.TYPE_ROTATION_3D)],time)
  if lookup.has(Vector2i(bone,Animation.TYPE_SCALE_3D)):scale_v=clip.scale_track_interpolate(lookup[Vector2i(bone,Animation.TYPE_SCALE_3D)],time)
  locals.append(Transform3D(Basis(q).scaled_local(scale_v),p))
 var result:Array[Vector3]=[]
 for bone in ids:
  var xf:=locals[bone]
  var par:=sk.get_bone_parent(bone)
  var n:=0
  while par>=0 and n<sk.get_bone_count():
   xf=locals[par]*xf
   par=sk.get_bone_parent(par)
   n+=1
  if par>=0 or not xf.origin.is_finite():return []
  result.append(xf.origin)
 return result
static func sampled(sk:Skeleton3D,clip:Animation,lookup:Dictionary,time:float,ids:PackedInt32Array,in_place:bool,cycle:Vector3)->Array[Vector3]:
 var looping:=clip.loop_mode==Animation.LOOP_LINEAR
 var t:=fposmod(time,clip.length) if looping else clampf(time,0,clip.length)
 var result:=pose(sk,clip,lookup,t,ids)
 if looping and not in_place:
  var shift:=floorf(time/clip.length)*cycle
  for i in result.size():result[i]+=shift
 return result
static func bake(sk:Skeleton3D,specs:Array[Dictionary],track_root:String,bones:PackedStringArray,rate:float=30.0)->Resource:
 if sk==null or bones.size()!=3 or specs.is_empty() or specs.size()>256 or rate<10 or rate>120 or sk.get_bone_count()>512:return null
 var ids:=PackedInt32Array()
 for name_value in bones:
  var b:=sk.find_bone(name_value)
  if b<0 or b in ids:return null
  ids.append(b)
 var result:=Table.new()
 result.sample_rate=rate
 var means:=PackedFloat64Array()
 var m2:=PackedFloat64Array()
 means.resize(D);m2.resize(D)
 var fit_count:=0
 var names:Dictionary={}
 for spec in specs:
  var clip:Animation=spec.get("animation")
  var name_value:String=spec.get("name","")
  var eligible:bool=spec.get("eligible",true)
  var protected_clip:bool=spec.get("protected",false)
  var in_place:bool=spec.get("in_place",true)
  var nominal:Vector3=spec.get("nominal_velocity",Vector3.ZERO)
  if clip==null or name_value.is_empty() or names.has(name_value) or clip.length<=0 or clip.length>120 or not nominal.is_finite() or nominal.length()>20:return null
  names[name_value]=true
  var map:=track_map(sk,clip,track_root)
  if map.is_empty():return null
  var contacts:Resource=spec.get("contacts")
  if contacts==null:
   contacts=Contact.bake(sk,clip,track_root,PackedStringArray([bones[1],bones[2]]),nominal.length(),120.0,0.035,0.35,in_place,nominal.normalized() if nominal.length()>1e-6 else Vector3.FORWARD)
  var looping:=clip.loop_mode==Animation.LOOP_LINEAR
  var num:=maxi(2,ceili(clip.length*rate))
  var step:=clip.length/num
  var rows:=num if looping else num+1
  if result.clips.size()+rows>32768:return null
  var cycle:=Vector3.ZERO
  if not in_place and looping:
   var first:=pose(sk,clip,map,0,ids)
   var end:=pose(sk,clip,map,clip.length,ids)
   if first.size()!=3 or end.size()!=3:return null
   cycle=end[0]-first[0]
  var rest:=sk.get_bone_global_rest(ids[0]).origin
  for j in rows:
   var t:=j*step
   var now:=sampled(sk,clip,map,t,ids,in_place,cycle)
   var a_time:=t-step if looping else maxf(0,t-step)
   var b_time:=t+step if looping else minf(clip.length,t+step)
   var a:=sampled(sk,clip,map,a_time,ids,in_place,cycle)
   var b:=sampled(sk,clip,map,b_time,ids,in_place,cycle)
   if now.size()!=3 or a.size()!=3 or b.size()!=3:return null
   var span:=maxf(1e-6,b_time-a_time)
   var hip:=now[0]-rest
   if not in_place:hip=Vector3(0,hip.y,0) # root translation extracted by game movement
   var current:=[hip,now[1]-now[0],now[2]-now[0]]
   var velocity:= (b[0]-a[0])/span
   if in_place:velocity+=nominal
   var rates:=[velocity,((b[1]-b[0])-(a[1]-a[0]))/span,((b[2]-b[0])-(a[2]-a[0]))/span]
   var row:=PackedFloat32Array()
   for v:Vector3 in current+rates:row.append(v.x);row.append(v.y);row.append(v.z)
   for horizon in HORIZONS:
    var end_time:float=t+horizon if looping else minf(clip.length,t+horizon)
    var future:Vector3=nominal*(end_time-t) if in_place else Vector3.ZERO
    if not in_place:
     var f:=sampled(sk,clip,map,end_time,ids,in_place,cycle)
     if f.size()!=3:return null
     future=f[0]-now[0]
    row.append(future.x);row.append(future.z)
   if row.size()!=D:return null
   for x in row:
    if not is_finite(x) or absf(x)>1e4:return null
   result.features.append_array(row)
   result.clips.append(name_value);result.times.append(t);result.durations.append(clip.length)
   result.flags.append((1 if eligible else 0)|(2 if protected_clip else 0)|(4 if looping else 0)|(32|(int(contacts.contact_mask(t))<<3) if contacts!=null else 0))
   if eligible:
    fit_count+=1
    for d in D:
     var delta:=float(row[d])-means[d]
     means[d]+=delta/fit_count
     m2[d]+=delta*(float(row[d])-means[d])
 for d in D:
  var floor_scale:=0.05 if d<9 else 0.15 if d<18 else 0.10
  result.scales.append(maxf(floor_scale,sqrt(maxf(0,m2[d]/maxi(1,fit_count)))))
 return result
static func bake_and_save(sk:Skeleton3D,specs:Array[Dictionary],track_root:String,bones:PackedStringArray,path:String,rate:float=30.0)->int:
 var table:=bake(sk,specs,track_root,bones,rate)
 if table==null:return ERR_INVALID_DATA
 return ResourceSaver.save(table,path)

