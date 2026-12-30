extends SceneTree

const COUNT=34133
var opts={}
var manifest={}
var rd: RenderingDevice
var owned: Array[RID]=[]
var tex={}
var sampler={}
var buffers={}
var failure=""
func _initialize():call_deferred("run")
func args():
	for x in OS.get_cmdline_user_args():
		if x.begins_with("--") and x.contains("="):
			var p=x.substr(2).split("=",true,1)
			opts[p[0]]=p[1]
func val(k:String,d:String)->String:return str(opts.get(k,d))
func die(msg:String):
	push_error(msg)
	failure=msg
func keep(r:RID)->RID:
	if r.is_valid():owned.append(r)
	return r
func data(case_name:String,n:String)->PackedByteArray:
	return FileAccess.get_file_as_bytes("res://assets/"+case_name+"/"+n)
func validate()->bool:
	var checks=0
	var formats={"code.r8":Image.FORMAT_R8,"source.r16":Image.FORMAT_R16,"decoded.r16":Image.FORMAT_R16,"bc4.bin":Image.FORMAT_RGTC_R,"bc4_opt.bin":Image.FORMAT_RGTC_R,"bc5.bin":Image.FORMAT_RGTC_RG}
	for case_name in manifest:
		var m=manifest[case_name]
		for n in m.files:
			var p="res://assets/"+case_name+"/"+n
			var b=FileAccess.get_file_as_bytes(p)
			if b.size()!=int(m.files[n].bytes) or FileAccess.get_sha256(p)!=m.files[n].sha256:
				die("File hash/size "+case_name+" "+n);return false
			checks+=1
			if formats.has(n):
				var im=Image.create_from_data(128,128,true,formats[n],b)
				if not im or im.is_empty() or im.get_mipmap_count()!=7 or im.get_data()!=b:
					die("Image format or raw mip mismatch "+case_name+" "+n);return false
				checks+=1
		var meta=data(case_name,"meta.bin")
		var mi=Image.create_from_data(int(m.metadata_words),1,false,Image.FORMAT_RGBA8,meta)
		if mi.is_empty() or mi.get_data()!=meta:
			die("Metadata image mismatch");return false
		checks+=1
		var levels=data(case_name,"levels.bin").to_int32_array()
		if levels.size()!=16:die("Level descriptor size");return false
		for j in range(8):
			if levels[j]!=int(m.mip_base[j]) or levels[j+8]!=int(m.routes[j]):die("Level descriptor values");return false
		checks+=1
	print("CPU VALIDATED ",checks," hashes, native image formats/mips, metadata/level records. No GPU sampling.")
	return true
func make_tex(case_name:String,n:String,fmt:int)->RID:
	if not rd.texture_is_format_supported_for_usage(fmt,RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT):
		die("Native texture format not supported: "+n);return RID()
	var f=RDTextureFormat.new()
	f.width=128;f.height=128;f.depth=1;f.array_layers=1;f.mipmaps=8
	f.texture_type=RenderingDevice.TEXTURE_TYPE_2D;f.format=fmt
	f.usage_bits=RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT
	var r=keep(rd.texture_create(f,RDTextureView.new(),[data(case_name,n)]))
	if not r.is_valid():die("Texture creation failed "+n)
	return r
func make_sampler(clamp_edge:bool,aniso:bool)->RID:
	var s=RDSamplerState.new()
	s.min_filter=RenderingDevice.SAMPLER_FILTER_LINEAR;s.mag_filter=RenderingDevice.SAMPLER_FILTER_LINEAR;s.mip_filter=RenderingDevice.SAMPLER_FILTER_LINEAR
	s.repeat_u=RenderingDevice.SAMPLER_REPEAT_MODE_CLAMP_TO_EDGE if clamp_edge else RenderingDevice.SAMPLER_REPEAT_MODE_REPEAT
	s.repeat_v=s.repeat_u;s.repeat_w=s.repeat_u;s.min_lod=0.0;s.max_lod=7.0
	s.use_anisotropy=aniso;s.anisotropy_max=8.0 if aniso else 1.0
	return keep(rd.sampler_create(s))
