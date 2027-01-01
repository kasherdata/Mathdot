extends SceneTree
const REF=preload("res://face_reference.gd")
const GEO=preload("res://face_geometry.gd")
const BAKE=preload("res://bake_voice.gd")
var checks=0
func check(ok:bool,what:String):
 checks+=1
 if not ok:
  push_error(what);quit(1);assert(ok,what)
func _initialize():call_deferred("run")
func run():
 var reference="--reference" in OS.get_cmdline_user_args()
 var data=GEO.arrays();var mesh=GEO.mesh(data)
 var ds=[];var ms=[]
 for i in 50:
  var s=Skeleton3D.new();s.scale=Vector3(1,1.1,1.2);root.add_child(s);s.modifier_callback_mode_process=Skeleton3D.MODIFIER_CALLBACK_MODE_PROCESS_MANUAL;s.add_bone("head")
  var m=MeshInstance3D.new();m.mesh=mesh;m.name="Face";s.add_child(m);ms.append(m)
  var d=REF.new() if reference else ClassDB.instantiate("MathdotLivingFace3D")
  check(d!=null,"native absent")
  s.add_child(d);d.set_seed(i+42);d.forward_positive=(i%2==0)
  check(d.bind_meshes([NodePath("../Face")],{}),"bind")
  check(d.set_cues([[0.0,.12,10,.8],[.12,.24,1,.7],[.24,.4,12,.6]]),"cues")
  d.set_emotion(i%8,1);d.set_gaze_angles(.4,0)
  ds.append(d)
 var start=Time.get_ticks_usec()
 for k in 180:
  var t=fmod(k/60.0,.4)
  for i in ds.size():
   ds[i].set_speech_time(t);ds[i].get_parent().advance(1.0/60)
  await process_frame
  for i in ds.size():
   var a=ds[i].get_coefficients()
   check(a.size()==52,"coefficients")
   for v in a:check(is_finite(v) and v>=0 and v<=1,"finite")
   if t>=.15 and t<=.21:
    check(a[26]>.999 and a[24]<.001 and a[43]<.001,"closure over emotion")
    check(ms[i].get_blend_shape_value(26)>.999,"actual per-instance mesh closure")
 print("50 reference scene wall ms/update ",float(Time.get_ticks_usec()-start)/180000)
 check(ms[0].mesh==ms[49].mesh,"shared mesh")
 var wav=AudioStreamWAV.new();wav.format=AudioStreamWAV.FORMAT_16_BITS;wav.mix_rate=16000
 var bytes=PackedByteArray();bytes.resize(1600*2)
 for i in 1600:bytes.encode_s16(i*2,roundi(3000*sin(i*.1)))
 wav.data=bytes
 var result=BAKE.bake(wav)
 check(result.ok and result.envelope.size()==5 and result.mode=="acoustic_only","WAV bake")
 check(not BAKE.bake(wav,[[0,.2,1,.2]]).ok,"refuse out-of-range cue")
 var rh=BAKE.import_rhubarb({"mouthCues":[{"start":0.0,"end":.04,"value":"A"},{"start":.04,"end":.08,"value":"D"}]})
 check(rh.ok and rh.cues[0][2]==1 and rh.cues[1][2]==10,"Rhubarb mapping")
 check(not BAKE.import_rhubarb({"mouthCues":[{"start":0.0,"end":.04,"value":"Z"}]}).ok,"unknown Rhubarb refuse")
 var actual=BAKE.import_rhubarb(JSON.parse_string(FileAccess.get_file_as_string("res://rhubarb_fixture.json")))
 check(actual.ok and actual.cues.size()==15,"actual recognized audio cue import")
 var temp_path="res://_temporary_bake_test.json"
 if FileAccess.file_exists(temp_path):DirAccess.remove_absolute(ProjectSettings.globalize_path(temp_path))
 check(BAKE.save_bake(temp_path,result),"save")
 var loaded=JSON.parse_string(FileAccess.get_file_as_string(temp_path))
 check(loaded.envelope.size()==5 and loaded.mode=="acoustic_only","reload")
 check(not BAKE.save_bake(temp_path,result),"no overwrite")
 DirAccess.remove_absolute(ProjectSettings.globalize_path(temp_path))
 print("Living faces ",checks," checks passed.")
 quit(0)
