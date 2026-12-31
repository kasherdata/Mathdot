extends SceneTree
# Isolated original scene, actual public Viewport VRS APIs.
const RATES: Array[Vector2i] = [Vector2i(1,1),Vector2i(1,2),Vector2i(2,1),Vector2i(2,2),Vector2i(2,4),Vector2i(4,2),Vector2i(4,4)]
const REGIONS: Array[Rect2] = [Rect2(0,0,72,128),Rect2(72,0,64,128),Rect2(136,0,56,128)]
const AMP: Array[float] = [0.025,0.055,0.10]
const FRAMES: int = 18
var opt: Dictionary = {}
var view: SubViewport
var camera: Camera3D
var world_width: float
var out_size: Vector2i
var input_size: Vector2i
var tile_size: int
var maximum: int
var scene_kind: String
var mode: String
var camera_motion: bool
var objects: Array[MeshInstance3D] = []
var mats: Array[ShaderMaterial] = []
var tex: ImageTexture
var img: Image
var map_cost: Array[float] = []
var rate_work: Array[float] = []
var shader_resource: Shader

func _initialize() -> void:
 call_deferred("_run")

func parse() -> Dictionary:
 var d := {}
 for arg in OS.get_cmdline_user_args():
  var bits := arg.split("=",true,1)
  if bits.size()==2: d[bits[0]]=bits[1]
 return d

func fail(why: String) -> void:
 push_error(why)
 quit(2)

func rect_at(i: int,f: int) -> Rect2:
 if i==0: return Rect2(29+3*f,32,32,50)
 if i==1: return Rect2(110-2*f,20,25,85)
 return Rect2(145,18+f,27,27)

func shift_at(f: int) -> float:
 if not camera_motion: return 0.0
 return 4.0*sin(TAU*float(f)/float(FRAMES))

func world_center(r: Rect2,z: float) -> Vector3:
 var c := r.get_center()
 return Vector3((c.x-96.0)*world_width/192.0,64.0-c.y,z)

func place(n: MeshInstance3D,r: Rect2,z: float) -> void:
 n.position=world_center(r,z)
 n.scale=Vector3(r.size.x*world_width/192.0,r.size.y,1.0)

func make_circle() -> ArrayMesh:
 var v := PackedVector3Array([Vector3.ZERO])
 var uv := PackedVector2Array([Vector2(0.5,0.5)])
 var idx := PackedInt32Array()
 for i in range(64):
  var a := TAU*float(i)/64.0
  var p := Vector2(cos(a),sin(a))*0.5
  v.append(Vector3(p.x,p.y,0))
  uv.append(Vector2(p.x+0.5,0.5-p.y))
 for i in range(64):
  idx.append_array(PackedInt32Array([0,i+1,1+((i+1)%64)]))
 var ar := []
 ar.resize(Mesh.ARRAY_MAX)
 ar[Mesh.ARRAY_VERTEX]=v
 ar[Mesh.ARRAY_TEX_UV]=uv
 ar[Mesh.ARRAY_INDEX]=idx
 var mesh := ArrayMesh.new()
 mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,ar)
 return mesh

func add_mesh(kind: int,r: Rect2,z: float,circle: bool=false) -> MeshInstance3D:
 var n := MeshInstance3D.new()
 if circle: n.mesh=make_circle()
 else:
  var quad := QuadMesh.new()
  quad.size=Vector2.ONE
  n.mesh=quad
 var m := ShaderMaterial.new()
 m.shader=shader_resource
 m.set_shader_parameter("kind",kind)
 m.set_shader_parameter("city",scene_kind=="city")
 m.set_shader_parameter("calibration",scene_kind=="calibration")
 m.set_shader_parameter("output_size",Vector2(out_size))
 m.set_shader_parameter("world_width",world_width)
 n.material_override=m
 mats.append(m)
 place(n,r,z)
 view.add_child(n)
 return n

