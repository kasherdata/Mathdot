extends SkeletonModifier3D
const NAMES = ["browDownLeft","browDownRight","browInnerUp","browOuterUpLeft","browOuterUpRight","cheekPuff","cheekSquintLeft","cheekSquintRight","eyeBlinkLeft","eyeBlinkRight","eyeLookDownLeft","eyeLookDownRight","eyeLookInLeft","eyeLookInRight","eyeLookOutLeft","eyeLookOutRight","eyeLookUpLeft","eyeLookUpRight","eyeSquintLeft","eyeSquintRight","eyeWideLeft","eyeWideRight","jawForward","jawLeft","jawOpen","jawRight","mouthClose","mouthDimpleLeft","mouthDimpleRight","mouthFrownLeft","mouthFrownRight","mouthFunnel","mouthLeft","mouthLowerDownLeft","mouthLowerDownRight","mouthPressLeft","mouthPressRight","mouthPucker","mouthRight","mouthRollLower","mouthRollUpper","mouthShrugLower","mouthShrugUpper","mouthSmileLeft","mouthSmileRight","mouthStretchLeft","mouthStretchRight","mouthUpperUpLeft","mouthUpperUpRight","noseSneerLeft","noseSneerRight","tongueOut"]
var meshes: Array[MeshInstance3D]=[]
var mappings: Array=[]
var cues: Array=[]
var speech_time=0.0
var clock=0.0
var mode=0
var energy=0.0
var texture=0.0
var emo=0
var strength=0.0
var gaze=Vector2.ZERO
var eye=Vector2.ZERO
var head=Vector2.ZERO
var saccade=Vector2.ZERO
var next_shift=0.3
var next_blink=2.2
var blink_start=-10.0
var rng=RandomNumberGenerator.new()
var out=PackedFloat32Array()
var affect=PackedFloat32Array()
var simple=false
var forward_positive=false
var last_error=""
var bones: Array[int]=[]
func _ready():
 out.resize(52); affect.resize(52); set_seed(1)
func set_seed(s:int):
 rng.seed=s; clock=0; next_shift=.25+rng.randf(); next_blink=1.1+rng.randf()*2.6; blink_start=-10
func bind_meshes(paths:Array, mapping:Dictionary={}) -> bool:
 meshes.clear(); mappings.clear()
 for path in paths:
  var m=get_node_or_null(path) as MeshInstance3D
  if m==null: return false
  meshes.append(m)
  var ids=[]
  for key in NAMES: ids.append(m.find_blend_shape_by_name(mapping.get(key,key)))
  mappings.append(ids)
 return true
func configure_bones(ns:PackedStringArray, _axis:Vector3=Vector3.RIGHT)->bool:
 if ns.size()!=4: return false
 bones.clear()
 for n in ns: bones.append(-1 if n.is_empty() else get_skeleton().find_bone(n))
 return true
func set_cues(rows:Array)->bool:
 var t=0.0
 for row in rows:
  if row.size()!=4 or row[0]<t or row[1]<=row[0] or row[2]<0 or row[2]>=15 or row[3]<0 or row[3]>1: return false
  t=row[1]
 cues=rows.duplicate(true); mode=1; return true
func set_speech_time(t:float)->bool:
 speech_time=t; mode=1; return true
func set_audio_features(e:float,t:float)->bool:
 energy=e;texture=t;mode=2;return true
func set_emotion(id:int,s:float)->bool:
 emo=id; strength=s;return true
func set_gaze_angles(y:float,p:float)->bool:
 gaze=Vector2(clampf(y,-.7,.7),clampf(p,-.45,.45));return true
func get_coefficients()->PackedFloat32Array: return out
func get_breath()->float: return sin(clock*1.54+.15*sin(clock*.37))
func get_head_angles()->Vector2:return head
func get_last_error()->String:return last_error
func viseme(id:int)->PackedFloat32Array:
 var v=PackedFloat32Array();v.resize(52)
 match id:
  1: v[26]=1;v[35]=.75;v[36]=.75
  2: v[24]=.16;v[39]=.85;v[47]=.25;v[48]=.25
  3: v[24]=.23;v[51]=.35
  4: v[24]=.25;v[45]=.16;v[46]=.16
  5: v[24]=.39
  6: v[24]=.22;v[31]=.48;v[37]=.4
  7: v[24]=.12;v[45]=.3;v[46]=.3
  8: v[24]=.26
  9: v[24]=.27;v[37]=.24
  10:v[24]=.83;v[33]=.32;v[34]=.32
  11:v[24]=.48;v[45]=.45;v[46]=.45
  12:v[24]=.28;v[45]=.56;v[46]=.56
  13:v[24]=.5;v[31]=.7;v[37]=.35
  14:v[24]=.19;v[37]=.9;v[31]=.43
 return v
