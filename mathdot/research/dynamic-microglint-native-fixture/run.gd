extends SceneTree
# Isolated owner test project; no game or engine edits. Run non-headless Forward+.
var rd: RenderingDevice
var output_dir = ""
var input_dir = ""
var kind = 1
var mode = 1
var explicit_filter = 0
var timed_repeats = 25
var use_box = 0
var box_h: RID
var box_v: RID
var box_h_pipe: RID
var box_v_pipe: RID
var box_h_set: RID
var box_v_set: RID
var base_side = 1024
var mip_levels = 11
var work_side = 512
var source_tex: RID
var metadata: RID
var cache_tex: RID
var mask_tex: RID
var out_tex: RID
var sampler: RID
var nearest_sampler: RID
var update_shader: RID
var update_pipeline: RID
var update_set: RID
var mip_shader: RID
var mip_pipeline: RID
var draw_shader: RID
var draw_pipeline: RID
var draw_set: RID
var framebuffer: RID
var slices: Array[RID] = []
var mip_sets: Array[RID] = []
var lvalues = []
var vvalues = []
var owned: Array[RID] = []

func _initialize() -> void:
    call_deferred("run")
func remember(x: RID) -> RID:
    if x.is_valid(): owned.append(x)
    return x
func fail(reason: String) -> void:
    push_error(reason)
    quit(2)
func parse_args():
    var args = OS.get_cmdline_user_args()
    for s in args:
        if s.begins_with("--input="): input_dir=s.trim_prefix("--input=")
        elif s.begins_with("--output="): output_dir=s.trim_prefix("--output=")
        elif s.begins_with("--kind="): kind=int(s.trim_prefix("--kind="))
        elif s.begins_with("--mode="): mode=int(s.trim_prefix("--mode="))
        elif s.begins_with("--explicit="): explicit_filter=int(s.trim_prefix("--explicit="))
        elif s.begins_with("--box="):use_box=int(s.trim_prefix("--box="))
        elif s.begins_with("--repeats="): timed_repeats=int(s.trim_prefix("--repeats="))
        else: return false
    return not input_dir.is_empty() and not output_dir.is_empty() and kind in [1,2] and mode in [0,1,2,3] and explicit_filter in [0,1] and use_box in [0,1] and timed_repeats>=1 and timed_repeats<=200
func tex2d(side_x:int,side_y:int,data_format:int,usage:int,levels:int=1,bytes:PackedByteArray=PackedByteArray()) -> RID:
    if not rd.texture_is_format_supported_for_usage(data_format,usage):
        push_error("Unsupported texture format/usage: %s / %s" % [data_format,usage])
        return RID()
    var fmt=RDTextureFormat.new()
    fmt.width=side_x
    fmt.height=side_y
    fmt.format=data_format
    fmt.texture_type=RenderingDevice.TEXTURE_TYPE_2D
    fmt.usage_bits=usage
    fmt.mipmaps=levels
    var arr:Array[PackedByteArray]=[]
    if not bytes.is_empty():arr.append(bytes)
    return remember(rd.texture_create(fmt,RDTextureView.new(),arr))
func compile_shader(compute:String,vertex:String="",fragment:String="") -> RID:
    var s=RDShaderSource.new()
    if not compute.is_empty():s.source_compute=FileAccess.get_file_as_string("res://"+compute)
    else:
        s.source_vertex=FileAccess.get_file_as_string("res://"+vertex)
        s.source_fragment=FileAccess.get_file_as_string("res://"+fragment)
    var spirv=rd.shader_compile_spirv_from_source(s)
    if spirv==null:return RID()
    var stages=[RenderingDevice.SHADER_STAGE_COMPUTE] if not compute.is_empty() else [RenderingDevice.SHADER_STAGE_VERTEX,RenderingDevice.SHADER_STAGE_FRAGMENT]
    for stage in stages:
        var error=spirv.get_stage_compile_error(stage)
        if not error.is_empty():
            push_error(error)
            return RID()
    return remember(rd.shader_create_from_spirv(spirv))
func uniform(type:int,binding:int,ids:Array) -> RDUniform:
    var u=RDUniform.new()
    u.uniform_type=type
    u.binding=binding
    for id in ids:u.add_id(id)
    return u
