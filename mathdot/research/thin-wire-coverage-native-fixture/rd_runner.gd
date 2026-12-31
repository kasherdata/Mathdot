extends SceneTree
# Isolated RenderingDevice draw/readback diagnostic; independent of scene renderer.
const Mask=preload("res://mask_data.gd")
const SIDE:=64
var rd:RenderingDevice
var keep:Array[RID]=[]
var opts:={"kind":"wire","mode":"explicit_dither","samples":"8","test":"wire","frames":"2","reverse":"0","size":"33.6","bc3":"0","out":""}
func _initialize()->void:call_deferred("run")
func own(id:RID)->RID:
 assert(id.is_valid(),"invalid RD resource")
 keep.append(id);return id
func sample_enum(n:int)->int:return RenderingDevice.TEXTURE_SAMPLES_8 if n==8 else RenderingDevice.TEXTURE_SAMPLES_4
func uniform(binding:int,type:int,ids:Array[RID])->RDUniform:
 var u:=RDUniform.new();u.binding=binding;u.uniform_type=type
 for id in ids:u.add_id(id)
 return u
func texture_from_image(im:Image)->RID:
 var f:=RDTextureFormat.new();f.width=im.get_width();f.height=im.get_height();f.mipmaps=im.get_mipmap_count()+1
 match im.get_format():
  Image.FORMAT_RH:f.format=RenderingDevice.DATA_FORMAT_R16_SFLOAT
  Image.FORMAT_RGBA8:f.format=RenderingDevice.DATA_FORMAT_R8G8B8A8_UNORM
  Image.FORMAT_DXT5:f.format=RenderingDevice.DATA_FORMAT_BC3_UNORM_BLOCK
  _:push_error("unexpected source format");return RID()
 f.usage_bits=RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT
 if not rd.texture_is_format_supported_for_usage(f.format,f.usage_bits):return RID()
 return own(rd.texture_create(f,RDTextureView.new(),[im.get_data()]))
func target(fmt:int,usage:int,samples:int)->RID:
 var f:=RDTextureFormat.new();f.format=fmt;f.width=SIDE;f.height=SIDE;f.usage_bits=usage
 f.samples=RenderingDevice.TEXTURE_SAMPLES_1 if samples==1 else sample_enum(samples)
 if not rd.texture_is_format_supported_for_usage(fmt,usage):return RID()
 var tex:=rd.texture_create(f,RDTextureView.new())
 if tex.is_valid():keep.append(tex)
 return tex
func sampler()->RID:
 var f:=RDSamplerState.new()
 f.min_filter=RenderingDevice.SAMPLER_FILTER_LINEAR;f.mag_filter=RenderingDevice.SAMPLER_FILTER_LINEAR;f.mip_filter=RenderingDevice.SAMPLER_FILTER_LINEAR
 f.repeat_u=RenderingDevice.SAMPLER_REPEAT_MODE_REPEAT;f.repeat_v=RenderingDevice.SAMPLER_REPEAT_MODE_REPEAT
 return own(rd.sampler_create(f))
func compile_raster(explicit:bool)->RID:
 var s:=RDShaderSource.new()
 s.source_vertex=FileAccess.get_file_as_string("res://mask.vert.glsl")
 s.source_fragment=FileAccess.get_file_as_string("res://mask.frag.glsl")
 if explicit:s.source_fragment=s.source_fragment.replace("#version 450","#version 450\n#define EXPLICIT_MASK")
 var sp:=rd.shader_compile_spirv_from_source(s)
 for stage in [RenderingDevice.SHADER_STAGE_VERTEX,RenderingDevice.SHADER_STAGE_FRAGMENT]:
  var msg:=sp.get_stage_compile_error(stage)
  if not msg.is_empty():push_error(msg);return RID()
 var id:=rd.shader_create_from_spirv(sp)
 if id.is_valid():keep.append(id)
 return id
func compile_read()->RID:
 var s:=RDShaderSource.new();s.source_compute=FileAccess.get_file_as_string("res://read_samples.comp.glsl")
 var sp:=rd.shader_compile_spirv_from_source(s)
 var msg:=sp.get_stage_compile_error(RenderingDevice.SHADER_STAGE_COMPUTE)
 if not msg.is_empty():push_error(msg);return RID()
 var id:=rd.shader_create_from_spirv(sp)
 if id.is_valid():keep.append(id)
 return id
