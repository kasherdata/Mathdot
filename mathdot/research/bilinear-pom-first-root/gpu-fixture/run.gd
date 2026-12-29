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
# Explicit IEEE binary16 RN-even encoding to agree with frozen.cpp.
# Do not use PackedByteArray.encode_half, which truncates in this engine.
const RN_U8_HALF = [
	0x0000, 0x1c04, 0x2004, 0x2206, 0x2404, 0x2505, 0x2606, 0x2707, 0x2804, 0x2885, 0x2905, 0x2986, 0x2a06, 0x2a87, 0x2b07, 0x2b88,
	0x2c04, 0x2c44, 0x2c85, 0x2cc5, 0x2d05, 0x2d45, 0x2d86, 0x2dc6, 0x2e06, 0x2e46, 0x2e87, 0x2ec7, 0x2f07, 0x2f47, 0x2f88, 0x2fc8,
	0x3004, 0x3024, 0x3044, 0x3064, 0x3085, 0x30a5, 0x30c5, 0x30e5, 0x3105, 0x3125, 0x3145, 0x3165, 0x3186, 0x31a6, 0x31c6, 0x31e6,
	0x3206, 0x3226, 0x3246, 0x3266, 0x3287, 0x32a7, 0x32c7, 0x32e7, 0x3307, 0x3327, 0x3347, 0x3367, 0x3388, 0x33a8, 0x33c8, 0x33e8,
	0x3404, 0x3414, 0x3424, 0x3434, 0x3444, 0x3454, 0x3464, 0x3474, 0x3485, 0x3495, 0x34a5, 0x34b5, 0x34c5, 0x34d5, 0x34e5, 0x34f5,
	0x3505, 0x3515, 0x3525, 0x3535, 0x3545, 0x3555, 0x3565, 0x3575, 0x3586, 0x3596, 0x35a6, 0x35b6, 0x35c6, 0x35d6, 0x35e6, 0x35f6,
	0x3606, 0x3616, 0x3626, 0x3636, 0x3646, 0x3656, 0x3666, 0x3676, 0x3687, 0x3697, 0x36a7, 0x36b7, 0x36c7, 0x36d7, 0x36e7, 0x36f7,
	0x3707, 0x3717, 0x3727, 0x3737, 0x3747, 0x3757, 0x3767, 0x3777, 0x3788, 0x3798, 0x37a8, 0x37b8, 0x37c8, 0x37d8, 0x37e8, 0x37f8,
	0x3804, 0x380c, 0x3814, 0x381c, 0x3824, 0x382c, 0x3834, 0x383c, 0x3844, 0x384c, 0x3854, 0x385c, 0x3864, 0x386c, 0x3874, 0x387c,
	0x3885, 0x388d, 0x3895, 0x389d, 0x38a5, 0x38ad, 0x38b5, 0x38bd, 0x38c5, 0x38cd, 0x38d5, 0x38dd, 0x38e5, 0x38ed, 0x38f5, 0x38fd,
	0x3905, 0x390d, 0x3915, 0x391d, 0x3925, 0x392d, 0x3935, 0x393d, 0x3945, 0x394d, 0x3955, 0x395d, 0x3965, 0x396d, 0x3975, 0x397d,
	0x3986, 0x398e, 0x3996, 0x399e, 0x39a6, 0x39ae, 0x39b6, 0x39be, 0x39c6, 0x39ce, 0x39d6, 0x39de, 0x39e6, 0x39ee, 0x39f6, 0x39fe,
	0x3a06, 0x3a0e, 0x3a16, 0x3a1e, 0x3a26, 0x3a2e, 0x3a36, 0x3a3e, 0x3a46, 0x3a4e, 0x3a56, 0x3a5e, 0x3a66, 0x3a6e, 0x3a76, 0x3a7e,
	0x3a87, 0x3a8f, 0x3a97, 0x3a9f, 0x3aa7, 0x3aaf, 0x3ab7, 0x3abf, 0x3ac7, 0x3acf, 0x3ad7, 0x3adf, 0x3ae7, 0x3aef, 0x3af7, 0x3aff,
	0x3b07, 0x3b0f, 0x3b17, 0x3b1f, 0x3b27, 0x3b2f, 0x3b37, 0x3b3f, 0x3b47, 0x3b4f, 0x3b57, 0x3b5f, 0x3b67, 0x3b6f, 0x3b77, 0x3b7f,
	0x3b88, 0x3b90, 0x3b98, 0x3ba0, 0x3ba8, 0x3bb0, 0x3bb8, 0x3bc0, 0x3bc8, 0x3bd0, 0x3bd8, 0x3be0, 0x3be8, 0x3bf0, 0x3bf8, 0x3c00
]
func rn_half_bits(x: int,y: int,l: int) -> int:
	if l==4:
		if x==0 and y==0:return 0x3500
		if (x==1 and y==0) or (x==0 and y==1):return 0x3700
		if x==1 and y==1:return 0x3a80
		return 0x3c00
	return RN_U8_HALF[code(x,y,l)]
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
					else:raw.encode_u16(2*i,rn_half_bits(x,y,l))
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
