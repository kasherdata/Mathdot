extends Node3D
const ANIMALS=preload("res://animals.gd")
const EDGE=preload("res://perch_edges.gd")
const NAMES=["gull","pigeon","rat","cat","butterfly","fish","fly","bat"]
var batches=[]
var model_data=[]
var ledges=[]
var native:Node3D
var reader:FileAccess
var writer:FileAccess
var time=0.0
var rows_seen=0
var wall_usec=0
var path=""
var output=""
var cam:Camera3D
func habitat(k:int)->AABB:
 var x=-12.0+6*(k%4);var z=-6.0+6*(k/4 as int)
 var y=-.65 if k==5 else 0.0 if k in [1,2,3] else .08
 var top=[4.5,2.8,1.5,1.5,1.6,-.08,1.6,2.8][k]
 return AABB(Vector3(x+.2,y,z+.2),Vector3(5.6,top-y,5.6))
func geometry_box(center:Vector3,size:Vector3,col:Color)->MeshInstance3D:
 var node=MeshInstance3D.new();var mesh=BoxMesh.new();mesh.size=size
 var mat=StandardMaterial3D.new();mat.albedo_color=col;mesh.material=mat;node.mesh=mesh;node.position=center;add_child(node);return node
func edge_positions(k:int)->PackedVector3Array:
 var x=-12.0+6*(k%4);var z=-6.0+6*(k/4 as int)
 var y=.72 if k==4 else .45 if k==6 else 2.4 if k==7 else 1.0
 var e=PackedVector3Array()
 for j in 6:
  var center=Vector3(x+.675+j*.85,y+(.04 if k==7 else -.04),z+5.14)
  var node=geometry_box(center,Vector3(.45,.08,.08),Color("#84796b"))
  ledges.append([center.x,center.y,center.z,.45,.08,.08])
  var actual=EDGE.extract(node,self,k==7,.04)
  # use front edge from actual box mesh, not fabricated point.
  var found=false
  for i in range(0,actual.size(),2):
   if absf(actual[i].z-(z+5.1))<.0001 and absf(actual[i+1].z-(z+5.1))<.0001 and absf(actual[i].y-y)<.0001:
    e.append(actual[i]);e.append(actual[i+1]);found=true;break
  if not found:push_error("No actual matching edge: "+str(k))
 return e
func _ready():
 for arg in OS.get_cmdline_user_args():
  if arg.begins_with("--trace="):path=arg.substr(8)
  if arg.begins_with("--record="):output=arg.substr(9)
 if path.is_empty():
  native=ClassDB.instantiate("MathdotSmallLife3D")
  if native==null:push_error("Native engine required or use --trace=actual compiled-core trace");get_tree().quit(1);return
  add_child(native);native.seed=9876
 else:
  reader=FileAccess.open(path,FileAccess.READ)
  if reader==null:push_error("Trace unavailable");get_tree().quit(1);return
 for k in 8:
  var parts=ANIMALS.animal(k);model_data.append(parts)
  var meshes=[];for part in parts:meshes.append(ANIMALS.array_mesh(part))
  var box=habitat(k)
  var x=-12.0+6*(k%4);var z=-6.0+6*(k/4 as int)
  var floor_y=-.75 if k==5 else 0.0
  geometry_box(Vector3(x+3,floor_y-.05,z+3),Vector3(5.8,.1,5.8),Color("#336a76") if k==5 else Color("#777769") if k==0 else Color("#9a9989") if k==1 else Color("#68695b") if k==7 else Color("#878764"))
  var e=PackedVector3Array()
  if k in [0,1,4,6,7]:e=edge_positions(k)
  if native:
   var id=native.add_habitat(k,25,box,meshes[0],meshes[1],meshes[2])
   if id!=k:push_error(native.get_last_error());get_tree().quit(1);return
   native.set_attachment_pivots(id,pivot(k,1),pivot(k,2))
   if not e.is_empty() and not native.set_perch_edges(id,e):push_error(native.get_last_error());get_tree().quit(1);return
  else:
   var batch=[]
   for m in meshes:
    var mm=MultiMesh.new();mm.transform_format=MultiMesh.TRANSFORM_3D;mm.mesh=m;mm.instance_count=25;mm.custom_aabb=box.grow(2)
    var node=MultiMeshInstance3D.new();node.multimesh=mm;add_child(node);batch.append(mm)
   batches.append(batch)
 var light=DirectionalLight3D.new();light.rotation_degrees=Vector3(-50,-30,0);add_child(light)
 var env=WorldEnvironment.new();env.environment=Environment.new();env.environment.background_mode=Environment.BG_COLOR;env.environment.background_color=Color("#637585");env.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR;env.environment.ambient_light_color=Color.WHITE;env.environment.ambient_light_energy=.5;add_child(env)
 cam=Camera3D.new();cam.fov=40;add_child(cam);cam.position=Vector3(0,10,9.8);cam.look_at(Vector3.ZERO)
 if native:native.set_focus(cam.global_position)
 if not output.is_empty():
  writer=FileAccess.open(output,FileAccess.WRITE)
  if writer:writer.store_line(JSON.stringify({"models":model_data,"ledges":ledges,"names":NAMES}))
