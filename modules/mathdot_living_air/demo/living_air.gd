@tool
extends Node3D
class_name MathdotLivingAir
const REF=preload("res://reference.gd")
const FOG_SHADER=preload("res://fog.gdshader")
@export_range(8,96) var grid_side:int=48
@export_range(2.,200.) var span:float=24.
@export_range(.3,8.) var layer_height:float=2.2
@export_range(.05,3.) var depth_scale:float=.42
@export_range(0.,2.) var optical_scale:float=.34
@export_range(0.,4.) var ambient_density:float=.9
@export_range(0.,3.) var replenish_rate:float=.42
@export_range(0.,.6) var diffusion:float=.18
@export var wind:Vector2=Vector2(.15,.05)
@export var tint:Color=Color(.78,.83,.82)
@export var floor_map:Texture2D
@export_range(0.,5.) var floor_scale:float=1.
@export var density_map:Texture2D
@export var closed_areas:Array[Rect2]=[] # local centered XZ rectangles (entire rooms or walls)
@export var automatic:bool=true
@export_tool_button("Build fog field") var build_action:Callable=build_editor
var last_error:String=""
var last_result:Dictionary={}
var q:=PackedFloat32Array()
var solid:=PackedByteArray()
var target:=PackedFloat32Array()
var floor_values:=PackedFloat32Array()
var _kernel:RefCounted
var _density_texture:ImageTexture
var _fog: FogVolume
var _job:int=-1
var _worker_result:Dictionary={}
var _queued:=PackedFloat32Array()
var _elapsed:float=0.
var _reference:bool=false
func _ready()->void:
 set_process(false)
 if not Engine.is_editor_hint():
  # Scene parameter data is baked at loading; no visibility unless explicitly placed.
  if ClassDB.class_exists("MathdotMistGrid"):initialize(false)
func _exit_tree()->void:
 if _job>=0:WorkerThreadPool.wait_for_task_completion(_job);_job=-1
func fail(msg:String)->bool:last_error=msg;push_warning(msg);return false
func build_editor()->void:
 if Engine.is_editor_hint():initialize(false)
func _sample(img:Image,u:float,v:float,fallback:float)->float:
 if img==null:return fallback
 var x:=clampi(int(u*img.get_width()),0,img.get_width()-1);var z:=clampi(int(v*img.get_height()),0,img.get_height()-1);return img.get_pixel(x,z).r
func initialize(reference:bool=false)->bool:
 if _job>=0:return fail("Wait for active fog update before rebuilding")
 if grid_side<8 or grid_side>96 or span<grid_side*.2 or span>200. or layer_height<=0. or depth_scale<=0. or ambient_density<0. or ambient_density>4. or not wind.is_finite() or abs(wind.x)>2.5 or abs(wind.y)>2.5:return fail("Invalid field dimensions or limits")
 _reference=reference;_kernel=REF.new() if reference else (ClassDB.instantiate("MathdotMistGrid") if ClassDB.class_exists("MathdotMistGrid") else null)
 if _kernel==null:return fail("Native class absent; explicit stock reference only")
 var floor_img:Image=floor_map.get_image() if floor_map else null;var den_img:Image=density_map.get_image() if density_map else null
 if floor_img and floor_img.is_compressed() and floor_img.decompress()!=OK:return fail("Floor map decompression failed")
 if den_img and den_img.is_compressed() and den_img.decompress()!=OK:return fail("Density map decompression failed")
 var n:=grid_side;var cell:=span/n;q.resize(n*n);solid.resize(n*n);target.resize(n*n);floor_values.resize(n*n)
 for z in n:
  for x in n:
   var at:=z*n+x;var u:float=(x+.5)/n;var v:float=(z+.5)/n;var xy:=Vector2((u-.5)*span,(v-.5)*span)
   var y:=clampf(_sample(floor_img,u,v,0.)*floor_scale,0.,layer_height*.85);floor_values[at]=y;var block:=false
   for rect in closed_areas:
    if rect.abs().grow(cell*.71).has_point(xy):block=true;break
   solid[at]=255 if block else 0
   target[at]=0. if block else ambient_density*clampf(_sample(den_img,u,v,1.),0.,1.)*lerpf(1.,.35,clampf(y/(layer_height*.85),0.,1.));q[at]=target[at]
 var old:=get_node_or_null("LocalMist")
 if old:remove_child(old);old.queue_free()
 _fog=FogVolume.new();_fog.name="LocalMist";_fog.size=Vector3(span,layer_height,span);_fog.position=Vector3(0.,layer_height*.5,0.)
 var m:=ShaderMaterial.new();m.resource_local_to_scene=true;m.shader=FOG_SHADER;_density_texture=ImageTexture.create_from_image(_image(q));m.set_shader_parameter("density_map",_density_texture);m.set_shader_parameter("ground_map",ImageTexture.create_from_image(_image(floor_values)));m.set_shader_parameter("solid_map",ImageTexture.create_from_image(Image.create_from_data(n,n,false,Image.FORMAT_R8,solid)));m.set_shader_parameter("layer_height",layer_height);m.set_shader_parameter("depth_scale",depth_scale);m.set_shader_parameter("optical_scale",optical_scale);m.set_shader_parameter("mist_color",tint);_fog.material=m;add_child(_fog)
 _queued.clear();last_error="";_elapsed=0.;set_process(automatic and not Engine.is_editor_hint());return true