func best_rate(id: int) -> Vector2i:
 var fx: float = [0.04,0.025,0.16][id]
 var fy: float = [0.025,0.04,0.05][id]
 if scene_kind=="calibration": return Vector2i.ONE
 if scene_kind=="city":
  fx=[0.26,0.025,0.39][id]
  fy=[0.025,0.35,0.05][id]
 # 96-term ripple derivative, + margin for representative outside fine center lattice.
 var gx: float = (AMP[id]*fx+0.000037248)*float(out_size.x)/float(input_size.x)
 var gy: float = (AMP[id]*fy+0.000018624)*float(out_size.y)/float(input_size.y)
 var best := Vector2i.ONE
 var best_error: float=0.0
 for rate in RATES:
  if rate.x>maximum or rate.y>maximum: continue
  var e := gx*float(rate.x if rate.x>1 else 0)+gy*float(rate.y if rate.y>1 else 0)
  if e<=0.025 and (rate.x*rate.y>best.x*best.y or (rate.x*rate.y==best.x*best.y and e<best_error)):
   best=rate
   best_error=e
 return best

func world_tile(x: int,y: int,f: int) -> Rect2:
 var p := Vector2(float(x*tile_size)/float(input_size.x)*192.0,float(y*tile_size)/float(input_size.y)*128.0)
 var q := Vector2(float(mini((x+1)*tile_size,input_size.x))/float(input_size.x)*192.0,float(mini((y+1)*tile_size,input_size.y))/float(input_size.y)*128.0)
 p.x+=shift_at(f)
 q.x+=shift_at(f)
 return Rect2(p,q-p)

func encode(r: Vector2i) -> Color:
 # Actual pinned vrs.glsl factor2 uses exponent bins 0, 0.5, 1.
 return Color(0.0 if r.x==1 else (128.0/255.0 if r.x==2 else 1.0),0.0 if r.y==1 else (128.0/255.0 if r.y==2 else 1.0),0.0,1.0)

func make_map(frame: int) -> void:
 var t0 := Time.get_ticks_usec()
 var guard_rects: Array[Rect2] = []
 var static_map := mode=="static" or mode=="fixed"
 var margin := Vector2(5.0*192.0/float(input_size.x),5.0*128.0/float(input_size.y))
 for i in range(3):
  var r := rect_at(i,frame)
  if static_map:
   r=rect_at(i,0).merge(rect_at(i,FRAMES-1))
  else:
   r=r.merge(rect_at(i,(frame+1)%FRAMES)).merge(rect_at(i,posmod(frame-1,FRAMES)))
  guard_rects.append(r)
 if scene_kind=="registered": guard_rects.append(Rect2(0,80,60,48))
 var rates: Array[Vector2i] = [best_rate(0),best_rate(1),best_rate(2)]
 var work: float=0.0
 var pixels: float=0.0
 for y in range(img.get_height()):
  for x in range(img.get_width()):
   var r := world_tile(x,y,0 if static_map else frame)
   if static_map and camera_motion:
    r=Rect2(r.position-Vector2(4,0),r.size+Vector2(8,0))
   r=Rect2(r.position-margin,r.size+2.0*margin)
   var rate:=Vector2i.ONE
   if mode=="coarse": rate=Vector2i(maximum,maximum)
   elif mode=="calibration":
    # Intentionally unprotected asymmetric quadrants: detect encoding/orientation and ignored VRS.
    if x<img.get_width()/2 and y<img.get_height()/2: rate=Vector2i(maximum,maximum)
    if x>=img.get_width()/2 and y<img.get_height()/2: rate=Vector2i(1,2)
    if x<img.get_width()/2 and y>=img.get_height()/2: rate=Vector2i(2,1)
   else:
    var id: int=-1
    for j in range(REGIONS.size()):
     if REGIONS[j].encloses(r): id=j
    var protected_tile := id<0
    for g in guard_rects:
     if g.intersects(r): protected_tile=true
    if not protected_tile:
     rate=Vector2i(maximum,maximum) if mode=="fixed" else rates[id]
   img.set_pixel(x,y,encode(rate))
   var n: float=float(mini(tile_size,input_size.x-x*tile_size)*mini(tile_size,input_size.y-y*tile_size))
   pixels+=n
   work+=n/float(rate.x*rate.y)
 if tex==null:
  tex=ImageTexture.create_from_image(img)
  view.vrs_texture=tex
 else: tex.update(img)
 rate_work.append(work/pixels)
 map_cost.append(float(Time.get_ticks_usec()-t0)/1000.0)

