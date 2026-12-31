extends SceneTree
# Local RD experiment, never modifies engine shaders or project settings.
var rd:RenderingDevice
var owned:Array[RID]=[]
var opt:Dictionary={"kind":"packet","mode":"0","input":"","out":"","scene":"palette-p0","repeat":"20","bench_w":"1920","bench_h":"1080"}

func _initialize()->void:
 call_deferred("run")

func own(r:RID)->RID:
 assert(r.is_valid(),"RD operation returned invalid RID")
 owned.append(r)
 return r

func u(binding:int,kind:int,ids:Array[RID])->RDUniform:
 var q:=RDUniform.new()
 q.binding=binding
 q.uniform_type=kind
 for id in ids:q.add_id(id)
 return q

func bytes(path:String)->PackedByteArray:
 var d:=FileAccess.get_file_as_bytes(path)
 assert(not d.is_empty(),"missing/empty file: "+path)
 return d

func write(path:String,data:PackedByteArray)->void:
 var f:=FileAccess.open(path,FileAccess.WRITE)
 assert(f!=null,"cannot create output")
 f.store_buffer(data)
 f.close()

func compile_shader(kind:String,mode:int)->RID:
 var body:=FileAccess.get_file_as_string("res://"+kind+".comp.glsl")
 var common:=FileAccess.get_file_as_string("res://gamut_common.glsl")
 assert(not body.is_empty() and not common.is_empty())
 var src:=RDShaderSource.new()
 src.source_compute=body.replace("@COMMON@",common).replace("#version 450","#version 450\n#define MODE "+str(mode))
 var spirv:=rd.shader_compile_spirv_from_source(src)
 var msg:=spirv.get_stage_compile_error(RenderingDevice.SHADER_STAGE_COMPUTE)
 assert(msg.is_empty(),msg)
 return own(rd.shader_create_from_spirv(spirv))

func tex(w:int,h:int,fmt:int,data:PackedByteArray)->RID:
 var f:=RDTextureFormat.new()
 f.width=w
 f.height=h
 f.format=fmt
 f.usage_bits=RenderingDevice.TEXTURE_USAGE_STORAGE_BIT|RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT|RenderingDevice.TEXTURE_USAGE_CAN_UPDATE_BIT|RenderingDevice.TEXTURE_USAGE_CAN_COPY_FROM_BIT
 assert(rd.texture_is_format_supported_for_usage(fmt,f.usage_bits),"required format unavailable, no substitution")
 return own(rd.texture_create(f,RDTextureView.new(),[data]))

func sampler()->RID:
 var state:=RDSamplerState.new()
 state.min_filter=RenderingDevice.SAMPLER_FILTER_LINEAR
 state.mag_filter=RenderingDevice.SAMPLER_FILTER_LINEAR
 state.mip_filter=RenderingDevice.SAMPLER_FILTER_NEAREST
 state.repeat_u=RenderingDevice.SAMPLER_REPEAT_MODE_CLAMP_TO_EDGE
 state.repeat_v=RenderingDevice.SAMPLER_REPEAT_MODE_CLAMP_TO_EDGE
 return own(rd.sampler_create(state))

func params(w:int,h:int)->PackedByteArray:
 var p:=PackedByteArray()
 p.resize(16)
 p.encode_s32(0,w)
 p.encode_s32(4,h)
 p.encode_float(8,1.0)
 p.encode_float(12,1080.0)
 return p

func dispatch(pipe:RID,uset:RID,p:PackedByteArray,gx:int,gy:int,n:int=1)->void:
 var l:=rd.compute_list_begin()
 rd.compute_list_bind_compute_pipeline(l,pipe)
 rd.compute_list_bind_uniform_set(l,uset,0)
 rd.compute_list_set_push_constant(l,p,p.size())
 for i in range(n):
  rd.compute_list_dispatch(l,gx,gy,1)
  if i+1<n:rd.compute_list_add_barrier(l)
 rd.compute_list_end()