func emotional(id:int)->PackedFloat32Array:
 var v=PackedFloat32Array();v.resize(52)
 match id:
  1:v[0]=.75;v[1]=.75;v[18]=.35;v[19]=.35;v[35]=.35;v[36]=.35
  2:v[2]=.9;v[3]=.65;v[4]=.65;v[20]=.8;v[21]=.8;v[45]=.35;v[46]=.35
  3:v[43]=.75;v[44]=.75;v[6]=.65;v[7]=.65
  4:v[2]=.8;v[29]=.7;v[30]=.7;v[18]=.25;v[19]=.25
  5:v[49]=.8;v[50]=.8;v[47]=.45;v[48]=.45;v[0]=.4;v[1]=.4
  6:v[27]=.7;v[43]=.55;v[3]=.25
  7:v[0]=.5;v[1]=.5;v[18]=.5;v[19]=.5;v[35]=.35;v[36]=.35
 return v
func _process_modification_with_delta(dt:float):
 if dt<=0:return
 clock+=dt
 if clock>=next_blink:blink_start=next_blink;next_blink=clock+1.5+rng.randf()*4.8
 if clock>=next_shift:saccade=Vector2(rng.randf()-.5,rng.randf()-.5)*Vector2(.036,.027);next_shift=clock+.23+rng.randf()*1.25
 var b=clock-blink_start
 var blink=0.0
 if b>=0 and b<.18:blink=smoothstep(0,.055,b) if b<.055 else 1-smoothstep(.055,.18,b)
 eye=eye.lerp(gaze+saccade,1-exp(-dt/.042))
 head=head.lerp(gaze*Vector2(.66,.56),1-exp(-dt/.23))
 var w=PackedFloat32Array();w.resize(15);w[0]=1
 var closure=0.0
 if mode==1:
  for i in cues.size():
   var c=cues[i]
   if speech_time>=c[0] and speech_time<c[1]:
    var window=minf(.065,(c[1]-c[0])*.45)
    var a=0.0;var z=0.0
    if i>0 and c[0]-cues[i-1][1]<.005:a=(1-smoothstep(0,window,speech_time-c[0]))*.5
    if i+1<cues.size() and cues[i+1][0]-c[1]<.005:z=(1-smoothstep(0,window,c[1]-speech_time))*.5
    w.fill(0);w[c[2]]=1-a-z
    if a>0:w[cues[i-1][2]]+=a
    if z>0:w[cues[i+1][2]]+=z
    if c[2]==1:
     var edge=minf(.018,(c[1]-c[0])*.25)
     closure=minf(smoothstep(0,edge,speech_time-c[0]),smoothstep(0,edge,c[1]-speech_time))
    break
 elif mode==2:
  w[0]=1-energy;w[10]=energy*(1-texture)*.65;w[13]=energy*(1-texture)*.35;w[7]=energy*texture*.7;w[12]=energy*texture*.3
 out.fill(0)
 for j in 15:
  if w[j]==0:continue
  var v=viseme(j)
  for k in 52:out[k]+=w[j]*v[k]
 var em=emotional(emo)
 for k in 52:
  affect[k]=lerpf(affect[k],em[k]*strength,1-exp(-dt/.14))
  var a=affect[k]
  if k>=22 and k<=48:a*=1-.72*(1-w[0])
  out[k]=clampf(out[k]+a,0,1)
 for k in [24,31,37,43,44,45,46,33,34,47,48,29,30,51]:out[k]*=1-closure
 out[26]=maxf(out[26],closure);out[35]=maxf(out[35],closure*.75);out[36]=maxf(out[36],closure*.75)
 out[8]=blink;out[9]=blink
 var ev=eye-head
 out[14]=clampf(-ev.x/.55,0,1);out[13]=out[14];out[12]=clampf(ev.x/.55,0,1);out[15]=out[12]
 out[16]=clampf(ev.y/.45,0,1);out[17]=out[16];out[10]=clampf(-ev.y/.45,0,1);out[11]=out[10]
 for i in meshes.size():
  for k in 52:
   if mappings[i][k]>=0:meshes[i].set_blend_shape_value(mappings[i][k],out[k] if not simple or k in [8,9,24,26] else 0)
 if bones.size()==4:
  var sk=get_skeleton()
  if bones[0]>=0:sk.set_bone_pose_rotation(bones[0],sk.get_bone_pose_rotation(bones[0])*Quaternion(Vector3.RIGHT,(-1 if forward_positive else 1)*.32*out[24]))
