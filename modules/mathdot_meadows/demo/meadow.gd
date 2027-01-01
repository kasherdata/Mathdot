@tool
extends Node3D
class_name MathdotMeadow
@export_range(1,256) var cells_per_tile:int=80
@export_range(1,32) var tiles_x:int=4
@export_range(1,32) var tiles_z:int=4
@export_range(.015,4.) var spacing:float=.2
@export_range(0.,1.) var density:float=.92
@export_range(.02,2.) var blade_height:float=.34
@export_range(.002,.25) var blade_width:float=.029
@export_range(0.,1.) var dryness:float=.17
@export var seed:int=112
@export var density_map:Texture2D
@export var height_map:Texture2D
@export var height_scale:float=2.
@export var max_blades:int=2000000
@export var base_color:Color=Color(.28,.42,.095)
@export var earth_color:Color=Color(.26,.34,.12)
@export var dry_color:Color=Color(.62,.49,.25)
@export var wind_strength:float=.14
@export var wind_direction:Vector2=Vector2(.8,.6)
@export var high_begin:float=24.
@export var high_end:float=38.
@export var low_begin:float=56.
@export var low_end:float=72.
@export_tool_button("Bake meadow (editor)") var bake_action:Callable=bake_editor
const BAKER = preload("res://meadow_reference.gd")
const SHADER=preload("res://meadow.gdshader")
var last_error:String=""
var blade_count:int=0
var low_count:int=0
var _stamps:Array[Vector4]=[]
var _mats:Array[ShaderMaterial]=[]
var _tick:float=0.
func _ready()->void:
 set_process(false)
 _find_materials()
func _find_materials()->void:
 _mats.clear()
 var baked:=get_node_or_null("BakedMeadow")
 if baked:
  for x in baked.get_children():
   if x is MultiMeshInstance3D and x.material_override is ShaderMaterial and not _mats.has(x.material_override):_mats.append(x.material_override)
func _fail(s:String)->bool:
 last_error=s;push_warning(s);return false
func bake_editor()->void:
 if not Engine.is_editor_hint():return
 bake(false)
func _mat(low:bool)->ShaderMaterial:
 var m:=ShaderMaterial.new();m.resource_local_to_scene=true;m.shader=SHADER
 for pair in [["green_color",base_color],["dry_color",dry_color],["ground_color",earth_color],["wind_strength",wind_strength],["wind_direction",wind_direction],["high_begin",high_begin],["high_end",high_end],["low_begin",low_begin],["low_end",low_end],["low_detail",low]]:m.set_shader_parameter(pair[0],pair[1])
 return m
static func blade_mesh(low:bool)->ArrayMesh:
 var s:=SurfaceTool.new();s.begin(Mesh.PRIMITIVE_TRIANGLES)
 var template:Array=[Vector3(-.5,0,0),Vector3(.5,0,0),Vector3(.30,.52,.65),Vector3(-.5,0,0),Vector3(.30,.52,.65),Vector3(-.30,.52,.65),Vector3(-.30,.52,.65),Vector3(.30,.52,.65),Vector3(0,1,3.0)]
 if low:template=[Vector3(-.7,0,0),Vector3(.7,0,0),Vector3(0,1,2.)]
 var leaves:=1 if low else 3
 for blade in leaves:
  var angle:=float(blade)*2.12;var basis:=Basis(Vector3.UP,angle);var height:=1.-float(blade)*.17
  for p in template:
   var v:Vector3=basis*Vector3(p.x,p.y*height,p.z);s.set_color(Color(0.,0.,0.,1.));s.set_normal(basis*Vector3(0.,0.,1.));s.add_vertex(v)
 if not low:
  # Two tiny crossed seed/flower triangles anchored at the stem tip. Shader suppresses for plain grass.
  for p in [Vector3(-.34,.88,2.4),Vector3(.34,.88,2.4),Vector3(0,1.18,3.),Vector3(0,.88,2.05),Vector3(0,.88,2.75),Vector3(0,1.18,3.)]:
   s.set_color(Color(1.,0.,0.,1.));s.set_normal(Vector3(0,0,1));s.add_vertex(p)
 s.generate_normals()
 return s.commit()
func _grid(img:Image,tx:int,tz:int,side:int,scale:float)->PackedFloat32Array:
 var out:=PackedFloat32Array()
 if img==null:return out
 out.resize(side*side)
 for j in side:
  for i in side:
   var u:float=(tx+float(i)/(side-1))/tiles_x;var v:float=(tz+float(j)/(side-1))/tiles_z
   var sx:float=u*(img.get_width()-1);var sz:float=v*(img.get_height()-1);var x:=floori(sx);var z:=floori(sz);var x2:=mini(x+1,img.get_width()-1);var z2:=mini(z+1,img.get_height()-1)
   out[j*side+i]=lerpf(lerpf(img.get_pixel(x,z).r,img.get_pixel(x2,z).r,sx-x),lerpf(img.get_pixel(x,z2).r,img.get_pixel(x2,z2).r,sx-x),sz-z)*scale
 return out