func packet(input_dir:String,out_dir:String,mode:int)->Dictionary:
 var input:=bytes(input_dir.path_join("packets.bin"))
 assert(input.size()%192==0)
 var count:=int(input.size()/192)
 assert(count>=24576)
 var ib:=own(rd.storage_buffer_create(input.size(),input))
 var ob:=own(rd.storage_buffer_create(count*48))
 var sh:=compile_shader("packet",mode)
 var pipe:=own(rd.compute_pipeline_create(sh))
 var us:Array[RDUniform]=[u(0,RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER,[ib]),u(1,RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER,[ob])]
 var setid:=own(rd.uniform_set_create(us,sh,0))
 var p:=PackedByteArray()
 p.resize(16)
 p.encode_u32(0,count)
 dispatch(pipe,setid,p,ceili(float(count)/64),1)
 rd.submit()
 rd.sync()
 var result:=rd.buffer_get_data(ob)
 assert(result.size()==count*48)
 var filename:="packets-mode%02d.bin"%mode
 write(out_dir.path_join(filename),result)
 return {"kind":"packet","mode":mode,"count":count,"output":filename}

func frame_set(sh:RID,current:RID,samp:RID,history:RID,cv:RID,pv:RID,dest:RID)->RID:
 var us:Array[RDUniform]=[u(0,RenderingDevice.UNIFORM_TYPE_IMAGE,[current]),u(1,RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE,[samp,history]),u(2,RenderingDevice.UNIFORM_TYPE_IMAGE,[cv]),u(3,RenderingDevice.UNIFORM_TYPE_IMAGE,[pv]),u(4,RenderingDevice.UNIFORM_TYPE_IMAGE,[dest])]
 return own(rd.uniform_set_create(us,sh,0))

func tiled(data:PackedByteArray,w:int,h:int,ow:int,oh:int,stride:int)->PackedByteArray:
 var result:=PackedByteArray()
 # Row copies, outside timed dispatches.
 for y in range(oh):
  var row:=data.slice((y%h)*w*stride,((y%h)+1)*w*stride)
  var full:=int(ow/w)
  for i in range(full):result.append_array(row)
  var remainder:=ow%w
  if remainder>0:result.append_array(row.slice(0,remainder*stride))
 return result

func get_gpu_interval()->Dictionary:
 var result:Dictionary={}
 for i in range(rd.get_captured_timestamps_count()):
  result[rd.get_captured_timestamp_name(i)]=rd.get_captured_timestamp_gpu_time(i)
 if result.has("gamut_begin") and result.has("gamut_end") and int(result["gamut_end"])>int(result["gamut_begin"]):
  return {"available":true,"elapsed_ns":int(result["gamut_end"])-int(result["gamut_begin"])}
 return {"available":false,"markers":result}

