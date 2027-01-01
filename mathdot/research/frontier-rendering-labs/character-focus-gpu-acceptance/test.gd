extends SceneTree
const Budget = preload("res://budget.gd")
const W=256
const H=192
const X0=8
const Y0=16
var portrait: SubViewport
var background: SubViewport
var camera: Camera3D
var normal_material: StandardMaterial3D
var items: Array[MeshInstance3D]=[]
var failures: Array[String]=[]
var gpu_missing=0

func _initialize()->void:
	call_deferred("run")

func expect(ok:bool, why:String)->void:
	if not ok:
		failures.append(why)
		push_error(why)

func setup_view(at:Vector2)->SubViewport:
	var v=SubViewport.new()
	v.size=Vector2i(W,H)
	v.own_world_3d=true
	v.render_target_update_mode=SubViewport.UPDATE_ALWAYS
	v.scaling_3d_mode=Viewport.SCALING_3D_MODE_BILINEAR
	v.scaling_3d_scale=1.0
	v.msaa_3d=Viewport.MSAA_DISABLED
	v.screen_space_aa=Viewport.SCREEN_SPACE_AA_DISABLED
	v.use_taa=false
	root.add_child(v)
	var rect=TextureRect.new()
	rect.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
	rect.stretch_mode=TextureRect.STRETCH_SCALE
	rect.texture_filter=CanvasItem.TEXTURE_FILTER_NEAREST
	rect.texture=v.get_texture()
	rect.position=at
	rect.size=Vector2(W,H)
	root.add_child(rect)
	return v

func env(v:SubViewport, col:Color)->void:
	var node=WorldEnvironment.new()
	node.environment=Environment.new()
	node.environment.background_mode=Environment.BG_COLOR
	node.environment.background_color=col
	node.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	node.environment.ambient_light_color=Color.WHITE
	node.environment.ambient_light_energy=0.2
	v.add_child(node)

func quad(v:SubViewport, pos:Vector3, extent:Vector2, mat:Material)->void:
	var m=MeshInstance3D.new()
	var q=QuadMesh.new()
	q.size=extent
	m.mesh=q
	m.material_override=mat
	m.position=pos
	v.add_child(m)

func flat(col:Color)->StandardMaterial3D:
	var m=StandardMaterial3D.new()
	m.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	m.albedo_color=col
	m.cull_mode=BaseMaterial3D.CULL_DISABLED
	return m

func make_normal()->ImageTexture:
	var im=Image.create_empty(512,512,false,Image.FORMAT_RGB8)
	for y in range(512):
		for x in range(512):
			var u=(float(x)+0.5)/512.0
			var v=(float(y)+0.5)/512.0
			var nx=0.46*sin(TAU*(45.0*u+13.0*v))
			var ny=0.46*sin(TAU*(9.0*u-58.0*v))
			var nz=sqrt(1.0-nx*nx-ny*ny)
			im.set_pixel(x,y,Color(nx*.5+.5,ny*.5+.5,nz*.5+.5))
	im.generate_mipmaps(true)
	return ImageTexture.create_from_image(im)

func setup()->void:
	portrait=setup_view(Vector2(X0,Y0))
	background=setup_view(Vector2(280,Y0))
	env(portrait,Color(.09,.11,.13))
	env(background,Color(.03,.08,.28))
	camera=Camera3D.new()
	camera.projection=Camera3D.PROJECTION_ORTHOGONAL
	camera.size=2.0
	camera.position=Vector3(0,0,3)
	portrait.add_child(camera)
	camera.current=true
	var key=DirectionalLight3D.new()
	key.rotation_degrees=Vector3(-35,-30,0)
	key.light_energy=1.5
	portrait.add_child(key)
	var proc=Shader.new()
	proc.code="shader_type spatial; render_mode unshaded,cull_disabled; void fragment(){float p=0.5+0.42*cos(6.28318530718*(72.0*UV.x+23.0*UV.y)); ALBEDO=vec3(p);}"
	var pm=ShaderMaterial.new()
	pm.shader=proc
	quad(portrait,Vector3(-.68,0,0),Vector2(1.10,1.45),pm)
	var nm=StandardMaterial3D.new()
	nm.albedo_color=Color(.53,.61,.70)
	nm.roughness=.62
	nm.metallic_specular=0.0
	nm.specular_mode=BaseMaterial3D.SPECULAR_DISABLED
	nm.normal_enabled=true
	nm.normal_texture=make_normal()
	normal_material=nm
	nm.texture_filter=BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	quad(portrait,Vector3(.68,0,0),Vector2(1.10,1.45),nm)
	# Add overlapping geometry in reverse depth order. No alpha/coverage trick.
	quad(portrait,Vector3(0,.16,.4),Vector2(.11,.25),flat(Color(.95,.03,.03)))
	quad(portrait,Vector3(0,.16,-.4),Vector2(.20,.45),flat(Color(.03,.95,.03)))
	var bc=Camera3D.new()
	bc.position=Vector3(10,9,16)
	background.add_child(bc)
	bc.look_at(Vector3.ZERO)
	bc.current=true
	var bl=DirectionalLight3D.new()
	bl.light_energy=2.0
	bl.shadow_enabled=true
	bl.rotation_degrees=Vector3(-45,-25,0)
	background.add_child(bl)
	var mesh=SphereMesh.new()
	mesh.radial_segments=32
	mesh.rings=16
	var mat=StandardMaterial3D.new()
	mat.albedo_color=Color(.3,.5,.65)
	mat.roughness=.45
	for i in range(320):
		var m=MeshInstance3D.new()
		m.mesh=mesh
		m.material_override=mat
		m.position=Vector3((i%16-7.5)*.65,sin(i*.37)*.5,(int(i/16.0)-9.5)*.65)
		m.scale=Vector3.ONE*.65
		background.add_child(m)
		items.append(m)
	load_count(80)
	for v in [portrait,background,root]:
		RenderingServer.viewport_set_measure_render_time(v.get_viewport_rid(),true)

