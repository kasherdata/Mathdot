extends SceneTree
# Original isolated F+ profiling fixture; no gameplay imports.
const SHADER_TEMPLATE := """
shader_type spatial;
render_mode cull_disabled, diffuse_lambert, specular_disabled;
uniform sampler2D tex_a : filter_nearest, repeat_disable;
uniform sampler2D tex_b : filter_nearest, repeat_disable;
void fragment(){
 ivec2 base=ivec2(UV*float(__SIZE__-1));
 vec3 sum=vec3(0.0);
 float checksum=0.0;
 for(int i=0;i<__PAIRS__;i++){
  ivec2 q=(base+ivec2(i*37,i*71)) & ivec2(__SIZE__-1);
  checksum+=float((q.x ^ q.y)&255)/255.0;
  sum+= __FETCH__;
 }
 float a=fract(UV.x*0.61+UV.y*0.37);
 for(int j=0;j<__ALU__;j++){
  a=fract(a*1.6180339+UV.y*0.173+float(j)*0.013);
 }
 vec3 tiny=vec3(0.00003*(a+checksum/float(__PAIRS__)));
 ALBEDO=vec3(0.26,0.32,0.38)*(vec3(0.8)+0.2*sum/float(__PAIRS__))+vec3(0.035*UV.x)+tiny;
 ROUGHNESS=1.0;
 METALLIC=0.0;
 SPECULAR=0.0;
}
"""
var opt: Dictionary={}
var view: SubViewport
var grid: int
var layers: int
var lights: int
var pairs: int
var alu_steps: int
var tex_size: int
var fetch_on: bool
var order: String
var prepass: String
var selftest_only: bool
var target: Vector2i
var mesh: ArrayMesh
var scene_nodes: Array[MeshInstance3D]=[]
var mesh_mats: Array[ShaderMaterial]=[]
var light_nodes: Array[OmniLight3D]=[]
var img_a: Image
var img_b: Image
var texture_a: ImageTexture
var texture_b: ImageTexture
var shader_resource: Shader
var complement_errors: int=0

func _initialize() -> void:
 call_deferred("_run")

func parse() -> Dictionary:
 var d: Dictionary={}
 for arg in OS.get_cmdline_user_args():
  var s:=arg.split("=",true,1)
  if s.size()==2: d[s[0]]=s[1]
 return d

func fail(why: String) -> void:
 push_error(why)
 quit(2)

func make_mesh() -> ArrayMesh:
 var pos:=PackedVector3Array()
 var normal:=PackedVector3Array()
 var uv:=PackedVector2Array()
 var ix:=PackedInt32Array()
 var w:=9.0*float(target.x)/float(target.y)
 for j in range(grid+1):
  for i in range(grid+1):
   var u:=float(i)/float(grid)
   var v:=float(j)/float(grid)
   pos.append(Vector3((u-0.5)*w,(0.5-v)*9.0,0.0))
   normal.append(Vector3(0,0,1))
   uv.append(Vector2(u,v))
 for j in range(grid):
  for i in range(grid):
   var a:=j*(grid+1)+i
   var b:=a+1
   var c:=a+grid+1
   var d:=c+1
   ix.append_array(PackedInt32Array([a,b,c,b,d,c]))
 var arrays: Array=[]
 arrays.resize(Mesh.ARRAY_MAX)
 arrays[Mesh.ARRAY_VERTEX]=pos
 arrays[Mesh.ARRAY_NORMAL]=normal
 arrays[Mesh.ARRAY_TEX_UV]=uv
 arrays[Mesh.ARRAY_INDEX]=ix
 var m:=ArrayMesh.new()
 m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
 return m

func make_textures() -> void:
 var a:=PackedByteArray()
 var b:=PackedByteArray()
 var n:=tex_size*tex_size
 a.resize(4*n)
 b.resize(4*n)
 var rng:=RandomNumberGenerator.new()
 rng.seed=135792468
 for i in range(n):
  var x:=rng.randi()
  var k:=4*i
  a[k]=x&255
  a[k+1]=(x>>8)&255
  a[k+2]=(x>>16)&255
  a[k+3]=255
  b[k]=255-a[k]
  b[k+1]=255-a[k+1]
  b[k+2]=255-a[k+2]
  b[k+3]=255
  if selftest_only:
   for j in range(3):
    if int(a[k+j])+int(b[k+j])!=255: complement_errors+=1
 img_a=Image.create_from_data(tex_size,tex_size,false,Image.FORMAT_RGBA8,a)
 img_b=Image.create_from_data(tex_size,tex_size,false,Image.FORMAT_RGBA8,b)
 if not selftest_only:
  texture_a=ImageTexture.create_from_image(img_a)
  texture_b=ImageTexture.create_from_image(img_b)

