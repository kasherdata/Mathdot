extends SceneTree
# Research only; never changes existing cutout eligibility.
const SIZE:=Vector2i(256,192)
const ROI:=Rect2i(104,74,56,44)
var full:SubViewport
var crop:SubViewport
var full_cam:Camera3D
var crop_cam:Camera3D
var native:StandardMaterial3D
var explicit_grad:ShaderMaterial
var cards:Array[MeshInstance3D]=[]
var bar:MeshInstance3D
var failures:Array[String]=[]
var mip_rows:Array[Dictionary]=[]
var generated:ImageTexture
var cpu_upload:Image
var timing_missing:=0
var readback_us:Array[float]=[]
var compose_us:Array[float]=[]
var mutation_guard_proxy_us:Array[float]=[]

func _initialize()->void:
	call_deferred("run")

func check(ok:bool,why:String)->void:
	if not ok:
		failures.append(why)
		push_error(why)

func frames(n:int)->void:
	for i in range(n):
		await process_frame
		await RenderingServer.frame_post_draw

func make_view(dim:Vector2i,own:bool)->SubViewport:
	var v:=SubViewport.new()
	v.size=dim
	v.own_world_3d=own
	v.render_target_update_mode=SubViewport.UPDATE_ALWAYS
	v.scaling_3d_mode=Viewport.SCALING_3D_MODE_BILINEAR
	v.scaling_3d_scale=1
	v.msaa_3d=Viewport.MSAA_DISABLED
	v.use_taa=false
	v.screen_space_aa=Viewport.SCREEN_SPACE_AA_DISABLED
	root.add_child(v)
	RenderingServer.viewport_set_measure_render_time(v.get_viewport_rid(),true)
	return v

func camera(v:SubViewport)->Camera3D:
	var c:=Camera3D.new()
	c.keep_aspect=Camera3D.KEEP_HEIGHT
	v.add_child(c)
	c.current=true
	return c

func flat(c:Color)->StandardMaterial3D:
	var m:=StandardMaterial3D.new()
	m.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	m.albedo_color=c
	m.cull_mode=BaseMaterial3D.CULL_DISABLED
	return m

func mesh_node(mesh:Mesh,p:Vector3,m:Material)->MeshInstance3D:
	var n:=MeshInstance3D.new()
	n.mesh=mesh
	n.material_override=m
	n.position=p
	n.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	full.add_child(n)
	return n

func box(p:Vector3,s:Vector3,m:Material)->MeshInstance3D:
	var b:=BoxMesh.new()
	b.size=s
	return mesh_node(b,p,m)

func authored()->Image:
	var im:=Image.create_empty(512,512,false,Image.FORMAT_RGBA8)
	for y in range(512):
		for x in range(512):
			var u:float=(x+.5)/512.0
			var v:float=(y+.5)/512.0
			var wave:=sin(TAU*(23.0*u+1.2*sin(3.6*v)+.46*v))
			var taper:=.03+.7*v*v
			var tip:=.89+.075*cos(TAU*(4*u+.11*sin(12*u)))
			var alpha:=1.0 if wave>taper and v<tip else 0.0
			var sheen:=.74+.17*sin(TAU*(8.0*u+1.9*v))
			im.set_pixel(x,y,Color(sheen,.10+.055*cos(12*v),.82+.07*cos(14*u),alpha))
	im.generate_mipmaps()
	return im

func coverage(im:Image)->Array[Dictionary]:
	var rows:Array[Dictionary]=[]
	var data:=im.get_data()
	for level in range(im.get_mipmap_count()+1):
		var w:=maxi(1,im.get_width()>>level)
		var h:=maxi(1,im.get_height()>>level)
		var offset:=im.get_mipmap_offset(level)
		var solid:=0
		var fractional:=0
		var sum:=0.0
		for j in range(w*h):
			var a:int=data[offset+4*j+3]
			if a>=128:solid+=1
			if a>0 and a<255:fractional+=1
			sum+=float(a)/255.0
		rows.append({"level":level,"size":[w,h],"fraction_alpha_ge_half":float(solid)/(w*h),"fraction_fractional_alpha":float(fractional)/(w*h),"mean_alpha":sum/(w*h)})
	return rows