func load_count(n:int)->void:
	for i in range(items.size()):
		items[i].visible=i<n

func frames(n:int)->void:
	for i in range(n):
		await process_frame
		await RenderingServer.frame_post_draw

func capture(v:Viewport)->Image:
	return v.get_texture().get_image()

func linear_rgb(c:Color)->Vector3:
	var a=c.srgb_to_linear()
	return Vector3(a.r,a.g,a.b)

func reference(im:Image, x:int,y:int)->Vector3:
	var sum=Vector3.ZERO
	for j in range(4):
		for i in range(4):
			sum+=linear_rgb(im.get_pixel(4*x+i,4*y+j))
	return sum/16.0

func errors(im:Image, ref:Image, box:Rect2i)->Dictionary:
	var err=0.0
	var sigma=0.0
	var energy=0.0
	var mean=Vector3.ZERO
	var n=box.size.x*box.size.y
	for y in range(box.position.y,box.end.y):
		for x in range(box.position.x,box.end.x):
			var a=linear_rgb(im.get_pixel(x,y))
			var b=reference(ref,x,y)
			err+=(a-b).length_squared()
			energy+=b.length_squared()
			mean+=b
	mean/=float(n)
	sigma=maxf(0.0,energy/n-mean.length_squared())
	return {"rmse":sqrt(err/(3*n)),"ref_rms_contrast":sqrt(sigma/3)}

func temporal_error(im:Image, old:Image, ref:Image, old_ref:Image, box:Rect2i)->float:
	var sum=0.0
	for y in range(box.position.y,box.end.y):
		for x in range(box.position.x,box.end.x):
			var d=linear_rgb(im.get_pixel(x,y))-linear_rgb(old.get_pixel(x,y))
			var r=reference(ref,x,y)-reference(old_ref,x,y)
			sum+=(d-r).length_squared()
	return sum/(3*box.size.x*box.size.y)

func compositor(im:Image, screen:Image)->float:
	var worst=0.0
	for y in range(10,H-10,5):
		for x in range(10,W-10,5):
			var a=im.get_pixel(x,y)
			var b=screen.get_pixel(X0+x,Y0+y)
			worst=maxf(worst,maxf(absf(a.r-b.r),maxf(absf(a.g-b.g),absf(a.b-b.b))))
	return worst

func visual()->void:
	var rows=[]
	var total0=[0.0,0.0]
	var total2=[0.0,0.0]
	var prev_images={}
	var prev_refs={}
	var temporal=[0.0,0.0]
	for k in range(8):
		camera.position.x=(float(k)-3.5)*.0025
		portrait.scaling_3d_scale=1.0
		portrait.size=Vector2i(W*4,H*4)
		await frames(8)
		var ref=capture(portrait)
		expect(ref.get_size()==Vector2i(W*4,H*4),"4x reference extent")
		portrait.size=Vector2i(W,H)
		for level in [0,3]:
			portrait.scaling_3d_scale=Budget.SCALES[level]
			await frames(8)
			var im=capture(portrait)
			var screen=capture(root)
			expect(im.get_size()==Vector2i(W,H),"output extent")
			expect(screen.get_width()>=X0+W and screen.get_height()>=Y0+H,"root extent")
			var c=im.get_pixel(128,81)
			var g=im.get_pixel(128,63)
			expect(c.r>c.g+.40 and c.r>c.b+.40,"front red depth control")
			expect(g.g>g.r+.40 and g.g>g.b+.40,"behind green depth control")
			var comp=compositor(im,screen)
			expect(comp<=3.0/255.0,"root opaque composite parity")
			var proc=errors(im,ref,Rect2i(20,55,84,90))
			var norm=errors(im,ref,Rect2i(152,55,84,90))
			rows.append({"phase":k,"scale":Budget.SCALES[level],"procedural":proc,"normal":norm,"composition_max_code":comp})
			if prev_images.has(level):
				temporal[0 if level==0 else 1]+=temporal_error(im,prev_images[level],ref,prev_refs[level],Rect2i(20,55,84,90))
			prev_images[level]=im
			prev_refs[level]=ref
			var accum=total0 if level==0 else total2
			accum[0]+=proc.rmse*proc.rmse
			accum[1]+=norm.rmse*norm.rmse
			expect(proc.ref_rms_contrast>.025,"procedural reference nonflat")
			expect(norm.ref_rms_contrast>.005,"normal reference nonflat")
	portrait.scaling_3d_scale=2.0
	await frames(8)
	var mapped=capture(portrait)
	normal_material.normal_enabled=false
	await frames(8)
	var flat_im=capture(portrait)
	normal_material.normal_enabled=true
	var diff=0.0
	for y in range(55,145):
		for x in range(152,236):
			diff+=(linear_rgb(mapped.get_pixel(x,y))-linear_rgb(flat_im.get_pixel(x,y))).length_squared()
	var normal_control=sqrt(diff/(3*84*90))
	expect(normal_control>.005,"actual normal map influences rendered lighting")
	var p_ratio=sqrt(total2[0]/maxf(total0[0],1e-20))
	var n_ratio=sqrt(total2[1]/maxf(total0[1],1e-20))
	expect(p_ratio<=.85,"2x must improve alias-positive procedural control >=15%")
	expect(n_ratio<=1.10,"normal map aggregate error must not regress >10%")
	print("FOCUS_VISUAL=",JSON.stringify({"rows":rows,"procedural_rmse_ratio":p_ratio,"normal_rmse_ratio":n_ratio,"normal_map_on_off_rmse":normal_control,"procedural_motion_residual_rmse":[sqrt(temporal[0]/7.0),sqrt(temporal[1]/7.0)]}))

