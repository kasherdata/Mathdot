extends SceneTree
const CASES=4237
const MODES=["legacy","vndf","transformed"]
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
	var s:=FileAccess.get_file_as_bytes("res://samples.bin")
	var cr:=FileAccess.get_file_as_bytes("res://converged_ref64.bin")
	if h.size()!=135584 or o.size()!=685584 or n.size()!=4256 or s.size()!=65536 or cr.size()!=CASES*16:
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
	var expected:Array=[]
	for i in 4096:
		expected.append([(float(i%64)+0.5)/64.0,(float(floori(float(i)/64.0))+0.5)/64.0])
	for v in [0.001,0.005,0.02,0.1,0.5,1.0]:
		for r in [0.01,0.075,0.25,0.9]: expected.append([v,r])
	for v in [0.0001,0.0003,0.0015,0.003,0.0075,0.015,0.03,0.06,0.15,0.35,0.7,0.97,0.9999]:
		for r in [0.001,0.003,0.025,0.05,0.12,0.3,0.6,0.85,0.999]: expected.append([v,r])
	if expected.size()!=CASES:
		fail("fixed case count mismatch");return
	var pos:=0
	var total_outer:=0
	var total_evals:=0
	var orders:Dictionary={}
	for i in CASES:
		var p:int=i*32
		var oo:int=h.decode_u32(p); var oc:int=h.decode_u32(p+4)
		var io:int=h.decode_u32(p+8); var ic:int=h.decode_u32(p+12)
		var v:float=h.decode_float(p+16);var a2:float=h.decode_float(p+20);var gv:float=h.decode_float(p+24);var vx:float=h.decode_float(p+28)
		if oo!=pos or oc<8 or oc>16 or ic<16 or ic>22 or oc*ic*ic>4096 or (oo+oc)*16>o.size() or (io+ic)*32>n.size() or not is_finite(v) or not is_finite(a2) or not is_finite(gv) or not is_finite(vx) or v<=0 or v>1 or a2<=0 or a2>1 or gv<=0 or gv>1 or vx<0 or vx>1 or absf(v*v+vx*vx-1.0)>0.0000002:
			fail("case header out of bounds");return
		var ev:float=expected[i][0];var er:float=expected[i][1]
		var ea:float=er*er;var e2:float=ea*ea
		var ex:float=sqrt((1.0-ev)*(1.0+ev));var eg:float=sqrt(e2*ex*ex+ev*ev)
		if absf(v-ev)>0.00000006 or absf(a2-e2)>e2*0.0000002 or absf(vx-ex)>0.00000006 or absf(gv-eg)>0.00000006:
			fail("fixed parameters mismatch");return
		if of[oo*4]!=0:
			fail("panel start invalid");return
		for j in range(1,oc):
			if absf(of[(oo+j)*4]-of[(oo+j-1)*4]-of[(oo+j-1)*4+2])>0.0000002:
				fail("panel chain invalid");return
		if orders.has(ic) and orders[ic]!=io:
			fail("Gauss order range mismatch");return
		orders[ic]=io
		pos+=oc;total_outer+=oc*ic;total_evals+=oc*ic*ic
	if orders.size()!=7:
		fail("fixed Gauss order count invalid");return
	var offset_seen:Dictionary={}
	for order in orders:
		if offset_seen.has(orders[order]):
			fail("duplicate Gauss range");return
		offset_seen[orders[order]]=true
	var pos_g:=0
	while pos_g<133:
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
	if pos!=42849 or pos_g!=133 or total_outer!=847848 or total_evals!=16831686:
		fail("fixed compact counts invalid");return
	var sf:=s.to_float32_array()
	for i in 4096:
		var p:int=i*4
		if sf[p]!=(float(i)+0.5)/4096.0 or not is_finite(sf[p+1]) or not is_finite(sf[p+2]) or absf(sf[p+1]*sf[p+1]+sf[p+2]*sf[p+2]-1.0)>0.0000002 or sf[p+3]!=0.0:
			fail("sample table invalid");return
	var truth:=cr.to_float64_array()
	var finite:Dictionary={}
	for i in range(CASES*2):
		if not is_finite(truth[i]) or truth[i]<0.0 or truth[i]>1.001:
			fail("truth reference invalid");return
	for name in MODES:
		var raw:=FileAccess.get_file_as_bytes("res://finite-"+name+".bin")
		if raw.size()!=CASES*16:
			fail("finite reference size "+name);return
		var a:=raw.to_float64_array()
		for x in a:
			if not is_finite(x) or x<0.0 or x>2.0:
				fail("finite reference invalid "+name);return
		finite[name]=a
		if FileAccess.file_exists("res://gpu-"+name+".bin"):
			fail("refusing overwrite; use fresh output folder");return
	if FileAccess.file_exists("res://pilot-report.json"):
		fail("refusing overwrite of pilot report");return
	var validate_ms:=ms(start)
	rd=RenderingServer.create_local_rendering_device()
	if rd==null:
		fail("no local RenderingDevice");return
	var device:String=rd.get_device_name()
	var dn:=device.to_lower()
	if device.is_empty() or "llvmpipe" in dn or "lavapipe" in dn or "swiftshader" in dn or "basic render" in dn or "software" in dn:
		fail("physical GPU not established");return
	var upload_start:=Time.get_ticks_usec()
	var shared_bufs:Array[RID]=[]
	for data in [h,o,n,s]:
		var buf:RID=rd.storage_buffer_create(data.size(),data)
		if not buf.is_valid():
			fail("fixed input buffer invalid");return
		owned.append(buf)
		shared_bufs.append(buf)
	var upload_ms:=ms(upload_start)
	var pipelines:Dictionary={}
	var sets:Dictionary={}
	var outputs:Dictionary={}
	var setup_by_mode:Dictionary={}
	for name in MODES:
		var t:=Time.get_ticks_usec()
		var source:=RDShaderSource.new()
		source.source_compute=FileAccess.get_file_as_string("res://bake-"+name+".comp")
		var spirv:RDShaderSPIRV=rd.shader_compile_spirv_from_source(source,false)
		if spirv==null:
			fail("SPIR-V compile failed "+name);return
		var err:String=spirv.get_stage_compile_error(RenderingDevice.SHADER_STAGE_COMPUTE)
		if not err.is_empty() or spirv.get_stage_bytecode(RenderingDevice.SHADER_STAGE_COMPUTE).is_empty():
			fail("compute compile "+name+": "+err);return
		var shader:RID=rd.shader_create_from_spirv(spirv)
		if not shader.is_valid():
			fail("shader invalid "+name);return
		owned.append(shader)
		var pipe:RID=rd.compute_pipeline_create(shader)
		if not pipe.is_valid():
			fail("pipeline invalid "+name);return
		owned.append(pipe)
		var ob:RID=rd.storage_buffer_create(CASES*8)
		if not ob.is_valid():
			fail("output invalid "+name);return
		owned.append(ob)
		var bufs:Array[RID]=[shared_bufs[0]]
		if name=="transformed":
			bufs.append(shared_bufs[1]);bufs.append(shared_bufs[2])
		else:
			bufs.append(shared_bufs[3])
		bufs.append(ob)
		var uniforms:Array[RDUniform]=[]
		for i in bufs.size():
			var u:=RDUniform.new()
			u.uniform_type=RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER
			u.binding=i;u.add_id(bufs[i]);uniforms.append(u)
		var us:RID=rd.uniform_set_create(uniforms,shader,0)
		if not us.is_valid():
			fail("uniform set invalid "+name);return
		owned.append(us)
		pipelines[name]=pipe;sets[name]=us;outputs[name]=ob;setup_by_mode[name]=ms(t)
	var setup:=ms(start)
	var records:Array=[]
	var previous:Dictionary={}
	var actual:Dictionary={}
	var order_list:Array=[["legacy","vndf","transformed"],["vndf","transformed","legacy"],["transformed","legacy","vndf"],["transformed","vndf","legacy"],["legacy","transformed","vndf"],["vndf","legacy","transformed"]]
	# First full dispatch+readback per method is warm-up and explicitly marked.
	var passes:Array=[["legacy","vndf","transformed"]]
	passes.append_array(order_list)
	for repeat in passes.size():
		for name in passes[repeat]:
			var t:=Time.get_ticks_usec()
			var list:int=rd.compute_list_begin()
			rd.compute_list_bind_compute_pipeline(list,pipelines[name])
			rd.compute_list_bind_uniform_set(list,sets[name],0)
			rd.compute_list_dispatch(list,CASES,1,1)
			rd.compute_list_end()
			rd.submit();rd.sync()
			var dispatch:=ms(t)
			t=Time.get_ticks_usec()
			var raw:PackedByteArray=rd.buffer_get_data(outputs[name])
			var readback:=ms(t)
			if raw.size()!=CASES*8:
				fail("wrong readback size "+name);return
			if previous.has(name) and raw!=previous[name]:
				fail("GPU repeat mismatch "+name);return
			previous[name]=raw
			var a:=raw.to_float32_array()
			actual[name]=a
			var f:PackedFloat64Array=finite[name]
			var fmax:=0.0;var cmax:=0.0;var fsq:=0.0;var csq:=0.0;var peak:=0.0;var fi:=0;var ci:=0
			var over1e6:=0;var over1e3:=0;var energy_overshoot:=0
			for i in range(CASES*2):
				if not is_finite(a[i]) or a[i]<0.0 or a[i]>2.0:
					fail("nonfinite/negative/invalid GPU output "+name);return
				var fd:float=absf(a[i]-f[i]);var cd:float=absf(a[i]-truth[i])
				if fd>fmax: fmax=fd;fi=i
				if cd>cmax: cmax=cd;ci=i
				fsq+=fd*fd;csq+=cd*cd
			for i in CASES:
				var pe:float=maxf(absf(a[2*i]-truth[2*i]),absf(a[2*i+1]-truth[2*i+1]))
				if pe>0.000001: over1e6+=1
				if pe>0.001: over1e3+=1
				var energy:float=a[2*i]+a[2*i+1]
				peak=maxf(peak,energy)
				if energy>1.00001: energy_overshoot+=1
			records.append({"method":name,"repeat":repeat,"warmup":repeat==0,"dispatch_sync_ms":dispatch,"readback_ms":readback,"finite_max":fmax,"oracle_max":cmax,"finite_rms":sqrt(fsq/(CASES*2)),"oracle_rms":sqrt(csq/(CASES*2)),"finite_worst":fi,"oracle_worst":ci,"peak_energy":peak,"pairs_gt_1e-6":over1e6,"pairs_gt_1e-3":over1e3,"energy_overshoot":energy_overshoot})
			# Legacy/cap quality errors are reported, not silently rejected for
			# under-resolved sampling; transformed has predeclared stricter gate.
			if name=="transformed" and (fmax>0.000001 or cmax>0.000002 or peak>1.00001):
				print("AB_DIAGNOSTIC=",JSON.stringify(records[-1]))
				fail("transformed reference/energy tolerance exceeded");return
	var comparison:Dictionary={}
	var trans:PackedFloat32Array=actual["transformed"]
	for name in ["legacy","vndf"]:
		var a:PackedFloat32Array=actual[name]
		var wins_grid:=0;var wins_all:=0;var ties:=0
		for i in CASES:
			var old_err:float=maxf(absf(a[2*i]-truth[2*i]),absf(a[2*i+1]-truth[2*i+1]))
			var new_err:float=maxf(absf(trans[2*i]-truth[2*i]),absf(trans[2*i+1]-truth[2*i+1]))
			if new_err<old_err:
				wins_all+=1
				if i<4096:wins_grid+=1
			elif new_err==old_err:ties+=1
		comparison[name]={"transformed_strict_wins_grid":wins_grid,"transformed_strict_wins_all":wins_all,"ties_all":ties}
	for name in MODES:
		var output:=FileAccess.open("res://gpu-"+name+".bin",FileAccess.WRITE)
		if output==null:
			fail("output open failed "+name);return
		output.store_buffer(previous[name]);output.close()
	var report={"device":device,"driver":"vulkan","cases":CASES,"grid":4096,"legacy_evaluation_cap_total":17354752,"transformed_evaluation_cap_total":16831686,"validation_ms":validate_ms,"upload_ms":upload_ms,"setup_total_ms":setup,"setup_by_mode_ms":setup_by_mode,"records":records,"comparison":comparison,"repeat_exact":true}
	var file:=FileAccess.open("res://pilot-report.json",FileAccess.WRITE)
	if file==null:
		fail("report open failed");return
	file.store_string(JSON.stringify(report));file.close()
	print("AB_RESULT=",JSON.stringify(report))
	clean();quit(0)