func make_material(priority: int) -> ShaderMaterial:
 var m:=ShaderMaterial.new()
 m.shader=shader_resource
 m.render_priority=priority
 if not selftest_only:
  m.set_shader_parameter("tex_a",texture_a)
  m.set_shader_parameter("tex_b",texture_b)
 mesh_mats.append(m)
 return m

func scene_setup() -> void:
 view=SubViewport.new()
 view.own_world_3d=true
 view.transparent_bg=false
 view.render_target_update_mode=SubViewport.UPDATE_ALWAYS
 view.size=target
 view.use_taa=false
 view.use_debanding=false
 view.msaa_3d=Viewport.MSAA_DISABLED
 view.screen_space_aa=Viewport.SCREEN_SPACE_AA_DISABLED
 view.scaling_3d_scale=1.0
 view.vrs_mode=Viewport.VRS_DISABLED
 root.add_child(view)
 var cam:=Camera3D.new()
 cam.projection=Camera3D.PROJECTION_ORTHOGONAL
 cam.size=9.0
 cam.position=Vector3(0,0,5)
 cam.near=0.05
 cam.far=100.0
 view.add_child(cam)
 cam.current=true
 var world_env:=WorldEnvironment.new()
 var env:=Environment.new()
 env.background_mode=Environment.BG_COLOR
 env.background_color=Color(0.05,0.05,0.05)
 env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
 env.ambient_light_color=Color(0.65,0.65,0.65)
 env.ambient_light_energy=0.35
 env.tonemap_mode=Environment.TONE_MAPPER_LINEAR
 env.ssao_enabled=prepass=="forced_ssao"
 env.ssr_enabled=prepass=="forced_ssr"
 env.ssil_enabled=false
 env.sdfgi_enabled=false
 env.glow_enabled=false
 env.fog_enabled=false
 env.volumetric_fog_enabled=false
 world_env.environment=env
 view.add_child(world_env)
 mesh=make_mesh()
 make_textures()
 shader_resource=Shader.new()
 shader_resource.code=SHADER_TEMPLATE.replace("__SIZE__",str(tex_size)).replace("__PAIRS__",str(pairs)).replace("__ALU__",str(alu_steps)).replace("__FETCH__","texelFetch(tex_a,q,0).rgb+texelFetch(tex_b,q,0).rgb" if fetch_on else "vec3(1.0)")
 var shared:=make_material(0) if order=="native" else null
 for i in range(layers):
  var n:=MeshInstance3D.new()
  n.mesh=mesh
  n.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
  n.position.z=-0.05*float(i)
  var priority:=i if order=="near" else -i
  n.material_override=shared if shared!=null else make_material(priority)
  view.add_child(n)
  scene_nodes.append(n)
 for i in range(lights):
  var l:=OmniLight3D.new()
  l.position=Vector3(0,0,2.5)
  l.omni_range=25.0
  l.omni_attenuation=1.0
  l.light_color=Color.WHITE
  l.light_energy=1.6/float(lights)
  l.shadow_enabled=false
  view.add_child(l)
  light_nodes.append(l)

func verify_construction() -> Dictionary:
 var arrays:=mesh.surface_get_arrays(0)
 var v: PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
 var normals: PackedVector3Array=arrays[Mesh.ARRAY_NORMAL]
 var uv: PackedVector2Array=arrays[Mesh.ARRAY_TEX_UV]
 var ix: PackedInt32Array=arrays[Mesh.ARRAY_INDEX]
 var bad: int=0
 var bad_plane: int=0
 var bad_normal: int=0
 var normal_max_error: float=0.0
 var bad_uv: int=0
 var light_sum: float=0.0
 var bad_light: int=0
 for point in v:
  if point.z!=0.0: bad_plane+=1
 for normal in normals:
  var err:=normal.distance_to(Vector3(0,0,1))
  normal_max_error=maxf(normal_max_error,err)
  if err>0.0001: bad_normal+=1
 for point in uv:
  if point.x<0.0 or point.x>1.0 or point.y<0.0 or point.y>1.0: bad_uv+=1
 for light in light_nodes:
  light_sum+=light.light_energy
  if light.shadow_enabled or not light.position.is_equal_approx(Vector3(0,0,2.5)) or absf(light.omni_range-25.0)>0.0001: bad_light+=1
 for k in ix:
  if k<0 or k>=v.size(): bad+=1
 for i in range(scene_nodes.size()):
  var m:=scene_nodes[i].material_override
  var want:=0 if order=="native" else (i if order=="near" else -i)
  if m.render_priority!=want: bad+=1
 return {"constructed_vertices":v.size(),"constructed_indices":ix.size(),"expected_vertices":(grid+1)*(grid+1),"expected_indices":6*grid*grid,"uv_count":uv.size(),"bad_indices_or_priorities":bad,"layers":scene_nodes.size(),"material_resources":mesh_mats.size(),"lights":light_nodes.size(),"light_energy_sum":light_sum,"bad_light_state":bad_light,"bad_plane_state":bad_plane,"bad_normal_state":bad_normal,"normal_max_error":normal_max_error,"bad_uv_state":bad_uv,"normal_count":normals.size(),"complement_errors":complement_errors,"tex_size":tex_size,"image_pair_bytes":8*tex_size*tex_size,"logical_triangles":2*grid*grid*layers,"logical_fetches_per_fragment":2*pairs if fetch_on else 0,"logical_address_loops":pairs,"logical_alu_steps":alu_steps}

