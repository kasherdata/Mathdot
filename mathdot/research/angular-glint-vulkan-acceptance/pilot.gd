extends SceneTree
const CASES=772
const PER_CASE=320
const QUERIES=CASES*PER_CASE
var rd:RenderingDevice
var owned:Array[RID]=[]
func _initialize()->void:
	call_deferred("run")
func clean()->void:
	if rd!=null:
		for i in range(owned.size()-1,-1,-1):
			rd.free_rid(owned[i])
		rd.free()
		rd=null
	owned.clear()
func fail(msg:String)->void:
	clean()
	printerr("GLINT_FAIL: ",msg)
	quit(1)
func ms(t:int)->float:
	return (Time.get_ticks_usec()-t)/1000.0
func run()->void:
	var start=Time.get_ticks_usec()
	if DisplayServer.get_name().to_lower()=="headless" or RenderingServer.get_current_rendering_driver_name()!="vulkan" or RenderingServer.get_current_rendering_method()!="forward_plus":
		fail("physical Forward+ Vulkan required");return
	var cb=FileAccess.get_file_as_bytes("res://cases.bin")
	var qb=FileAccess.get_file_as_bytes("res://queries.bin")
	if cb.size()!=CASES*48 or qb.size()!=QUERIES*16:
		fail("fixed input sizes invalid");return
	for i in range(CASES):
		var p=i*48
		var tag=cb.decode_u32(p+32)
		var family=cb.decode_u32(p+36)
		var clip=cb.decode_u32(p+40)
		var frame=cb.decode_u32(p+44)
		if tag>1 or family>12 or clip>3 or frame>15:
			fail("case metadata invalid");return
		if (i<768 and family!=int(i/64.0)) or (i>=768 and family!=12):
			fail("case order invalid");return
		for k in range(8):
			var v=cb.decode_float(p+4*k)
			if not is_finite(v) or absf(v)>1.3:
				fail("case coefficient invalid");return
	for i in range(QUERIES):
		var p=i*16
		var r=qb.decode_float(p+4)
		var phi=qb.decode_float(p+8)
		if qb.decode_u32(p)!=int(i/PER_CASE) or qb.decode_u32(p+12)!=i%5 or not is_finite(r) or not is_finite(phi) or r<.79 or r>.999 or phi<0.0 or phi>7.0:
			fail("query invalid");return
	rd=RenderingServer.create_local_rendering_device()
	if rd==null:
		fail("no local RenderingDevice");return
	var device=rd.get_device_name()
	var dn=device.to_lower()
	if device.is_empty() or "llvmpipe" in dn or "lavapipe" in dn or "swiftshader" in dn or "basic render" in dn or "software" in dn:
		fail("physical GPU not established");return
	var source=RDShaderSource.new()
	source.source_compute=FileAccess.get_file_as_string("res://glint.comp")
	var spirv=rd.shader_compile_spirv_from_source(source,false)
	if spirv==null:
		fail("SPIR-V compile failed");return
	var err=spirv.get_stage_compile_error(RenderingDevice.SHADER_STAGE_COMPUTE)
	if not err.is_empty() or spirv.get_stage_bytecode(RenderingDevice.SHADER_STAGE_COMPUTE).is_empty():
		fail("shader compile: "+err);return
	var shader=rd.shader_create_from_spirv(spirv)
	if not shader.is_valid():
		fail("shader invalid");return
	owned.append(shader)
	var pipe=rd.compute_pipeline_create(shader)
	if not pipe.is_valid():
		fail("pipeline invalid");return
	owned.append(pipe)
	var buffers:Array[RID]=[]
	for data in [cb,qb]:
		var buf=rd.storage_buffer_create(data.size(),data)
		if not buf.is_valid():
			fail("input buffer invalid");return
		owned.append(buf);buffers.append(buf)
	var ob=rd.storage_buffer_create(QUERIES*8)
	if not ob.is_valid():
		fail("output buffer invalid");return
	owned.append(ob);buffers.append(ob)
	var uniforms:Array[RDUniform]=[]
	for i in range(3):
		var u=RDUniform.new()
		u.uniform_type=RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER
		u.binding=i;u.add_id(buffers[i]);uniforms.append(u)
	var us=rd.uniform_set_create(uniforms,shader,0)
	if not us.is_valid():
		fail("uniform set invalid");return
	owned.append(us)
	var times=[]
	var prev={}
	var setup=ms(start)
	# Warm every mode, then alternating-order timing blocks. Readback outside dispatch-sync timer.
	for mode in [0,1,2,0,1,2,2,1,0,0,1,2,2,1,0]:
		var pc=PackedByteArray()
		pc.resize(16)
		pc.encode_u32(0,QUERIES)
		pc.encode_u32(4,mode)
		pc.encode_u32(8,0)
		pc.encode_u32(12,0)
		var t=Time.get_ticks_usec()
		var li=rd.compute_list_begin()
		rd.compute_list_bind_compute_pipeline(li,pipe)
		rd.compute_list_bind_uniform_set(li,us,0)
		rd.compute_list_set_push_constant(li,pc,16)
		rd.compute_list_dispatch(li,int((QUERIES+63)/64),1,1)
		rd.compute_list_end()
		rd.submit()
		rd.sync()
		var elapsed=ms(t)
		t=Time.get_ticks_usec()
		var raw=rd.buffer_get_data(ob)
		var readback=ms(t)
		if raw.size()!=QUERIES*8:
			fail("output size");return
		var v=raw.to_float32_array()
		for i in range(0,v.size(),2):
			if not is_finite(v[i]) or v[i]<0.0 or v[i]>1.0 or (v[i+1]!=0.0 and v[i+1]!=1.0):
				fail("invalid result");return
		if prev.has(mode) and prev[mode]!=raw:
			fail("repeat byte mismatch");return
		if prev.size()==3:
			times.append({"mode":mode,"dispatch_sync_ms":elapsed,"readback_ms":readback})
		prev[mode]=raw
	for mode in [0,1,2]:
		var f=FileAccess.open("res://out%d.bin"%mode,FileAccess.WRITE)
		if f==null:
			fail("output open failed");return
		f.store_buffer(prev[mode])
		f.close()
	print("GLINT_GPU=",JSON.stringify({"device":device,"queries":QUERIES,"cases":CASES,"setup_ms":setup,"records":times,"repeat_exact":true}))
	clean()
	quit(0)
