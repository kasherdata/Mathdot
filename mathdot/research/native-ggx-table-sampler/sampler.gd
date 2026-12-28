extends SceneTree

var N: int = 64
const HELD: int = 310
var COUNT: int = HELD + 64*64
const LIMIT: float = 0.001
var rd: RenderingDevice
var owned: Array[RID] = []
var problem: String = ""
var seed: int = 0x7ad1142d

func _initialize():
	call_deferred("run")

func cleanup():
	if rd != null:
		for i in range(owned.size()-1,-1,-1):
			rd.free_rid(owned[i])
		rd.free()
		rd=null
	owned.clear()

func fail(message: String):
	cleanup()
	printerr("LUT_SAMPLER_FAIL: ",message)
	quit(1)

func digest(bytes: PackedByteArray) -> String:
	var ctx=HashingContext.new()
	ctx.start(HashingContext.HASH_SHA256)
	ctx.update(bytes)
	return ctx.finish().hex_encode()

func numeric(x: Variant) -> bool:
	return (typeof(x)==TYPE_INT or typeof(x)==TYPE_FLOAT) and is_finite(float(x))

func pair(x: Variant) -> bool:
	return typeof(x)==TYPE_ARRAY and x.size()==2 and numeric(x[0]) and numeric(x[1])

func pair_error(a: Array,b: Array) -> float:
	return maxf(absf(float(a[0])-float(b[0])),absf(float(a[1])-float(b[1])))

func rand01() -> float:
	seed=(seed*1664525+1013904223)&0xffffffff
	return float(seed)/4294967296.0

func fixed_points() -> Array:
	seed=0x7ad1142d
	var out: Array=[]
	for v in [0.0001,0.00015,0.0003,0.001,0.003,0.01,0.03,0.1,0.35,0.75,1.0]:
		for r in [0.0,0.0001,0.001,0.003,0.01,0.05,0.2,0.5,0.9,1.0]:
			out.append([v,r])
	for i in 100:
		out.append([0.0001+0.9999*rand01(),rand01()])
	for i in 100:
		out.append([0.0001+0.9999*pow(rand01(),4.0),pow(rand01(),2.0)])
	return out

# Decode half positive finite values without relying on Vector2/real_t conversion.
func half_value(bits: int) -> float:
	var e: int=(bits>>10)&31
	var m: int=bits&1023
	if (bits&0x8000)!=0 or e==31:
		return -1.0
	if e==0:
		return float(m)*pow(2.0,-24.0)
	return float(1024+m)*pow(2.0,float(e-25))

func texel(data: PackedByteArray,x: int,y: int) -> Array:
	var off: int=(y*N+x)*4
	return [half_value(data.decode_u16(off)),half_value(data.decode_u16(off+2))]

# Independent explicit scalar normalized clamp-to-edge linear interpolation.
func sample(data: PackedByteArray,u: float,v: float) -> Array:
	var x: float=clampf(u*N-0.5,0.0,float(N-1))
	var y: float=clampf(v*N-0.5,0.0,float(N-1))
	var i: int=floori(x)
	var j: int=floori(y)
	var a: float=x-i
	var b: float=y-j
	var p=texel(data,i,j)
	var q=texel(data,mini(i+1,N-1),j)
	var s=texel(data,i,mini(j+1,N-1))
	var t=texel(data,mini(i+1,N-1),mini(j+1,N-1))
	var result: Array=[]
	for k in 2:
		result.append((1.0-b)*((1.0-a)*p[k]+a*q[k])+b*((1.0-a)*s[k]+a*t[k]))
	return result

