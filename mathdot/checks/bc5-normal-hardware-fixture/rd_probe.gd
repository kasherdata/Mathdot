extends SceneTree
const COUNT=34133
var opts={}
var rd:RenderingDevice
var owned:Array[RID]=[]
func _initialize():call_deferred("run")
func args():
	for x in OS.get_cmdline_user_args():
		if x.begins_with("--") and x.contains("="):
			var p=x.substr(2).split("=",true,1);opts[p[0]]=p[1]
func val(k:String,d:String)->String:return str(opts.get(k,d))
func keep(r:RID)->RID:
	if r.is_valid():owned.append(r)
	return r
func fail(s:String):push_error(s);cleanup();quit(2)
func cleanup():
	if rd:
		for i in range(owned.size()-1,-1,-1):
			if owned[i].is_valid():rd.free_rid(owned[i])
		owned.clear();rd.free();rd=null
func make_tex(raw:PackedByteArray,fmt:int)->RID:
	if not rd.texture_is_format_supported_for_usage(fmt,RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT):return RID()
	var f=RDTextureFormat.new();f.width=128;f.height=128;f.depth=1;f.array_layers=1;f.mipmaps=8
	f.texture_type=RenderingDevice.TEXTURE_TYPE_2D;f.format=fmt;f.usage_bits=RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT
	return keep(rd.texture_create(f,RDTextureView.new(),[raw]))
func sampler(clamp_edge:bool,aniso:bool)->RID:
	var s=RDSamplerState.new()
	s.min_filter=RenderingDevice.SAMPLER_FILTER_LINEAR;s.mag_filter=RenderingDevice.SAMPLER_FILTER_LINEAR;s.mip_filter=RenderingDevice.SAMPLER_FILTER_LINEAR
	s.repeat_u=RenderingDevice.SAMPLER_REPEAT_MODE_CLAMP_TO_EDGE if clamp_edge else RenderingDevice.SAMPLER_REPEAT_MODE_REPEAT
	s.repeat_v=s.repeat_u;s.repeat_w=s.repeat_u;s.min_lod=0.0;s.max_lod=7.0;s.use_anisotropy=aniso;s.anisotropy_max=8.0 if aniso else 1.0
	return keep(rd.sampler_create(s))
func make_uniform(b:int,ids:Array[RID],kind:int)->RDUniform:
	var u=RDUniform.new();u.binding=b;u.uniform_type=kind
	for id in ids:u.add_id(id)
	return u
func write(path:String,b:PackedByteArray)->bool:
	var f=FileAccess.open(path,FileAccess.WRITE)
	if not f:return false
	f.store_buffer(b);f.close();return true
func validate(m:Dictionary)->bool:
	var checks=0
	for name in m:
		for fname in m[name].files:
			var path="res://assets/"+name+"/"+fname
			var b=FileAccess.get_file_as_bytes(path)
			if FileAccess.get_sha256(path)!=m[name].files[fname].sha256 or b.size()!=int(m[name].files[fname].bytes):return false
			checks+=1
			var format=Image.FORMAT_RG8 if fname.ends_with(".rg8") else Image.FORMAT_RGTC_RG
			var im=Image.create_from_data(128,128,true,format,b)
			if im.is_empty() or im.get_data()!=b or im.get_mipmap_count()!=7:return false
			checks+=1
	print("CPU VALIDATED ",checks," byte/mip/image-format checks; no hardware sampling")
	return true
func run():
	args();var m=JSON.parse_string(FileAccess.get_file_as_string("res://manifest.json"))
	if not m is Dictionary or not validate(m):fail("Manifest/image validation failed");return
	if val("validate-only","0")=="1":quit();return
	var name=val("case","rock_04")
	if not m.has(name) or DisplayServer.get_name()=="headless":fail("Unknown case or headless GPU refusal");return
	rd=RenderingServer.create_local_rendering_device()
	if rd==null:fail("No local RenderingDevice");return
	var samplers=[sampler(false,false),sampler(true,false),sampler(false,true)]
	for s in samplers:
		if not s.is_valid():fail("Native sampler creation");return
	var src=RDShaderSource.new();src.source_compute=FileAccess.get_file_as_string("res://probe.comp.txt")
	var sp=rd.shader_compile_spirv_from_source(src);var err=sp.get_stage_compile_error(RenderingDevice.SHADER_STAGE_COMPUTE)
	if not err.is_empty():fail("RD shader compilation "+err);return
	var sh=keep(rd.shader_create_from_spirv(sp));var pipe=keep(rd.compute_pipeline_create(sh))
	if not pipe.is_valid():fail("Native compute pipeline");return
	var modes=["source.rg8","godot_cpu.bc5","exhaustive.bc5"]
	if val("betsy-verified","0")=="1":modes.append("betsy_requested.bc5")
	var out=ProjectSettings.globalize_path(val("out","user://bc5-native-probe"));DirAccess.make_dir_recursive_absolute(out)
	var rows=[]
	for mode in modes:
		var bytes=FileAccess.get_file_as_bytes("res://assets/"+name+"/"+mode)
		var fmt=RenderingDevice.DATA_FORMAT_R8G8_UNORM if mode.ends_with(".rg8") else RenderingDevice.DATA_FORMAT_BC5_UNORM_BLOCK
		if bytes.size()!=int(m[name].logical_bytes_rg8 if mode.ends_with(".rg8") else m[name].logical_bytes_bc5):fail("Native payload missing/size mismatch "+mode);return
		var tex=make_tex(bytes,fmt);var buffer=keep(rd.storage_buffer_create(COUNT*64))
		if not tex.is_valid() or not buffer.is_valid():fail("Native format or buffer unsupported");return
		var uniforms:Array[RDUniform]=[]
		for j in range(3):uniforms.append(make_uniform(j,[samplers[j],tex],RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE))
		uniforms.append(make_uniform(3,[buffer],RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER))
		var uset=keep(rd.uniform_set_create(uniforms,sh,0))
		if not uset.is_valid():fail("Uniform set invalid");return
		var cl=rd.compute_list_begin();rd.compute_list_bind_compute_pipeline(cl,pipe);rd.compute_list_bind_uniform_set(cl,uset,0);rd.compute_list_dispatch(cl,ceili(float(COUNT)/64),1,1);rd.compute_list_end();rd.submit();rd.sync()
		var b=rd.buffer_get_data(buffer)
		if b.size()!=COUNT*64 or not write(out+"/"+mode+".probe.bin",b):fail("Readback failure");return
		rows.append({"mode":mode,"bytes":bytes.size(),"sha256":FileAccess.get_sha256("res://assets/"+name+"/"+mode)})
	var receipt={"case":name,"rows":rows,"query_count":COUNT,"stride_floats":16,"driver":RenderingServer.get_current_rendering_driver_name(),"method":RenderingServer.get_current_rendering_method(),"adapter":RenderingServer.get_video_adapter_name(),"engine":Engine.get_version_info(),"spirv_bytes":sp.get_stage_bytecode(RenderingDevice.SHADER_STAGE_COMPUTE).size(),"gpu_time_claim":false,"betsy_route_verified_by_operator":val("betsy-verified","0")=="1"}
	if not write(out+"/receipt.json",JSON.stringify(receipt,"\t").to_utf8_buffer()):fail("Cannot write receipt");return
	print("RD PROBE ",out);cleanup();quit()