func measure()->Vector3:
	var p=RenderingServer.viewport_get_measured_render_time_gpu(portrait.get_viewport_rid())
	var b=RenderingServer.viewport_get_measured_render_time_gpu(background.get_viewport_rid())
	var r=RenderingServer.viewport_get_measured_render_time_gpu(root.get_viewport_rid())
	if not is_finite(p+b+r) or minf(p,minf(b,r))<=0:
		gpu_missing+=1
		return Vector3.ZERO
	return Vector3(p,b,r)

func stats(values:Array)->Dictionary:
	if values.is_empty():
		return {"count":0}
	values.sort()
	return {"count":values.size(),"median":values[int(values.size()*.5)],"p95":values[int(values.size()*.95)],"maximum":values[-1],"over_60hz_budget":values.filter(func(t):return t>Budget.TARGET).size()}

func fixed_cost()->void:
	var out=[]
	for count in [80,320]:
		load_count(count)
		for level in [0,3,3,0]:
			portrait.scaling_3d_scale=Budget.SCALES[level]
			await frames(36)
			var ps=[]
			var bs=[]
			var rs=[]
			var sums=[]
			for i in range(60):
				await frames(1)
				var m=measure()
				if m.x>0:
					ps.append(m.x)
					bs.append(m.y)
					rs.append(m.z)
					sums.append(m.x+m.y+m.z)
			out.append({"load":count,"scale":Budget.SCALES[level],"portrait":stats(ps),"background":stats(bs),"root":stats(rs),"sum":stats(sums)})
	print("FOCUS_FIXED_GPU=",JSON.stringify(out))

func adaptive()->void:
	var result=[]
	for mode in ["off","always2","auto"]:
		var ctl=Budget.new()
		var counts=[0,0,0,0]
		var times=[]
		var cut_level=-1
		var level=0
		load_count(80)
		portrait.scaling_3d_scale=1.0
		await frames(36)
		for i in range(240):
			if i==80 or i==160:
				load_count(320 if i==80 else 80)
				ctl.reset()
				level=0
				camera.position.x=-.012 if i==80 else .012
			if mode=="always2":
				level=3
			elif mode=="off":
				level=0
			portrait.scaling_3d_scale=Budget.SCALES[level]
			if i==80:cut_level=level
			await frames(1)
			var m=measure()
			if m.x>0:
				times.append(m.x+m.y+m.z)
			counts[level]+=1
			if mode=="auto":
				level=ctl.observe(m.x,m.x+m.y+m.z,true)
		if mode=="auto":expect(cut_level==0,"actual cut resets auto level")
		result.append({"mode":mode,"levels":counts,"sum":stats(times),"cut_level":cut_level})
	print("FOCUS_ADAPTIVE_GPU=",JSON.stringify(result))

func run()->void:
	if DisplayServer.get_name()=="headless" or RenderingServer.get_current_rendering_method()!="forward_plus":
		push_error("Actual visible Forward+ required")
		quit(2)
		return
	Engine.max_fps=0
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	root.size=Vector2i(544,224)
	setup()
	await frames(40)
	await visual()
	await fixed_cost()
	await adaptive()
	expect(gpu_missing==0,"all measured samples require real GPU timings")
	print("FOCUS_RESULT=",JSON.stringify({"failures":failures,"gpu_missing":gpu_missing,"renderer":RenderingServer.get_current_rendering_method(),"passes":failures.is_empty()}))
	quit(0 if failures.is_empty() else 1)
