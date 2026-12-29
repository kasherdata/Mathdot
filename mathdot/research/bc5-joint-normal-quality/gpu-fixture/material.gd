extends SceneTree
const OPTIONS:Array[String]=["raw","native","scalar","strict","guarded_scalar","hybrid"]
const W:int=256
const H:int=192
var vp:SubViewport
var mat:StandardMaterial3D
var sun:DirectionalLight3D
var captures:int=0
var formats:Dictionary={}
var texture_formats:Dictionary={}
var verified_format:int=-2
func _format_result(value:int)->void:verified_format=value
func _initialize()->void:call_deferred("_run")
func capture(name0:String, compressed:bool=false)->void:
	await process_frame
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	# Check the actual RenderingDevice texture resource, not just Image metadata.
	verified_format=-2
	var tx:RID=mat.normal_texture.get_rid()
	RenderingServer.call_on_render_thread(func():
		var rd:=RenderingServer.get_rendering_device()
		var rid:=RenderingServer.texture_get_rd_texture(tx,false)
		var value:int=-1
		if rd!=null and rid.is_valid():value=rd.texture_get_format(rid).format
		call_deferred("_format_result",value)
	)
	for i in range(30):
		if verified_format!=-2:break
		await process_frame
	var expected:int=RenderingDevice.DATA_FORMAT_BC5_UNORM_BLOCK if compressed else RenderingDevice.DATA_FORMAT_R8G8_UNORM
	if verified_format!=expected:
		push_error("actual native texture format mismatch %s %d != %d"%[name0,verified_format,expected]);quit(1);return
	texture_formats[name0]=verified_format
	var im:=vp.get_texture().get_image()
	if im==null or im.get_width()!=W or im.get_height()!=H:
		push_error("invalid native viewport readback");quit(1);return
	formats[name0]=im.get_format()
	im.convert(Image.FORMAT_RGBAF)
	var f:=FileAccess.open("res://material-captures/%s.f32"%name0,FileAccess.WRITE)
	f.store_buffer(im.get_data());f.close();captures+=1
func _run()->void:
	if RenderingServer.get_current_rendering_method()!="forward_plus":
		push_error("Forward+ required");quit(1);return
	var d:Dictionary=JSON.parse_string(FileAccess.get_file_as_string("res://fixture.json"))
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://material-captures"))
	vp=SubViewport.new();vp.size=Vector2i(W,H);vp.own_world_3d=true;vp.render_target_update_mode=SubViewport.UPDATE_ALWAYS;vp.use_hdr_2d=true
	vp.msaa_3d=Viewport.MSAA_DISABLED;vp.screen_space_aa=Viewport.SCREEN_SPACE_AA_DISABLED;vp.use_taa=false
	root.add_child(vp)
	var env:=Environment.new();env.background_mode=Environment.BG_COLOR;env.background_color=Color.BLACK
	env.ambient_light_source=Environment.AMBIENT_SOURCE_DISABLED;env.reflected_light_source=Environment.REFLECTION_SOURCE_DISABLED;env.tonemap_mode=Environment.TONE_MAPPER_LINEAR
	var world:=WorldEnvironment.new();world.environment=env;vp.add_child(world)
	var camera:=Camera3D.new();camera.projection=Camera3D.PROJECTION_ORTHOGONAL;camera.size=1.5;camera.position=Vector3(0,0,3);vp.add_child(camera);camera.current=true
	var plane:=MeshInstance3D.new();var quad:=QuadMesh.new();quad.size=Vector2(2,1.5);plane.mesh=quad;vp.add_child(plane)
	mat=StandardMaterial3D.new();mat.albedo_color=Color(0.58,0.63,0.67);mat.normal_enabled=true;mat.normal_scale=1.0;mat.texture_filter=BaseMaterial3D.TEXTURE_FILTER_LINEAR;mat.texture_repeat=true;mat.metallic=0.0;mat.roughness=0.45;mat.cull_mode=BaseMaterial3D.CULL_DISABLED;plane.material_override=mat
	sun=DirectionalLight3D.new();sun.light_energy=1.2;sun.shadow_enabled=false;vp.add_child(sun)
	var flat:=Image.create(32,24,false,Image.FORMAT_RG8);flat.fill(Color(0.5019608,0.5019608,0))
	for l in range(2):
		mat.roughness=0.45 if l==0 else 0.09;mat.metallic=0.0 if l==0 else 0.7
		sun.rotation_degrees=Vector3(-35,45,0) if l==0 else Vector3(-12,12,0)
		mat.normal_texture=ImageTexture.create_from_image(flat)
		await capture("flat_l%d"%l)
		for item in d.images:
			for k in OPTIONS:
				var fmt:int=Image.FORMAT_RG8 if k=="raw" else Image.FORMAT_RGTC_RG
				mat.normal_texture=ImageTexture.create_from_image(Image.create_from_data(32,24,false,fmt,PackedByteArray(item[k])))
				await capture("%s_%s_l%d"%[item.name,k,l],k!="raw")
			if item.family==2:
				mat.normal_texture=ImageTexture.create_from_image(Image.create_from_data(32,24,false,Image.FORMAT_RG8,PackedByteArray(item.raw)))
				await capture("%s_repeat_l%d"%[item.name,l])
	var f:=FileAccess.open("res://material-captures/metadata.json",FileAccess.WRITE);f.store_string(JSON.stringify({"width":W,"height":H,"formats":formats,"texture_formats":texture_formats,"bc5_format":RenderingDevice.DATA_FORMAT_BC5_UNORM_BLOCK,"rg8_format":RenderingDevice.DATA_FORMAT_R8G8_UNORM,"adapter":RenderingServer.get_video_adapter_name(),"method":RenderingServer.get_current_rendering_method(),"captures":captures}));f.close()
	print("BC5_NATIVE_MATERIAL captures=",captures)
	quit(0 if captures==198 else 1)
