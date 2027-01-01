extends SceneTree
var failures: Array[String]=[]
func check(ok: bool,label: String) -> void:
	if not ok:failures.append(label)
func _initialize() -> void:call_deferred("_run")
func finish(info: Dictionary) -> void:
	info["failures"]=failures
	print("BILINEAR_POM_GPU_RESULT="+JSON.stringify(info))
	quit(0 if failures.is_empty() else 1)
func code(x: int,y: int,l: int) -> int:
	if l==0:return 160+(x+2*y)%32-16+((3*x-y)%64+64)%64-32
	if l==1:return 235 if ((x>>1)+int(y/3.0))&1 else 20
	if l==2:return 15 if x%17==0 or y%23==0 else 240
	if l==3:return (x*73+y*151+x*y*19)&255
	if l==4:
		if x==0 and y==0:return 80
		if (x==1 and y==0) or (x==0 and y==1):return 112
		if x==1 and y==1:return 207
		return 255
	return 26
func half_value(x: int,y: int,l: int) -> float:
	if l==4:
		if x==0 and y==0:return 0.3125
		if (x==1 and y==0) or (x==0 and y==1):return 0.4375
		if x==1 and y==1:return 0.8125
		return 1.0
	return float(code(x,y,l))/255.0
func make_tex(rd: RenderingDevice,n: int,layers: int,fmt: int,meta: bool,bytes: Array[PackedByteArray])->RID:
	var tf:=RDTextureFormat.new()
	tf.width=n;tf.height=n;tf.depth=1;tf.array_layers=layers;tf.mipmaps=1
	tf.texture_type=RenderingDevice.TEXTURE_TYPE_2D_ARRAY
	tf.format=RenderingDevice.DATA_FORMAT_R32_SFLOAT if meta else (RenderingDevice.DATA_FORMAT_R8_UNORM if fmt==0 else RenderingDevice.DATA_FORMAT_R16_SFLOAT)
	tf.usage_bits=RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT
	return rd.texture_create(tf,RDTextureView.new(),bytes)
