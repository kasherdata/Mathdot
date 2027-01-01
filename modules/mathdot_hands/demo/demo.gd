extends Node3D
const F=preload("res://fixture.gd")
var r:Dictionary
var time:float=0
var frame:int=0
var record_dir:String=""
var stream:FileAccess
var once:bool=false
var close_view:bool=false
var camera:Camera3D
var captured:int=0
var raw_poses:Array=[]
func encode_v(v:Vector3)->Array:return [v.x,v.y,v.z]
func encode_t(t:Transform3D)->Array:return [encode_v(t.basis.x),encode_v(t.basis.y),encode_v(t.basis.z),encode_v(t.origin)]
func _ready()->void:
 var args:=OS.get_cmdline_user_args()
 var reference:bool="--reference" in args
 once="--once" in args;close_view="--close" in args
 var shape:int=0
 for arg in args:
  if arg.begins_with("--record="):record_dir=arg.trim_prefix("--record=")
  if arg.begins_with("--shape="):shape=clampi(int(arg.trim_prefix("--shape=")),0,9)
 r=F.add_rig(self,reference,F.fixtures()[shape])
 if r.is_empty():printerr("Native module missing.");get_tree().quit(2);return
 camera=Camera3D.new();add_child(camera);camera.current=true;camera.fov=40
 var focus:=Vector3(.045,1.24,.39) if close_view else Vector3(0,.9,0)
 camera.position=focus+(Vector3(.3,.22,.6) if close_view else Vector3(8,9,7).normalized()*14)
 camera.look_at(focus)
 var sun:=DirectionalLight3D.new();add_child(sun);sun.rotation_degrees=Vector3(-45,35,0);sun.light_energy=1.2
 var ground:=MeshInstance3D.new();var m:=BoxMesh.new();m.size=Vector3(20,.05,20);ground.mesh=m;ground.position.y=-.02;add_child(ground)
 if not record_dir.is_empty():
  DirAccess.make_dir_recursive_absolute(record_dir)
  var geo:Array=[]
  for part in r.parts:
   var v:Array=[]
   for p in part.mesh.get_faces():v.append(encode_v(part.transform*p))
   geo.append({"bone":part.bone,"group":part.group,"vertices":v})
  var obj:Array=[]
  for p in r.shape.get_faces():obj.append(encode_v(p))
  var jf:=FileAccess.open(record_dir.path_join("geometry.json"),FileAccess.WRITE)
  jf.store_string(JSON.stringify({"parts":geo,"object":obj,"shape":F.fixtures()[shape].name}));jf.close()
  stream=FileAccess.open(record_dir.path_join("poses.jsonl"),FileAccess.WRITE)
 r.mod.modification_processed.connect(capture)
func capture()->void:
 captured+=1
 if stream==null:return
 var output:=F.capture(r);var poses:Array=[]
 for p in output.poses:poses.append(encode_t(p))
 var targets:Array=[]
 for obj in r.objects:targets.append(encode_t(obj.transform))
 var raw:Array=[]
 for p in raw_poses:raw.append(encode_t(p))
 stream.store_line(JSON.stringify({"raw_poses":raw,"frame":frame,"time":time,"poses":poses,"targets":targets,"bad":output.bad}))
func _process(delta:float)->void:
 if r.is_empty():return
 frame+=1;time+=delta
 raw_poses=F.move(r,time)
 if once and frame>=120:
  if stream!=null:stream.close();stream=null
  print("Actual demo frames=",frame," modifier callbacks=",captured," last refusal=",r.mod.call("get_unreachable_mask"))
  get_tree().quit()