func setup()->void:
	full=make_view(SIZE,true)
	crop=make_view(ROI.size,false)
	crop.world_3d=full.find_world_3d()
	crop.render_target_update_mode=SubViewport.UPDATE_DISABLED
	full_cam=camera(full)
	crop_cam=camera(crop)
	var env:=WorldEnvironment.new()
	env.environment=Environment.new()
	env.environment.background_mode=Environment.BG_COLOR
	env.environment.background_color=Color(.07,.08,.15)
	full.add_child(env)
	cpu_upload=authored()
	generated=ImageTexture.create_from_image(cpu_upload)
	native=flat(Color.WHITE)
	native.albedo_texture=generated
	native.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	native.alpha_scissor_threshold=.5
	native.alpha_antialiasing_mode=BaseMaterial3D.ALPHA_ANTIALIASING_OFF
	native.texture_filter=BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	native.texture_repeat=false
	explicit_grad=ShaderMaterial.new()
	var shader:=Shader.new()
	shader.code="shader_type spatial; render_mode unshaded,cull_disabled; uniform sampler2D hair_tex:source_color,filter_linear_mipmap,repeat_disable; uniform float footprint=1.0; void fragment(){vec2 dx=dFdx(UV)*footprint; vec2 dy=dFdy(UV)*footprint; vec4 t=textureGrad(hair_tex,UV,dx,dy); ALBEDO=t.rgb; ALPHA=t.a; ALPHA_SCISSOR_THRESHOLD=.5;}"
	explicit_grad.shader=shader
	explicit_grad.set_shader_parameter("hair_tex",generated)
	box(Vector3(0,0,-1.2),Vector3(2.8,2.5,.18),flat(Color(.025,.82,.07)))
	box(Vector3(0,0,-.35),Vector3(.5,.62,.18),flat(Color(.07,.13,.82)))
	for i in range(2):
		var q:=QuadMesh.new()
		q.size=Vector2(.44,.53)
		var card:=mesh_node(q,Vector3(-.09+.23*i,.02,.32+.13*i),native)
		card.rotation_degrees.y=-28+43*i
		cards.append(card)
	bar=box(Vector3(.08,.02,.85),Vector3(.12,.88,.1),flat(Color(.95,.025,.03)))
	bar.rotation_degrees.z=-33

func camera_phase(k:int)->void:
	var f:=float(k)
	full_cam.position=Vector3(.27*cos(.77*f),.15*sin(.66*f),4.6+.12*sin(.53*f))
	full_cam.look_at(Vector3(0,0,0))
	full_cam.rotate_object_local(Vector3(0,0,1),.075*sin(.73*f))
	full_cam.set_perspective(36.0+2.0*sin(.8*f),.16,24)
	crop_cam.global_transform=full_cam.global_transform
	var near_height:=2*full_cam.near*tan(deg_to_rad(full_cam.fov)*.5)
	var delta:=Vector2(ROI.position)+Vector2(ROI.size)*.5-Vector2(SIZE)*.5
	crop_cam.set_frustum(near_height*float(ROI.size.y)/SIZE.y,Vector2(delta.x,-delta.y)*near_height/float(SIZE.y),full_cam.near,full_cam.far)
	for i in range(cards.size()):
		cards[i].rotation_degrees.y=-28+43*i+8*sin(.81*f+i)
		cards[i].rotation_degrees.z=8*cos(.63*f+i)
	bar.rotation_degrees.z=-33+11*f

func material_mode(mode:String,scale:int)->void:
	for c in cards:
		c.material_override=native if mode=="native" else explicit_grad
	if mode=="gradient":
		explicit_grad.set_shader_parameter("footprint",float(scale))

func shot(v:SubViewport,dim:Vector2i)->Image:
	v.size=dim
	await frames(8)
	var im:=v.get_texture().get_image()
	check(im.get_size()==dim,"capture extent")
	return im

func lin(c:Color)->Vector3:
	var a:=c.srgb_to_linear()
	return Vector3(a.r,a.g,a.b)

func sample_avg(im:Image,p:Vector2i,k:int)->Vector3:
	var s:=Vector3.ZERO
	for y in range(k):
		for x in range(k):
			s+=lin(im.get_pixel(p.x*k+x,p.y*k+y))
	return s/float(k*k)

func compose(b:Image,c:Image)->Image:
	var im:=b.duplicate() as Image
	for y in range(ROI.size.y):
		for x in range(ROI.size.x):
			var p:=Vector2i(x,y)
			var v:=sample_avg(c,p,4)
			im.set_pixelv(ROI.position+p,Color(v.x,v.y,v.z).linear_to_srgb())
	return im

