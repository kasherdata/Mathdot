extends SceneTree
const W=32
const H=32
const SAMPLES=2048
var rd: RenderingDevice
var owned: Array[RID]=[]
func _initialize():
	call_deferred("run")
func clean():
	if rd!=null:
		for i in range(owned.size()-1,-1,-1):
			rd.free_rid(owned[i])
		rd.free()
		rd=null
	owned.clear()
func fail(msg: String):
	clean()
	printerr("OFFLINE_GGX_FAIL: ",msg)
	quit(1)
func elapsed(start: int) -> float:
	return (Time.get_ticks_usec()-start)/1000.0
func run():
	var begin: int=Time.get_ticks_usec()
	if DisplayServer.get_name().to_lower()=="headless" or RenderingServer.get_current_rendering_driver_name()!="vulkan" or RenderingServer.get_current_rendering_method()!="forward_plus":
		fail("real Forward+ Vulkan context required")
		return
	var sample_data: PackedByteArray=FileAccess.get_file_as_bytes("res://samples.bin")
	var ref_data: PackedByteArray=FileAccess.get_file_as_bytes("res://ref64.bin")
	if sample_data.size()!=SAMPLES*3*4 or ref_data.size()!=W*H*2*8:
		fail("wrong fixed input/reference size")
		return
	var sample_values: PackedFloat32Array=sample_data.to_float32_array()
	var ref: PackedFloat64Array=ref_data.to_float64_array()
	for i in range(SAMPLES):
		if sample_values[3*i]!=(float(i)+.5)/SAMPLES or not is_finite(sample_values[3*i+1]) or not is_finite(sample_values[3*i+2]) or absf(sample_values[3*i+1]*sample_values[3*i+1]+sample_values[3*i+2]*sample_values[3*i+2]-1.0)>.00001:
			fail("sample data invalid")
			return
	for v in ref:
		if not is_finite(v) or v<0 or v>1.01:
			fail("reference invalid")
			return
	rd=RenderingServer.create_local_rendering_device()
	if rd==null:
		fail("no local RenderingDevice")
		return
	var device: String=rd.get_device_name()
	var name_lower: String=device.to_lower()
	if device.is_empty() or "llvmpipe" in name_lower or "lavapipe" in name_lower or "swiftshader" in name_lower or "basic render" in name_lower or "software" in name_lower:
		fail("physical local device not established")
		return
	var source:=RDShaderSource.new()
	source.source_compute=FileAccess.get_file_as_string("res://bake.comp")
	var spirv: RDShaderSPIRV=rd.shader_compile_spirv_from_source(source,false)
	if spirv==null:
		fail("SPIR-V compile failed")
		return
	var err: String=spirv.get_stage_compile_error(RenderingDevice.SHADER_STAGE_COMPUTE)
	if not err.is_empty() or spirv.get_stage_bytecode(RenderingDevice.SHADER_STAGE_COMPUTE).is_empty():
		fail("compute compile: "+err)
		return
	var shader: RID=rd.shader_create_from_spirv(spirv)
	if not shader.is_valid():
		fail("shader RID invalid")
		return
	owned.append(shader)
	var pipeline: RID=rd.compute_pipeline_create(shader)
	if not pipeline.is_valid():
		fail("pipeline RID invalid")
		return
	owned.append(pipeline)
	var sb: RID=rd.storage_buffer_create(sample_data.size(),sample_data)
	if not sb.is_valid():
		fail("sample storage buffer invalid")
		return
	owned.append(sb)
	var ob: RID=rd.storage_buffer_create(W*H*2*4)
	if not ob.is_valid():
		fail("output storage buffer invalid")
		return
	owned.append(ob)
	var u0:=RDUniform.new()
	u0.uniform_type=RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER
	u0.binding=0
	u0.add_id(sb)
	var u1:=RDUniform.new()
	u1.uniform_type=RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER
	u1.binding=1
	u1.add_id(ob)
	var unifs: Array[RDUniform]=[u0,u1]
	var us: RID=rd.uniform_set_create(unifs,shader,0)
	if not us.is_valid():
		fail("uniform set invalid")
		return
	owned.append(us)
	var setup_ms: float=elapsed(begin)
	var records: Array=[]
	var first_total_ms: float=0.0
	var actual: PackedFloat32Array
	for repeat in range(4):
		var t: int=Time.get_ticks_usec()
		var list: int=rd.compute_list_begin()
		rd.compute_list_bind_compute_pipeline(list,pipeline)
		rd.compute_list_bind_uniform_set(list,us,0)
		rd.compute_list_dispatch(list,16,1,1)
		rd.compute_list_end()
		rd.submit()
		rd.sync()
		var dispatch_sync_ms: float=elapsed(t)
		t=Time.get_ticks_usec()
		var raw: PackedByteArray=rd.buffer_get_data(ob)
		var readback_ms: float=elapsed(t)
		if repeat==0:
			first_total_ms=elapsed(begin)
		if raw.size()!=W*H*2*4:
			fail("wrong readback size")
			return
		actual=raw.to_float32_array()
		var max_err: float=0.0
		var sum_sq: float=0.0
		var peak_energy: float=0.0
		for i in range(W*H*2):
			if not is_finite(actual[i]) or actual[i]<0:
				fail("nonfinite or negative result")
				return
			var delta: float=actual[i]-ref[i]
			max_err=maxf(max_err,absf(delta))
			sum_sq+=delta*delta
		for i in range(W*H):
			peak_energy=maxf(peak_energy,actual[2*i]+actual[2*i+1])
		if max_err>.001 or peak_energy>1.01:
			fail("CPU64 or energy sanity mismatch, max "+str(max_err))
			return
		records.append({"repeat":repeat,"dispatch_plus_sync_wall_ms":dispatch_sync_ms,"readback_wall_ms":readback_ms,"max_abs":max_err,"rms":sqrt(sum_sq/(W*H*2)),"peak_energy":peak_energy})
	var output:=FileAccess.open("res://ggx-vulkan.csv",FileAccess.WRITE)
	if output==null:
		fail("output open failed")
		return
	output.store_line("x,y,A,B")
	for i in range(W*H):
		output.store_line("%d,%d,%.10f,%.10f" % [i%W,i>>5,actual[2*i],actual[2*i+1]])
	output.close()
	print("OFFLINE_GGX_RESULT=",JSON.stringify({"device":device,"vendor":rd.get_device_vendor_name(),"api":RenderingServer.get_video_adapter_api_version(),"driver":"vulkan","width":W,"height":H,"samples_per_texel":SAMPLES,"setup_wall_ms":setup_ms,"first_through_readback_wall_ms":first_total_ms,"gpu_event_ms":null,"records":records,"scope":"fixed offline standard GGX numerical integration; finite sample CPU64 parity; wall timings only, not game fps"}))
	clean()
	quit(0)
