extends Node3D
# Independent stock Godot reference implementation; not native ClassDB execution.
const COUNT=[20,20,24,24,7]
const SPEED=[2.3,1.75,1.8,3.4,.6]
const SPREAD=[.8,.55,1.25,.46,.7]
const LIFE=[.8,2.6,.78,.32,.26]
const SIZE=[.027,.023,.052,.010,.013]
const ASPECT=[1.5,4.1,1.0,7.5,1.9]
const DRAG=[.5,.6,2.8,.9,2.5]
const BOUNCE=[.36,.30,.1,.54,0]
const GRAVITY=[9.8,9.8,3.7,8,5]
var particles:Array=[]
var marks:Array=[]
var cursor:=0
var particle_cursor:=0
var mark_evictions:=0
var particle_evictions:=0
var events:=0
var clock:=0.0
var carry:=0.0
var floor_height:=0.0
var mark_lifetime:=0.0
var seed:=1
var last_error:=""
func _init()->void:
 marks.resize(256);particles.resize(1024)
func kind_of(value:Variant)->int:
 if value is int:return value if value>=0 and value<5 else -1
 if value is String or value is StringName:return ["stone","wood","dirt","metal","cloth"].find(String(value).to_lower())
 return -1
func resolve_material(target:Node3D)->int:
 if target==null:return -1
 if target.has_meta("mathdot_impact_material"):return kind_of(target.get_meta("mathdot_impact_material"))
 if target is StaticBody3D or target is RigidBody3D:
  var material:PhysicsMaterial=target.physics_material_override
  if material!=null and material.has_meta("mathdot_impact_material"):return kind_of(material.get_meta("mathdot_impact_material"))
 return -1
func make_frame(normal:Vector3,direction:Vector3)->Basis:
 var n:=normal.normalized()
 var t:Vector3=(direction-n*direction.dot(n)).normalized()
 if t.length_squared()<.5:
  var a:=Vector3.UP if absf(n.y)<.9 else Vector3.RIGHT
  t=(a-n*a.dot(n)).normalized()
 return Basis(t,n.cross(t).normalized(),n)
func emit_impact(target:Node3D,position:Vector3,normal:Vector3,direction:Vector3,effect:float=1.0,kind:int=-1,detail:float=1.0)->Dictionary:
 if kind==-1:kind=resolve_material(target)
 last_error=""
 if kind<0 or kind>=5 or not position.is_finite() or not normal.is_finite() or normal.length_squared()<1e-12 or not direction.is_finite() or not is_finite(effect) or effect<0 or effect>1 or not is_finite(detail) or detail<0 or detail>1 or position.length_squared()>1e12:
  last_error="Invalid impact or material tag."
  return {"ok":false,"particles":0,"slot":-1,"error":last_error}
 if target!=null and (not target.is_inside_tree() or not target.global_transform.is_finite() or absf(target.global_transform.basis.determinant())<1e-8):return {"ok":false,"error":"Invalid target transform"}
 if effect==0:return {"ok":true,"kind":kind,"particles":0,"slot":-1}
 var f:=make_frame(normal,direction)
 var sx:float=(.035+.06*effect)*(1.7 if kind==1 else 1.45 if kind==3 else 1.0)
 var sy:float=(.035+.04*effect)*(.45 if kind==1 else .66 if kind==3 else 1.0)
 var world:=Transform3D(Basis(f.x*sx,f.y*sy,f.z),position+f.z*.003)
 var slot:int=cursor%256;cursor+=1
 if marks[slot]!=null:mark_evictions+=1
 marks[slot]={"target":weakref(target) if target!=null else null,"local":target.global_transform.affine_inverse()*world if target!=null else world,"kind":kind,"born":clock}
 if detail==0:return {"ok":true,"kind":kind,"slot":slot,"particles":0,"particle_budget_limited":false,"detail_omitted":true,"error":""}
 if events>=32:return {"ok":true,"kind":kind,"slot":slot,"particles":0,"particle_budget_limited":true,"error":"Transient burst budget exhausted; mark retained."}
 events+=1
 var rng:=RandomNumberGenerator.new();rng.seed=seed;seed+=1
 var count:int=maxi(1,ceili(COUNT[kind]*(.3+.7*effect)*detail))
 for i in count:
  var t:int=3 if kind==0 and i%3==0 else kind
  var angle:float=(rng.randf()-.5)*2*SPREAD[kind]
  var out:float=(.22+.75*rng.randf())*(1.8 if kind==2 else 1.0)
  var v:Vector3=(f.x*(cos(angle)*(.5+.5*rng.randf()))+f.y*sin(angle)+f.z*out).normalized()
  v*=SPEED[t]*(.65+.6*rng.randf())*(.4+.6*effect)
  var id:int=particle_cursor%1024;particle_cursor+=1
  if particles[id]!=null:particle_evictions+=1
  particles[id]={"p":position+f.z*(SIZE[t]*.55+.005),"v":v,"size":SIZE[t]*(.6+.75*rng.randf()),"life":LIFE[t]*(.65+.7*rng.randf()),"age":0.0,"aspect":ASPECT[t],"kind":t,"rest":false,"bounces":0}
 return {"ok":true,"kind":kind,"slot":slot,"particles":count,"particle_budget_limited":false,"error":""}