func init_rd(case_name:String)->bool:
	rd=RenderingServer.create_local_rendering_device()
	if rd==null:die("No local RenderingDevice (real Vulkan/D3D12 required)");return false
	var f={"code.r8":RenderingDevice.DATA_FORMAT_R8_UNORM,"source.r16":RenderingDevice.DATA_FORMAT_R16_UNORM,"decoded.r16":RenderingDevice.DATA_FORMAT_R16_UNORM,"bc4.bin":RenderingDevice.DATA_FORMAT_BC4_UNORM_BLOCK,"bc4_opt.bin":RenderingDevice.DATA_FORMAT_BC4_UNORM_BLOCK,"bc5.bin":RenderingDevice.DATA_FORMAT_BC5_UNORM_BLOCK}
	for n in f:
		tex[n]=make_tex(case_name,n,f[n])
		if not tex[n].is_valid():return false
	sampler["repeat"]=make_sampler(false,false);sampler["clamp"]=make_sampler(true,false);sampler["aniso"]=make_sampler(false,true)
	for n in sampler:
		if not sampler[n].is_valid():die("Sampler creation failed "+n);return false
	for n in ["meta.bin","levels.bin"]:
		var b=data(case_name,n);buffers[n]=keep(rd.storage_buffer_create(b.size(),b))
		if not buffers[n].is_valid():die("Storage buffer "+n);return false
	return true
func make_uniform(binding:int,ids:Array[RID],type:int)->RDUniform:
	var u=RDUniform.new();u.binding=binding;u.uniform_type=type
	for r in ids:u.add_id(r)
	return u
func binding_list(out:RID)->Dictionary:
	var a={}
	var refs={0:["code.r8","repeat"],2:["source.r16","repeat"],3:["decoded.r16","repeat"],4:["bc4.bin","repeat"],5:["bc4_opt.bin","repeat"],6:["bc5.bin","repeat"],7:["source.r16","clamp"],8:["source.r16","aniso"],9:["decoded.r16","aniso"]}
	for k in refs:
		var z=refs[k];a[k]=make_uniform(k,[sampler[z[1]],tex[z[0]]],RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE)
	a[1]=make_uniform(1,[buffers["meta.bin"]],RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER)
	a[10]=make_uniform(10,[out],RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER)
	a[11]=make_uniform(11,[buffers["levels.bin"]],RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER)
	return a
func required_bindings(bytes:PackedByteArray)->Array[int]:
	var w=bytes.to_int32_array();var i=5;var binding={};var sets={}
	while i<w.size():
		var count=(w[i]>>16)&65535;var op=w[i]&65535
		if count<1 or i+count>w.size():die("Invalid SPIR-V");return []
		if op==71 and count>=4:
			if w[i+2]==33:binding[w[i+1]]=w[i+3]
			if w[i+2]==34:sets[w[i+1]]=w[i+3]
		i+=count
	var out:Array[int]=[]
	for t in binding:
		if sets.get(t,-1)==0:out.append(binding[t])
	out.sort();return out
func make_program(src:String,bytes:int)->Dictionary:
	var ss=RDShaderSource.new();ss.source_compute=src
	var sp=rd.shader_compile_spirv_from_source(ss)
	var err=sp.get_stage_compile_error(RenderingDevice.SHADER_STAGE_COMPUTE)
	if not err.is_empty():die("Native RD shader compile: "+err);return {}
	var bytecode=sp.get_stage_bytecode(RenderingDevice.SHADER_STAGE_COMPUTE)
	var shader=keep(rd.shader_create_from_spirv(sp))
	if not shader.is_valid():die("Native shader creation failed");return {}
	var pipeline=keep(rd.compute_pipeline_create(shader))
	var output=keep(rd.storage_buffer_create(bytes))
	if not pipeline.is_valid() or not output.is_valid():die("Pipeline/output failed");return {}
	var all=binding_list(output);var needed=required_bindings(bytecode);var uniforms:Array[RDUniform]=[]
	for k in needed:
		if not all.has(k):die("Unexpected SPIR-V binding "+str(k));return {}
		uniforms.append(all[k])
	var uset=keep(rd.uniform_set_create(uniforms,shader,0))
	if not uset.is_valid():die("Uniform set invalid, bindings "+str(needed));return {}
	return {"shader":shader,"pipeline":pipeline,"output":output,"uset":uset,"spirv_bytes":bytecode.size(),"bindings":needed}