func pipeline(sh:RID,fb:RID,n:int,hardware_a2c:bool,blend:bool,alpha_one:bool,depth:bool)->RID:
 var rast:=RDPipelineRasterizationState.new();rast.cull_mode=RenderingDevice.POLYGON_CULL_DISABLED
 var ms:=RDPipelineMultisampleState.new();ms.sample_count=sample_enum(n)
 ms.enable_alpha_to_coverage=hardware_a2c;ms.enable_alpha_to_one=alpha_one
 var ds:=RDPipelineDepthStencilState.new();ds.enable_depth_test=true;ds.enable_depth_write=depth;ds.depth_compare_operator=RenderingDevice.COMPARE_OP_LESS
 var att:=RDPipelineColorBlendStateAttachment.new();att.enable_blend=blend
 if blend:
  att.color_blend_op=RenderingDevice.BLEND_OP_ADD;att.alpha_blend_op=RenderingDevice.BLEND_OP_ADD
  att.src_color_blend_factor=RenderingDevice.BLEND_FACTOR_SRC_ALPHA;att.dst_color_blend_factor=RenderingDevice.BLEND_FACTOR_ONE_MINUS_SRC_ALPHA
  att.src_alpha_blend_factor=RenderingDevice.BLEND_FACTOR_ONE;att.dst_alpha_blend_factor=RenderingDevice.BLEND_FACTOR_ZERO
 var cb:=RDPipelineColorBlendState.new();cb.attachments=[att]
 var id:=rd.render_pipeline_create(sh,rd.framebuffer_get_format(fb),RenderingDevice.INVALID_FORMAT_ID,RenderingDevice.RENDER_PRIMITIVE_TRIANGLES,rast,ms,ds,cb)
 if id.is_valid():keep.append(id)
 return id
func params(center:Vector2,size:float,angle:float,lod:float,repeats:float,constant:float,z:float,tint:Color,mode:int,n:int,seed:int,alpha_channel:bool,cutoff:float)->PackedByteArray:
 var b:=PackedByteArray();b.resize(80)
 var f:=[center.x,center.y,size,angle,lod,repeats,constant,z,tint.r,tint.g,tint.b,tint.a]
 for i in f.size():b.encode_float(i*4,float(f[i]))
 b.encode_u32(48,mode);b.encode_u32(52,n);b.encode_u32(56,seed);b.encode_u32(60,int(alpha_channel))
 b.encode_float(64,float(SIDE));b.encode_float(68,float(SIDE));b.encode_float(72,cutoff);b.encode_float(76,0.)
 return b
func draw(list:int,pipe:RID,uni:RID,b:PackedByteArray)->void:
 rd.draw_list_bind_render_pipeline(list,pipe)
 rd.draw_list_bind_uniform_set(list,uni,0)
 rd.draw_list_set_push_constant(list,b,b.size())
 rd.draw_list_draw(list,false,1,6)
func write(path:String,data:PackedByteArray)->void:
 var f:=FileAccess.open(path,FileAccess.WRITE)
 assert(f!=null)
 f.store_buffer(data);f.close()
func source_uniform(sh:RID,samp:RID,tex:RID)->RID:
 var u:Array[RDUniform]=[uniform(0,RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE,[samp,tex])]
 return own(rd.uniform_set_create(u,sh,0))
