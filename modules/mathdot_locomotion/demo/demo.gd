extends Node3D
const F = preload("res://fixture.gd")
var visual_recorder:RefCounted
var actors: Array[Dictionary] = []
var elapsed := 0.0
var mode := 0
var once := false
var shots := ""
var shot_pending := false
var shot_idx := 0
var is_reference := false
func _ready() -> void:
 var args := OS.get_cmdline_user_args()
 if "--match" in args:
  var child:=preload("res://motion_demo.gd").new()
  add_child(child)
  set_process(false)
  return
 if "--path" in args:
  var child:=preload("res://path_demo.gd").new()
  add_child(child)
  set_process(false)
  return
 if "--gait" in args:
  var child:=preload("res://gait_demo.gd").new()
  add_child(child)
  set_process(false)
  return
 once = "--once" in args
 is_reference = "--reference" in args
 for a in args:
  if a.begins_with("--shots="): shots = a.substr(8)
 var lib := F.clip_library()
 for i in 2:
  var r := F.add_rig(self,is_reference,i==1,lib)
  if r.is_empty():
   push_error("Native locomotion module unavailable. Stock-only --reference explicit.")
   get_tree().quit(2)
   return
  actors.append(r)
  r.actor.position.x = -1.7+i*3.4
  if i == 0: r.mod.active=false
 var cam := Camera3D.new()
 add_child(cam)
 cam.position = Vector3(0,4,13.4) if not "--close" in args else Vector3(0,2.0,5.3)
 cam.fov = 40
 cam.look_at(Vector3(0,0.9,0))
 cam.current = true
 var sun := DirectionalLight3D.new()
 add_child(sun)
 sun.rotation_degrees = Vector3(-40,-38,0)
 sun.light_energy=1.6
 var ground := MeshInstance3D.new()
 var box:=BoxMesh.new()
 box.size=Vector3(14,0.15,20)
 ground.mesh=box
 add_child(ground)
 ground.position.y=-0.1
 for i in 2:
  var label:=Label3D.new()
  label.text="Ordinary hard switch" if i==0 else "Inertial pose transition"
  add_child(label)
  label.position=Vector3(-1.7+i*3.4,2.5,0)
 var env:=WorldEnvironment.new()
 env.environment=Environment.new()
 env.environment.background_mode=Environment.BG_COLOR
 env.environment.background_color=Color(0.16,0.2,0.26)
 env.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
 env.environment.ambient_light_color=Color(0.7,0.75,0.85)
 env.environment.ambient_light_energy=0.7
 add_child(env)
 for arg in args:
  if arg.begins_with("--record="):
   visual_recorder=preload("res://visual_recorder.gd").new()
   visual_recorder.attach(self,actors,arg.substr(9))

func _process(dt:float) -> void:
 if actors.size()!=2:return
 elapsed+=dt
 var new_mode:=int(elapsed*2.0)%F.CLIPS.size()
 if not once:
  if Input.is_action_pressed("ui_up"):new_mode=2
  elif Input.is_action_pressed("ui_down"):new_mode=4
  elif Input.is_action_pressed("ui_left"):new_mode=1
  elif Input.is_action_pressed("ui_right"):new_mode=5
 if new_mode!=mode:
  var accepted:bool=actors[1].mod.call("begin_transition",0.28)
  print("SWITCH ",F.CLIPS[new_mode]," accepted ",accepted)
  for r in actors:F.start(r,F.CLIPS[new_mode],0.21)
  mode=new_mode
 for i in actors.size():
  var r:=actors[i]
  # Movement authoritative and independent of visual correction.
  r.actor.position.z=0.5*sin(elapsed*1.2)
  F.advance(r,dt)
 if not shots.is_empty() and not shot_pending and elapsed>=0.55+shot_idx*0.5 and shot_idx<6:
  shot_pending=true
  capture.call_deferred()
 if once and elapsed>3.2:
  print("DEMO COMPLETE")
  for r in actors:r.mesh.mesh=null
  get_tree().quit()
func capture() -> void:
 await RenderingServer.frame_post_draw
 var img:=get_viewport().get_texture().get_image()
 if img!=null and not img.is_empty():img.save_png(shots.path_join("transition_%02d.png"%shot_idx))
 shot_idx+=1
 shot_pending=false

