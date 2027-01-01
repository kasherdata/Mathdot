extends Node3D
const Ref=preload("res://reference.gd")
const View=preload("res://impact_view.gd")
var manager:Node3D
var view:Node3D
var props:Array[Node3D]=[]
var scene_meshes:Array[MeshInstance3D]=[]
var once:=false
var record_dir:String=""
var stream:FileAccess
var frame:=0
var time:=0.0
var shot:=false
var next_contact:=.18
var contact_count:=0
func add_mesh(parent:Node3D,mesh:Mesh,color:Color,pos:Vector3,rot:Vector3=Vector3.ZERO)->MeshInstance3D:
 var inst:=MeshInstance3D.new();parent.add_child(inst);inst.mesh=mesh;inst.position=pos;inst.rotation=rot
 var mat:=StandardMaterial3D.new();mat.albedo_color=color;mat.roughness=.78;inst.material_override=mat;scene_meshes.append(inst);return inst
func box(parent:Node3D,size:Vector3,color:Color,pos:Vector3)->MeshInstance3D:
 var m:=BoxMesh.new();m.size=size;return add_mesh(parent,m,color,pos)
func cyl(parent:Node3D,radius:float,height:float,color:Color,pos:Vector3,rot:Vector3=Vector3.ZERO,radial:int=20)->MeshInstance3D:
 var m:=CylinderMesh.new();m.top_radius=radius;m.bottom_radius=radius;m.height=height;m.radial_segments=radial;return add_mesh(parent,m,color,pos,rot)
func setup_props()->void:
 for k in 5:
  var node:=Node3D.new();add_child(node);node.position=Vector3((k-2)*1.75,0,0);node.set_meta("mathdot_impact_material",k);props.append(node)
  match k:
   0:
    for i in 3:
     var block:=BoxMesh.new();block.size=Vector3(.91,.37,.56)
     var sub:=add_mesh(node,block,Color(.49+.035*i,.47+.025*i,.43+.015*i),Vector3(0,.22+i*.39,0));sub.rotation.y=.025*(i-1)
    box(node,Vector3(1.13,.14,.69),Color(.37,.35,.32),Vector3(0,.07,0))
   1:
    box(node,Vector3(.9,1.08,.52),Color(.48,.27,.12),Vector3(0,.55,0))
    for i in 4:box(node,Vector3(.195,.95,.025),Color(.58+.025*i,.35+.012*i,.17),Vector3(-.315+.21*i,.57,.272))
    for y in [.16,.95]:box(node,Vector3(.98,.12,.08),Color(.34,.19,.09),Vector3(0,y,.30))
   2:
    box(node,Vector3(.97,.11,.63),Color(.38,.24,.12),Vector3(0,.065,0))
    for i in range(6):
     var m:=SphereMesh.new();m.radius=.13;m.height=.19;m.radial_segments=8;m.rings=4
     add_mesh(node,m,Color(.42+.025*(i%3),.28,.15),Vector3((i%3-1)*.27,.14,(i/3-1)*.14))
   3:
    box(node,Vector3(.5,.17,.5),Color(.30,.25,.20),Vector3(0,.1,0))
    cyl(node,.44,.085,Color(.50,.56,.60),Vector3(0,.66,.23),Vector3(PI/2,0,0),24)
    cyl(node,.38,.11,Color(.40,.46,.50),Vector3(0,.66,.244),Vector3(PI/2,0,0),24)
    cyl(node,.065,.12,Color(.74,.72,.62),Vector3(0,.66,.27),Vector3(PI/2,0,0),16)
   4:
    # Fully clothed, simple faceless mannequin with non-graphic paint-like scuff.
    box(node,Vector3(.43,.55,.26),Color(.22,.38,.50),Vector3(0,.99,0))
    box(node,Vector3(.35,.15,.23),Color(.10,.16,.25),Vector3(0,.68,0))
    for side in [-1,1]:
     cyl(node,.09,.51,Color(.24,.29,.38),Vector3(.11*side,.38,0))
     box(node,Vector3(.2,.12,.28),Color(.10,.13,.18),Vector3(.11*side,.08,.035))
     var arm:=cyl(node,.075,.46,Color(.24,.38,.49),Vector3(.30*side,.97,0),Vector3(0,0,-.17*side));arm.rotation.z=-.17*side
    var head:=SphereMesh.new();head.radius=.12;head.height=.26;head.radial_segments=12;head.rings=6
    add_mesh(node,head,Color(.65,.47,.32),Vector3(0,1.42,0))
    box(node,Vector3(.34,.075,.04),Color(.71,.64,.43),Vector3(0,1.19,.135))
 var floor:=Node3D.new();add_child(floor);box(floor,Vector3(14,.10,5),Color(.28,.28,.25),Vector3(0,-.05,0))