func run()->void:
 for arg in OS.get_cmdline_user_args():
  var p=arg.split("=",false,1)
  if p.size()==2 and opts.has(p[0]):opts[p[0]]=p[1]
 var mode:String=opts.mode
 var test:String=opts.test
 var n:=int(opts.samples)
 var out:String=opts.out
 var size:=float(opts.size)
 var table:={"hard_native":0,"hard_area":0,"hard_plain":0,"explicit_nearest":1,"explicit_dither":2,"hw_noblend":3,"hw_blend":4,"hw_one":5,"hw_no_depth":4,"explicit_same_phase":7}
 if not table.has(mode) or not (n in [4,8]) or out.is_empty() or not out.is_absolute_path() or not (test in ["swatch","wire","overlap","overlap_constant","shadow_proxy"]):
  push_error("Invalid mode, samples, test or absolute output directory");quit(2);return
 if not ClassDB.class_exists("MathdotCoverageMask"):
  push_error("requires current Mathdot native module");quit(3);return
 rd=RenderingServer.create_local_rendering_device()
 if rd==null:
  push_error("No local RenderingDevice");quit(4);return
 var hard:=mode.begins_with("hard_")
 var explicit:=mode.begins_with("explicit_")
 var hw:=mode.begins_with("hw_")
 var bc3:=opts.bc3=="1"
 if bc3 and (not hard or not Mask.bc3_supported(rd)):
  push_error("BC3 unsupported or invalid mode");quit(5);return
 var d:=Mask.info(opts.kind)
 var rdata:=Mask.info("wire_shift")
 var alpha_mode:="native" if mode=="hard_native" else "area" if mode=="hard_area" else "plain"
 var a:Image=Mask.alpha_image(d,alpha_mode,bc3) if hard else Mask.coverage_image(d)
 var b:Image=Mask.alpha_image(rdata,alpha_mode,bc3) if hard else Mask.coverage_image(rdata)
 var ta:=texture_from_image(a);var tb:=texture_from_image(b)
 if not ta.is_valid() or not tb.is_valid():
  push_error("source texture format unavailable");quit(5);return
 var color:=target(RenderingDevice.DATA_FORMAT_R16G16B16A16_SFLOAT,RenderingDevice.TEXTURE_USAGE_COLOR_ATTACHMENT_BIT|RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT|RenderingDevice.TEXTURE_USAGE_CAN_COPY_FROM_BIT,n)
 var depth:=target(RenderingDevice.DATA_FORMAT_D32_SFLOAT,RenderingDevice.TEXTURE_USAGE_DEPTH_STENCIL_ATTACHMENT_BIT|RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT,n)
 var resolved:=target(RenderingDevice.DATA_FORMAT_R16G16B16A16_SFLOAT,RenderingDevice.TEXTURE_USAGE_CAN_COPY_TO_BIT|RenderingDevice.TEXTURE_USAGE_CAN_COPY_FROM_BIT,1)
 if not color.is_valid() or not depth.is_valid() or not resolved.is_valid():
  push_error("MSAA requested color/depth/resolve resource unavailable; no silent lower sample count");quit(5);return
 var fb:=own(rd.framebuffer_create([color,depth]))
 var shader:=compile_raster(explicit)
 var solid_shader:=compile_raster(false)
 var read_shader:=compile_read()
 if not shader.is_valid() or not solid_shader.is_valid() or not read_shader.is_valid():
  push_error("native shader compilation failed");quit(6);return
 var pipe:=pipeline(shader,fb,n,hw,hw and mode!="hw_noblend",mode=="hw_one",mode!="hw_no_depth")
 var solid_pipe:=pipeline(solid_shader,fb,n,false,false,false,true)
 if not pipe.is_valid() or not solid_pipe.is_valid():
  push_error("pipeline refused; alpha-to-one or sample mask may be unsupported, no substitution");quit(6);return
 var samp:=sampler()
 var ua:=source_uniform(shader,samp,ta);var ub:=source_uniform(shader,samp,tb)
 var us:=source_uniform(solid_shader,samp,ta)
 var record_size:=SIDE*SIDE*n*32
 var records:=own(rd.storage_buffer_create(record_size))
 var ru:Array[RDUniform]=[uniform(0,RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE,[samp,color]),uniform(1,RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE,[samp,depth]),uniform(2,RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER,[records])]
 var read_set:=own(rd.uniform_set_create(ru,read_shader,0))
 var cp:=own(rd.compute_pipeline_create(read_shader))
 var rp:=PackedByteArray();rp.resize(16)
 rp.encode_u32(0,SIDE);rp.encode_u32(4,SIDE);rp.encode_u32(8,n);rp.encode_u32(12,0)
 var err:=DirAccess.make_dir_recursive_absolute(out)
 assert(err==OK or err==ERR_ALREADY_EXISTS)
 var frame_count:=1 if test in ["swatch","overlap_constant"] else int(opts.frames)
 var draw_mode:=int(table[mode]);var lod:=max(0.,log(512./size)/log(2.))
 var names:Array[String]=[]
 print("RD diagnostic device=",rd.get_device_name()," mode=",mode," samples=",n," test=",test," bc3=",bc3)
 for i in frame_count:
  var list:=rd.draw_list_begin(fb,RenderingDevice.DRAW_CLEAR_COLOR_0|RenderingDevice.DRAW_CLEAR_DEPTH,PackedColorArray([Color(0,0,0,0)]),1.0)
  var center:=Vector2(SIDE/2.,SIDE/2.)-Vector2(fposmod(i*.7549,1),fposmod(i*.5698,1))
  if test=="swatch":
   var vals:=[0.,.01,.0625,.125,.136,.25,.5,.75,1.]
   for j in vals.size():
    var c:=Vector2(10+(j%3)*22,10+int(j/3.0)*22)
    draw(list,pipe,ua,params(c,18.,0.,0.,1.,vals[j],.2,Color.WHITE,draw_mode,n,137,hard,float(d.threshold)))
  elif test=="overlap" or test=="overlap_constant":
   var constant:=-1. if test=="overlap" else .5
   var extent:=size if test=="overlap" else 64.
   var angle:=.12 if test=="overlap" else 0.
   var ca:=center if test=="overlap" else Vector2(32,32)
   var cb:=center+Vector2(.35,-.25) if test=="overlap" else Vector2(32,32)
   var fa:=params(ca,extent,angle,lod,2.,constant,.2,Color.RED,draw_mode,n,137,hard,float(d.threshold))
   var rb:=params(cb,extent,-angle,lod,2.,constant,.6,Color.GREEN,draw_mode,n,977,hard,float(rdata.threshold))
   if opts.reverse=="1":draw(list,pipe,ua,fa);draw(list,pipe,ub,rb)
   else:draw(list,pipe,ub,rb);draw(list,pipe,ua,fa)
   if test=="overlap":
    # Opaque middle depth control drawn last; correct per-sample depth must occlude rear, not front.
    draw(list,solid_pipe,us,params(Vector2(32,32),8.,0.,0.,1.,1.,.4,Color.BLUE,6,n,0,false,.5))
  else:
   # shadow_proxy is only hypothetical multisampled light-space caster readback, not native shadow map.
   draw(list,pipe,ua,params(center,size,.12,lod,2.,-1.,.2,Color.WHITE,draw_mode,n,137,hard,float(d.threshold)))
  rd.draw_list_end();rd.submit();rd.sync()
  var resolve_err:=rd.texture_resolve_multisample(color,resolved)
  if resolve_err!=OK:push_error("Resolve failed");quit(7);return
  var cl:=rd.compute_list_begin()
  rd.compute_list_bind_compute_pipeline(cl,cp)
  rd.compute_list_bind_uniform_set(cl,read_set,0)
  rd.compute_list_set_push_constant(cl,rp,16)
  rd.compute_list_dispatch(cl,SIDE>>3,SIDE>>3,1)
  rd.compute_list_end();rd.submit();rd.sync()
  var raw:=rd.buffer_get_data(records)
  var resolve_raw:=rd.texture_get_data(resolved,0)
  assert(raw.size()==record_size and resolve_raw.size()==SIDE*SIDE*8,"readback size mismatch")
  var name:="%s-%s-s%d-%s-size%s-bc%s-rev%s-f%02d"%[opts.kind,test,n,mode,str(size),opts.bc3,opts.reverse,i]
  write(out.path_join(name+".samples.f32"),raw)
  write(out.path_join(name+".resolved.rgba16f"),resolve_raw)
  names.append(name)
 var manifest:={"device":rd.get_device_name(),"samples":n,"width":SIDE,"height":SIDE,"mode":mode,"test":test,"kind":opts.kind,"reverse":opts.reverse,"bc3":bc3,"files":names,"mask_SHA":Mask.digest(a.get_data()),"rear_SHA":Mask.digest(b.get_data()),"record_layout":"RGBA f32 + depth/sample_id/sample_count/1 f32"}
 var mf:=FileAccess.open(out.path_join(names[0]+".manifest.json"),FileAccess.WRITE)
 assert(mf!=null);mf.store_string(JSON.stringify(manifest,"  "));mf.close()
 while not keep.is_empty():rd.free_rid(keep.pop_back())
 print("RD readbacks complete, verify all samples and driver logs; submit/sync/readback is not GPU timing.")
 quit()