func uset(shader:RID,items:Array) -> RID:
    var typed_items:Array[RDUniform]=[]
    for item in items:typed_items.append(item)
    return remember(rd.uniform_set_create(typed_items,shader,0))
func compute(pipe:RID,set_id:RID,side:int,params:PackedByteArray=PackedByteArray(),side_y:int=-1) -> void:
    var cmd=rd.compute_list_begin()
    rd.compute_list_bind_compute_pipeline(cmd,pipe)
    rd.compute_list_bind_uniform_set(cmd,set_id,0)
    if not params.is_empty():rd.compute_list_set_push_constant(cmd,params,params.size())
    rd.compute_list_dispatch(cmd,ceili(side/8.0),ceili((side if side_y<0 else side_y)/8.0),1)
    rd.compute_list_end()
func pose_params(t:int,requested:int) -> PackedByteArray:
    var L=Vector3(.14+.060*t,.075-.018*t,1.0).normalized()
    var V=Vector3(-.018*t,.030*t,1.0).normalized()
    var a=.012 if kind==1 else .018
    var F=Vector3(.86,.48,.15) if kind==1 else Vector3(.72,.78,.87)
    # Broad hammered case must refuse skip in production-like mode, but oracle GPU
    # test mode1 still runs with authored bit=0 to confirm exactly full parity.
    var b=PackedFloat32Array([L.x,L.y,L.z,a,V.x,V.y,V.z,.045,F.x,F.y,F.z,.003]).to_byte_array()
    b.append_array(PackedInt32Array([requested,base_side,explicit_filter,1 if kind==1 else 0]).to_byte_array())
    return b
func full_frame(t:int, requested:int, timestamp:bool) -> Dictionary:
    if timestamp:rd.capture_timestamp("update_begin")
    compute(update_pipeline,update_set,work_side,pose_params(t,requested))
    if timestamp:rd.capture_timestamp("update_end")
    if use_box==1:
        var window=int((24 if kind==1 else 16)*base_side/512)
        var box_params=PackedInt32Array([window,base_side,0,0]).to_byte_array()
        compute(box_h_pipe,box_h_set,ceili(base_side/32.0),box_params,base_side)
        compute(box_v_pipe,box_v_set,ceili(base_side/32.0),box_params,base_side)
    else:
        for i in range(1,mip_levels):
            compute(mip_pipeline,mip_sets[i-1],base_side>>i)
    if timestamp:rd.capture_timestamp("mip_end")
    var draw=rd.draw_list_begin(framebuffer,RenderingDevice.DRAW_IGNORE_COLOR_ALL)
    rd.draw_list_bind_render_pipeline(draw,draw_pipeline)
    rd.draw_list_bind_uniform_set(draw,draw_set,0)
    var constants=PackedFloat32Array([24.0 if kind==1 else 16.0,float(t),float(base_side),float(use_box)]).to_byte_array()
    rd.draw_list_set_push_constant(draw,constants,constants.size())
    rd.draw_list_draw(draw,false,1,3)
    rd.draw_list_end()
    if timestamp:rd.capture_timestamp("draw_end")
    var before=Time.get_ticks_usec()
    rd.submit()
    rd.sync()
    var elapsed=Time.get_ticks_usec()-before
    var row={"sync_submit_us":elapsed}
    if timestamp:
        var marks={}
        for i in rd.get_captured_timestamps_count():
            marks[rd.get_captured_timestamp_name(i)]=rd.get_captured_timestamp_gpu_time(i)
        row["gpu_ns"]=marks
        row["gpu_timestamp_frame"]=rd.get_captured_timestamps_frame()
    return row
func bytes_hash(bytes:PackedByteArray)->String:
    var hashing=HashingContext.new()
    if hashing.start(HashingContext.HASH_SHA256)!=OK:return ""
    if hashing.update(bytes)!=OK:return ""
    return hashing.finish().hex_encode()
func save_bytes(file:String,bytes:PackedByteArray,expected:int)->bool:
    if bytes.size()!=expected:
        push_error("Unexpected byte size %s: %s expected %s" % [file,bytes.size(),expected])
        return false
    var f=FileAccess.open(output_dir.path_join(file),FileAccess.WRITE)
    if f==null:return false
    f.store_buffer(bytes)
    f.close()
    return true