func advance(delta:float)->bool:
 if not is_finite(delta) or delta<=0 or delta>.1:return false
 events=0;clock+=delta;carry+=delta
 var h:=1.0/120
 var steps:=mini(12,floori((carry+1e-10)/h));carry=maxf(0,carry-steps*h)
 for step in steps:
  for i in particles.size():
   if particles[i]==null:continue
   var p:Dictionary=particles[i]
   p.age+=h
   if p.age>=p.life:particles[i]=null;continue
   if p.rest:continue
   var k:int=p.kind
   p.v=p.v*exp(-DRAG[k]*h)+Vector3(0,-GRAVITY[k]*h,0)
   var next:Vector3=p.p+p.v*h
   var level:float=floor_height+p.size*.45
   if next.y<level:
    next.y=level
    if p.v.y<0:
     p.v=Vector3(p.v.x*.68,-p.v.y*BOUNCE[k],p.v.z*.68);p.bounces+=1
    if k in [0,1] and (p.v.length()<.38 or p.bounces>4):p.rest=true;p.v=Vector3.ZERO;p.life=maxf(p.life,p.age+8)
   p.p=next
 return true
func get_mark(slot:int)->Dictionary:
 if slot<0 or slot>=marks.size() or marks[slot]==null:return {"ok":false}
 var m:Dictionary=marks[slot]
 if mark_lifetime>0 and clock-m.born>=mark_lifetime:marks[slot]=null;return {"ok":false}
 var world:Transform3D=m.local
 if m.target!=null:
  var target:Node3D=m.target.get_ref()
  if target==null or not target.is_inside_tree():marks[slot]=null;return {"ok":false}
  if not target.global_transform.is_finite() or absf(target.global_transform.basis.determinant())<1e-8:return {"ok":false}
  world=target.global_transform*m.local
 return {"ok":true,"transform":world,"kind":m.kind}
func get_mark_count()->int:
 var n:=0
 for i in marks.size():
  if get_mark(i).ok:n+=1
 return n
func get_particle_count()->int:
 var n:=0
 for p in particles:
  if p!=null:n+=1
 return n
func get_mark_evictions()->int:return mark_evictions
func get_particle_evictions()->int:return particle_evictions
func get_last_error()->String:return last_error
func clear()->void:
 marks.fill(null);particles.fill(null);cursor=0;particle_cursor=0;events=0;clock=0;carry=0;mark_evictions=0;particle_evictions=0
func encode(t:Transform3D,c:Color)->PackedFloat32Array:
 return PackedFloat32Array([t.basis.x.x,t.basis.y.x,t.basis.z.x,t.origin.x,t.basis.x.y,t.basis.y.y,t.basis.z.y,t.origin.y,t.basis.x.z,t.basis.y.z,t.basis.z.z,t.origin.z,c.r,c.g,c.b,c.a])
func color_for(k:int,age:float)->Color:
 match k:
  0:return Color(.66,.64,.60)
  1:return Color(.72,.40,.17)
  2:return Color(.74,.57,.38)
  3:return Color(1,.52+.35*(1-age),.10+.35*(1-age))
  _:return Color(.54,.09,.12)
func get_render_frame()->Array:
 var groups:Array=[]
 for k in 10:groups.append({"buffer":PackedFloat32Array(),"count":0})
 for p in particles:
  if p==null:continue
  var k:int=p.kind
  var axis:Vector3=p.v.normalized() if p.v.length_squared()>.01 else Vector3.RIGHT
  var f:=make_frame(axis,Vector3.UP)
  var age:float=clampf(p.age/p.life,0,1)
  var sz:float=p.size*(1+age*.55 if k==2 else 1)
  groups[k].buffer.append_array(encode(Transform3D(Basis(f.x*sz,f.y*sz,axis*sz*p.aspect),p.p),color_for(k,age)));groups[k].count+=1
 for i in marks.size():
  var m:=get_mark(i)
  if not m.ok:continue
  var k:int=m.kind+5
  groups[k].buffer.append_array(encode(m.transform,Color.WHITE));groups[k].count+=1
 for k in 10:groups[k].buffer.resize((1024 if k<5 else 256)*16)
 return groups