func stats(a: Array) -> Dictionary:
 if a.is_empty(): return {"n":0}
 var b:=a.duplicate()
 b.sort()
 return {"n":b.size(),"p50":b[int(floor(float(b.size())*0.5))],"p95":b[mini(b.size()-1,int(floor(float(b.size())*0.95)))],"min":b[0],"max":b[b.size()-1]}

func render_counters() -> Dictionary:
 return {"objects":view.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE,Viewport.RENDER_INFO_OBJECTS_IN_FRAME),"primitives":view.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE,Viewport.RENDER_INFO_PRIMITIVES_IN_FRAME),"draw_calls":view.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE,Viewport.RENDER_INFO_DRAW_CALLS_IN_FRAME),"shadow_draw_calls":view.get_render_info(Viewport.RENDER_INFO_TYPE_SHADOW,Viewport.RENDER_INFO_DRAW_CALLS_IN_FRAME)}

func _run() -> void:
 opt=parse()
 selftest_only=str(opt.get("selftest","0"))=="1"
 grid=int(opt.get("grid","1"))
 layers=int(opt.get("layers","1"))
 lights=int(opt.get("lights","1"))
 pairs=int(opt.get("pairs","1"))
 alu_steps=int(opt.get("alu","1"))
 tex_size=int(opt.get("tex_size","1024"))
 fetch_on=str(opt.get("fetch","1"))=="1"
 order=str(opt.get("order","native"))
 prepass=str(opt.get("prepass","off"))
 target=Vector2i(int(opt.get("width","1920")),int(opt.get("height","1080")))
 if grid<1 or grid>256 or layers<1 or layers>32 or lights<1 or lights>64 or pairs<1 or pairs>64 or alu_steps<0 or alu_steps>512:
  fail("Invalid fixture complexity");return
 if tex_size<16 or tex_size>2048 or (tex_size&(tex_size-1))!=0:
  fail("Texture size must be power of two 16..2048");return
 if target.x<64 or target.y<64 or not ["native","near","far"].has(order) or not ["off","on","forced_ssao","forced_ssr"].has(prepass):
  fail("Invalid target/order/prepass");return
 if grid*grid*layers>1048576:
  fail("Reject excessive hidden triangle count in fixture");return
 if not selftest_only:
  if RenderingServer.get_current_rendering_method()!="forward_plus":
   fail("Forward+ required");return
  if RenderingServer.get_current_rendering_driver_name()!=str(opt.get("backend","")):
   fail("Backend mismatch");return
  if bool(ProjectSettings.get_setting("rendering/driver/depth_prepass/enable"))!=(prepass=="on"):
   fail("Startup depth-prepass project override not loaded");return
  if bool(ProjectSettings.get_setting("rendering/lights_and_shadows/contact_shadow/enabled")):
   fail("SSCS unexpectedly enabled; prepass attribution invalid");return
 scene_setup()
 var checks:=verify_construction()
 if checks.constructed_vertices!=checks.expected_vertices or checks.constructed_indices!=checks.expected_indices or checks.uv_count!=checks.constructed_vertices or checks.bad_indices_or_priorities!=0 or checks.complement_errors!=0 or checks.layers!=layers or checks.lights!=lights or checks.bad_light_state!=0 or checks.bad_plane_state!=0 or checks.bad_normal_state!=0 or checks.bad_uv_state!=0 or checks.normal_count!=checks.constructed_vertices or absf(checks.light_energy_sum-1.6)>0.0001:
  fail("Construction checks failed");return
 if selftest_only:
  print(JSON.stringify({"selftest_only":true,"gpu_not_run":true,"prepass":prepass,"order":order,"fetch":fetch_on,"construction":checks}))
  quit();return
 var rd:=RenderingServer.get_rendering_device()
 if rd==null:
  fail("No actual RenderingDevice");return
 var n:=int(opt.get("frames","180"))
 var warm:=int(opt.get("warm","60"))
 if n<16 or warm<16:
  fail("Insufficient frames");return
 RenderingServer.viewport_set_measure_render_time(view.get_viewport_rid(),true)
 for k in range(warm): await RenderingServer.frame_post_draw
 var viewport_gpu: Array=[]
 var viewport_cpu: Array=[]
 var frame_gpu: Array=[]
 var frame_counters: Array=[]
 var pass_values: Dictionary={}
 var last_frame: int=-1
 var start:=Time.get_ticks_usec()
 for k in range(n):
  await RenderingServer.frame_post_draw
  var vg:=RenderingServer.viewport_get_measured_render_time_gpu(view.get_viewport_rid())
  if vg>0.0: viewport_gpu.append(vg)
  viewport_cpu.append(RenderingServer.viewport_get_measured_render_time_cpu(view.get_viewport_rid()))
  frame_counters.append(render_counters())
  var f:=rd.get_captured_timestamps_frame()
  if f==last_frame: continue
  last_frame=f
  var count:=rd.get_captured_timestamps_count()
  if count<2: continue
  var total:=float(rd.get_captured_timestamp_gpu_time(count-1)-rd.get_captured_timestamp_gpu_time(0))/1e6
  if total<=0.0: continue
  frame_gpu.append(total)
  var per_frame: Dictionary={}
  for j in range(count-1):
   var label:=rd.get_captured_timestamp_name(j).trim_prefix("> ").trim_prefix("< ")
   var dt:=float(rd.get_captured_timestamp_gpu_time(j+1)-rd.get_captured_timestamp_gpu_time(j))/1e6
   if dt>=0.0: per_frame[label]=float(per_frame.get(label,0.0))+dt
  for label in per_frame:
   if not pass_values.has(label): pass_values[label]=[]
   pass_values[label].append(per_frame[label])
 var elapsed:=float(Time.get_ticks_usec()-start)/1000.0/float(n)
 var pass_stats: Dictionary={}
 var depth_seen:=false
 var ssao_seen:=false
 var ssr_seen:=false
 for label in pass_values:
  pass_stats[label]=stats(pass_values[label])
  if label=="Render Depth Pre-Pass" or label=="GI + Render Depth Pre-Pass (Parallel)": depth_seen=true
  if label=="Process SSAO": ssao_seen=true
  if label=="Process SSR": ssr_seen=true
 var min_captured:=maxi(16,int(float(n)*0.8))
 var prepass_valid: bool=frame_gpu.size()>=min_captured and (depth_seen==(prepass!="off"))
 if prepass!="off":
  var direct_n: int=int(pass_stats.get("Render Depth Pre-Pass",{}).get("n",0))
  var parallel_n: int=int(pass_stats.get("GI + Render Depth Pre-Pass (Parallel)",{}).get("n",0))
  if direct_n+parallel_n<int(float(frame_gpu.size())*0.9): prepass_valid=false
 if prepass=="forced_ssao" and not ssao_seen: prepass_valid=false
 if prepass=="forced_ssr" and not ssr_seen: prepass_valid=false
 if viewport_gpu.is_empty():
  fail("Viewport GPU timer unavailable; not a hardware result");return
 var pic:=view.get_texture().get_image()
 if pic==null or pic.is_empty() or pic.get_size()!=target:
  fail("No matching rendered image");return
 var out_dir:=str(opt.get("out","user://opaque_attribution"))
 DirAccess.make_dir_recursive_absolute(out_dir)
 if pic.save_png(out_dir+"/frame.png")!=OK:
  fail("PNG write failed");return
 var data: Dictionary={"gpu_not_run":false,"backend":RenderingServer.get_current_rendering_driver_name(),"adapter":RenderingServer.get_video_adapter_name(),"prepass":prepass,"global_prepass_setting":ProjectSettings.get_setting("rendering/driver/depth_prepass/enable"),"depth_marker_seen":depth_seen,"ssao_marker_seen":ssao_seen,"ssr_marker_seen":ssr_seen,"attribution_valid":prepass_valid,"opaque_marker_seen":int(pass_stats.get("Render Opaque Pass",{}).get("n",0))>=maxi(1,int(float(frame_gpu.size())*0.9)),"target":[target.x,target.y],"order":order,"fetch":fetch_on,"construction":checks,"viewport_gpu_ms":stats(viewport_gpu),"viewport_cpu_ms":stats(viewport_cpu),"rd_frame_gpu_ms":stats(frame_gpu),"rd_pass_intervals_ms":pass_stats,"unique_timestamp_frames":frame_gpu.size(),"requested_frames":n,"wall_ms_per_frame":elapsed,"engine_visible_counters":frame_counters,"video_memory_mb":float(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED))/1048576.0}
 var f:=FileAccess.open(out_dir+"/result.json",FileAccess.WRITE)
 if f==null:
  fail("Result write failed");return
 f.store_string(JSON.stringify(data,"  "))
 print(JSON.stringify(data))
 quit()
