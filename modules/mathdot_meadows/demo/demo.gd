extends Node3D
const Meadow=preload("res://meadow.gd")
var meadow:MathdotMeadow
var _elapsed:float=0.
var _hero:MeshInstance3D
func hill(x:float,z:float)->float:
 return .65+.35*sin(x*.15)*cos(z*.13)+.25*sin(z*.19)
func _ready()->void:
 var args=OS.get_cmdline_user_args();var reference="--reference" in args
 var size:=32.0;var im:=Image.create(65,65,false,Image.FORMAT_RF);var dm:=Image.create(65,65,false,Image.FORMAT_RF)
 for j in 65:
  for i in 65:
   var x:=float(i)*size/64;var z:=float(j)*size/64
   im.set_pixel(i,j,Color(hill(x,z)/2.,0,0));dm.set_pixel(i,j,Color(smoothstep(.55,1.7,abs(x-16.-2.*sin(z*.18)))*(.72+.28*sin(x*.21+z*.17)*sin(x*.21+z*.17)),0,0))
 meadow=Meadow.new();meadow.cells_per_tile=100;meadow.tiles_x=2;meadow.tiles_z=2;meadow.spacing=.16;meadow.density_map=ImageTexture.create_from_image(dm);meadow.height_map=ImageTexture.create_from_image(im);meadow.blade_height=.54;meadow.blade_width=.038;meadow.density=.98
 add_child(meadow)
 if not meadow.bake(reference):get_tree().quit(2);return
 if "--ordinary" in args:
  var plain:=StandardMaterial3D.new();plain.albedo_color=meadow.base_color;plain.cull_mode=BaseMaterial3D.CULL_DISABLED;plain.roughness=1.
  for n in meadow.get_node("BakedMeadow").get_children():
   if n.name.ends_with("_1"):n.hide()
   else:n.multimesh.mesh=Meadow.blade_mesh(true);n.material_override=plain
 var surf:=SurfaceTool.new();surf.begin(Mesh.PRIMITIVE_TRIANGLES)
 for j in 64:
  for i in 64:
   var a:=Vector3(i*.5,hill(i*.5,j*.5),j*.5);var b:=Vector3((i+1)*.5,hill((i+1)*.5,j*.5),j*.5);var c:=Vector3(i*.5,hill(i*.5,(j+1)*.5),(j+1)*.5);var d:=Vector3((i+1)*.5,hill((i+1)*.5,(j+1)*.5),(j+1)*.5)
   for p in [a,b,c,b,d,c]:surf.add_vertex(p)
 surf.generate_normals();var ground:=MeshInstance3D.new();ground.mesh=surf.commit();var mat:=StandardMaterial3D.new();mat.albedo_color=meadow.earth_color;mat.roughness=1.;ground.material_override=mat;add_child(ground)
 var cam:=Camera3D.new();cam.fov=40.;add_child(cam);var center:=Vector3(16.,1.5,16.);cam.position=center+(Vector3(0,2.5,3.7) if "--close" in args else Vector3(0,8.4,11.2));cam.look_at(center);cam.current=true
 var sun:=DirectionalLight3D.new();sun.rotation_degrees=Vector3(-35.,-30.,0.);sun.shadow_enabled=true;add_child(sun)
 var env:=WorldEnvironment.new();env.environment=Environment.new();env.environment.background_mode=Environment.BG_COLOR;env.environment.background_color=Color(.55,.69,.85);env.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR;env.environment.ambient_light_color=Color(.78,.83,.9);env.environment.ambient_light_energy=.6;add_child(env)
 _hero=MeshInstance3D.new();_hero.mesh=CapsuleMesh.new();_hero.mesh.height=1.7;_hero.mesh.radius=.22;add_child(_hero)
 print("MEADOW baked ",meadow.blade_count," blades, ",meadow.low_count," low")
 for arg in args:
  if arg.begins_with("--record="):
   var fo:=FileAccess.open(arg.trim_prefix("--record="),FileAccess.WRITE);var arr:=PackedFloat32Array()
   for n in meadow.get_node("BakedMeadow").get_children():
    if n.name.ends_with("_0"):
     var buf:PackedFloat32Array=n.multimesh.buffer
     for i in range(0,buf.size(),16):buf[i+3]+=n.position.x;buf[i+11]+=n.position.z
     arr.append_array(buf)
   fo.store_buffer(arr.to_byte_array());fo.close();print("recorded actual instance buffer bytes ",arr.size()*4)
 if "--once" in args:await get_tree().process_frame;get_tree().quit()
func _process(delta:float)->void:
 if meadow==null or _hero==null:return
 _elapsed+=delta
 var z:=12.+fmod(_elapsed*2.,8.);var x:=19.0+sin(_elapsed)*1.5;_hero.position=Vector3(x,hill(x,z)+.85,z)
 if int(_elapsed*5.)!=int((_elapsed-delta)*5.):meadow.compress(_hero.position,.55,.85)
