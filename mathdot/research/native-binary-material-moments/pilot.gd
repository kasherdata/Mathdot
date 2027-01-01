extends SceneTree
var rd: RenderingDevice
var owned: Array[RID] = []
var shader: RID
var pipeline: RID
var lut_rid: RID
var sampler: RID
func _initialize():
	call_deferred("run")
func cleanup():
	if rd != null:
		for k in range(owned.size()-1,-1,-1):
			rd.free_rid(owned[k])
		rd.free()
		rd=null
	owned.clear()
func fail(msg:String):
	cleanup()
	printerr("MOMENT_FAIL: ",msg)
	quit(1)
func keep(r:RID)->RID:
	if r.is_valid():owned.append(r)
	return r
func bundle(bytes:PackedByteArray)->Array[RID]:
	var count:=int(bytes.size()/128)
	if count<=0 or bytes.size()!=count*128 or count>262144:return []
	var input:=keep(rd.storage_buffer_create(bytes.size(),bytes))
	var output:=keep(rd.storage_buffer_create(count*64))
	if not input.is_valid() or not output.is_valid():return []
	var uniforms:Array[RDUniform]=[]
	for entry in [input,output]:
		var u:=RDUniform.new()
		u.uniform_type=RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER;u.binding=uniforms.size();u.add_id(entry);uniforms.append(u)
	var t:=RDUniform.new()
	t.uniform_type=RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE;t.binding=2;t.add_id(sampler);t.add_id(lut_rid);uniforms.append(t)
	var set:=keep(rd.uniform_set_create(uniforms,shader,0))
	if not set.is_valid():return []
	return [set,output]
func dispatch(set:RID,count:int,mode:int)->float:
	var push:=PackedByteArray();push.resize(16);push.encode_u32(0,count);push.encode_u32(4,mode)
	var t:=Time.get_ticks_usec()
	var cl:=rd.compute_list_begin()
	rd.compute_list_bind_compute_pipeline(cl,pipeline)
	rd.compute_list_bind_uniform_set(cl,set,0)
	rd.compute_list_set_push_constant(cl,push,16)
	rd.compute_list_dispatch(cl,int(ceil(float(count)/64.0)),1,1)
	rd.compute_list_end()
	rd.submit();rd.sync()
	return (Time.get_ticks_usec()-t)/1000.0
func run():
	var args:=OS.get_cmdline_user_args()
	if args.size()!=1 or not args[0] in ["validate","timing"]:
		fail("fixed validation or timing mode required");return
	if DisplayServer.get_name().to_lower()=="headless" or RenderingServer.get_current_rendering_driver_name()!="vulkan" or RenderingServer.get_current_rendering_method()!="forward_plus":
		fail("physical Vulkan Forward+ required");return
	var lut:=FileAccess.get_file_as_bytes("res://warped-rne-128.rg16f")
	if lut.size()!=65536:
		fail("wrong LUT length");return
	var start:=Time.get_ticks_usec()
	rd=RenderingServer.create_local_rendering_device()
	if rd==null:
		fail("no local RD");return
	var device:=rd.get_device_name()
	if device.is_empty() or "llvmpipe" in device.to_lower() or "lavapipe" in device.to_lower() or "software" in device.to_lower():
		fail("physical device unavailable");return
	var source:=RDShaderSource.new();source.source_compute=FileAccess.get_file_as_string("res://probe.comp")
	var sp:=rd.shader_compile_spirv_from_source(source,false)
	if sp==null:
		fail("SPIR-V compile failed");return
	var err:=sp.get_stage_compile_error(RenderingDevice.SHADER_STAGE_COMPUTE)
	if not err.is_empty() or sp.get_stage_bytecode(RenderingDevice.SHADER_STAGE_COMPUTE).is_empty():
		fail("compute compile: "+err);return
	shader=keep(rd.shader_create_from_spirv(sp));pipeline=keep(rd.compute_pipeline_create(shader))
	if not shader.is_valid() or not pipeline.is_valid():
		fail("invalid shader/pipeline");return
	var format:=RDTextureFormat.new()
	format.width=128;format.height=128;format.texture_type=RenderingDevice.TEXTURE_TYPE_2D
	format.format=RenderingDevice.DATA_FORMAT_R16G16_SFLOAT
	format.usage_bits=RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT
	var layers:Array[PackedByteArray]=[lut]
	lut_rid=keep(rd.texture_create(format,RDTextureView.new(),layers))
	if not lut_rid.is_valid() or not rd.texture_is_valid(lut_rid):
		fail("LUT upload failed");return
	var samp:=RDSamplerState.new()
	samp.mag_filter=RenderingDevice.SAMPLER_FILTER_LINEAR;samp.min_filter=RenderingDevice.SAMPLER_FILTER_LINEAR
	samp.repeat_u=RenderingDevice.SAMPLER_REPEAT_MODE_CLAMP_TO_EDGE;samp.repeat_v=RenderingDevice.SAMPLER_REPEAT_MODE_CLAMP_TO_EDGE
	sampler=keep(rd.sampler_create(samp))
	if not sampler.is_valid():
		fail("sampler failed");return
	var setup:=(Time.get_ticks_usec()-start)/1000.0
	if args[0]=="validate":
		var bytes:=FileAccess.get_file_as_bytes("res://input.bin")
		var a:=bundle(bytes)
		if a.size()!=2:
			fail("input bundle failed");return
		var count:=int(bytes.size()/128)
		var dt:=dispatch(a[0],count,0)
		var first:=rd.buffer_get_data(a[1])
		var dt2:=dispatch(a[0],count,0)
		var second:=rd.buffer_get_data(a[1])
		if first.size()!=count*64 or second!=first:
			fail("readback repeat mismatch");return
		var values:=first.to_float32_array()
		for z in values:
			if not is_finite(z):
				fail("nonfinite GPU output");return
		var f:=FileAccess.open("res://output.bin",FileAccess.WRITE)
		if f==null:
			fail("output open failed");return
		f.store_buffer(first);f.close()
		print("MOMENT_VALIDATE="+JSON.stringify({"cases":count,"device":device,"setup_ms":setup,"first_ms":dt,"second_ms":dt2,"repeat_exact":true,"bytes":first.size()}))
	else:
		var records:Dictionary={}
		for family in ["common","mixed","refused"]:
			var bytes:=FileAccess.get_file_as_bytes("res://timing_"+family+".bin")
			var a:=bundle(bytes)
			if a.size()!=2:
				fail("timing bundle failed "+family);return
			var count:=int(bytes.size()/128)
			for mode in [1,2]:dispatch(a[0],count,mode)
			var time1:Array=[];var time2:Array=[]
			for i in range(16):
				for mode in ([1,2] if i%2==0 else [2,1]):
					var dt:=dispatch(a[0],count,mode)
					if mode==1:time1.append(dt)
					else:time2.append(dt)
			var final:=rd.buffer_get_data(a[1])
			if final.size()!=count*64:
				fail("timing readback failed");return
			records[family]={"count":count,"ordinary_ms":time1,"candidate_ms":time2}
		print("MOMENT_TIMING="+JSON.stringify({"device":device,"setup_ms":setup,"records":records,"unit":"submit_sync_wall_ms"}))
	cleanup();quit(0)
