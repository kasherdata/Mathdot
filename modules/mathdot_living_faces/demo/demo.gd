extends Node3D
const REF=preload("res://face_reference.gd")
const GEO=preload("res://face_geometry.gd")
const BAKE=preload("res://bake_voice.gd")
var drivers=[]
var meshes=[]
var data={}
var time=0.0
var frame=0
var player:AudioStreamPlayer
var record:FileAccess
var reference=false
var actual_cues:Array=SPEECH
var period=2.7
const SPEECH=[[0.0,.08,1,.6],[.08,.19,8,.6],[.19,.32,12,.6],[.32,.39,7,.2],[.39,.52,1,.8],[.52,.64,9,.4],[.64,.76,12,.6],[.76,.85,5,.2],[.85,.99,1,.7],[.99,1.13,10,.75],[1.13,1.24,12,.5],[1.24,1.38,1,.7],[1.38,1.48,8,.6],[1.48,1.65,14,.6],[1.65,1.78,1,.8],[1.78,1.96,10,.8],[1.96,2.07,1,.5],[2.07,2.7,0,0.0]]
func _ready():
 reference="--reference" in OS.get_cmdline_user_args()
 data=GEO.arrays()
 if FileAccess.file_exists("res://synthetic_cues.json"):
  var value=JSON.parse_string(FileAccess.get_file_as_string("res://synthetic_cues.json"))
  if value is Dictionary and value.has("cues"):
   actual_cues=value.cues;period=actual_cues.back()[1]+.6
   for row in actual_cues:row[2]=int(row[2])
 if "--automatic" in OS.get_cmdline_user_args():
  var converted=BAKE.import_rhubarb(JSON.parse_string(FileAccess.get_file_as_string("res://rhubarb_fixture.json")))
  if converted.ok:actual_cues=converted.cues;period=actual_cues.back()[1]+.6
 var shared=GEO.mesh(data)
 for i in 2:
  var sk=Skeleton3D.new();sk.position=Vector3((i-.5)*.34,1.62,0);add_child(sk)
  sk.add_bone("head")
  var m=MeshInstance3D.new();m.mesh=shared;sk.add_child(m);m.name="Face"
  var driver=REF.new() if reference else ClassDB.instantiate("MathdotLivingFace3D")
  if driver==null:push_error("Native module absent. Use --reference explicitly for oracle.");get_tree().quit(1);return
  sk.add_child(driver);driver.set_seed(100+i)
  driver.bind_meshes([NodePath("../Face")],{})
  driver.set_cues(actual_cues if i==0 else [])
  drivers.append(driver);meshes.append(m)
  sk.modifier_callback_mode_process=Skeleton3D.MODIFIER_CALLBACK_MODE_PROCESS_MANUAL
 var cam=Camera3D.new();cam.fov=40
 cam.position=Vector3(0,1.62, .72 if "--close" in OS.get_cmdline_user_args() else 14.0)
 add_child(cam);cam.look_at(Vector3(0,1.62,0))
 if "--audio" in OS.get_cmdline_user_args() and ResourceLoader.exists("res://synthetic_voice.wav"):
  player=AudioStreamPlayer.new();player.stream=load("res://synthetic_voice.wav");add_child(player);player.play()
 for arg in OS.get_cmdline_user_args():
  if arg.begins_with("--record="):record=FileAccess.open(arg.substr(9),FileAccess.WRITE)
 if record:
  record.store_line(JSON.stringify({"indices":Array(data.indices),"colors":Array(data.colors).map(func(c):return [c.r,c.g,c.b])}))
func _process(dt):
 if drivers.size()!=2:return
 var d=1.0/60 if "--once" in OS.get_cmdline_user_args() else minf(.1,dt)
 time+=d;frame+=1
 if player and not player.playing and fmod(time,period)<d:player.play()
 drivers[0].set_speech_time(fmod(time,period));drivers[0].set_emotion(int(time/3)%8,.7)
 drivers[0].set_gaze_angles(.18*sin(time*.8),.08*sin(time*1.2))
 drivers[1].set_speech_time(time);drivers[1].set_emotion(3,.35)
 drivers[1].set_gaze_angles(.4*sin(time*.31),.06*sin(time*.71))
 for node in drivers:node.get_parent().advance(d)
 for i in 2:
  var angles=drivers[i].get_head_angles()
  meshes[i].rotation=Vector3(angles.y,angles.x,0)
  meshes[i].position.y=drivers[i].get_breath()*.0015
 if record and frame%3==0:
  var rows=[]
  for i in 2:
   var w=PackedFloat32Array()
   for k in 52:w.append(meshes[i].get_blend_shape_value(k))
   var vv=GEO.evaluated(data,w)
   for j in vv.size():vv[j]=meshes[i].transform*vv[j]
   rows.append({"vertices":Array(vv).map(func(v):return [v.x,v.y,v.z]),"coefficients":Array(w),"head":[drivers[i].get_head_angles().x,drivers[i].get_head_angles().y],"breath":drivers[i].get_breath()})
  record.store_line(JSON.stringify({"t":time,"faces":rows}))
 if "--once" in OS.get_cmdline_user_args() and time>=30:
  print("Living faces demo 30 seconds complete.");get_tree().quit()
