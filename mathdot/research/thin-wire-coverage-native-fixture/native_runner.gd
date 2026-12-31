extends SceneTree
# Disposable native Forward+ diagnostic. No production settings or engine edits.
const Mask=preload("res://mask_data.gd")
const SIDE:=128
var vp:SubViewport
var world:Node3D
var cam:Camera3D
var opts:= {"kind":"wire","mode":"area","samples":"8","test":"single","frames":"2","size":"33.6","bc3":"0","reverse":"0","out":""}
func _initialize()->void:call_deferred("run")
func native_material(d:Dictionary,mode:String,tint:Color,bc3:bool)->StandardMaterial3D:
 var mat:=StandardMaterial3D.new()
 mat.albedo_color=tint
 mat.albedo_texture=ImageTexture.create_from_image(Mask.alpha_image(d,mode,bc3))
 mat.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
 mat.alpha_scissor_threshold=float(d.threshold)
 mat.alpha_antialiasing_mode=BaseMaterial3D.ALPHA_ANTIALIASING_OFF
 mat.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
 mat.cull_mode=BaseMaterial3D.CULL_DISABLED
 mat.texture_filter=BaseMaterial3D.TEXTURE_FILTER_LINEAR if mode=="reference" else BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
 mat.uv1_scale=Vector3(2,2,2)
 return mat
func coverage_material(d:Dictionary,mode:String,tint:Color,samples:int,size:float,constant:float=-1.)->ShaderMaterial:
 var mat:=ShaderMaterial.new()
 var sh:=Shader.new()
 var one:=mode!="coverage_plain"
 var prepass:=mode=="coverage_one_prepass"
 var depthmode:="depth_draw_opaque" if mode=="coverage_one_opaque_depth" else "depth_draw_always"
 var use_manual:=mode=="coverage_one_manual"
 var round_count:=mode=="coverage_one_round"
 var modes:="unshaded,cull_disabled,"+depthmode+","+("alpha_to_coverage_and_one" if one else "alpha_to_coverage")
 if prepass:modes+=",depth_prepass_alpha"
 var helper:=""
 if use_manual:helper=str(ClassDB.class_call_static("MathdotCoverageMask","get_shader_code"))
 var expr:="mathdot_coverage_mask_sample(coverage_tex, UV*2.0, fixture_lod)" if use_manual else "texture(coverage_tex,UV*2.0).r"
 var shader_code="shader_type spatial;\nrender_mode "+modes+";\n"+"""
 uniform sampler2D coverage_tex : filter_linear_mipmap, repeat_enable;
 uniform vec3 tint : source_color=vec3(1.0);
 uniform float fixed_alpha=-1.0;
 uniform float fixture_lod=0.0;
 uniform float sample_count=8.0;
 float ordered_rank(ivec2 p) {
  uvec2 q=uvec2(p)&uvec2(7u);
  uint x=q.x,y=q.y;
  uint a=(((x^y)&1u)*2u)+(y&1u);
  x>>=1u;y>>=1u;
  uint b=(((x^y)&1u)*2u)+(y&1u);
  x>>=1u;y>>=1u;
  uint c=(((x^y)&1u)*2u)+(y&1u);
  return (float(a*16u+b*4u+c)+0.5)/64.0;
 }
 """+helper+"\nvoid fragment(){\n float c=clamp(fixed_alpha>=0.0?fixed_alpha:"+expr+",0.0,1.0);\n"
 if round_count:shader_code+=" float z=c*sample_count; c=(floor(z)+(ordered_rank(ivec2(FRAGCOORD.xy))<fract(z)?1.0:0.0))/sample_count;\n"
 # No ALPHA_SCISSOR_THRESHOLD, ALPHA_HASH_SCALE, ALPHA_ANTIALIASING_EDGE or ALPHA_TEXTURE_COORDINATE.
 # Native transparent blend + alpha-to-one behavior must be measured; no per-sample count access.
 shader_code+=" ALBEDO=tint; ALPHA=c;\n}"
 sh.code=shader_code
 mat.shader=sh
 mat.set_shader_parameter("coverage_tex",ImageTexture.create_from_image(Mask.coverage_image(d)))
 mat.set_shader_parameter("tint",Vector3(tint.r,tint.g,tint.b))
 mat.set_shader_parameter("fixed_alpha",constant)
 mat.set_shader_parameter("fixture_lod",max(0.,log(512./size)/log(2.)))
 mat.set_shader_parameter("sample_count",float(samples))
 return mat