func frames(input_dir:String,out_dir:String,mode:int,is_bench:bool)->Dictionary:
 var manifest:Dictionary=JSON.parse_string(FileAccess.get_file_as_string(input_dir.path_join("manifest.json")))
 var w:=int(manifest.width)
 var h:=int(manifest.height)
 var n:=int(manifest.frames)
 var name:String=opt.scene
 assert(manifest.scene_files.has(name),"unknown scene")
 var files:Dictionary=manifest.scene_files[name]
 var raw:=bytes(input_dir.path_join(String(files.current.file)))
 var vraw:=bytes(input_dir.path_join(String(files.velocity.file)))
 var cb:=w*h*8
 var vb:=w*h*4
 assert(raw.size()==n*cb and vraw.size()==n*vb)
 var current0:=raw.slice(0,cb)
 var velocity0:=vraw.slice(0,vb)
 var history0:=current0.duplicate()
 if is_bench:
  # Tiled frame24 and frame23: nontrivial palette/occluder history; fixed no-feedback dispatches.
  var bw:=int(opt.bench_w)
  var bh:=int(opt.bench_h)
  assert(bw>=w and bh>=h and bw<=3840 and bh<=2160)
  current0=tiled(raw.slice(24*cb,25*cb),w,h,bw,bh,8)
  history0=tiled(raw.slice(23*cb,24*cb),w,h,bw,bh,8)
  velocity0=tiled(vraw.slice(24*vb,25*vb),w,h,bw,bh,4)
  w=bw
  h=bh
 var fmt:=RenderingDevice.DATA_FORMAT_R16G16B16A16_SFLOAT
 var vf:=RenderingDevice.DATA_FORMAT_R16G16_SFLOAT
 var current:=tex(w,h,fmt,current0)
 var cv:=tex(w,h,vf,velocity0)
 var pv:=tex(w,h,vf,velocity0)
 var history_a:=tex(w,h,fmt,history0)
 var history_b:=tex(w,h,fmt,history0)
 var samp:=sampler()
 var sh:=compile_shader("frame",mode)
 var pipe:=own(rd.compute_pipeline_create(sh))
 var set_ab:=frame_set(sh,current,samp,history_a,cv,pv,history_b)
 var set_ba:=frame_set(sh,current,samp,history_b,cv,pv,history_a)
 var p:=params(w,h)
 var gx:=ceili(float(w)/8)
 var gy:=ceili(float(h)/8)
 if is_bench:
  var repeats:=clampi(int(opt.repeat),1,100)
  dispatch(pipe,set_ab,p,gx,gy,3)
  rd.submit()
  rd.sync()
  var begin_cpu:=Time.get_ticks_usec()
  rd.capture_timestamp("gamut_begin")
  dispatch(pipe,set_ab,p,gx,gy,repeats)
  rd.capture_timestamp("gamut_end")
  rd.submit()
  rd.sync()
  var cpu_us:=Time.get_ticks_usec()-begin_cpu
  var gpu:=get_gpu_interval()
  # CPU wall time only if timestamps are not supported. Never call it GPU time.
  return {"kind":"bench","mode":mode,"scene":name,"w":w,"h":h,"repeat":repeats,"gpu_timestamp":gpu,"cpu_submit_sync_us":cpu_us,"history":"fixed previous color frame, no feedback"}
 var result:=PackedByteArray()
 result.append_array(current0)
 var first:=true
 for t in range(1,n):
  assert(rd.texture_update(current,0,raw.slice(t*cb,(t+1)*cb))==OK)
  assert(rd.texture_update(cv,0,vraw.slice(t*vb,(t+1)*vb))==OK)
  assert(rd.texture_update(pv,0,vraw.slice((t-1)*vb,t*vb))==OK)
  dispatch(pipe,set_ab if first else set_ba,p,gx,gy)
  rd.submit()
  rd.sync()
  var readback:=rd.texture_get_data(history_b if first else history_a,0)
  assert(readback.size()==cb)
  result.append_array(readback)
  first=not first
 var filename:="%s-mode%02d.rgba16f"%(name,mode)
 write(out_dir.path_join(filename),result)
 return {"kind":"frame","mode":mode,"scene":name,"w":w,"h":h,"frames":n,"output":filename}

func run()->void:
 for arg in OS.get_cmdline_user_args():
  var q:=arg.split("=",false,1)
  if q.size()==2 and opt.has(q[0]):opt[q[0]]=q[1]
 var input_dir:String=opt.input
 var out_dir:String=opt.out
 var kind:String=opt.kind
 var mode:=int(opt.mode)
 if not input_dir.is_absolute_path() or not out_dir.is_absolute_path() or mode<0 or mode>13 or not (kind in ["packet","frame","bench"]):
  push_error("Require absolute input/out directories, mode 0..13, valid kind")
  quit(2)
  return
 rd=RenderingServer.create_local_rendering_device()
 if rd==null:
  push_error("Local RenderingDevice unavailable")
  quit(3)
  return
 var err:=DirAccess.make_dir_recursive_absolute(out_dir)
 assert(err==OK or err==ERR_ALREADY_EXISTS)
 var report:Dictionary
 if kind=="packet":report=packet(input_dir,out_dir,mode)
 else:report=frames(input_dir,out_dir,mode,kind=="bench")
 report["device"]=rd.get_device_name()
 var stem:="%s-%s-mode%02d"%(kind,String(opt.scene),mode)
 write(out_dir.path_join(stem+".json"),JSON.stringify(report,"  ").to_utf8_buffer())
 print(JSON.stringify(report))
 while not owned.is_empty():rd.free_rid(owned.pop_back())
 quit()