func bake(reference:bool=false)->bool:
 # Heavy work explicitly offline/editor; no automatic rebake in gameplay.
 if cells_per_tile<1 or cells_per_tile>256 or tiles_x<1 or tiles_z<1 or tiles_x*tiles_z>1024 or cells_per_tile*cells_per_tile*tiles_x*tiles_z>max_blades or max_blades>2000000:return _fail("Requested maximum grid exceeds blade budget (up to 2,000,000 candidates)")
 if not (0.<high_begin and high_begin<high_end and high_end<low_begin and low_begin<low_end):return _fail("Invalid distance thresholds")
 var baker:RefCounted=BAKER.new() if reference else (ClassDB.instantiate("MathdotMeadowBaker") if ClassDB.class_exists("MathdotMeadowBaker") else null)
 if baker==null:return _fail("MathdotMeadowBaker class missing; stock reference is test-only")
 var den:Image=density_map.get_image() if density_map else null;var hei:Image=height_map.get_image() if height_map else null
 if den and den.is_compressed() and den.decompress()!=OK:return _fail("Density texture cannot be decompressed")
 if hei and hei.is_compressed() and hei.decompress()!=OK:return _fail("Height texture cannot be decompressed")
 var next:=Node3D.new();next.name="BakedMeadow";var hmat:=_mat(false);var lmat:=_mat(true);var hm:=blade_mesh(false);var lm:=blade_mesh(true);var count:=0;var lc:=0
 for z in tiles_z:
  for x in tiles_x:
   var s:Dictionary={"cells":cells_per_tile,"gx":x*cells_per_tile,"gz":z*cells_per_tile,"spacing":spacing,"density":density,"seed":seed,"height":blade_height,"width":blade_width,"dry":dryness}
   var result:Dictionary=baker.bake_tile(s,_grid(den,x,z,17,1.),_grid(hei,x,z,17,height_scale),17)
   if result.has("error"):next.free();return _fail(str(result.error))
   count+=result.count;lc+=result.lod_count
   for detail in 2:
    var data:PackedFloat32Array=result.buffer if detail==0 else result.lod
    if data.is_empty():continue
    var mm:=MultiMesh.new();mm.transform_format=MultiMesh.TRANSFORM_3D;mm.use_custom_data=true;mm.mesh=hm if detail==0 else lm
    @warning_ignore("integer_division")
    mm.instance_count=data.size()/16;mm.buffer=data
    var node:=MultiMeshInstance3D.new();node.name="Tile_%d_%d_%d"%[x,z,detail];node.position=Vector3(x*cells_per_tile*spacing,0,z*cells_per_tile*spacing);node.multimesh=mm;node.material_override=hmat if detail==0 else lmat
    # Whole-tile draw culling padded by transformed tile bounds; shader determines individual stable ranks.
    var bound:float=cells_per_tile*spacing*(global_basis.x.length()+global_basis.z.length())
    node.visibility_range_end=(high_end if detail==0 else low_end)+bound
    node.extra_cull_margin=maxf(1.,blade_height*2.+wind_strength);next.add_child(node)
 var old:=get_node_or_null("BakedMeadow")
 if old:remove_child(old);old.queue_free()
 add_child(next);if_owner(next);blade_count=count;low_count=lc;last_error="";_find_materials();return true
func if_owner(n:Node)->void:
 if Engine.is_editor_hint() and get_tree().edited_scene_root:
  n.owner=get_tree().edited_scene_root
  for c in n.get_children():if_owner(c)
func compress(world_pos:Vector3,radius:float,strength:float=1.)->bool:
 if not world_pos.is_finite() or not is_finite(radius) or radius<=0. or not is_finite(strength):return _fail("Bad compression stamp")
 if _mats.is_empty():_find_materials()
 if _mats.is_empty():return _fail("Bake before applying stamps")
 if _stamps.size()>=8:_stamps.pop_front()
 _stamps.push_back(Vector4(world_pos.x,world_pos.z,radius,clampf(strength,0.,1.)));_upload();set_process(true);return true
func set_ground_marks(texture:Texture2D,origin:Vector2,size:Vector2)->bool:
 if size.x<=0. or size.y<=0.:return _fail("Invalid ground-mark mapping")
 for m in _mats:
  m.set_shader_parameter("use_ground_mark",texture!=null);m.set_shader_parameter("ground_mark",texture);m.set_shader_parameter("map_origin",origin);m.set_shader_parameter("map_size",size)
 return true
func _upload()->void:
 var data:=PackedVector4Array(_stamps);data.resize(8)
 for m in _mats:
  m.set_shader_parameter("stamps",data);m.set_shader_parameter("stamp_count",_stamps.size())
func _process(delta:float)->void:
 # Only eight stamps, shader wave uses TIME; idle no callbacks.
 _tick+=delta
 if _tick<.083:return
 var factor:=exp(-_tick/1.6);_tick=0.
 for i in range(_stamps.size()-1,-1,-1):
  var q:=_stamps[i];q.w*=factor
  if q.w<.012:_stamps.remove_at(i)
  else:_stamps[i]=q
 _upload();if _stamps.is_empty():set_process(false)
