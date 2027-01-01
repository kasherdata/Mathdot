extends Node3D
const F=preload("res://fixture.gd")
const P=preload("res://path_fixture.gd")
const M=preload("res://motion_fixture.gd")
const H=preload("res://visual_humanoid.gd")
var lib:AnimationLibrary
var metas:Dictionary={}
var visual_recorder:RefCounted
var actors:Array[Dictionary]=[]
var states:Array[Dictionary]=[]
var elapsed:=0.0
var once:=false
var manual:=false
var manual_position:=Vector3.ZERO
var manual_velocity:=Vector3.ZERO
var manual_yaw:=0.0
var camera:Camera3D
var label:Label3D
var marks:Array[MeshInstance3D]=[]
var line:MeshInstance3D
var frames:=0
var shots:=""
var shot_index:=0
var pending:=false
var selected:=""
func _ready()->void:
 var args:=OS.get_cmdline_user_args()
 once="--once" in args
 for a in args:
  if a.begins_with("--shots="):shots=a.substr(8)
 lib=M.library()
 if "--human" in args:H.decorate(lib)
 var reference:bool="--reference" in args
 for i in 2:
  var r:=M.create_actor(self,reference,i==1,lib)
  if r.is_empty():push_error("Native module unavailable");get_tree().quit(2);return
  actors.append(r);states.append(M.new_state())
 var baked:=M.table(actors[1].sk,lib)
 if baked==null:push_error("Motion feature bake failed");get_tree().quit(2);return
 var table:RefCounted=baked if reference else baked.make_native()
 if table==null:push_error("Table setup failed");get_tree().quit(2);return
 metas=M.contact_metadata(actors[1].sk,lib)
 for i in 2:
  var r:=actors[i]
  r.mod.call("set_motion_table",table);r.mod.call("set_motion_matching_enabled",i==1)
  r.mod.call("set_path_phase_hints",metas.walk.free_phase(0),metas.walk.free_phase(1),metas.walk.land_phase(0),metas.walk.land_phase(1))
 if "--human" in args:
  var shared:=H.mesh(actors[0].sk)
  for r in actors:r.mesh.mesh=shared
 camera=Camera3D.new();add_child(camera);camera.fov=40;camera.current=true
 var sun:=DirectionalLight3D.new();add_child(sun);sun.rotation_degrees=Vector3(-45,-38,0);sun.light_energy=1.5
 var env:=WorldEnvironment.new();env.environment=Environment.new();env.environment.background_mode=Environment.BG_COLOR;env.environment.background_color=Color(0.15,0.19,0.23);env.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR;env.environment.ambient_light_color=Color(0.7,0.8,0.9);env.environment.ambient_light_energy=0.7;add_child(env)
 var ground:=MeshInstance3D.new();var box:=BoxMesh.new();box.size=Vector3(80,0.15,80);ground.mesh=box;ground.position.y=-0.1;add_child(ground)
 for color in [Color.GREEN,Color.ORANGE,Color.YELLOW,Color.CYAN,Color.SKY_BLUE,Color.DEEP_SKY_BLUE,Color.BLUE]:
  var mark:=MeshInstance3D.new();var sphere:=SphereMesh.new();sphere.radius=0.045;sphere.height=0.09
  var mat:=StandardMaterial3D.new();mat.albedo_color=color;mat.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
  sphere.material=mat;mark.mesh=sphere;add_child(mark);marks.append(mark)
 line=MeshInstance3D.new();line.mesh=ImmediateMesh.new();add_child(line)
 label=Label3D.new();add_child(label)
 for arg in args:
  if arg.begins_with("--record="):
   visual_recorder=preload("res://visual_recorder.gd").new()
   visual_recorder.attach(self,actors,arg.substr(9))

func game_input(dt:float)->Dictionary:
 var axis:=Input.get_vector("ui_left","ui_right","ui_up","ui_down")
 if not once and not manual and (axis.length()>0.01 or Input.is_action_just_pressed("ui_accept")):
  var current:=P.trajectory(elapsed,0)
  manual_position=current.p;manual_velocity=current.v;manual_yaw=current.yaw;manual=true
 if not manual:return P.trajectory(elapsed,0)
 var intent:=Vector3(axis.x,0,axis.y)*1.4
 if intent.length()>0.01:manual_velocity=intent
 else:manual_velocity=manual_velocity.move_toward(Vector3.ZERO,4*dt)
 manual_position+=manual_velocity*dt
 if Input.is_action_just_pressed("ui_accept"):manual_yaw+=PI/2
 return {"p":manual_position,"v":manual_velocity,"intent":intent,"yaw":manual_yaw,"face":Quaternion(Vector3.UP,manual_yaw)*Vector3.FORWARD}
func _process(dt:float)->void:
 if actors.size()!=2:return
 elapsed+=dt
 var game:=game_input(dt)
 for i in 2:
  var r:=actors[i];r.actor.position=game.p+Vector3(-1.6+3.2*i,0,0);r.actor.rotation.y=game.yaw
  var result:=M.driver(r,states[i],lib,metas,game,dt,63,elapsed,i==1)
  if i==1:
   if result.get("status","")=="switch":print("MATCH selected ",result.clip," cost=",states[1].last_cost)
   selected=result.get("clip","")
 camera.position=game.p+(Vector3(0,2,5.3) if "--close" in OS.get_cmdline_user_args() else Vector3(0,4,13.4))
 camera.look_at(game.p+Vector3(0,0.9,0))
 label.position=game.p+Vector3(0,2.5,0)
 label.text="Left: path fallback   Right: matching %s"%selected
 var m:SkeletonModifier3D=actors[1].mod
 var mask:int=m.call("get_locked_mask")
 for i in 2:
  marks[i].visible=bool(mask&(1<<i))
  marks[i].global_position=m.call("get_lock_target",i)
 marks[2].visible=m.call("get_path_step_foot")>=0
 marks[2].global_position=m.call("get_path_step_target")
 marks[3].visible=m.call("get_path_mode")==3
 marks[3].global_position=m.call("get_predicted_stop")+Vector3.UP*0.06
 var origin:Vector3=actors[1].actor.position+Vector3.UP*0.06
 for i in 3:marks[4+i].global_position=origin+game.intent*(0.2+0.2*i)
 var geometry:ImmediateMesh=line.mesh;geometry.clear_surfaces();geometry.surface_begin(Mesh.PRIMITIVE_LINES);geometry.surface_add_vertex(origin);geometry.surface_add_vertex(marks[6].global_position);geometry.surface_end()
 frames+=1
 if not shots.is_empty() and not pending and elapsed>=0.5+shot_index*0.5 and shot_index<8:pending=true;capture.call_deferred()
 if once and elapsed>4.35:
  print("MOTION DEMO COMPLETE frames=",frames," queries=",states[1].queries," accepted=",states[1].accepted," fallback=",states[1].fallbacks," statuses=",states[1].statuses)
  for r in actors:r.mesh.mesh=null
  get_tree().quit()
func capture()->void:
 await RenderingServer.frame_post_draw
 var img:=get_viewport().get_texture().get_image()
 if img!=null and not img.is_empty():img.save_png(shots.path_join("match_%02d.png"%shot_index))
 shot_index+=1;pending=false