func parse_input(model: String) -> Dictionary:
	# Explicit fixed owned test filenames only; no arbitrary file or shader paths.
	N=64 if model=="corr" else 128
	COUNT=HELD+N*N
	var f=FileAccess.open("res://"+model+str(N)+"-warp-half.json",FileAccess.READ)
	if f==null or f.get_length()<10000 or f.get_length()>2097152:
		problem="missing/bad bounded report "+model
		return {}
	var all=f.get_buffer(f.get_length())
	f.close()
	var payload=JSON.parse_string(all.get_string_from_utf8())
	if typeof(payload)!=TYPE_DICTIONARY or not payload.has("nativeFixture"):
		problem="report lacks nativeFixture "+model
		return {}
	var fixture=payload.nativeFixture
	var names=["nonFresnel","Fresnel"] if model=="corr" else ["FresnelWeighted","total"]
	if typeof(fixture)!=TYPE_DICTIONARY or fixture.size()!=7 or fixture.get("model")!=model or fixture.get("mode")!="warp" or fixture.get("n")!=N or fixture.get("format")!="half" or fixture.get("channels")!=names:
		problem="wrong fixture model/layout/channels "+model
		return {}
	var h=fixture.get("byteHex")
	if typeof(h)!=TYPE_STRING or h.length()!=N*N*8:
		problem="wrong hex length "+model
		return {}
	var data: PackedByteArray=h.hex_decode()
	if data.size()!=N*N*4 or data.hex_encode()!=h:
		problem="noncanonical hex "+model
		return {}
	for off in range(0,data.size(),4):
		var a: float=half_value(data.decode_u16(off))
		var b: float=half_value(data.decode_u16(off+2))
		if a<0.0 or b<0.0 or a>1.0 or b>1.0:
			problem="nonfinite/out-of-domain half "+model
			return {}
		if model=="corr" and a+b>1.001:
			problem="correlated energy overshoot "+model
			return {}
		if model=="schlick" and a>b+0.001:
			problem="Schlick channel order "+model
			return {}
	var queries=fixture.get("queries")
	var expected_points=fixed_points()
	if typeof(queries)!=TYPE_ARRAY or queries.size()!=HELD or expected_points.size()!=HELD:
		problem="wrong fixed query count "+model
		return {}
	var uv=PackedByteArray()
	uv.resize(COUNT*8)
	var expected64: Array=[]
	var expected32: Array=[]
	var truth: Array=[]
	var uv_error_max: float=0.0
	var expected_error_max: float=0.0
	var reversed_max: float=0.0
	var swapped_max: float=0.0
	var naive_mapping_max: float=0.0
	for i in HELD:
		var q=queries[i]
		if typeof(q)!=TYPE_DICTIONARY or q.size()!=5 or not numeric(q.get("v")) or not numeric(q.get("r")) or not pair(q.get("uv")) or not pair(q.get("expected")) or not pair(q.get("truth")):
			problem="malformed query "+model
			return {}
		var v: float=q.v
		var r: float=q.r
		if absf(v-expected_points[i][0])>1e-14 or absf(r-expected_points[i][1])>1e-14 or v<0.0001 or v>1.0 or r<0.0 or r>1.0:
			problem="fixed heldout sequence mismatch "+model
			return {}
		# Native JSON decimal parsing counts leading zeros toward its 18-digit mantissa.
		# At grazing the fourth root magnifies that tiny loss; regenerate UV from
		# the independently checked, canonical fixed seed/list instead of parsed v/r.
		var cv: float=expected_points[i][0]
		var cr: float=expected_points[i][1]
		var u: float=(float(N-1)*pow(clampf((cv-0.0001)/0.9999,0.0,1.0),0.25)+0.5)/float(N)
		var w: float=(float(N-1)*sqrt(cr)+0.5)/float(N)
		if absf(u-q.uv[0])>1e-11 or absf(w-q.uv[1])>1e-11:
			problem="normalized UV mismatch "+model
			return {}
		var e64: Array=sample(data,q.uv[0],q.uv[1])
		var cpu_delta: float=pair_error(e64,q.expected)
		expected_error_max=maxf(expected_error_max,cpu_delta)
		if cpu_delta>1e-9 or q.truth[0]<0.0 or q.truth[1]<0.0 or q.truth[0]>1.00001 or q.truth[1]>1.00001:
			problem="software expectation mismatch "+model
			return {}
		# Upload exactly emitter's normalized coordinates as f32, recompute reference at represented values.
		uv.encode_float(8*i,q.uv[0])
		uv.encode_float(8*i+4,q.uv[1])
		var u32: float=uv.decode_float(8*i)
		var v32: float=uv.decode_float(8*i+4)
		var e32: Array=sample(data,u32,v32)
		uv_error_max=maxf(uv_error_max,pair_error(e64,e32))
		reversed_max=maxf(reversed_max,pair_error(e64,sample(data,q.uv[0],1.0-q.uv[1])))
		swapped_max=maxf(swapped_max,pair_error(e64,[e64[1],e64[0]]))
		naive_mapping_max=maxf(naive_mapping_max,pair_error(e64,sample(data,v,1.0-r)))
		expected64.append(e64)
		expected32.append(e32)
		truth.append(q.truth)
	for j in N:
		for i in N:
			var idx: int=HELD+j*N+i
			uv.encode_float(idx*8,(float(i)+0.5)/N)
			uv.encode_float(idx*8+4,(float(j)+0.5)/N)
			expected32.append(texel(data,i,j))
	if minf(reversed_max,minf(swapped_max,naive_mapping_max))<0.01:
		problem="negative mapping/channel controls too weak "+model
		return {}
	return {"model":model,"size":N,"raw":data,"uv":uv,"expected64":expected64,"expected32":expected32,"truth":truth,"input_sha256":digest(all),"texture_sha256":digest(data),"expected_error_max":expected_error_max,"uv_conversion_max":uv_error_max,"negative_controls":{"reverse_y":reversed_max,"swap_channels":swapped_max,"naive_native_coords":naive_mapping_max}}