func _image(values:PackedFloat32Array)->Image:
 return Image.create_from_data(grid_side,grid_side,false,Image.FORMAT_RF,values.to_byte_array())
func disturb(world_pos:Vector3,world_velocity:Vector3,radius:float=.9,strength:float=1.)->bool:
 if _kernel==null:return fail("Build before disturbing")
 if not world_pos.is_finite() or not world_velocity.is_finite() or not is_finite(radius) or radius<.2 or radius>8. or not is_finite(strength) or strength<0. or strength>1.:return fail("Invalid disturbance")
 if _queued.size()>=384:return fail("64 wake events per pending tick; use one event per actor per tick")
 if absf(global_basis.determinant())<.000001:return fail("Singular field transform")
 var p:=to_local(world_pos);var velocity:=global_basis.inverse()*world_velocity;var scale_x:=global_basis.x.length();var scale_z:=global_basis.z.length();var local_r:=radius/maxf(.001,minf(scale_x,scale_z))
 if local_r<.2 or local_r>8. or absf(velocity.x)>30. or absf(velocity.z)>30.:return fail("Disturbance exceeds local radius or velocity limits")
 if absf(p.x)>span*.5+local_r or absf(p.z)>span*.5+local_r:last_error="Wake outside field";return false
 _queued.append_array(PackedFloat32Array([p.x+span*.5,p.z+span*.5,local_r,strength,velocity.x,velocity.z]));last_error="";return true
func settings()->Dictionary:
 return {"n":grid_side,"span":span,"dt":.1,"wind_x":wind.x,"wind_z":wind.y,"diffusion":diffusion,"relax":replenish_rate}
func _worker(input:PackedFloat32Array,mask:PackedByteArray,goal:PackedFloat32Array,events:PackedFloat32Array,s:Dictionary)->void:
 _worker_result=_kernel.step_grid(input,mask,goal,events,s)
func request_step()->bool:
 if _job>=0 or _kernel==null:return false
 var snapshot:=_queued.duplicate();_queued.clear()
 _job=WorkerThreadPool.add_task(_worker.bind(q.duplicate(),solid.duplicate(),target.duplicate(),snapshot,settings()),false,"Living air snapshot");return true
func poll_step()->bool:
 if _job<0 or not WorkerThreadPool.is_task_completed(_job):return false
 WorkerThreadPool.wait_for_task_completion(_job);_job=-1;last_result=_worker_result;_worker_result={}
 if last_result.has("error"):return fail(str(last_result.error))
 q=last_result.density;_density_texture.update(_image(q));return true
func _process(delta:float)->void:
 poll_step();_elapsed=minf(_elapsed+delta,.1)
 if _elapsed>=.1 and request_step():_elapsed=0.
