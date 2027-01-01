extends Node3D
# Explicit view companion; native manager returns ten fixed-capacity instance buffers.
var manager:Node3D
var batches:Array[MultiMeshInstance3D]=[]
var audio_players:Array[AudioStreamPlayer3D]=[]
var sounds:Array[AudioStreamWAV]=[]
var audio_cursor:=0
@export var detail_fade_start:float=16.0
@export var detail_fade_end:float=34.0
var enabled_audio:bool=true
var last_frame:Array=[]
var elapsed:=0.0
func tri(st:SurfaceTool,a:Vector2,b:Vector2,c:Vector2,col:Color,z:float=0)->void:
 for p in [a,b,c]:st.set_color(col);st.set_normal(Vector3.BACK);st.add_vertex(Vector3(p.x,p.y,z))
func line(st:SurfaceTool,a:Vector2,b:Vector2,width:float,col:Color,z:float=0)->void:
 var n:Vector2=(b-a).orthogonal().normalized()*width
 tri(st,a+n,b+n,b-n,col,z);tri(st,a+n,b-n,a-n,col,z)
func disc(st:SurfaceTool,radius:float,color:Color,seed_value:int,z:float=0)->void:
 var rng:=RandomNumberGenerator.new();rng.seed=seed_value
 var points:Array[Vector2]=[]
 for i in 14:points.append(Vector2.from_angle(TAU*i/14)*radius*(.65+.35*rng.randf()))
 for i in points.size():tri(st,Vector2.ZERO,points[i],points[(i+1)%points.size()],color,z)
func mark_mesh(k:int)->ArrayMesh:
 var st:=SurfaceTool.new();st.begin(Mesh.PRIMITIVE_TRIANGLES)
 match k:
  0:
   disc(st,.65,Color(.18,.17,.16),17)
   line(st,Vector2(-1,.1),Vector2(.95,-.18),.06,Color(.11,.10,.10),.0003)
   line(st,Vector2(-.4,.03),Vector2(-.83,-.66),.034,Color(.11,.10,.10),.0003)
   line(st,Vector2(.39,-.08),Vector2(.72,.68),.035,Color(.11,.10,.10),.0003)
   line(st,Vector2(-.8,.19),Vector2(.73,-.02),.03,Color(.7,.68,.63),.0005)
  1:
   for i in 4:
    var y:float=(i-1.5)*.24
    line(st,Vector2(-1+.13*i,y),Vector2(.93-.14*i,y+.08),.06,Color(.20,.108,.04),.0002)
    line(st,Vector2(-.96+.13*i,y+.08),Vector2(.82-.15*i,y+.15),.04,Color(.9,.60,.30),.0005)
  2:disc(st,1.0,Color(.20,.135,.075),41)
  3:
   disc(st,.66,Color(.29,.33,.36),81)
   for i in 9:
    var a:float=PI*.1+PI*.8*i/9
    var b:float=PI*.1+PI*.8*(i+1)/9
    line(st,Vector2.from_angle(a)*.74,Vector2.from_angle(b)*.74,.075,Color(.78,.82,.86),.0005)
   line(st,Vector2(-.95,.09),Vector2(.95,-.09),.033,Color(.15,.19,.22),.0008)
  _: # stylized red cloth paint-like scuff; no graphic injury
   disc(st,.64,Color(.48,.085,.12),66)
   line(st,Vector2(-.9,.14),Vector2(.85,-.1),.08,Color(.36,.045,.075),.0004)
 return st.commit()
func make_material(k:int,mark:bool)->StandardMaterial3D:
 var m:=StandardMaterial3D.new();m.vertex_color_use_as_albedo=true;m.cull_mode=BaseMaterial3D.CULL_DISABLED;m.roughness=.9
 if k==3 and not mark:m.emission_enabled=true;m.emission=Color(1,.56,.15);m.emission_energy_multiplier=2.2
 return m
func setup(node:Node3D,audio_enabled:bool=true)->void:
 manager=node;enabled_audio=audio_enabled
 for k in 10:
  var m:Mesh
  if k>=5:m=mark_mesh(k-5)
  elif k==2:
   var s:=SphereMesh.new();s.radius=.5;s.height=1;s.radial_segments=6;s.rings=2;m=s
  elif k in [0,1]:
   var s:=PrismMesh.new();s.size=Vector3.ONE;m=s
  else:
   var box:=BoxMesh.new();box.size=Vector3.ONE;m=box
  m.surface_set_material(0,make_material(k%5,k>=5))
  var mm:=MultiMesh.new();mm.transform_format=MultiMesh.TRANSFORM_3D;mm.use_colors=true;mm.mesh=m;mm.instance_count=1024 if k<5 else 256;mm.visible_instance_count=0
  var inst:=MultiMeshInstance3D.new();inst.multimesh=mm;add_child(inst);inst.top_level=true;inst.global_transform=Transform3D.IDENTITY;batches.append(inst)
 if enabled_audio:
  for k in 5:sounds.append(make_sound(k))
  for i in 6:
   var player:=AudioStreamPlayer3D.new();player.max_distance=18;add_child(player);audio_players.append(player)
func make_sound(kind:int)->AudioStreamWAV:
 # Original short aperiodic impact SFX, no music or sampled recording.
 var rng:=RandomNumberGenerator.new();rng.seed=731+kind
 var rate:=22050;var length:=int(rate*(.38 if kind==3 else .14))
 var bytes:=PackedByteArray();bytes.resize(length*2)
 for i in length:
  var t:=float(i)/rate
  var value:float=(rng.randf()*2-1)*exp(-t*(40 if kind!=3 else 95))*.34
  if kind==3:value+=.21*sin(TAU*845*t)*exp(-t*11)+.13*sin(TAU*1321*t)*exp(-t*18)+.07*sin(TAU*1937*t)*exp(-t*29)
  elif kind==1:value+=.2*sin(TAU*185*t)*exp(-t*50)
  bytes.encode_s16(i*2,roundi(clampf(value,-1,1)*32767))
 var snd:=AudioStreamWAV.new();snd.format=AudioStreamWAV.FORMAT_16_BITS;snd.mix_rate=rate;snd.data=bytes;return snd
func impact(target:Node3D,pos:Vector3,normal:Vector3,direction:Vector3,effect:float=1.0,kind:int=-1)->Dictionary:
 var camera:=get_viewport().get_camera_3d()
 var detail:float=1.0
 if camera!=null and detail_fade_end>detail_fade_start:detail=1.0-smoothstep(detail_fade_start,detail_fade_end,camera.global_position.distance_to(pos))
 var r:Dictionary=manager.call("emit_impact",target,pos,normal,direction,effect,kind,detail)
 if enabled_audio and r.get("ok",false) and r.get("particles",0)>0:
  var p:AudioStreamPlayer3D=audio_players[audio_cursor%audio_players.size()];audio_cursor+=1;p.global_position=pos;p.stream=sounds[r.kind];p.volume_db=linear_to_db(maxf(.05,effect*.35));p.play()
 return r
func tick(delta:float)->bool:
 if manager==null:return false
 var ok:bool=manager.call("advance",delta)
 elapsed+=delta
 if elapsed>=1.0/30:
  elapsed=fmod(elapsed,1.0/30)
  last_frame=manager.call("get_render_frame")
  for k in 10:
   batches[k].multimesh.buffer=last_frame[k].buffer
   batches[k].multimesh.visible_instance_count=last_frame[k].count
 return ok