func _run() -> void:
	var f: Variant=JSON.parse_string(FileAccess.get_file_as_string("res://fixture.json"))
	if typeof(f)!=TYPE_DICTIONARY or not f.has("rows") or f.rows.size()!=229:
		check(false,"fixture missing");finish({});return
	var rd:=RenderingServer.create_local_rendering_device()
	if rd==null:
		check(false,"actual Vulkan RenderingDevice required");finish({});return
	var src:=RDShaderSource.new();src.source_compute=FileAccess.get_file_as_string("res://fixture.glsl")
	var sp:=rd.shader_compile_spirv_from_source(src)
	if sp==null:
		check(false,"shader compiler unavailable");rd.free();finish({});return
	var err:=sp.get_stage_compile_error(RenderingDevice.SHADER_STAGE_COMPUTE)
	if not err.is_empty():
		check(false,err);rd.free();finish({});return
	var shader:=rd.shader_create_from_spirv(sp)
	if not shader.is_valid():
		check(false,"native shader unsupported");rd.free();finish({});return
	var pipeline:=rd.compute_pipeline_create(shader)
	if not pipeline.is_valid():
		check(false,"native pipeline unsupported");rd.free_rid(shader);rd.free();finish({});return
	var input:=PackedByteArray();input.resize(f.rows.size()*32)
	for i in range(f.rows.size()):
		for j in range(8):input.encode_float(i*32+j*4,float(f.rows[i].input[j]))
	var buffers: Array[RID]=[rd.storage_buffer_create(input.size(),input),rd.storage_buffer_create(f.rows.size()*48)]
	var state:=RDSamplerState.new()
	state.mag_filter=RenderingDevice.SAMPLER_FILTER_LINEAR;state.min_filter=RenderingDevice.SAMPLER_FILTER_LINEAR
	state.mip_filter=RenderingDevice.SAMPLER_FILTER_NEAREST
	state.repeat_u=RenderingDevice.SAMPLER_REPEAT_MODE_REPEAT
	state.repeat_v=RenderingDevice.SAMPLER_REPEAT_MODE_REPEAT
	var sampling:=rd.sampler_create(state)
	state.mag_filter=RenderingDevice.SAMPLER_FILTER_NEAREST;state.min_filter=RenderingDevice.SAMPLER_FILTER_NEAREST
	var min_sampling:=rd.sampler_create(state)
	var all_info: Array=[]
	var n:=int(f.size);var layers:=int(f.layers)
	for fmt in range(2):
		var images: Array[PackedByteArray]=[];var mins: Array[PackedByteArray]=[]
		for l in range(layers):
			var raw:=PackedByteArray();raw.resize(n*n*(fmt+1))
			for y in range(n):
				for x in range(n):
					var i:=y*n+x
					if fmt==0:raw[i]=code(x,y,l)
					else:raw.encode_half(2*i,half_value(x,y,l))
			images.append(raw)
			var meta:=PackedByteArray();var bn:=n>>2;meta.resize(bn*bn*4)
			for y in range(bn):
				for x in range(bn):
					var depth:=1.0
					for dy in range(5):
						for dx in range(5):
							var i:=((4*y+dy)%n)*n+(4*x+dx)%n
							var v:=float(raw[i])/255.0 if fmt==0 else raw.decode_half(i*2)
							depth=minf(depth,v)
					# Lower-round allowance; layer 5 intentionally stale and prohibited.
					meta.encode_float((y*bn+x)*4,.9 if l==5 else maxf(depth-0.0000001,0.0))
			mins.append(meta)
		var tex:=make_tex(rd,n,layers,fmt,false,images)
		var mintex:=make_tex(rd,n>>2,layers,fmt,true,mins)
		if not tex.is_valid() or not mintex.is_valid():
			check(false,"texture format unsupported %d"%fmt);break
		var uniforms: Array[RDUniform]=[]
		for i in range(4):
			var u:=RDUniform.new();u.binding=i
			if i<2:
				u.uniform_type=RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER;u.add_id(buffers[i])
			else:
				u.uniform_type=RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE
				u.add_id(sampling if i==2 else min_sampling);u.add_id(tex if i==2 else mintex)
			uniforms.append(u)
		var uset:=rd.uniform_set_create(uniforms,shader,0)
		var push:=PackedByteArray();push.resize(16);push.encode_u32(0,f.rows.size());push.encode_u32(4,n)
		var list:=rd.compute_list_begin()
		rd.compute_list_bind_compute_pipeline(list,pipeline);rd.compute_list_bind_uniform_set(list,uset,0)
		rd.compute_list_set_push_constant(list,push,push.size())
		rd.compute_list_dispatch(list,ceili(float(f.rows.size())/64.0),1,1)
		rd.compute_list_end();rd.submit();rd.sync()
		var data:=rd.buffer_get_data(buffers[1])
		var counts: Array[int]=[0,0,0,0,0]
		var max_root:=0.0;var max_manual:=0.0;var max_hardware:=0.0
		var old_max:=0.0;var old_bad:=0;var old_invalid:=0
		var reads:=0;var gather_reads:=0;var meta_reads:=0
		for i in range(f.rows.size()):
			var q: Dictionary=f.rows[i];var expected: Dictionary=q.expected[fmt];var off:=i*48
			var s:=data.decode_float(off+4);var t:=data.decode_float(off);var source:=data.decode_float(off+16)
			var valid: bool=is_finite(s) and s>=0 and s<=4 and s==floor(s)
			check(valid,"status range %d/%d"%[fmt,i])
			if not valid:continue
			counts[int(s)]+=1
			check(s==float(expected.status),"expected status %d/%d"%[fmt,i])
			var c:=int(data.decode_float(off+8));var m:=int(data.decode_float(off+12));var b:=int(data.decode_float(off+20))
			gather_reads+=c;meta_reads+=m;reads+=b
			if s==1:
				check(data.decode_u32(off+32)==data.decode_u32(off) and data.decode_float(off+36)==1.0,"selected promoted %d/%d"%[fmt,i])
				var e:=absf(t-float(expected.t));var em:=absf(data.decode_float(off+24));var eh:=absf(data.decode_float(off+28))
				max_root=maxf(max_root,e);max_manual=maxf(max_manual,em);max_hardware=maxf(max_hardware,eh)
				check(is_finite(t) and t>=0 and t<=1 and e<0.00002,"first root %d/%d"%[fmt,i])
				check(em<0.00002 and eh<0.006,"manual/hardware depth residual %d/%d"%[fmt,i])
			else:
				check(t==-1.0,"refusal sentinel %d/%d"%[fmt,i])
				if s==2:check(data.decode_float(off+32)==-1.0 and data.decode_float(off+36)==0.0,"invalid no fallback %d/%d"%[fmt,i])
				else:check(data.decode_u32(off+32)==data.decode_u32(off+16) and data.decode_float(off+36)==2.0,"fallback source exact %d/%d"%[fmt,i])
			if s==2:check(c==0 and m==0 and b==0 and source==-1.0,"stale/sampler refusal before reads %d/%d"%[fmt,i])
			else:
				if not is_finite(source) or source<0:old_invalid+=1
				else:
					var er:=absf(source-float(expected.t));old_max=maxf(old_max,er);old_bad+=1 if er>.001 else 0
		check(counts==([10,216,3,0,0] if fmt==0 else [13,213,3,0,0]),"count gate %d"%fmt)
		all_info.append({"format":fmt,"counts":counts,"root_max":max_root,"manual_max":max_manual,"hardware_max":max_hardware,"source_max":old_max,"source_bad":old_bad,"source_invalid":old_invalid,"source_samples":reads,"cell_gathers":gather_reads,"min_metadata_reads":meta_reads})
		rd.free_rid(uset);rd.free_rid(tex);rd.free_rid(mintex)
	for b in buffers:rd.free_rid(b)
	rd.free_rid(sampling);rd.free_rid(min_sampling);rd.free_rid(pipeline);rd.free_rid(shader);rd.free()
	finish({"formats":all_info,"queries":f.rows.size()})