func pivot(k:int,part:int)->Vector3:
 if k==0:return Vector3(0,.42*.29,0)
 if k==1:return Vector3(0,.28*.29,0)
 if k==2:return Vector3(0,.24*.22,0)
 if k==3:return Vector3(0,.47*.35,0)
 if k==5 and part==1:return Vector3(0,0,.105)
 return Vector3.ZERO
func make_transform(row:Array,k:int,part:int)->Transform3D:
 var pos=Vector3(row[0],row[1],row[2])
 var pitch=row[4];var yaw=row[3];var flap=row[5];var size=row[6];var roll=row[9];var fold=row[10]
 var b=Basis(Vector3.UP,yaw)*Basis(Vector3.RIGHT,pitch)*Basis(Vector3.BACK,roll)
 b=b.scaled_local(Vector3.ONE*size)
 var base=b
 if part>0:
  var direction=-1 if part==1 else 1
  if k in [0,1,7]:b=b*Basis(Vector3.UP,-direction*1.35*fold)
  var axis=Vector3.RIGHT if k in [2,3] else Vector3.UP if k==5 else Vector3.BACK
  b=b*Basis(axis,direction*flap)
 if part>0:pos+=base*pivot(k,part)-b*pivot(k,part)
 return Transform3D(b,pos)
func transform_array(t:Transform3D)->Array:
 return [t.basis.x.x,t.basis.x.y,t.basis.x.z,t.basis.y.x,t.basis.y.y,t.basis.y.z,t.basis.z.x,t.basis.z.y,t.basis.z.z,t.origin.x,t.origin.y,t.origin.z]
func _process(delta):
 time+=delta
 if native:
  if Input.is_action_just_pressed("ui_accept"):native.stimulate(Vector3(0,0,-3),8,.9,1)
  return
 if reader==null:return
 if reader.eof_reached():
  print("Actual 200-object MultiMesh replay ",rows_seen," frames, update mean ",float(wall_usec)/maxi(1,rows_seen)/1000," ms (stock script/dummy renderer).")
  get_tree().quit();return
 # Consume one real code-generated simulation frame per process update.
 var line=reader.get_line()
 if line.is_empty():return
 var row=JSON.parse_string(line)
 if not row is Dictionary or row.rows.size()!=200:push_error("Invalid actual trace");get_tree().quit(2);return
 var recorded=[]
 var start=Time.get_ticks_usec()
 for k in 8:
  var list=[]
  for j in 25:
   var a=row.rows[k*25+j];var pack=[]
   for part in 3:
    var t=make_transform(a,k,part)
    batches[k][part].set_instance_transform(j,t)
    if writer:pack.append(transform_array(t))
   if writer:list.append([pack,a[7],a[8]])
  if writer:recorded.append(list)
 wall_usec+=Time.get_ticks_usec()-start
 if writer:writer.store_line(JSON.stringify({"t":row.t,"groups":recorded}))
 rows_seen+=1