func errors(b:Image,a:Image,c:Image,r:Image)->Dictionary:
	var combined:=compose(b,c)
	var n:=ROI.size.x*ROI.size.y
	var registration:=0.0
	var hi_error:=0.0
	var base_error:=0.0
	var local_error:=0.0
	var magenta_ref:=0
	var magenta_c:=0
	for y in range(ROI.size.y):
		for x in range(ROI.size.x):
			var p:=Vector2i(x,y)
			var bp:=lin(b.get_pixelv(ROI.position+p))
			var cp:=lin(combined.get_pixelv(ROI.position+p))
			var rp:=sample_avg(r,ROI.position+p,4)
			registration+=(bp-lin(a.get_pixelv(p))).length_squared()
			base_error+=(bp-rp).length_squared()
			local_error+=(cp-rp).length_squared()
			for yy in range(4):
				for xx in range(4):
					var h:=p*4+Vector2i(xx,yy)
					var hv:=lin(c.get_pixelv(h))
					var rv:=lin(r.get_pixelv(ROI.position*4+h))
					hi_error+=(hv-rv).length_squared()
					if rv.x>rv.y+.35 and rv.z>rv.y+.35:magenta_ref+=1
					if hv.x>hv.y+.35 and hv.z>hv.y+.35:magenta_c+=1
	return {"crop1_registration":sqrt(registration/(3*n)),"native4_pixel_rmse":sqrt(hi_error/(3*n*16)),"base_rmse":sqrt(base_error/(3*n)),"local_rmse":sqrt(local_error/(3*n)),"ratio":sqrt(local_error/maxf(base_error,1e-20)),"reference_magenta_samples":magenta_ref,"crop_magenta_samples":magenta_c}

func rgb_delta(a:Image,b:Image)->float:
	var s:=0.0
	for y in range(ROI.size.y*4):
		for x in range(ROI.size.x*4):
			var p:=ROI.position*4+Vector2i(x,y)
			s+=(lin(a.get_pixelv(p))-lin(b.get_pixelv(p))).length_squared()
	return sqrt(s/(3*ROI.size.x*ROI.size.y*16))

func statistics(v:Array[float])->Dictionary:
	if v.is_empty(): return {"count":0}
	v.sort()
	return {"count":v.size(),"median":v[int(v.size()/2.0)],"p95":v[mini(v.size()-1,int(v.size()*.95))],"max":v[-1]}

func measure_mode(with_crop:bool)->Dictionary:
	full.size=SIZE
	crop.size=ROI.size*4
	crop.render_target_update_mode=SubViewport.UPDATE_ALWAYS if with_crop else SubViewport.UPDATE_DISABLED
	await frames(24)
	var gpu_full:Array[float]=[]
	var gpu_crop:Array[float]=[]
	var gpu_proxy:Array[float]=[]
	var cpu_full:Array[float]=[]
	var cpu_crop:Array[float]=[]
	for i in range(24):
		await frames(1)
		var a:=RenderingServer.viewport_get_measured_render_time_gpu(full.get_viewport_rid())
		var b:=RenderingServer.viewport_get_measured_render_time_gpu(crop.get_viewport_rid()) if with_crop else 0.0
		var ac:=RenderingServer.viewport_get_measured_render_time_cpu(full.get_viewport_rid())
		var bc:=RenderingServer.viewport_get_measured_render_time_cpu(crop.get_viewport_rid()) if with_crop else 0.0
		if is_finite(a+b+ac+bc) and a>0 and ac>0 and (not with_crop or (b>0 and bc>0)):
			gpu_full.append(a)
			gpu_proxy.append(a+b)
			cpu_full.append(ac)
			if with_crop:
				gpu_crop.append(b)
				cpu_crop.append(bc)
		else:
			timing_missing+=1
	return {"with_crop":with_crop,"gpu_full_ms":statistics(gpu_full),"gpu_crop_ms":statistics(gpu_crop),"gpu_sum_proxy_ms":statistics(gpu_proxy),"cpu_full_ms":statistics(cpu_full),"cpu_crop_ms":statistics(cpu_crop)}

