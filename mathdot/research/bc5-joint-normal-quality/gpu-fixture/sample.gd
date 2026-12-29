extends SceneTree
const W:int=32
const H:int=24
const N:int=4096
const OPTIONS:Array[String]=["raw","native","scalar","strict","guarded_scalar","hybrid"]
var state:int=0x6aed2391
func rnd()->float:
	state=(state^(state<<13))&0xffffffff
	state=(state^(state>>17))&0xffffffff
	state=(state^(state<<5))&0xffffffff
	return float(state)/4294967296.0
func sampler(rd:RenderingDevice, linear:bool)->RID:
	var s:=RDSamplerState.new()
	s.mag_filter=RenderingDevice.SAMPLER_FILTER_LINEAR if linear else RenderingDevice.SAMPLER_FILTER_NEAREST
	s.min_filter=s.mag_filter
	s.repeat_u=RenderingDevice.SAMPLER_REPEAT_MODE_REPEAT
	s.repeat_v=RenderingDevice.SAMPLER_REPEAT_MODE_REPEAT
	return rd.sampler_create(s)
func make_binding(kind:int,b:int,ids:Array[RID])->RDUniform:
	var u:=RDUniform.new();u.uniform_type=kind;u.binding=b
	for id in ids:u.add_id(id)
	return u
func _initialize()->void:call_deferred("_run")
func _run()->void:
	var d:Dictionary=JSON.parse_string(FileAccess.get_file_as_string("res://fixture.json"))
	var rd:=RenderingServer.create_local_rendering_device()
	if rd==null:
		push_error("No local RenderingDevice");quit(1);return
	var usage:int=RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT
	if not rd.texture_is_format_supported_for_usage(RenderingDevice.DATA_FORMAT_BC5_UNORM_BLOCK,usage):
		push_error("Native BC5 sampler unsupported");rd.free();quit(1);return
	var sh:=RDShaderSource.new()
	sh.source_compute=FileAccess.get_file_as_string("res://sample.glsl")
	var spirv:=rd.shader_compile_spirv_from_source(sh)
	var error:=spirv.get_stage_compile_error(RenderingDevice.SHADER_STAGE_COMPUTE)
	if not error.is_empty():
		push_error(error);rd.free();quit(1);return
	var shader:=rd.shader_create_from_spirv(spirv)
	var pipe:=rd.compute_pipeline_create(shader)
	var ns:=sampler(rd,false);var ls:=sampler(rd,true)
	var queries:=PackedFloat32Array()
	for y in range(H):
		for x in range(W):
			queries.append_array(PackedFloat32Array([(x+0.5)/W,(y+0.5)/H]))
	for i in range(N):
		var x:float=rnd()*W;var y:float=rnd()*H
		queries.append_array(PackedFloat32Array([(x+0.5)/W,(y+0.5)/H,(x+0.5+0.317)/W,(y+0.5-0.213)/H]))
	var count:int=queries.size()/2
	var ib:=rd.storage_buffer_create(queries.size()*4,queries.to_byte_array())
	var ob:=rd.storage_buffer_create(count*16)
	var push:=PackedByteArray();push.resize(16);push.encode_u32(0,count)
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://gpu-captures"))
	var qf:=FileAccess.open("res://gpu-captures/query.f32",FileAccess.WRITE);qf.store_buffer(queries.to_byte_array());qf.close()
	var captures:int=0
	for item in d.images:
		for k in OPTIONS:
			var f:=RDTextureFormat.new();f.width=W;f.height=H;f.depth=1;f.array_layers=1;f.mipmaps=1;f.texture_type=RenderingDevice.TEXTURE_TYPE_2D;f.usage_bits=usage
			f.format=RenderingDevice.DATA_FORMAT_R8G8_UNORM if k=="raw" else RenderingDevice.DATA_FORMAT_BC5_UNORM_BLOCK
			var tex:=rd.texture_create(f,RDTextureView.new(),[PackedByteArray(item[k])])
			if not tex.is_valid():
				push_error("texture creation failed "+item.name+"/"+k);quit(1);return
			var bindings:Array[RDUniform]=[make_binding(RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE,0,[ns,tex]),make_binding(RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE,1,[ls,tex]),make_binding(RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER,2,[ib]),make_binding(RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER,3,[ob])]
			var us:=rd.uniform_set_create(bindings,shader,0)
			var cl:=rd.compute_list_begin();rd.compute_list_bind_compute_pipeline(cl,pipe);rd.compute_list_bind_uniform_set(cl,us,0);rd.compute_list_set_push_constant(cl,push,push.size());rd.compute_list_dispatch(cl,ceili(float(count)/64.0),1,1);rd.compute_list_end();rd.submit();rd.sync()
			var raw:=rd.buffer_get_data(ob)
			if raw.size()!=count*16:
				push_error("bad readback");quit(1);return
			var out:=FileAccess.open("res://gpu-captures/%s_%s.f32"%[item.name,k],FileAccess.WRITE);out.store_buffer(raw);out.close()
			rd.free_rid(us);rd.free_rid(tex);captures+=1
	for id in [ib,ob,ns,ls,pipe,shader]:rd.free_rid(id)
	rd.free()
	print("BC5_GPU samples per capture=",count," captures=",captures," values=",count*captures)
	quit(0 if captures==96 else 1)