func encode_v(v:Vector3)->Array:return [v.x,v.y,v.z]
func encode_t(t:Transform3D)->Array:return [encode_v(t.basis.x),encode_v(t.basis.y),encode_v(t.basis.z),encode_v(t.origin)]
func geometry_data(mesh:Mesh)->Array:
 var out:Array=[]
 for s in mesh.get_surface_count():
  var a:=mesh.surface_get_arrays(s);var vertices:PackedVector3Array=a[Mesh.ARRAY_VERTEX];var indices:PackedInt32Array=a[Mesh.ARRAY_INDEX] if a[Mesh.ARRAY_INDEX]!=null else PackedInt32Array();var colors:PackedColorArray=a[Mesh.ARRAY_COLOR] if a[Mesh.ARRAY_COLOR]!=null else PackedColorArray();var n:=indices.size() if not indices.is_empty() else vertices.size()
  for i in range(0,n,3):
   var ids:Array=[indices[i],indices[i+1],indices[i+2]] if not indices.is_empty() else [i,i+1,i+2]
   var p:Array=[];var cs:Array=[]
   for id in ids:
    p.append(encode_v(vertices[id]));var c:=colors[id] if colors.size()==vertices.size() else Color.WHITE;cs.append([c.r,c.g,c.b])
   out.append({"p":p,"c":cs})
 return out
func save_geometry()->void:
 var meshes:Array=[]
 for inst in scene_meshes:
  var mat:StandardMaterial3D=inst.material_override
  meshes.append({"triangles":geometry_data(inst.mesh),"color":[mat.albedo_color.r,mat.albedo_color.g,mat.albedo_color.b]})
 var effects:Array=[]
 for inst in view.batches:effects.append(geometry_data(inst.multimesh.mesh))
 DirAccess.make_dir_recursive_absolute(record_dir)
 var file:=FileAccess.open(record_dir.path_join("geometry.json"),FileAccess.WRITE)
 file.store_string(JSON.stringify({"props":meshes,"effects":effects,"names":["stone","wood","dirt","metal","cloth"]}));file.close()
 stream=FileAccess.open(record_dir.path_join("frames.jsonl"),FileAccess.WRITE)
func record_frame()->void:
 if stream==null:return
 var transforms:Array=[]
 for m in scene_meshes:transforms.append(encode_t(m.global_transform))
 var groups:Array=[]
 for row in view.last_frame:
  var data:Array=[]
  for i in row.count*16:data.append(row.buffer[i])
  groups.append(data)
 stream.store_line(JSON.stringify({"f":frame,"time":time,"transforms":transforms,"groups":groups}))
func _ready()->void:
 var args:=OS.get_cmdline_user_args();once="--once" in args
 for arg in args:
  if arg.begins_with("--record="):record_dir=arg.trim_prefix("--record=")
 if "--reference" in args:manager=Ref.new()
 elif ClassDB.class_exists("MathdotImpacts3D"):manager=ClassDB.instantiate("MathdotImpacts3D") as Node3D
 else:printerr("Native Mathdot class required; --reference is stock-only verification.");get_tree().quit(2);return
 add_child(manager);view=View.new();add_child(view);view.setup(manager,not "--mute" in args)
 setup_props()
 var camera:=Camera3D.new();add_child(camera);camera.current=true;camera.fov=40
 camera.position=Vector3(0,5.6,13.1);camera.look_at(Vector3(0,.7,0))
 var sun:=DirectionalLight3D.new();add_child(sun);sun.rotation_degrees=Vector3(-38,-32,0);sun.light_energy=1.2
 var amb:=WorldEnvironment.new();var env:=Environment.new();env.background_mode=Environment.BG_COLOR;env.background_color=Color(.10,.13,.18);env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR;env.ambient_light_color=Color(.7,.75,.8);env.ambient_light_energy=.7;amb.environment=env;add_child(amb)
 if not record_dir.is_empty():save_geometry()
func _process(delta:float)->void:
 if manager==null:return
 frame+=1;time+=delta
 if not shot and time>=next_contact:
  shot=true
  for k in 5:
   var node:Node3D=props[k];var local:Vector3=Vector3(-.16,.65 if k!=2 and k!=4 else .245 if k==2 else 1.01,.285 if k==1 else .30 if k==3 else .135 if k==4 else .28)
   if k==2:local=Vector3(.02,.12,.265)
   var normal:Vector3=Vector3.UP if k==2 else Vector3.BACK
   var r:Dictionary=view.impact(node,node.global_transform*local,node.global_transform.basis*normal,Vector3(1,.16,-.2),.9)
   if r.ok:contact_count+=1
 # Move two marked objects after burst; marks remain affixed to the current rigid frame.
 if time>.45:
  props[1].rotation.y=.10*sin((time-.45)*2)
  props[4].rotation.z=.08*sin((time-.45)*2)
 view.tick(minf(delta,.1))
 if frame%2==0:record_frame()
 if once and frame>=126:
  if stream!=null:stream.close();stream=null
  print("actual demo frames=",frame," material responses=",contact_count," retained marks=",manager.call("get_mark_count")," particles=",manager.call("get_particle_count"))
  get_tree().quit(0 if contact_count==5 else 2)