func uniform(kind: int,binding: int,ids: Array) -> RDUniform:
	var u=RDUniform.new()
	u.uniform_type=kind
	u.binding=binding
	for id in ids:
		u.add_id(id)
	return u

func native_sample(input: Dictionary, shader: RID, pipe: RID, sampler: RID, fmt: RDTextureFormat) -> Dictionary:
	N=input["size"]
	COUNT=HELD+N*N
	fmt.width=N
	fmt.height=N
	var layers: Array[PackedByteArray]=[input.raw]
	var tex: RID=rd.texture_create(fmt,RDTextureView.new(),layers)
	if not tex.is_valid():
		problem="texture allocation"
		return {}
	owned.append(tex)
	var readback: PackedByteArray=rd.texture_get_data(tex,0)
	if readback!=input.raw:
		problem="texture byte mismatch"
		return {}
	var ib: RID=rd.storage_buffer_create(COUNT*8,input.uv)
	if not ib.is_valid():
		problem="input buffer allocation"
		return {}
	owned.append(ib)
	var sentinel=PackedByteArray()
	sentinel.resize(COUNT*8)
	for off in range(0,sentinel.size(),4):
		sentinel.encode_u32(off,0x7fc00000)
	var ob: RID=rd.storage_buffer_create(COUNT*8,sentinel)
	if not ob.is_valid():
		problem="output buffer allocation"
		return {}
	owned.append(ob)
	var us: RID=rd.uniform_set_create([uniform(RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE,0,[sampler,tex]),uniform(RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER,1,[ib]),uniform(RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER,2,[ob])],shader,0)
	if not us.is_valid():
		problem="uniform set allocation"
		return {}
	owned.append(us)
	var previous=PackedByteArray()
	var times: Array=[]
	var groups: int=ceili(float(COUNT)/64.0)
	if groups*64<COUNT or (groups-1)*64>=COUNT:
		problem="dispatch coverage mismatch"
		return {}
	for repeat in 3:
		var start: int=Time.get_ticks_usec()
		var cl: int=rd.compute_list_begin()
		rd.compute_list_bind_compute_pipeline(cl,pipe)
		rd.compute_list_bind_uniform_set(cl,us,0)
		rd.compute_list_dispatch(cl,groups,1,1)
		rd.compute_list_end()
		rd.submit()
		rd.sync()
		var dispatch: float=(Time.get_ticks_usec()-start)/1000.0
		start=Time.get_ticks_usec()
		var result: PackedByteArray=rd.buffer_get_data(ob)
		var read_ms: float=(Time.get_ticks_usec()-start)/1000.0
		if result.size()!=COUNT*8 or (repeat>0 and result!=previous):
			problem="GPU readback/repeat mismatch"
			return {}
		previous=result
		times.append({"dispatch_sync_ms":dispatch,"readback_ms":read_ms})
	var max_filter: float=0.0
	var max_truth: float=0.0
	var max_cpu_truth: float=0.0
	var rmse: float=0.0
	var worst: int=0
	var over_limit: int=0
	var center_mismatch: int=0
	var center_max_error: float=0.0
	var center_diagnostics: Array=[]
	var center_worst: Dictionary={}
	var center_rows: Array=[]
	center_rows.resize(N)
	center_rows.fill(0)
	var actual: Array=[]
	for i in COUNT:
		var value: Array=[previous.decode_float(i*8),previous.decode_float(i*8+4)]
		if not pair(value):
			problem="GPU nonfinite or unwritten sentinel index "+str(i)
			return {}
		var e: float=pair_error(value,input.expected32[i])
		if i>=HELD:
			if e!=0.0:
				center_mismatch+=1
				var k: int=i-HELD
				var row: int=floori(float(k)/float(N))
				center_rows[row]+=1
				var d: Dictionary={"query":i,"x":k%N,"y":row,"actual":value,"expected":input.expected32[i],"error":e,"uv":[input.uv.decode_float(i*8),input.uv.decode_float(i*8+4)],"half_bits":[input.raw.decode_u16(k*4),input.raw.decode_u16(k*4+2)]}
				if center_diagnostics.size()<12:
					center_diagnostics.append(d)
				if e>center_max_error:
					center_max_error=e
					center_worst=d
			continue
		if e>max_filter:
			max_filter=e
			worst=i
		rmse+=e*e
		over_limit+=int(e>LIMIT)
		max_truth=maxf(max_truth,pair_error(value,input.truth[i]))
		max_cpu_truth=maxf(max_cpu_truth,pair_error(input.expected64[i],input.truth[i]))
		actual.append(value)
	return {"model":input.model,"size":N,"input_sha256":input.input_sha256,"texture_sha256":input.texture_sha256,"texture_readback_exact":true,"sample_output_sha256":digest(previous),"repeat_exact":true,"heldout_count":HELD,"center_count":N*N,"center_mismatch":center_mismatch,"center_max_error":center_max_error,"center_first_mismatches":center_diagnostics,"center_worst":center_worst,"center_row_mismatch_counts":center_rows,"dispatch_groups":groups,"dispatch_invocations":groups*64,"max_filter_vs_f32_coordinate":max_filter,"filter_max_channel_rmse":sqrt(rmse/HELD),"max_gpu_vs_model_truth":max_truth,"max_software_vs_model_truth":max_cpu_truth,"expected_crosscheck_max":input.expected_error_max,"uv_conversion_error_max":input.uv_conversion_max,"negative_controls":input.negative_controls,"worst_query":worst,"worst_actual":actual[worst],"worst_expected":input.expected32[worst],"filter_over_limit":over_limit,"timings":times,"actual":actual}

