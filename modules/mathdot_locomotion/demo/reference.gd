extends SkeletonModifier3D
# Explicit stock-only mathematical oracle; no automatic production fallback.
var channels: Array[Dictionary] = []
var layout := -1
var last_error := ""
func configure(names: PackedStringArray) -> bool:
 var sk := get_skeleton()
 if sk == null or names.is_empty() or names.size() > 256: return false
 var next: Array[Dictionary] = []
 var ids: Array[int] = []
 for name_value in names:
  var b := sk.find_bone(name_value)
  if b < 0 or ids.has(b) or not sk.is_bone_enabled(b): return false
  ids.append(b)
  next.append({"id":b,"parent":sk.get_bone_parent(b),"samples":0,"stage":0})
 channels = next
 layout = sk.get_version()
 return true
func reset_history() -> void:
 for ch in channels:
  ch.samples = 0
  ch.stage = 0
func begin_transition(seconds: float = 0.22) -> bool:
 if channels.is_empty() or not active or influence != 1 or seconds < 0.04 or seconds > 2 or not is_finite(seconds): return false
 for ch in channels:
  if ch.samples < 2: return false
 for ch in channels:
  ch.stage = 1
  ch.duration = seconds
 return true
func is_transitioning() -> bool:
 for ch in channels:
  if ch.stage != 0: return true
 return false
func get_last_error() -> String: return last_error
func is_configured() -> bool: return not channels.is_empty()
func get_channel_count() -> int: return channels.size()
func _skeleton_changed(_old: Skeleton3D, _new: Skeleton3D) -> void: channels.clear()
static func qlog(q: Quaternion) -> Vector3:
 q = q.normalized()
 if q.w < 0 or (q.w == 0 and (q.x < 0 or (q.x == 0 and (q.y < 0 or (q.y == 0 and q.z < 0))))): q = -q
 var v := Vector3(q.x,q.y,q.z)
 var n := v.length()
 return v * (2.0 if n < 1e-8 else 2.0*atan2(n,q.w)/n)
static func qexp(v: Vector3) -> Quaternion:
 var a := v.length()
 if a < 1e-8: return Quaternion(v.x*0.5,v.y*0.5,v.z*0.5,1.0).normalized()
 return Quaternion(v/a,a)
static func inv_left(r: Vector3,w: Vector3) -> Vector3:
 var a := r.length()
 var c := 1.0/12.0 + a*a/720.0 if a < 1e-4 else (1.0-0.5*a/tan(0.5*a))/(a*a)
 return w-0.5*r.cross(w)+c*r.cross(r.cross(w))
static func velocity(a: Dictionary,b: Dictionary,dt: float) -> Dictionary:
 return {"p":(a.p-b.p)/dt,"s":(a.s-b.s)/dt,"w":qlog(a.q*b.q.inverse())/dt}
static func predict(a: Dictionary,v: Dictionary,dt: float) -> Dictionary:
 return {"p":a.p+v.p*dt,"s":a.s+v.s*dt,"q":(qexp(v.w*dt)*a.q).normalized()}
static func curve(x: Vector3,v: Vector3,t: float,T: float) -> Vector3:
 var s := clampf(t/T,0,1)
 return (1-s)*(1-s)*(1-s)*((1+3*s)*x + T*s*v)
func _process_modification_with_delta(dt: float) -> void:
 if channels.is_empty(): return
 var sk := get_skeleton()
 if sk.get_version() != layout:
  channels.clear()
  last_error = "layout changed"
  return
 if not is_finite(dt) or dt < 0 or dt > 0.25 or influence != 1:
  reset_history()
  last_error = "unsupported delta or influence"
  return
 var inputs: Array[Dictionary] = []
 for ch in channels:
  var b: int = ch.id
  if sk.get_bone_parent(b) != ch.parent or not sk.is_bone_enabled(b):
   channels.clear()
   last_error = "layout changed"
   return
  var s := sk.get_bone_pose_scale(b)
  if minf(s.x,minf(s.y,s.z)) < 1e-6 or not s.is_finite():
   reset_history()
   last_error = "unsupported scale"
   return
  inputs.append({"p":sk.get_bone_pose_position(b),"q":sk.get_bone_pose_rotation(b).normalized(),"s":Vector3(log(s.x),log(s.y),log(s.z))})
 for i in channels.size():
  var ch := channels[i]
  var target := inputs[i]
  var out := target
  var was_active: bool = ch.stage != 0
  if dt == 0:
   if was_active and ch.samples > 0: out = ch.last
  else:
   if ch.stage == 1:
    out = predict(ch.last,ch.rate,dt)
    ch.stage = 2
   elif ch.stage == 2:
    var tv := velocity(target,ch.raw,dt)
    out = predict(ch.last,ch.rate,dt)
    var offset: Quaternion = (out.q*target.q.inverse()).normalized()
    ch.dp = out.p-target.p
    ch.ds = out.s-target.s
    ch.dr = qlog(offset)
    ch.dvp = ch.rate.p-tv.p
    ch.dvs = ch.rate.s-tv.s
    ch.dvr = inv_left(ch.dr,ch.rate.w-offset*tv.w)
    ch.elapsed = 0.0
    ch.stage = 3
   elif ch.stage == 3:
    ch.elapsed += dt
    if ch.elapsed >= ch.duration: ch.stage = 0
    else:
     out = {"p":target.p+curve(ch.dp,ch.dvp,ch.elapsed,ch.duration),"s":target.s+curve(ch.ds,ch.dvs,ch.elapsed,ch.duration),"q":(qexp(curve(ch.dr,ch.dvr,ch.elapsed,ch.duration))*target.q).normalized()}
   if ch.samples > 0: ch.rate = velocity(out,ch.last,dt)
   ch.last = out
   ch.raw = target
   ch.samples = mini(2,ch.samples+1)
  if was_active:
   sk.set_bone_pose_position(ch.id,out.p)
   sk.set_bone_pose_rotation(ch.id,out.q)
   sk.set_bone_pose_scale(ch.id,Vector3(exp(out.s.x),exp(out.s.y),exp(out.s.z)))
 last_error = ""

