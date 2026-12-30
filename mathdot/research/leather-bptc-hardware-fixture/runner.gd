extends SceneTree
# Disposable local RD test, never run in a live game project.
var rd: RenderingDevice
const SIZE=256
var keep: Array[RID]=[]
func own(x: RID)->RID:
 assert(x.is_valid())
 keep.append(x)
 return x
func fmt(s: String)->int:
 match s:
  "R16G16B16A16_SFLOAT": return RenderingDevice.DATA_FORMAT_R16G16B16A16_SFLOAT
  "BC7_SRGB_BLOCK": return RenderingDevice.DATA_FORMAT_BC7_SRGB_BLOCK
  "BC7_UNORM_BLOCK": return RenderingDevice.DATA_FORMAT_BC7_UNORM_BLOCK
  "BC1_RGB_SRGB_BLOCK": return RenderingDevice.DATA_FORMAT_BC1_RGB_SRGB_BLOCK
  "BC1_RGB_UNORM_BLOCK": return RenderingDevice.DATA_FORMAT_BC1_RGB_UNORM_BLOCK
  "BC5_UNORM_BLOCK": return RenderingDevice.DATA_FORMAT_BC5_UNORM_BLOCK
 return -1
func supported(s: String)->bool:
 return rd.texture_is_format_supported_for_usage(fmt(s), RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT)
func texture(meta: Dictionary, root: String)->RID:
 var bytes=FileAccess.get_file_as_bytes(root.path_join(meta.file))
 assert(bytes.size()==int(meta.bytes))
 var hc=HashingContext.new()
 hc.start(HashingContext.HASH_SHA256)
 hc.update(bytes)
 assert(hc.finish().hex_encode()==meta.sha256)
 var f=RDTextureFormat.new()
 f.format=fmt(meta.format)
 f.width=int(meta.width)
 f.height=int(meta.width)
 f.mipmaps=int(meta.mips)
 f.usage_bits=RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT
 return own(rd.texture_create(f,RDTextureView.new(),[bytes]))
func output()->RID:
 var f=RDTextureFormat.new()
 f.format=RenderingDevice.DATA_FORMAT_R16G16B16A16_SFLOAT
 f.width=SIZE
 f.height=SIZE
 f.usage_bits=RenderingDevice.TEXTURE_USAGE_STORAGE_BIT|RenderingDevice.TEXTURE_USAGE_CAN_COPY_FROM_BIT
 return own(rd.texture_create(f,RDTextureView.new()))
func sampler(aniso: float, repeat: bool)->RID:
 var ss=RDSamplerState.new()
 ss.mag_filter=RenderingDevice.SAMPLER_FILTER_LINEAR
 ss.min_filter=RenderingDevice.SAMPLER_FILTER_LINEAR
 ss.mip_filter=RenderingDevice.SAMPLER_FILTER_LINEAR
 ss.use_anisotropy=aniso>1
 ss.anisotropy_max=aniso
 if repeat:
  ss.repeat_u=RenderingDevice.SAMPLER_REPEAT_MODE_REPEAT
  ss.repeat_v=RenderingDevice.SAMPLER_REPEAT_MODE_REPEAT
 else:
  ss.repeat_u=RenderingDevice.SAMPLER_REPEAT_MODE_CLAMP_TO_EDGE
  ss.repeat_v=RenderingDevice.SAMPLER_REPEAT_MODE_CLAMP_TO_EDGE
 return own(rd.sampler_create(ss))
func uniform(binding: int, type: int, ids: Array[RID])->RDUniform:
 var u=RDUniform.new()
 u.binding=binding
 u.uniform_type=type
 for id in ids: u.add_id(id)
 return u
func shader(defines: String)->RID:
 var src=RDShaderSource.new()
 src.source_compute=FileAccess.get_file_as_string("res://material.comp.glsl").replace("#version 450","#version 450\n"+defines)
 var spirv=rd.shader_compile_spirv_from_source(src)
 var err=spirv.get_stage_compile_error(RenderingDevice.SHADER_STAGE_COMPUTE)
 assert(err.is_empty(),err)
 return own(rd.shader_create_from_spirv(spirv))
func params(seed: int, extent: float, foreshorten: float, angle: float, pan: float, light_angle: float, light_z: float, derivative_scale: float)->PackedByteArray:
 var a=PackedByteArray()
 a.resize(56)
 for j in range(3): a.encode_float(j*4,[128.,32.,8.][j])
 a.encode_u32(12,32)
 a.encode_u32(16,seed)
 a.encode_u32(20,SIZE)
 a.encode_u32(24,SIZE)
 for j in range(7): a.encode_float(28+4*j,[extent,foreshorten,angle,pan,light_angle,light_z,derivative_scale][j])
 return a
func descriptor(m: Dictionary, normal: bool)->RID:
 var f=PackedFloat32Array()
 var scale=m.normal_scale if normal else m.scale
 var center=m.normal_center if normal else m.center
 for x in scale: f.append(float(x))
 for x in center: f.append(float(x))
 for j in range(8): f.append(0.0)
 for r in m.coefficient:
  for x in r: f.append(0.0 if normal else float(x))
 var b=f.to_byte_array()
 assert(b.size()==144)
 return own(rd.uniform_buffer_create(b.size(),b))
func write_result(path: String, tex: RID)->void:
 var f=FileAccess.open(path,FileAccess.WRITE)
 assert(f!=null)
 f.store_buffer(rd.texture_get_data(tex,0))
 f.close()
func _initialize()->void:
 call_deferred("run")
