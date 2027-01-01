extends Node3D
const F=preload("res://fixture.gd")
const P=preload("res://path_fixture.gd")
const G=preload("res://gait_fixture.gd")
var visual_recorder:RefCounted
var actors:Array[Dictionary]=[]
const H=preload("res://visual_humanoid.gd")
var lib:AnimationLibrary
var metas:Dictionary={}
var state:Dictionary={"rev":-1,"name":"idle","time":0.0,"phase_start":0.0}
var elapsed:=0.0
var once:=false
var manual:=false
var manual_position:=Vector3.ZERO
var manual_velocity:=Vector3.ZERO
var manual_yaw:=0.0
var baseline_time:=0.0
var baseline_name:="idle"
var available:=63
var shots:=""
var shot_index:=0
var pending:=false
var camera:Camera3D
var debug_marks:Array[MeshInstance3D]=[]
var debug_line:MeshInstance3D
var label:Label3D
var frames:=0
var last_revision:=-1
var events:=0
func _ready()->void:
 var args:=OS.get_cmdline_user_args()
 once="--once" in args
 available=0 if "--fallback" in args else 63
 for a in args:
  if a.begins_with("--shots="):shots=a.substr(8)
 lib=P.library()
 if "--human" in args:H.decorate(lib)
 for i in 2:
  var r:=P.add_actor(self,"--reference" in args,false,lib)
  if r.is_empty():
   push_error("Build native module or use explicit --reference stock oracle.")
   get_tree().quit(2)
   return
  actors.append(r)
  if i==0:r.mod.call("set_path_enabled",false);r.mod.call("set_gait_enabled",false);r.mod.active=false
 metas=P.metadata(actors[1].sk,lib)
 actors[1].mod.call("set_path_phase_hints",metas.walk.free_phase(0),metas.walk.free_phase(1),metas.walk.land_phase(0),metas.walk.land_phase(1))
 if "--human" in args:
  var shared:=H.mesh(actors[0].sk)
  for r in actors:r.mesh.mesh=shared
 camera=Camera3D.new()
 add_child(camera);camera.fov=40;camera.current=true
 var sun:=DirectionalLight3D.new()
 add_child(sun);sun.rotation_degrees=Vector3(-45,-38,0);sun.light_energy=1.5
 var env:=WorldEnvironment.new()
 env.environment=Environment.new();env.environment.background_mode=Environment.BG_COLOR;env.environment.background_color=Color(0.15,0.19,0.23);env.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR;env.environment.ambient_light_color=Color(0.7,0.8,0.9);env.environment.ambient_light_energy=0.7
 add_child(env)
 var floor_node:=MeshInstance3D.new()
 var box:=BoxMesh.new();box.size=Vector3(80,0.15,80)
 floor_node.mesh=box;floor_node.position.y=-0.1;add_child(floor_node)
 for color in [Color.GREEN,Color.ORANGE,Color.YELLOW,Color.CYAN]:
  var m:=MeshInstance3D.new()
  var sphere:=SphereMesh.new();sphere.radius=0.055;sphere.height=0.11
  var mat:=StandardMaterial3D.new();mat.albedo_color=color;mat.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
  sphere.material=mat;m.mesh=sphere;add_child(m);debug_marks.append(m)
 debug_line=MeshInstance3D.new();debug_line.mesh=ImmediateMesh.new();add_child(debug_line)
 label=Label3D.new();add_child(label)
 for arg in args:
  if arg.begins_with("--record="):
   visual_recorder=preload("res://visual_recorder.gd").new()
   visual_recorder.attach(self,actors,arg.substr(9))

func game_input(dt:float)->Dictionary:
 var axis:=Input.get_vector("ui_left","ui_right","ui_up","ui_down")
 if not once and not manual and (axis.length()>0.01 or Input.is_action_just_pressed("ui_accept")):
  var current:=P.trajectory(elapsed,0)
  manual_position=current.p
  manual_velocity=current.v
  manual_yaw=current.yaw
  manual=true
 if not manual:return P.trajectory(elapsed,0)
 var intent:=Vector3(axis.x,0,axis.y)*1.4
 if intent.length()>0.01:manual_velocity=intent
 else:manual_velocity=manual_velocity.move_toward(Vector3.ZERO,4.0*dt)
 manual_position+=manual_velocity*dt
 if Input.is_action_just_pressed("ui_accept"):manual_yaw+=PI/2
 return {"p":manual_position,"v":manual_velocity,"intent":intent,"yaw":manual_yaw,"face":Quaternion(Vector3.UP,manual_yaw)*Vector3.FORWARD}
func _process(dt:float)->void:
 if actors.size()!=2:return
 elapsed+=dt
 var game:=game_input(dt)
 for i in 2:
  var r:=actors[i]
  r.actor.position=game.p+Vector3(-1.6+3.2*i,0,0)
  r.actor.rotation.y=game.yaw
 var b:=actors[0]
 var speed:float=game.v.length()
 var name_value:="idle" if speed<0.04 else "walk" if speed<1.9 else "run" if speed<3.6 else "sprint"
 if name_value!=baseline_name:baseline_name=name_value;baseline_time=0
 baseline_time=fposmod(baseline_time+dt,lib.get_animation(baseline_name).length)
 P.seek_sample(b,baseline_name,baseline_time);b.sk.advance(dt)
 var out:=P.driver(actors[1],state,lib,metas,game,dt,available)
 if out.get("rev",-1)!=last_revision:
  last_revision=out.get("rev",-1);events+=1
  print("PATH EVENT mode=",out.get("mode",-1)," clip=",out.get("clip",""))
 var pivot:Vector3=game.p
 camera.position=pivot+(Vector3(0,2,5.3) if "--close" in OS.get_cmdline_user_args() else Vector3(0,4,13.4))
 camera.look_at(pivot+Vector3(0,0.9,0))
 label.position=pivot+Vector3(0,2.4,0)
 label.text="Left: ordinary  Right: planned  %s"%out.get("clip","")
 var m:SkeletonModifier3D=actors[1].mod
 var locked:int=m.call("get_locked_mask")
 for i in 2:
  debug_marks[i].visible=bool(locked&(1<<i))
  debug_marks[i].global_position=m.call("get_lock_target",i)
 debug_marks[2].visible=m.call("get_path_step_foot")>=0
 debug_marks[2].global_position=m.call("get_path_step_target")
 debug_marks[3].visible=m.call("get_path_mode")==3
 debug_marks[3].global_position=m.call("get_predicted_stop")+Vector3(0,0.05,0)
 var line:ImmediateMesh=debug_line.mesh
 line.clear_surfaces()
 line.surface_begin(Mesh.PRIMITIVE_LINES)
 line.surface_add_vertex(actors[1].actor.position+Vector3.UP*0.06)
 line.surface_add_vertex(debug_marks[3].global_position if debug_marks[3].visible else debug_marks[2].global_position if debug_marks[2].visible else actors[1].actor.position+game.v*0.25+Vector3.UP*0.06)
 line.surface_end()
 if not shots.is_empty() and not pending and elapsed>=0.4+shot_index*0.5 and shot_index<8:
  pending=true;capture.call_deferred()
 frames+=1
 if once and elapsed>4.35:
  print("PATH DEMO COMPLETE frames=",frames," event requests=",events)
  for r in actors:r.mesh.mesh=null
  get_tree().quit()
func capture()->void:
 await RenderingServer.frame_post_draw
 var img:=get_viewport().get_texture().get_image()
 if img!=null and not img.is_empty():img.save_png(shots.path_join("path_%02d.png"%shot_index))
 shot_index+=1
 pending=false