func run()->void:
    if not parse_args():
        fail("Expected --input=... --output=... --kind=1|2 --mode=0|1|2|3 --explicit=0|1 --box=0|1 --repeats=25")
        return
    input_dir=ProjectSettings.globalize_path(input_dir)
    output_dir=ProjectSettings.globalize_path(output_dir)
    if DirAccess.make_dir_recursive_absolute(output_dir)!=OK:
        fail("Output directory unavailable")
        return
    rd=RenderingServer.create_local_rendering_device()
    if rd==null:
        fail("No local RD; use non-headless Vulkan or supported D3D12")
        return
    base_side=1024 if mode<2 else (2048 if mode==2 else 4096)
    mip_levels=1 if use_box==1 else 1+int(log(base_side)/log(2.0)+.5)
    work_side=512 if mode<2 else base_side
    var raw=FileAccess.get_file_as_bytes(input_dir.path_join("kind%d.rg8"%kind))
    var meta=FileAccess.get_file_as_bytes(input_dir.path_join("kind%d.cone6"%kind))
    if raw.size()!=524288 or meta.size()!=1572864:
        fail("Generated source/metadata sizes invalid")
        return
    var mem_before={"textures":rd.get_memory_usage(RenderingDevice.MEMORY_TEXTURES),"buffers":rd.get_memory_usage(RenderingDevice.MEMORY_BUFFERS)}
    source_tex=tex2d(512,512,RenderingDevice.DATA_FORMAT_R8G8_UNORM,RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT|RenderingDevice.TEXTURE_USAGE_CAN_COPY_FROM_BIT,1,raw)
    metadata=remember(rd.storage_buffer_create(meta.size(),meta))
    var usage=RenderingDevice.TEXTURE_USAGE_STORAGE_BIT|RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT|RenderingDevice.TEXTURE_USAGE_CAN_COPY_FROM_BIT
    cache_tex=tex2d(base_side,base_side,RenderingDevice.DATA_FORMAT_R16G16B16A16_SFLOAT,usage,mip_levels)
    mask_tex=tex2d(512,512,RenderingDevice.DATA_FORMAT_R32_UINT,RenderingDevice.TEXTURE_USAGE_STORAGE_BIT|RenderingDevice.TEXTURE_USAGE_CAN_COPY_FROM_BIT)
    out_tex=tex2d(192,144,RenderingDevice.DATA_FORMAT_R16G16B16A16_SFLOAT,RenderingDevice.TEXTURE_USAGE_COLOR_ATTACHMENT_BIT|RenderingDevice.TEXTURE_USAGE_CAN_COPY_FROM_BIT)
    if not source_tex.is_valid() or not metadata.is_valid() or not cache_tex.is_valid() or not mask_tex.is_valid() or not out_tex.is_valid():
        fail("Texture/buffer format or allocation unsupported")
        return
    if not rd.sampler_is_format_supported_for_filter(RenderingDevice.DATA_FORMAT_R8G8_UNORM,RenderingDevice.SAMPLER_FILTER_LINEAR) or not rd.sampler_is_format_supported_for_filter(RenderingDevice.DATA_FORMAT_R16G16B16A16_SFLOAT,RenderingDevice.SAMPLER_FILTER_LINEAR):
        fail("Required actual linear source/cache format filtering unsupported")
        return
    if rd.texture_get_data(source_tex,0)!=raw or rd.buffer_get_data(metadata)!=meta:
        fail("Source texture or packed metadata upload/readback mismatch")
        return
    var state=RDSamplerState.new()
    state.mag_filter=RenderingDevice.SAMPLER_FILTER_LINEAR
    state.min_filter=RenderingDevice.SAMPLER_FILTER_LINEAR
    state.mip_filter=RenderingDevice.SAMPLER_FILTER_LINEAR
    state.repeat_u=RenderingDevice.SAMPLER_REPEAT_MODE_REPEAT
    state.repeat_v=RenderingDevice.SAMPLER_REPEAT_MODE_REPEAT
    state.max_lod=32.0
    sampler=remember(rd.sampler_create(state))
    var nearest=RDSamplerState.new()
    nearest.mag_filter=RenderingDevice.SAMPLER_FILTER_NEAREST
    nearest.min_filter=RenderingDevice.SAMPLER_FILTER_NEAREST
    nearest.mip_filter=RenderingDevice.SAMPLER_FILTER_NEAREST
    nearest_sampler=remember(rd.sampler_create(nearest))
    for i in range(mip_levels):
        var slice=remember(rd.texture_create_shared_from_slice(RDTextureView.new(),cache_tex,0,i,1,RenderingDevice.TEXTURE_SLICE_2D))
        if not slice.is_valid():
            fail("Native per-mip 2D view unsupported")
            return
        slices.append(slice)
    update_shader=compile_shader("update.comp")
    mip_shader=compile_shader("mip.comp")
    draw_shader=compile_shader("","draw.vert","draw.frag")
    if not update_shader.is_valid() or not mip_shader.is_valid() or not draw_shader.is_valid():
        fail("Shader compile failed")
        return
    update_pipeline=remember(rd.compute_pipeline_create(update_shader))
    mip_pipeline=remember(rd.compute_pipeline_create(mip_shader))
    update_set=uset(update_shader,[uniform(RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE,0,[sampler,source_tex]),uniform(RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER,1,[metadata]),uniform(RenderingDevice.UNIFORM_TYPE_IMAGE,2,[slices[0]]),uniform(RenderingDevice.UNIFORM_TYPE_IMAGE,3,[mask_tex])])
    for i in range(1,mip_levels):
        mip_sets.append(uset(mip_shader,[uniform(RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE,0,[nearest_sampler,slices[i-1]]),uniform(RenderingDevice.UNIFORM_TYPE_IMAGE,1,[slices[i]])]))
    var targets:Array[RID]=[out_tex]
    framebuffer=remember(rd.framebuffer_create(targets))
    var blend=RDPipelineColorBlendState.new()
    var attach=RDPipelineColorBlendStateAttachment.new()
    attach.write_r=true
    attach.write_g=true
    attach.write_b=true
    attach.write_a=true
    var attachments:Array[RDPipelineColorBlendStateAttachment]=[attach]
    blend.attachments=attachments
    draw_pipeline=remember(rd.render_pipeline_create(draw_shader,rd.framebuffer_get_format(framebuffer),-1,RenderingDevice.RENDER_PRIMITIVE_TRIANGLES,RDPipelineRasterizationState.new(),RDPipelineMultisampleState.new(),RDPipelineDepthStencilState.new(),blend))
    if use_box==1:
        box_h=tex2d(base_side,base_side,RenderingDevice.DATA_FORMAT_R32G32B32A32_SFLOAT,RenderingDevice.TEXTURE_USAGE_STORAGE_BIT|RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT)
        box_v=tex2d(base_side,base_side,RenderingDevice.DATA_FORMAT_R16G16B16A16_SFLOAT,usage)
        if not box_h.is_valid() or not box_v.is_valid():
            fail("Box atlas allocation unsupported")
            return
        var h_shader=compile_shader("box_h.comp")
        var v_shader=compile_shader("box_v.comp")
        if not h_shader.is_valid() or not v_shader.is_valid():
            fail("Box shader compile failed")
            return
        box_h_pipe=remember(rd.compute_pipeline_create(h_shader))
        box_v_pipe=remember(rd.compute_pipeline_create(v_shader))
        box_h_set=uset(h_shader,[uniform(RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE,0,[nearest_sampler,cache_tex]),uniform(RenderingDevice.UNIFORM_TYPE_IMAGE,1,[box_h])])
        box_v_set=uset(v_shader,[uniform(RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE,0,[nearest_sampler,box_h]),uniform(RenderingDevice.UNIFORM_TYPE_IMAGE,1,[box_v])])
    draw_set=uset(draw_shader,[uniform(RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE,0,[sampler,box_v if use_box==1 else cache_tex])])
    if not update_pipeline.is_valid() or not mip_pipeline.is_valid() or not draw_pipeline.is_valid() or not update_set.is_valid() or not draw_set.is_valid() or not sampler.is_valid() or not nearest_sampler.is_valid() or not framebuffer.is_valid() or not rd.render_pipeline_is_valid(draw_pipeline):
        fail("Native pipeline/descriptor creation failed")
        return
    for s in mip_sets:
        if not s.is_valid():
            fail("Native mip descriptor creation failed")
            return
    if use_box==1 and (not box_h_pipe.is_valid() or not box_v_pipe.is_valid() or not box_h_set.is_valid() or not box_v_set.is_valid()):
        fail("Box pipeline unsupported")
        return
    var mem_after={"textures":rd.get_memory_usage(RenderingDevice.MEMORY_TEXTURES),"buffers":rd.get_memory_usage(RenderingDevice.MEMORY_BUFFERS)}
    # Prepopulate actual previous light with full cache, then overwrite every pixel
    # through all subsequent sparse/non-sparse frames. Timing excludes bootstrap.
    full_frame(4,0 if mode<2 else mode,false)
    var rows=[]
    var first_last=[]
    var visits=[0,1,2,3,4,0] # repeated pose0 after violent opposite history
    var total_mip_bytes=0
    for i in range(mip_levels):total_mip_bytes+=(base_side>>i)*(base_side>>i)*8
    for idx in range(visits.size()):
        var t=visits[idx]
        var warm=full_frame(t,mode,false)
        var first={"cache":bytes_hash(rd.texture_get_data(cache_tex,0)),"draw":bytes_hash(rd.texture_get_data(out_tex,0))}
        if mode<2:first["mask"]=bytes_hash(rd.texture_get_data(mask_tex,0))
        if use_box==1:first["box"]=bytes_hash(rd.texture_get_data(box_v,0))
        for n in range(timed_repeats):
            var before=Time.get_ticks_usec()
            var row=full_frame(t,mode,true)
            row["total_cpu_sync_us"]=Time.get_ticks_usec()-before
            row["visit"]=idx
            row["pose"]=t
            rows.append(row)
        # Actual native readback outside timed loop, mip chain in one parent.
        var cache_raw=rd.texture_get_data(cache_tex,0)
        var draw_raw=rd.texture_get_data(out_tex,0)
        var last={"cache":bytes_hash(cache_raw),"draw":bytes_hash(draw_raw)}
        if not save_bytes("visit%d-cache.rgba16f"%idx,cache_raw,total_mip_bytes):
            fail("Cache readback size/format mismatch")
            return
        if use_box==1:
            var box_raw=rd.texture_get_data(box_v,0)
            last["box"]=bytes_hash(box_raw)
            if not save_bytes("visit%d-box.rgba16f"%idx,box_raw,base_side*base_side*8):
                fail("Box atlas readback mismatch")
                return
        if not save_bytes("visit%d-draw.rgba16f"%idx,draw_raw,192*144*8):
            fail("Draw readback mismatch")
            return
        if mode<2:
            var mask_raw=rd.texture_get_data(mask_tex,0)
            last["mask"]=bytes_hash(mask_raw)
            if not save_bytes("visit%d-mask.r32u"%idx,mask_raw,512*512*4):
                fail("Mask readback mismatch")
                return
        first_last.append({"visit":idx,"pose":t,"first":first,"last":last,"exact":first==last})
    var manifest={"source_sha256":FileAccess.get_sha256(input_dir.path_join("kind%d.rg8"%kind)),"cone_sha256":FileAccess.get_sha256(input_dir.path_join("kind%d.cone6"%kind)),"mode":mode,"kind":kind,"box":use_box,"explicit":explicit_filter,"base_side":base_side,"mip_levels":mip_levels,"cache_bytes":total_mip_bytes,"timed_repeats":timed_repeats,"first_last":first_last,"mem_before":mem_before,"mem_after":mem_after,"rows":rows,"device":rd.get_device_name(),"vendor":rd.get_device_vendor_name()}
    var f=FileAccess.open(output_dir.path_join("manifest.json"),FileAccess.WRITE)
    if f==null:
        fail("Manifest write failed")
        return
    f.store_string(JSON.stringify(manifest,"  "))
    f.close()
    print("GLINT_FIXTURE_COMPLETED "+output_dir)
    # dependency order reverse; parent texture freed last after shared views and sets
    for i in range(owned.size()-1,-1,-1):
        var id=owned[i]
        if id.is_valid():rd.free_rid(id)
    rd.free()
    quit(0)
