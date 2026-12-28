extends SceneTree
const N=128
var rd:RenderingDevice
var owned:Array[RID]=[]
func _initialize():
	call_deferred("run")
func cleanup():
	if rd!=null:
		for i in range(owned.size()-1,-1,-1):rd.free_rid(owned[i])
		rd.free()
		rd=null
	owned.clear()
func fail(message:String):
	cleanup();printerr("DFG_FAIL: ",message);quit(1)
func time_ms(start:int)->float:
	return (Time.get_ticks_usec()-start)/1000.0
func run():
	var begin:=Time.get_ticks_usec()
	if DisplayServer.get_name()=="headless" or RenderingServer.get_current_rendering_driver_name()!="vulkan" or RenderingServer.get_current_rendering_method()!="forward_plus":
		fail("physical Vulkan context required");return
	rd=RenderingServer.create_local_rendering_device()
	if rd==null:
		fail("no local device");return
	var name:=rd.get_device_name()
	if name.is_empty() or "llvmpipe" in name.to_lower() or "software" in name.to_lower():
		fail("physical device not established");return
	var records:Array=[]
	for mode in ["clamp","stable","stable_old","stable8192"]:
		var start:=Time.get_ticks_usec()
		var source:=RDShaderSource.new()
		source.source_compute=FileAccess.get_file_as_string("res://"+mode+".comp")
		var spirv:RDShaderSPIRV=rd.shader_compile_spirv_from_source(source,false)
		if spirv==null:
			fail("SPIR-V generation failed");return
		var err:=spirv.get_stage_compile_error(RenderingDevice.SHADER_STAGE_COMPUTE)
		if not err.is_empty() or spirv.get_stage_bytecode(RenderingDevice.SHADER_STAGE_COMPUTE).is_empty():
			fail("compute compile "+err);return
		var shader:=rd.shader_create_from_spirv(spirv)
		if not shader.is_valid():
			fail("shader invalid");return
		owned.append(shader)
		var pipe:=rd.compute_pipeline_create(shader)
		if not pipe.is_valid():
			fail("pipeline invalid");return
		owned.append(pipe)
		var fmt:=RDTextureFormat.new()
		fmt.width=N;fmt.height=N
		fmt.format=RenderingDevice.DATA_FORMAT_R16G16_SFLOAT
		fmt.usage_bits=RenderingDevice.TEXTURE_USAGE_STORAGE_BIT|RenderingDevice.TEXTURE_USAGE_CAN_COPY_FROM_BIT
		var tex:=rd.texture_create(fmt,RDTextureView.new())
		if not tex.is_valid():
			fail("texture invalid");return
		owned.append(tex)
		var u:=RDUniform.new()
		u.uniform_type=RenderingDevice.UNIFORM_TYPE_IMAGE
		u.binding=0;u.add_id(tex)
		var us:=rd.uniform_set_create([u],shader,0)
		if not us.is_valid():
			fail("uniform set invalid");return
		owned.append(us)
		var setup:=time_ms(start)
		var prev:=PackedByteArray()
		var times:Array=[]
		for repeat in range(3):
			var t:=Time.get_ticks_usec()
			var list:=rd.compute_list_begin()
			rd.compute_list_bind_compute_pipeline(list,pipe)
			rd.compute_list_bind_uniform_set(list,us,0)
			rd.compute_list_dispatch(list,16,16,1)
			rd.compute_list_end();rd.submit();rd.sync()
			var dispatch:=time_ms(t)
			t=Time.get_ticks_usec()
			var raw:=rd.texture_get_data(tex,0)
			var read:=time_ms(t)
			if raw.size()!=N*N*4:
				fail("unexpected half texture bytes");return
			if repeat>0 and raw!=prev:
				fail("repeat output changed");return
			prev=raw
			times.append({"dispatch_sync_ms":dispatch,"readback_ms":read})
		var out:=FileAccess.open("res://"+mode+".bin",FileAccess.WRITE)
		if out==null:
			fail("output open failed");return
		out.store_buffer(prev);out.close()
		records.append({"mode":mode,"setup_ms":setup,"times":times,"repeat_exact":true})
	print("DFG_RESULT=",JSON.stringify({"device":name,"size":N,"format":"RG16F","total_wall_ms":time_ms(begin),"records":records}))
	cleanup();quit(0)