func run()->void:
	if DisplayServer.get_name()=="headless" or RenderingServer.get_current_rendering_method()!="forward_plus":
		push_error("visible Forward+ required")
		quit(2)
		return
	Engine.max_fps=30
	setup()
	await frames(8)
	var native_read:=generated.get_image()
	var mip_match:=native_read.get_format()==cpu_upload.get_format() and native_read.get_size()==cpu_upload.get_size() and native_read.get_mipmap_count()==cpu_upload.get_mipmap_count() and native_read.get_data()==cpu_upload.get_data()
	check(mip_match,"native mip bytes and metadata equal authored upload")
	if mip_match:
		mip_rows=coverage(native_read)
	else:
		print("FOCUS_MIP_COST=",JSON.stringify({"status":"FAIL","failures":failures,"mip_bytes_match":false}))
		quit(1)
		return
	var visual_rows:Array[Dictionary]=[]
	for k in range(4):
		camera_phase(k)
		var native_ref:Image
		for mode in ["native","gradient"]:
			material_mode(mode,1)
			crop.render_target_update_mode=SubViewport.UPDATE_DISABLED
			var b:=await shot(full,SIZE)
			crop.render_target_update_mode=SubViewport.UPDATE_ALWAYS
			var a:=await shot(crop,ROI.size)
			material_mode(mode,4)
			var c:=await shot(crop,ROI.size*4)
			crop.render_target_update_mode=SubViewport.UPDATE_DISABLED
			var r:=await shot(full,SIZE*4)
			var e:=errors(b,a,c,r)
			check(e.crop1_registration<=.01,"native1 crop registration "+mode+str(k))
			check(e.native4_pixel_rmse<=.02,"same-density native4 crop registration "+mode+str(k))
			check(e.reference_magenta_samples>100,"mip cutout visible "+mode+str(k))
			e["phase"]=k
			e["mode"]=mode
			if mode=="native":
				native_ref=r
				check(e.ratio<=.85,"native mip local quality "+str(k))
			else:
				e["native_vs_baseline_footprint_reference_rmse"]=rgb_delta(native_ref,r)
				if k==0:
					# Same exact shader at footprint 1 and 4 isolates the derivative policy.
					material_mode("gradient",1)
					var unscaled:=await shot(full,SIZE*4)
					e["same_shader_unscaled_vs_scaled_rmse"]=rgb_delta(unscaled,r)
					e["native_vs_unscaled_explicit_rmse"]=rgb_delta(native_ref,unscaled)
					check(e.same_shader_unscaled_vs_scaled_rmse>.001,"explicit gradient footprint changes rendered mip coverage/color")
			visual_rows.append(e)
	camera_phase(1)
	material_mode("native",1)
	var cost_rows:Array[Dictionary]=[]
	for enabled in [false,true,true,false]:
		var row:=await measure_mode(enabled)
		cost_rows.append(row)
	# Explicit wall timings measured outside per-viewport GPU block; synchronous
	# readback and CPU replacement are not engine-native compositing.
	crop.render_target_update_mode=SubViewport.UPDATE_ALWAYS
	await frames(8)
	for i in range(6):
		await frames(1)
		var t:=Time.get_ticks_usec()
		var b:=full.get_texture().get_image()
		var c:=crop.get_texture().get_image()
		readback_us.append(float(Time.get_ticks_usec()-t))
		t=Time.get_ticks_usec()
		var result:=compose(b,c)
		compose_us.append(float(Time.get_ticks_usec()-t))
		check(result.get_size()==SIZE,"CPU compose extent")
		t=Time.get_ticks_usec()
		var stable:bool=generated.get_image().get_data()==cpu_upload.get_data()
		mutation_guard_proxy_us.append(float(Time.get_ticks_usec()-t))
		check(stable,"native mip bytes stable")
	print("FOCUS_MIP_COST=",JSON.stringify({"status":"PASS" if failures.is_empty() else "FAIL","mip_bytes_match":mip_match,"mip_coverage":mip_rows,"visual_rows":visual_rows,"timing_status":"MEASURED" if timing_missing==0 else "INCONCLUSIVE","timing_missing":timing_missing,"cost_rows":cost_rows,"readback_us":statistics(readback_us),"cpu_compose_us":statistics(compose_us),"one_texture_guard_readback_us":statistics(mutation_guard_proxy_us),"failures":failures}))
	quit(0 if failures.is_empty() else 1)
