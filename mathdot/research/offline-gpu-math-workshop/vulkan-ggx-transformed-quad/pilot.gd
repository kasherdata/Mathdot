extends SceneTree
const CASES=1165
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
func fail(msg:String):
	clean()
	printerr("QUAD_FAIL: ",msg)
	quit(1)
func ms(start:int)->float:
	return (Time.get_ticks_usec()-start)/1000.0
func run():
	var start:=Time.get_ticks_usec()
	if DisplayServer.get_name().to_lower()=="headless" or RenderingServer.get_current_rendering_driver_name()!="vulkan" or RenderingServer.get_current_rendering_method()!="forward_plus":
		fail("physical Forward+ Vulkan context required"); return
	var h:=FileAccess.get_file_as_bytes("res://case_headers.bin")
	var o:=FileAccess.get_file_as_bytes("res://outer_nodes.bin")
	var n:=FileAccess.get_file_as_bytes("res://inner_nodes.bin")
	var fr:=FileAccess.get_file_as_bytes("res://finite_ref64.bin")
	var cr:=FileAccess.get_file_as_bytes("res://converged_ref64.bin")
	if h.size()!=CASES*32 or o.size()==0 or o.size()%32!=0 or n.size()==0 or n.size()%8!=0 or fr.size()!=CASES*16 or cr.size()!=CASES*16:
		fail("fixed binary input sizes invalid");return
	var nf:=n.to_float32_array()
	for i in range(0,nf.size(),2):
		if not is_finite(nf[i]) or not is_finite(nf[i+1]) or nf[i]<=0.0 or nf[i]>=1.0 or nf[i+1]<=0.0:
			fail("inner quadrature data invalid");return
	var of:=o.to_float32_array()
	for i in range(0,of.size(),8):
		for j in range(6):
			if not is_finite(of[i+j]):
				fail("outer quadrature data invalid");return
		if of[i+4]<0.0 or of[i+4]>PI+0.000001 or of[i+5]<0.0 or of[i+6]!=0.0 or of[i+7]!=0.0:
			fail("outer bounds invalid");return
	for i in CASES:
		var p:int=i*32
		var oo:int=h.decode_u32(p); var oc:int=h.decode_u32(p+4)
		var io:int=h.decode_u32(p+8);var ic:int=h.decode_u32(p+12)
		var v:float=h.decode_float(p+16);var a2:float=h.decode_float(p+20);var gv:float=h.decode_float(p+24)
		if oc<=0 or ic<=0 or oc*ic>4096 or (oo+oc)*32>o.size() or (io+ic)*8>n.size() or not is_finite(v) or not is_finite(a2) or not is_finite(gv) or v<=0.0 or v>1.0 or a2<=0.0 or a2>1.0 or gv<=0.0 or h.decode_float(p+28)!=0.0:
			fail("case header out of fixed bounds");return
	var finite:=fr.to_float64_array()
	var converged:=cr.to_float64_array()
	for i in range(CASES*2):
		if not is_finite(finite[i]) or not is_finite(converged[i]) or finite[i]<0.0 or converged[i]<0.0 or finite[i]>1.001 or converged[i]>1.001:
			fail("reference invalid");return
	var validate_ms:=ms(start)
	rd=RenderingServer.create_local_rendering_device()
	if rd==null:
		fail("no local RenderingDevice");return
	var device:String=rd.get_device_name()
	var dn:=device.to_lower()
	if device.is_empty() or "llvmpipe" in dn or "lavapipe" in dn or "swiftshader" in dn or "basic render" in dn or "software" in dn:
		fail("physical GPU not established");return
	var source:=RDShaderSource.new()
	source.source_compute=FileAccess.get_file_as_string("res://bake.comp")
	var spirv:RDShaderSPIRV=rd.shader_compile_spirv_from_source(source,false)
	if spirv==null:
		fail("SPIR-V compile failed");return
	var err:String=spirv.get_stage_compile_error(RenderingDevice.SHADER_STAGE_COMPUTE)
	if not err.is_empty() or spirv.get_stage_bytecode(RenderingDevice.SHADER_STAGE_COMPUTE).is_empty():
		fail("compute compile: "+err);return
	var shader:RID=rd.shader_create_from_spirv(spirv)
	if not shader.is_valid():
		fail("shader invalid");return
	owned.append(shader)
	var pipe:RID=rd.compute_pipeline_create(shader)
	if not pipe.is_valid():
		fail("pipeline invalid");return
	owned.append(pipe)
	var upload_start:=Time.get_ticks_usec()
	var bufs:Array[RID]=[]
	for data in [h,o,n]:
		var b:RID=rd.storage_buffer_create(data.size(),data)
		if not b.is_valid():
			fail("input buffer invalid");return
		owned.append(b);bufs.append(b)
	var ob:RID=rd.storage_buffer_create(CASES*8)
	if not ob.is_valid():
		fail("output invalid");return
	owned.append(ob);bufs.append(ob)
	var uniforms:Array[RDUniform]=[]
	for i in 4:
		var u:=RDUniform.new()
		u.uniform_type=RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER
		u.binding=i;u.add_id(bufs[i]);uniforms.append(u)
	var us:RID=rd.uniform_set_create(uniforms,shader,0)
	if not us.is_valid():
		fail("uniform set invalid");return
	owned.append(us)
	var upload_ms:=ms(upload_start)
	var setup:=ms(start)
	var records:Array=[]
	var previous:=PackedByteArray()
	var actual:PackedFloat32Array
	for repeat in range(4):
		var t:=Time.get_ticks_usec()
		var list:int=rd.compute_list_begin()
		rd.compute_list_bind_compute_pipeline(list,pipe)
		rd.compute_list_bind_uniform_set(list,us,0)
		rd.compute_list_dispatch(list,CASES,1,1)
		rd.compute_list_end()
		rd.submit();rd.sync()
		var dispatch:=ms(t)
		t=Time.get_ticks_usec()
		var raw:PackedByteArray=rd.buffer_get_data(ob)
		var readback:=ms(t)
		if raw.size()!=CASES*8:
			fail("wrong readback size");return
		if repeat>0 and raw!=previous:
			fail("GPU repeat mismatch");return
		previous=raw
		actual=raw.to_float32_array()
		var fmax:=0.0;var cmax:=0.0;var fsq:=0.0;var csq:=0.0;var peak:=0.0;var fi:=0;var ci:=0
		for i in range(CASES*2):
			if not is_finite(actual[i]) or actual[i]<0.0:
				fail("nonfinite or negative output");return
			var fd:float=absf(actual[i]-finite[i])
			var cd:float=absf(actual[i]-converged[i])
			if fd>fmax: fmax=fd;fi=i
			if cd>cmax: cmax=cd;ci=i
			fsq+=fd*fd;csq+=cd*cd
		for i in CASES:
			peak=maxf(peak,actual[2*i]+actual[2*i+1])
		records.append({"repeat":repeat,"dispatch_sync_ms":dispatch,"readback_ms":readback,"finite_max":fmax,"oracle_max":cmax,"finite_rms":sqrt(fsq/(CASES*2)),"oracle_rms":sqrt(csq/(CASES*2)),"finite_worst":fi,"oracle_worst":ci,"peak_energy":peak})
		if fmax>0.000001 or cmax>0.000002 or peak>1.00001:
			print("QUAD_DIAGNOSTIC=",JSON.stringify(records[-1]))
			fail("reference/energy tolerance exceeded");return
	var output:=FileAccess.open("res://ggx-quad-output.bin",FileAccess.WRITE)
	if output==null:
		fail("output open failed");return
	output.store_buffer(previous);output.close()
	print("QUAD_RESULT=",JSON.stringify({"device":device,"driver":"vulkan","cases":CASES,"validation_ms":validate_ms,"upload_ms":upload_ms,"setup_total_ms":setup,"records":records,"repeat_exact":true}))
	clean();quit(0)