func mesh_quad(size:Vector2,pos:Vector3,mat:Material,rot:float=0.)->MeshInstance3D:
 var q:=QuadMesh.new()
 q.size=size
 var m:=MeshInstance3D.new()
 m.mesh=q
 m.material_override=mat
 m.position=pos
 m.rotation.z=rot
 world.add_child(m)
 return m
func color_material(tint:Color,lit:bool=false)->StandardMaterial3D:
 var mat:=StandardMaterial3D.new()
 mat.albedo_color=tint
 mat.cull_mode=BaseMaterial3D.CULL_DISABLED
 if not lit:mat.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
 mat.roughness=1.0
 mat.metallic=0.0
 mat.metallic_specular=0.0
 return mat
func run()->void:
 for arg in OS.get_cmdline_user_args():
  var p=arg.split("=",false,1)
  if p.size()==2 and opts.has(p[0]):opts[p[0]]=p[1]
 var mode:String=opts.mode
 var test:String=opts.test
 var samples:=int(opts.samples)
 var size:=float(opts.size)
 var out:String=opts.out
 if out.is_empty() or not out.is_absolute_path() or not (samples in [1,4,8]) or not (test in ["single","constant","overlap","shadow","shadow_clear"]):
  push_error("Provide absolute out dir; samples 1/4/8; test single/constant/overlap/shadow/shadow_clear")
  quit(2);return
 if not ClassDB.class_exists("MathdotCoverageMask"):
  push_error("This is not the current Mathdot build")
  quit(3);return
 var rd:=RenderingServer.get_rendering_device()
 if rd==null:
  push_error("No RenderingDevice, no hardware claim")
  quit(4);return
 var cov:=mode.begins_with("coverage_")
 if cov and not (mode in ["coverage_plain","coverage_one","coverage_one_round","coverage_one_manual","coverage_one_opaque_depth","coverage_one_prepass"]):
  push_error("Unknown coverage mode");quit(2);return
 if test=="constant" and not cov:
  push_error("Constant swatches are coverage-mode controls");quit(2);return
 var bc3:=opts.bc3=="1"
 if bc3 and (cov or mode=="reference" or not Mask.bc3_supported(rd)):
  push_error("BC3 source path unavailable/refused (no coverage or reference transcode)");quit(5);return
 if mode=="reference":samples=1
 if cov and samples==1:print("NEGATIVE: single-sample native A2C is not a coverage-count route")
 var d:=Mask.info(opts.kind)
 var err:=DirAccess.make_dir_recursive_absolute(out)
 assert(err==OK or err==ERR_ALREADY_EXISTS)
 vp=SubViewport.new()
 vp.size=Vector2i(SIDE*8,SIDE*8) if mode=="reference" else Vector2i(SIDE,SIDE)
 vp.own_world_3d=true
 vp.render_target_update_mode=SubViewport.UPDATE_ALWAYS
 vp.msaa_3d=Viewport.MSAA_8X if samples==8 else Viewport.MSAA_4X if samples==4 else Viewport.MSAA_DISABLED
 vp.use_taa=false
 vp.screen_space_aa=Viewport.SCREEN_SPACE_AA_DISABLED
 root.add_child(vp)
 world=Node3D.new();vp.add_child(world)
 cam=Camera3D.new()
 cam.projection=Camera3D.PROJECTION_ORTHOGONAL
 cam.size=float(SIDE)
 cam.position=Vector3(0,0,10)
 cam.near=0.1;cam.far=40.
 world.add_child(cam);cam.current=true
 var env:=Environment.new()
 env.background_mode=Environment.BG_COLOR
 env.background_color=Color.BLACK
 env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
 env.ambient_light_color=Color.BLACK
 env.ambient_light_energy=0.
 env.tonemap_mode=Environment.TONE_MAPPER_LINEAR
 var we:=WorldEnvironment.new();we.environment=env;world.add_child(we)
 var layers:Array[MeshInstance3D]=[]
 if test=="constant":
  var vals:=[0.,.01,.0625,.125,.136,.25,.5,.75,1.]
  for i in vals.size():
   var mat:=coverage_material(d,mode,Color.WHITE,samples,32.,vals[i])
   mesh_quad(Vector2(28,28),Vector3((i%3-1)*36,(1-int(i/3.0))*36,0),mat)
 elif test=="shadow" or test=="shadow_clear":
  var light:=DirectionalLight3D.new()
  light.shadow_enabled=true;light.light_energy=1.0
  light.directional_shadow_mode=DirectionalLight3D.SHADOW_ORTHOGONAL
  light.directional_shadow_max_distance=30.
  light.shadow_bias=.01
  world.add_child(light)
  mesh_quad(Vector2(100,100),Vector3(0,0,-2),color_material(Color.WHITE,true))
  if test=="shadow":
   var mat:Material=coverage_material(d,mode,Color.WHITE,samples,size) if cov else native_material(d,mode,Color.WHITE,bc3)
   var caster:=mesh_quad(Vector2(size,size),Vector3(0,0,0),mat,.12)
   caster.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
   layers.append(caster)
 else:
  var front:Material=coverage_material(d,mode,Color.RED if test=="overlap" else Color.WHITE,samples,size) if cov else native_material(d,mode,Color.RED if test=="overlap" else Color.WHITE,bc3)
  var f:=mesh_quad(Vector2(size,size),Vector3(0,0,.5),front,.12)
  layers.append(f)
  if test=="overlap":
   var rear_d:=Mask.info("wire_shift")
   var rear:Material=coverage_material(rear_d,mode,Color.GREEN,samples,size) if cov else native_material(rear_d,mode,Color.GREEN,bc3)
   var r:=mesh_quad(Vector2(size,size),Vector3(.35,-.25,0),rear,-.12)
   layers.append(r)
   front.render_priority=1 if opts.reverse=="0" else -1
   rear.render_priority=-1 if opts.reverse=="0" else 1
   # Opaque blue foreground-to-rear depth blocker in between their Z depths.
   mesh_quad(Vector2(6,size+4),Vector3(0,0,.25),color_material(Color.BLUE))
 print("native diagnostic device=",rd.get_device_name()," mode=",mode," test=",test," samples=",samples," size=",size," bc3=",bc3," reverse=",opts.reverse)
 var frame_count:=1 if test in ["constant","shadow_clear"] else int(opts.frames)
 for i in frame_count:
  var shift:=Vector2(fposmod(i*.7549,1),fposmod(i*.5698,1))
  cam.position.x=shift.x;cam.position.y=shift.y
  for _wait in 4:await RenderingServer.frame_post_draw
  var im:=vp.get_texture().get_image()
  assert(im!=null and im.get_width()==vp.size.x,"native readback absent")
  var name:="%s-%s-s%d-%s-size%s-bc%s-rev%s-f%02d.png"%[opts.kind,test,samples,mode,str(size),opts.bc3,opts.reverse,i]
  var save_err:=im.save_png(out.path_join(name))
  assert(save_err==OK)
  print("saved ",name)
 # GPU render/shader validation errors must be checked in log; pictures not proof of mask semantics.
 quit()