func run()->void:
 var args=OS.get_cmdline_user_args()
 if args.size()<2 or args.size()>3:
  print("Expected -- <fixture-data-dir> <output-dir> [full]")
  quit(2)
  return
 rd=RenderingServer.create_local_rendering_device()
 if rd==null:
  print("No local RenderingDevice; do not claim GPU test")
  quit(3)
  return
 var full=args.size()==3 and args[2]=="full"
 var root=args[0]
 var out=args[1]
 DirAccess.make_dir_recursive_absolute(out)
 var m: Dictionary=JSON.parse_string(FileAccess.get_file_as_string(root.path_join("manifest.json")))
 var bptc=supported("BC7_SRGB_BLOCK") and supported("BC7_UNORM_BLOCK")
 var bc1=supported("BC1_RGB_SRGB_BLOCK") and supported("BC1_RGB_UNORM_BLOCK") and supported("BC5_UNORM_BLOCK")
 if not bptc and not bc1:
  print("Neither compressed baseline supported, refuse test; normal renderer unchanged")
  quit(4)
  return
 print("BPTC=",bptc," BC1/BC5=",bc1)
 var variants={}
 variants["base"]=shader("#define BASE_ONLY")
 if bptc:
  variants["candidate"]=shader("#define RANK1")
  if supported("BC5_UNORM_BLOCK"):
   variants["normal"]=shader("#define RANK1\n#define NORMALBC5")
   variants["native05"]=shader("#define BASE_ONLY\n#define NATIVE_DETAIL 0.5")
   variants["native10"]=shader("#define BASE_ONLY\n#define NATIVE_DETAIL 1.0")
 if bc1: variants["fallback"]=shader("#define BASE_ONLY\n#define BASE_PLANES")
 var tile=RID()
 var ntile=RID()
 var native_tile=RID()
 var desc=RID()
 var ndesc=RID()
 if bptc:
  tile=texture(m.tile,root)
  desc=descriptor(m,false)
  if variants.has("normal"):
   ntile=texture(m.normal_tile,root)
   native_tile=texture(m.native_detail,root)
   ndesc=descriptor(m,true)
 var index=0
 for crop in m.crops:
  var begin=keep.size()
  var tex={}
  for mode in crop.modes:
   if (mode=="fallback" and not bc1) or (mode in ["full","half","low"] and not bptc): continue
   var ids:Array[RID]=[]
   for meta in crop.modes[mode]: ids.append(texture(meta,root))
   tex[mode]=ids
  var c=output()
  var n=output()
  var light=output()
  for anis in ([1.,4.,8.] if full else [1.]):
   var begin_samplers=keep.size()
   var bs=sampler(anis,false)
   var ts=sampler(anis,true)
   for view in ([[0.65,1.,0.,1.],[0.65,4.,0.4,8.],[0.5,8.,1.25,16.]] if full else [[0.65,1.,0.,1.]]):
    for illumination in ([[0.3,0.9],[1.4,0.2]] if full else [[0.3,0.9]]):
     for pan in ([0.,0.00390625,0.0078125] if full else [0.,0.00390625]):
      for mode in ["reference","full","half","low","candidate","normal","native05","native10","fallback"]:
       var variant="base" if mode in ["reference","full","half","low"] else mode
       if not variants.has(variant) or (mode not in ["candidate","normal","native05","native10"] and not tex.has(mode)): continue
       var tx=tex["low"] if mode in ["candidate","normal","native05","native10"] else tex[mode]
       var bs0=keep.size()
       var sh=variants[variant]
       var u:Array[RDUniform]=[
        uniform(0,RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE,[bs,tx[0]]),
        uniform(1,RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE,[bs,tx[1]]),
        uniform(5,RenderingDevice.UNIFORM_TYPE_IMAGE,[c]),
        uniform(7,RenderingDevice.UNIFORM_TYPE_IMAGE,[n]),
        uniform(8,RenderingDevice.UNIFORM_TYPE_IMAGE,[light])]
       if mode in ["candidate","normal"]:
        u.append(uniform(2,RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE,[ts,tile if mode=="candidate" else ntile]))
        u.append(uniform(4,RenderingDevice.UNIFORM_TYPE_UNIFORM_BUFFER,[desc if mode=="candidate" else ndesc]))
       if mode in ["native05","native10"]: u.append(uniform(2,RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE,[ts,native_tile]))
       if mode=="fallback": u.append(uniform(6,RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE,[bs,tx[2]]))
       var uniform_set=own(rd.uniform_set_create(u,sh,0))
       var pipe=own(rd.compute_pipeline_create(sh))
       var list=rd.compute_list_begin()
       rd.compute_list_bind_compute_pipeline(list,pipe)
       rd.compute_list_bind_uniform_set(list,uniform_set,0)
       var pc=params(int(crop.seed),view[0],view[1],view[2],pan,illumination[0],illumination[1],view[3])
       rd.compute_list_set_push_constant(list,pc,pc.size())
       rd.compute_list_dispatch(list,SIZE/8,SIZE/8,1)
       rd.compute_list_end()
       rd.submit()
       rd.sync()
       var name="%s-a%d-v%s-l%s-p%s-%s" % [crop.key,int(anis),str(view[1]),str(illumination[1]),str(pan),mode]
       write_result(out.path_join(name+"-color.rgba16f"),c)
       write_result(out.path_join(name+"-normal.rgba16f"),n)
       write_result(out.path_join(name+"-light.rgba16f"),light)
       while keep.size()>bs0: rd.free_rid(keep.pop_back())
       index+=1
   while keep.size()>begin_samplers: rd.free_rid(keep.pop_back())
  while keep.size()>begin: rd.free_rid(keep.pop_back())
 while not keep.is_empty(): rd.free_rid(keep.pop_back())
 print("Readback fixtures=",index,". Submit/sync and readback are NOT kernel timing.")
 quit()
