extends SceneTree
const CASES=16512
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
	var o:=FileAccess.get_file_as_bytes("res://panels.bin")
	var n:=FileAccess.get_file_as_bytes("res://gauss.bin")
	var fr:=FileAccess.get_file_as_bytes("res://truth64.bin")
	var cr:=fr
	if h.size()!=528384 or o.size()!=2651056 or n.size()!=3552 or fr.size()!=CASES*16 or cr.size()!=CASES*16:
		fail("fixed compact binary sizes invalid");return
	var nf:=n.to_float32_array()
	var of:=o.to_float32_array()
	for i in range(0,nf.size(),8):
		for k in range(5):
			if not is_finite(nf[i+k]):
				fail("Gauss nonfinite");return
		if nf[i]<=0 or nf[i]>=1 or nf[i+1]<=0 or nf[i+2]<=0 or nf[i+3]<=0 or nf[i+4]<=0 or absf(nf[i+2]+nf[i+3]-1.0)>0.0000002 or nf[i+5]!=0 or nf[i+6]!=0 or nf[i+7]!=0:
			fail("Gauss invalid");return
	for i in range(0,of.size(),4):
		for k in range(3):
			if not is_finite(of[i+k]):
				fail("panel nonfinite");return
		if of[i]<0 or of[i+1]<=0 or of[i+2]<=0 or absf(of[i]+of[i+1]+of[i+2]-PI/2.0)>0.0000002 or of[i+3]!=0:
			fail("panel bounds invalid");return
	var pos:=0
	var total_outer:=0
	var total_evals:=0
	var orders:Dictionary={}
	for i in CASES:
		var p:int=i*32
		var oo:int=h.decode_u32(p); var oc:int=h.decode_u32(p+4)
		var io:int=h.decode_u32(p+8); var ic:int=h.decode_u32(p+12)
		var v:float=h.decode_float(p+16);var a2:float=h.decode_float(p+20);var gv:float=h.decode_float(p+24);var vx:float=h.decode_float(p+28)
		if oo!=pos or oc<9 or oc>16 or ic<16 or ic>21 or oc*ic*ic>4096 or (oo+oc)*16>o.size() or (io+ic)*32>n.size() or not is_finite(v) or not is_finite(a2) or not is_finite(gv) or not is_finite(vx) or v<=0 or v>1 or a2<=0 or a2>1.02 or (i<16384 and a2>1.0) or gv<=0 or gv>1 or vx<0 or vx>1 or absf(v*v+vx*vx-1.0)>0.0000002:
			fail("case header out of bounds");return
		if of[oo*4]!=0:
			fail("panel start invalid");return
		for j in range(1,oc):
			if absf(of[(oo+j)*4]-of[(oo+j-1)*4]-of[(oo+j-1)*4+2])>0.0000002:
				fail("panel chain invalid");return
		if orders.has(ic) and orders[ic]!=io:
			fail("Gauss order range mismatch");return
		orders[ic]=io
		pos+=oc;total_outer+=oc*ic;total_evals+=oc*ic*ic
	var pos_g:=0
	while pos_g<111:
		var found:=false
		for order in orders:
			if orders[order]==pos_g:
				var sum:=0.0
				for k in range(order):
					sum+=nf[8*(pos_g+k)+1]
				if absf(sum-2.0)>0.000002:
					fail("Gauss weight sum invalid");return
				pos_g+=order;found=true;break
		if not found:
			fail("Gauss range gap");return
	if pos!=165691 or pos_g!=111 or total_outer!=3292957 or total_evals!=65622835:
		fail("fixed compact counts invalid");return
	var finite:=fr.to_float64_array()
	var converged:=finite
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
	source.source_compute=FileAccess.get_file_as_string("res://bake_explicit_rne.comp")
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
	var format:=RDTextureFormat.new()
	format.width=128;format.height=129
	format.format=RenderingDevice.DATA_FORMAT_R16G16_SFLOAT
	format.usage_bits=RenderingDevice.TEXTURE_USAGE_STORAGE_BIT|RenderingDevice.TEXTURE_USAGE_CAN_COPY_FROM_BIT
	var out_half:=rd.texture_create(format,RDTextureView.new())
	if not out_half.is_valid():
		fail("half output invalid");return
	owned.append(out_half)
	var uhalf:=RDUniform.new()
	uhalf.uniform_type=RenderingDevice.UNIFORM_TYPE_IMAGE
	uhalf.binding=4;uhalf.add_id(out_half);uniforms.append(uhalf)
	var us:RID=rd.uniform_set_create(uniforms,shader,0)
	if not us.is_valid():
		fail("uniform set invalid");return
	owned.append(us)
	var upload_ms:=ms(upload_start)
	var setup:=ms(start)
	var records:Array=[]
	var previous:=PackedByteArray()
	var previous_half:=PackedByteArray()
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
		var raw_half:=rd.texture_get_data(out_half,0)
		var readback:=ms(t)
		if raw.size()!=CASES*8 or raw_half.size()!=CASES*4:
			fail("wrong readback size");return
		if repeat>0 and (raw!=previous or raw_half!=previous_half):
			fail("GPU repeat mismatch");return
		previous=raw
		previous_half=raw_half
		actual=raw.to_float32_array()
		var fmax:=0.0;var cmax:=0.0;var fsq:=0.0;var csq:=0.0;var peak:=0.0;var fi:=0;var ci:=0;var half_max:=0.0
		for i in range(CASES*2):
			if not is_finite(actual[i]) or actual[i]<0.0:
				fail("nonfinite or negative output");return
			var packed:float=raw_half.decode_half(i*2)
			if not is_finite(packed) or packed<0.0:
				fail("invalid half result");return
			half_max=maxf(half_max,absf(packed-converged[i]))
			var fd:float=absf(actual[i]-finite[i])
			var cd:float=absf(actual[i]-converged[i])
			if fd>fmax: fmax=fd;fi=i
			if cd>cmax: cmax=cd;ci=i
			fsq+=fd*fd;csq+=cd*cd
		for i in CASES:
			if actual[2*i]>actual[2*i+1]+0.000001:
				fail("A exceeds B");return
			peak=maxf(peak,actual[2*i+1])
		records.append({"repeat":repeat,"dispatch_sync_ms":dispatch,"readback_ms":readback,"finite_max":fmax,"oracle_max":cmax,"finite_rms":sqrt(fsq/(CASES*2)),"oracle_rms":sqrt(csq/(CASES*2)),"finite_worst":fi,"oracle_worst":ci,"peak_B":peak,"half_max":half_max})
		if fmax>0.000002 or cmax>0.000002 or peak>1.00001 or half_max>0.0005:
			print("QUAD_DIAGNOSTIC=",JSON.stringify(records[-1]))
			fail("reference/energy tolerance exceeded");return
	var output:=FileAccess.open("res://dfg-explicit-rne-f32.bin",FileAccess.WRITE)
	if output==null:
		fail("output open failed");return
	output.store_buffer(previous);output.close()
	var half_file:=FileAccess.open("res://dfg-explicit-rne-rg16f.bin",FileAccess.WRITE)
	if half_file==null:
		fail("half file open failed");return
	half_file.store_buffer(previous_half);half_file.close()
	print("QUAD_RESULT=",JSON.stringify({"device":device,"driver":"vulkan","cases":CASES,"validation_ms":validate_ms,"upload_ms":upload_ms,"setup_total_ms":setup,"records":records,"repeat_exact":true}))
	clean();quit(0)