func set_frame(f: int) -> void:
 camera.position.x=shift_at(f)*world_width/192.0
 for i in range(3): place(objects[i],rect_at(i,f),0.1+float(i)*0.1)
 for i in range(3):
  mats[i].set_shader_parameter("flash_phase",f if scene_kind=="registered" or scene_kind=="unregistered" else -1)
 if mode=="guard": make_map(f)

func median(a: Array[float]) -> float:
 if a.is_empty(): return 0.0
 var b:=a.duplicate()
 b.sort()
 return b[b.size()/2]

func _run() -> void:
 opt=parse()
 view=SubViewport.new()
 view.own_world_3d=true
 view.render_target_update_mode=SubViewport.UPDATE_ALWAYS
 root.add_child(view)
 mode=str(opt.get("mode","off"))
 scene_kind=str(opt.get("scene","palace"))
 tile_size=int(opt.get("tile","0"))
 maximum=int(opt.get("maxrate","2"))
 var scale:=float(opt.get("scale","1"))
 var fsr:=str(opt.get("fsr2","0"))=="1"
 var msaa:=str(opt.get("msaa","0"))=="1"
 camera_motion=str(opt.get("camera","0"))=="1"
 out_size=Vector2i(int(opt.get("width","1920")),int(opt.get("height","1080")))
 if out_size.x<64 or out_size.y<64 or not [1,2,4].has(maximum):
  fail("Invalid target dimensions or rate capability");return
 if not ["off","adaptive","static","fixed","guard","coarse","calibration"].has(mode):
  fail("Unknown mode");return
 if not ["palace","city","registered","unregistered","calibration"].has(scene_kind):
  fail("Unknown scene");return
 if fsr and msaa:
  fail("FSR2 and MSAA rows are separate");return
 if msaa and maximum>2:
  fail("4x4 optional rates prohibited with 4x MSAA");return
 if scale<=0.0 or scale>1.0 or (not fsr and scale!=1.0):
  fail("Scale must be 1 unless FSR2 enabled");return
 if mode!="off" and not [8,16].has(tile_size):
  fail("Pass externally verified hardware tile size 8 or16");return
 if mode!="off" and str(opt.get("capability_verified","0"))!="1":
  fail("External adapter capability and pinned driver tile compatibility required");return
 if mode!="off" and RenderingServer.get_current_rendering_driver_name()!=str(opt.get("backend","")):
  fail("Actual backend differs from externally verified backend");return
 if mode!="off" and str(opt.get("backend",""))=="d3d12" and tile_size==16:
  fail("Pinned D3D12 driver min16/max8 mismatch: do not interpret map before independent fix");return
 input_size=Vector2i(maxi(1,int(float(out_size.x)*scale)),maxi(1,int(float(out_size.y)*scale)))
 world_width=128.0*float(out_size.x)/float(out_size.y)
 view.size=out_size
 view.use_taa=false
 view.use_debanding=false
 view.screen_space_aa=Viewport.SCREEN_SPACE_AA_DISABLED
 if msaa: view.msaa_3d=Viewport.MSAA_4X
 if fsr:
  view.scaling_3d_mode=Viewport.SCALING_3D_MODE_FSR2
  view.scaling_3d_scale=scale
 camera=Camera3D.new()
 camera.projection=Camera3D.PROJECTION_ORTHOGONAL
 camera.size=128.0
 camera.position=Vector3(0,0,5)
 view.add_child(camera)
 camera.current=true
 var env_node:=WorldEnvironment.new()
 var env:=Environment.new()
 env.background_mode=Environment.BG_COLOR
 env.background_color=Color(0.1,0.12,0.15)
 env.tonemap_mode=Environment.TONE_MAPPER_LINEAR
 env_node.environment=env
 view.add_child(env_node)
 shader_resource=load("res://scene.gdshader") as Shader
 for j in range(3): add_mesh(j,REGIONS[j],0)
 for j in range(3): objects.append(add_mesh(j+3,rect_at(j,0),0.1+float(j)*0.1,j==0))
 if mode=="adaptive":
  # A fresh process + project override ensures cached C++ threshold is initialized correctly.
  if not ClassDB.class_get_integer_constant_list("Viewport").has("VRS_ADAPTIVE"):
   fail("Target engine lacks VRS_ADAPTIVE; build pinned Mathdot rather than stock Godot");return
  view.set("vrs_mode",ClassDB.class_get_integer_constant("Viewport","VRS_ADAPTIVE"))
  view.vrs_update_mode=Viewport.VRS_UPDATE_ALWAYS
 elif mode!="off":
  img=Image.create(ceili(float(input_size.x)/float(tile_size)),ceili(float(input_size.y)/float(tile_size)),false,Image.FORMAT_RGBA8)
  view.vrs_mode=Viewport.VRS_TEXTURE
  view.vrs_update_mode=Viewport.VRS_UPDATE_ALWAYS if mode=="guard" else Viewport.VRS_UPDATE_ONCE
  make_map(0)
 var setup_ms:=median(map_cost)
 var setup_work:=median(rate_work)
 RenderingServer.viewport_set_measure_render_time(view.get_viewport_rid(),true)
 for k in range(54):
  set_frame(k%FRAMES)
  await RenderingServer.frame_post_draw
 map_cost.clear()
 rate_work.clear()
 var times: Array[float]=[]
 var cycles:=int(opt.get("cycles","8"))
 if cycles<1:
  fail("cycles must be positive");return
 for k in range(cycles*FRAMES):
  set_frame(k%FRAMES)
  await RenderingServer.frame_post_draw
  times.append(RenderingServer.viewport_get_measured_render_time_gpu(view.get_viewport_rid()))
 var map_ms:=median(map_cost)
 var work:=median(rate_work) if not rate_work.is_empty() else setup_work
 var out_dir:=str(opt.get("out","user://vrs_acceptance"))
 DirAccess.make_dir_recursive_absolute(out_dir)
 # Separate readback cycle; timings above never include PNG readback.
 for k in range(FRAMES):
  set_frame(k)
  await RenderingServer.frame_post_draw
  var pic:=view.get_texture().get_image()
  if pic==null or pic.is_empty() or pic.get_size()!=out_size:
   fail("No rendered image; headless dummy is not a hardware test");return
  if pic.save_png(out_dir+"/frame_%02d.png"%k)!=OK:
   fail("PNG write failed");return
  if img!=null and mode=="guard": img.save_png(out_dir+"/map_%02d.png"%k)
 var rd:=RenderingServer.get_rendering_device()
 var data: Dictionary={"mode":mode,"scene":scene_kind,"tile":tile_size,"maxrate":maximum,"width":out_size.x,"height":out_size.y,"input_assumed":str(input_size),"fsr2_requested":fsr,"scale":scale,"msaa":msaa,"camera":camera_motion,"threshold":ProjectSettings.get_setting("rendering/vrs/adaptive_threshold"),"adapter":RenderingServer.get_video_adapter_name(),"driver":RenderingServer.get_current_rendering_driver_name(),"gpu_median_ms":median(times),"gpu_ms":times,"map_cpu_median_ms":map_ms,"map_setup_cpu_ms":setup_ms,"rate_map_area_proxy":work,"rd_tile_binding":rd!=null and rd.has_method("vrs_get_texel_size")}
 if img!=null:
  img.save_png(out_dir+"/map_last.png")
  data["rate_map_size"]=str(img.get_size())
 var file:=FileAccess.open(out_dir+"/timings.json",FileAccess.WRITE)
 if file==null:
  fail("Could not write timings");return
 file.store_string(JSON.stringify(data,"  "))
 print(JSON.stringify(data))
 quit()
