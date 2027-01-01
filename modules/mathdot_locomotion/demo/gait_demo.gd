extends Node3D
const F=preload("res://fixture.gd")
const G=preload("res://gait_fixture.gd")
var actors:Array[Dictionary]=[]
var metas:Array[Resource]=[]
var times:Array[float]=[0.0,0.0]
var elapsed:=0.0
var once:=false
var shots:=""
var shot_index:=0
var pending:=false
var ref_mode:=false
var cam:Camera3D
var label:Label3D
var markers:Array[MeshInstance3D]=[]
var frame_count:=0
func _ready()->void:
 var args:=OS.get_cmdline_user_args()
 once="--once" in args
 ref_mode="--reference" in args
 for a in args:
  if a.begins_with("--shots="):shots=a.substr(8)
 var lib:=G.library()
 for i in 2:
  var r:=G.add_actor(self,ref_mode,false,lib)
  if r.is_empty():
   push_error("Native locomotion unavailable.")
   get_tree().quit(2)
   return
  actors.append(r)
  r.actor.position.x=-1.6+i*3.2
  if i==0:r.mod.call("set_gait_enabled",false)
 for c in 4:metas.append(G.metadata(actors[1].sk,lib,c))
 for r in actors:F.start(r,"walk",0.0)
 cam=Camera3D.new()
 add_child(cam)
 cam.fov=40
 cam.current=true
 var sun:=DirectionalLight3D.new()
 add_child(sun)
 sun.rotation_degrees=Vector3(-45,-40,0)
 sun.light_energy=1.5
 var floor_obj:=MeshInstance3D.new()
 var floor_mesh:=BoxMesh.new()
 floor_mesh.size=Vector3(80,0.15,80)
 floor_obj.mesh=floor_mesh
 floor_obj.position.y=-0.1
 add_child(floor_obj)
 var env:=WorldEnvironment.new()
 env.environment=Environment.new()
 env.environment.background_mode=Environment.BG_COLOR
 env.environment.background_color=Color(0.15,0.19,0.23)
 env.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
 env.environment.ambient_light_color=Color(0.7,0.8,0.9)
 env.environment.ambient_light_energy=0.7
 add_child(env)
 for i in 2:
  var marker:=MeshInstance3D.new()
  var sphere:=SphereMesh.new()
  sphere.radius=0.045
  sphere.height=0.09
  var mat:=StandardMaterial3D.new()
  mat.albedo_color=Color.GREEN if i==0 else Color.ORANGE
  mat.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
  sphere.material=mat
  marker.mesh=sphere
  add_child(marker)
  markers.append(marker)
 label=Label3D.new()
 add_child(label)
func _process(dt:float)->void:
 if actors.size()!=2:return
 elapsed+=dt
 var direction:=Vector3(sin(elapsed*1.15),0,-cos(elapsed*1.15))
 if not once:
  var input:=Input.get_vector("ui_left","ui_right","ui_up","ui_down")
  if input.length()>0.01:direction=Vector3(input.x,0,input.y)
 var velocity:=direction*1.7
 for i in 2:
  var r:=actors[i]
  r.actor.position+=velocity*dt
  var rate:float=1.0
  if i==1:
   r.mod.call("set_gait_motion",velocity,1.3,false,false)
   rate=r.mod.call("get_playback_rate")
   var mask:int=metas[1].contact_mask(times[i]+dt*rate)
   r.mod.call("set_gait_motion",velocity,1.3,(mask&1)!=0,(mask&2)!=0)
  times[i]+=dt*rate
  r.player.advance(dt*rate)
  r.sk.advance(dt)
 var pivot:Vector3=(actors[0].actor.position+actors[1].actor.position)*0.5
 cam.position=pivot+(Vector3(0,2,5.3) if "--close" in OS.get_cmdline_user_args() else Vector3(0,4,13.4))
 cam.look_at(pivot+Vector3(0,0.9,0))
 label.position=pivot+Vector3(0,2.5,0)
 var mask:int=actors[1].mod.call("get_locked_mask")
 label.text="Left: ordinary clip  Right: adapted stride/lock  Rate %.2f"%actors[1].mod.call("get_playback_rate")
 for i in 2:
  markers[i].visible=bool(mask&(1<<i))
  markers[i].global_position=actors[1].mod.call("get_lock_target",i)
 if not shots.is_empty() and not pending and elapsed>=0.6+shot_index*0.55 and shot_index<6:
  pending=true
  capture.call_deferred()
 frame_count+=1
 if once and elapsed>4.0:
  print("GAIT DEMO COMPLETE frames=",frame_count," direction weights=",actors[1].mod.call("get_direction_weights"))
  for r in actors:r.mesh.mesh=null
  get_tree().quit()
func capture()->void:
 await RenderingServer.frame_post_draw
 var img:=get_viewport().get_texture().get_image()
 if img!=null and not img.is_empty():img.save_png(shots.path_join("gait_%02d.png"%shot_index))
 shot_index+=1
 pending=false