func run():
	if DisplayServer.get_name().to_lower()=="headless" or RenderingServer.get_current_rendering_driver_name()!="vulkan" or RenderingServer.get_current_rendering_method()!="forward_plus":
		fail("physical Forward+ Vulkan required")
		return
	if FileAccess.file_exists("res://sampler-report.json"):
		fail("refuse overwrite; use fresh project")
		return
	var inputs: Array=[]
	for name in ["corr","schlick"]:
		var p: Dictionary=parse_input(name)
		if p.is_empty():
			fail(problem)
			return
		inputs.append(p)
	var truth_diff: float=0.0
	for i in HELD:
		var t: Array=inputs[0].truth[i]
		truth_diff=maxf(truth_diff,pair_error([t[1],t[0]+t[1]],inputs[1].truth[i]))
	if truth_diff<0.1:
		fail("independent model distinction control failed")
		return
	rd=RenderingServer.create_local_rendering_device()
	if rd==null:
		fail("local RenderingDevice unavailable")
		return
	var device: String=rd.get_device_name()
	var label: String=device.to_lower()
	if device.is_empty() or "llvmpipe" in label or "lavapipe" in label or "swiftshader" in label or "basic render" in label or "software" in label:
		fail("physical device not established")
		return
	var fmt=RDTextureFormat.new()
	fmt.width=N
	fmt.height=N
	fmt.depth=1
	fmt.array_layers=1
	fmt.mipmaps=1
	fmt.texture_type=RenderingDevice.TEXTURE_TYPE_2D
	fmt.format=RenderingDevice.DATA_FORMAT_R16G16_SFLOAT
	fmt.usage_bits=RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT|RenderingDevice.TEXTURE_USAGE_CAN_COPY_FROM_BIT
	if not rd.texture_is_format_supported_for_usage(fmt.format,fmt.usage_bits) or not rd.sampler_is_format_supported_for_filter(fmt.format,RenderingDevice.SAMPLER_FILTER_LINEAR):
		fail("RG16F linear sampling/readback unsupported")
		return
	var state=RDSamplerState.new()
	state.mag_filter=RenderingDevice.SAMPLER_FILTER_LINEAR
	state.min_filter=RenderingDevice.SAMPLER_FILTER_LINEAR
	state.repeat_u=RenderingDevice.SAMPLER_REPEAT_MODE_CLAMP_TO_EDGE
	state.repeat_v=RenderingDevice.SAMPLER_REPEAT_MODE_CLAMP_TO_EDGE
	state.repeat_w=RenderingDevice.SAMPLER_REPEAT_MODE_CLAMP_TO_EDGE
	state.max_lod=0.0
	state.min_lod=0.0
	var sampler: RID=rd.sampler_create(state)
	if not sampler.is_valid():
		fail("sampler allocation")
		return
	owned.append(sampler)
	var results: Array=[]
	for p in inputs:
		var source=RDShaderSource.new()
		source.source_compute=FileAccess.get_file_as_string("res://sample_corr64.comp" if p.model=="corr" else "res://sample_schlick128.comp")
		var spirv: RDShaderSPIRV=rd.shader_compile_spirv_from_source(source,false)
		if spirv==null or not spirv.get_stage_compile_error(RenderingDevice.SHADER_STAGE_COMPUTE).is_empty():
			fail("compute shader compilation")
			return
		var shader: RID=rd.shader_create_from_spirv(spirv)
		if not shader.is_valid():
			fail("shader allocation")
			return
		owned.append(shader)
		var pipe: RID=rd.compute_pipeline_create(shader)
		if not pipe.is_valid():
			fail("pipeline allocation")
			return
		owned.append(pipe)
		var result: Dictionary=native_sample(p,shader,pipe,sampler,fmt)
		if result.is_empty():
			fail(problem)
			return
		results.append(result)
	var gpu_diff: float=0.0
	for i in HELD:
		var t: Array=results[0].actual[i]
		gpu_diff=maxf(gpu_diff,pair_error([t[1],t[0]+t[1]],results[1].actual[i]))
	var ok: bool=gpu_diff>0.1
	for record in results:
		ok=ok and record.center_mismatch==0 and record.filter_over_limit==0
	var report={"ok":ok,"device":device,"format":"R16G16_SFLOAT","sizes":{"corr":64,"schlick":128},"filter_limit":LIMIT,"cross_model_truth_difference":truth_diff,"cross_model_gpu_packed_difference":gpu_diff,"results":results}
	var output=FileAccess.open("res://sampler-report.json",FileAccess.WRITE)
	if output==null:
		fail("report open error")
		return
	output.store_string(JSON.stringify(report,"\t"))
	output.close()
	print("LUT_SAMPLER_RESULT=",JSON.stringify(report))
	cleanup()
	quit(0 if ok else 1)