func dispatch(p:Dictionary,count:int,amp:float,seed:int,timestamp:bool)->Dictionary:
	var pc=PackedByteArray();pc.resize(16);pc.encode_u32(0,count);pc.encode_float(4,amp);pc.encode_u32(8,seed);pc.encode_u32(12,0)
	var start=Time.get_ticks_usec()
	if timestamp:rd.capture_timestamp("height_start")
	var cl=rd.compute_list_begin();rd.compute_list_bind_compute_pipeline(cl,p.pipeline);rd.compute_list_bind_uniform_set(cl,p.uset,0);rd.compute_list_set_push_constant(cl,pc,16);rd.compute_list_dispatch(cl,ceili(float(count)/64),1,1);rd.compute_list_end()
	if timestamp:rd.capture_timestamp("height_end")
	rd.submit();rd.sync()
	var wall=(Time.get_ticks_usec()-start)/1000.0
	var stamps=[]
	if timestamp:
		for j in range(rd.get_captured_timestamps_count()):
			stamps.append({"name":rd.get_captured_timestamp_name(j),"cpu_raw":rd.get_captured_timestamp_cpu_time(j),"gpu_raw":rd.get_captured_timestamp_gpu_time(j)})
	return {"submit_sync_wall_ms":wall,"raw_timestamp_receipts":stamps}
func write_bytes(path:String,b:PackedByteArray)->bool:
	var f=FileAccess.open(path,FileAccess.WRITE)
	if not f:return false
	f.store_buffer(b);f.close();return true
func write_json(path:String,v)->bool:
	var f=FileAccess.open(path,FileAccess.WRITE)
	if not f:return false
	f.store_string(JSON.stringify(v,"\t"));f.close();return true
func cleanup():
	if rd:
		for i in range(owned.size()-1,-1,-1):
			if owned[i].is_valid():rd.free_rid(owned[i])
		owned.clear();rd.free();rd=null
func run():
	args();manifest=JSON.parse_string(FileAccess.get_file_as_string("res://manifest.json"))
	if not manifest is Dictionary:die("Missing manifest");quit(2);return
	if not validate():quit(2);return
	if val("validate-only","0")=="1":quit();return
	var case_name=val("case","rock")
	if not manifest.has(case_name):die("Unknown fixture case");quit(2);return
	if val("address","repeat")!="repeat" or val("size","128")!="128":
		die("Unsupported candidate address/size; clamp and NPOT intentionally refuse");quit(2);return
	if DisplayServer.get_name()=="headless":
		die("Refusing native GPU collection in dummy headless display");quit(2);return
	if not init_rd(case_name):cleanup();quit(2);return
	var m=manifest[case_name];var amp=float(m.amplitude);var out=ProjectSettings.globalize_path(val("out","user://height-rd-result"))
	DirAccess.make_dir_recursive_absolute(out)
	var probe=FileAccess.get_file_as_string("res://probe.comp.txt");var p=make_program(probe,COUNT*160)
	if p.is_empty():cleanup();quit(3);return
	var time=dispatch(p,COUNT,amp,11,false);var bytes=rd.buffer_get_data(p.output)
	if bytes.size()!=COUNT*160 or not write_bytes(out+"/probe.bin",bytes):die("Output write/size");cleanup();quit(4);return
	var receipt={"case":case_name,"profile":m.profile,"engine":Engine.get_version_info(),"method":RenderingServer.get_current_rendering_method(),"driver":RenderingServer.get_current_rendering_driver_name(),"adapter":RenderingServer.get_video_adapter_name(),"count":COUNT,"stride_floats":40,"probe_spirv_bytes":p.spirv_bytes,"bindings":p.bindings,"probe_submit_sync_wall_ms":time.submit_sync_wall_ms,"gpu_timing_claim":false,"bench":[]}
	if val("bench","0")=="1":
		var src=FileAccess.get_file_as_string("res://time.comp.txt");var count=65536;var ts=val("rd-timestamps","0")=="1"
		for op in range(4):
			for mode in [0,1,3,4,5,6]:
				var p2=make_program(src.replace("#version 450","#version 450\n#define MODE "+str(mode)+"\n#define OP "+str(op)),count*4)
				if p2.is_empty():cleanup();quit(3);return
				for warm in range(3):dispatch(p2,count,amp,23+warm,false)
				var trials=[]
				for j in range(6):trials.append(dispatch(p2,count,amp,71+j,ts))
				var result=rd.buffer_get_data(p2.output).to_float32_array()
				if result.size()!=count:die("Bench output size");cleanup();quit(4);return
				var sum=0.0
				for x in result:
					if not is_finite(x):die("Nonfinite bench output");cleanup();quit(4);return
					sum+=x
				receipt.bench.append({"mode":mode,"operation":op,"count":count,"spirv_bytes":p2.spirv_bytes,"bindings":p2.bindings,"trials":trials,"output_sum":sum})
	if not write_json(out+"/receipt.json",receipt):die("Receipt write failed");cleanup();quit(4);return
	print("NATIVE RD output ",out," rows ",COUNT," (GPU timings not inferred from wall time)")
	cleanup();quit()
