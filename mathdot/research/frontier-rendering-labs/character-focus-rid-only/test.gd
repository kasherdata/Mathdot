extends SceneTree
# All synthetic scene, camera and canvas objects are raw owned RenderingServer RIDs.
# No synthetic scene-tree Nodes, no real game world, no generic material permission.
const SIZE:=Vector2i(256,192)
const ROI:=Rect2i(99,73,58,46) # 232x184 native4; <= previous max native extent
const NEAR:=.16
const FAR:=24.0
const QUAD:=[Vector3(-.5,-.5,0),Vector3(.5,-.5,0),Vector3(.5,.5,0),Vector3(-.5,.5,0)]
var owned:Array[RID]=[]
var viewports:Array[RID]=[]
var instances:Array[RID]=[]
var scenario:RID
var env:RID
var full:RID
var crop:RID
var composition:RID
var main_camera:RID
var crop_camera:RID
var quad:RID
var hair_texture:RID
var hair_image:Image
var hair_mat:RID
var solid_hair:RID
var canvas:RID
var canvas_item:RID
var canvas_mat:RID
var borrowed_full_tex:RID
var borrowed_crop_tex:RID
var cards:Array[RID]=[]
var card_transforms:Array[Transform3D]=[]
var bar:RID
var camera_transform:=Transform3D()
var fov:=36.0
var revision:=0
var sealed:=-1
var allowed:=false
var recipe_supported:=false
var texture_verified:=false
var failures:Array[String]=[]
var visual_rows:Array[Dictionary]=[]
var alpha_witness:Dictionary={}
var lifetime_rows:Array[Dictionary]=[]
var root_children:=0
var timing_missing:=0

func _initialize()->void:
	call_deferred("run")

func check(ok:bool,why:String)->void:
	if not ok:
		failures.append(why)
		push_error(why)

func own(r:RID)->RID:
	if r.is_valid():
		owned.append(r)
	else:
		check(false,"raw RID factory returned invalid RID")
	return r

func frames(n:int)->void:
	for i in range(n):
		await process_frame
		await RenderingServer.frame_post_draw

func raw_material(code:String,params:Dictionary)->RID:
	var shader:=own(RenderingServer.shader_create())
	RenderingServer.shader_set_code(shader,code)
	var m:=own(RenderingServer.material_create())
	RenderingServer.material_set_shader(m,shader)
	for key in params:
		RenderingServer.material_set_param(m,key,params[key])
	return m

func color_material(c:Color)->RID:
	return raw_material("shader_type spatial; render_mode unshaded,cull_disabled; uniform vec4 tint:source_color; void fragment(){ALBEDO=tint.rgb;}",{"tint":c})

func make_quad()->RID:
	var m:=own(RenderingServer.mesh_create())
	var p:=PackedVector3Array(QUAD)
	var u:=PackedVector2Array([Vector2(0,1),Vector2(1,1),Vector2(1,0),Vector2(0,0)])
	var ix:=PackedInt32Array([0,1,2,0,2,3])
	var arrays:Array=[]
	arrays.resize(RenderingServer.ARRAY_MAX)
	arrays[RenderingServer.ARRAY_VERTEX]=p
	arrays[RenderingServer.ARRAY_TEX_UV]=u
	arrays[RenderingServer.ARRAY_INDEX]=ix
	RenderingServer.mesh_add_surface_from_arrays(m,RenderingServer.PRIMITIVE_TRIANGLES,arrays)
	check(RenderingServer.mesh_get_surface_count(m)==1,"raw mesh surface exists")
	return m

func form(p:Vector3,w:float,h:float,angle_y:float=0,angle_z:float=0)->Transform3D:
	var b:=Basis(Vector3.UP,deg_to_rad(angle_y))*Basis(Vector3(0,0,1),deg_to_rad(angle_z))
	return Transform3D(b*Basis.from_scale(Vector3(w,h,1)),p)

func instance_at(t:Transform3D,m:RID)->RID:
	var i:=own(RenderingServer.instance_create())
	instances.append(i)
	RenderingServer.instance_set_base(i,quad)
	RenderingServer.instance_set_scenario(i,scenario)
	RenderingServer.instance_set_transform(i,t)
	RenderingServer.instance_geometry_set_material_override(i,m)
	RenderingServer.instance_geometry_set_cast_shadows_setting(i,RenderingServer.SHADOW_CASTING_SETTING_OFF)
	return i

func make_hair()->Image:
	var im:=Image.create_empty(192,192,false,Image.FORMAT_RGBA8)
	for y in range(192):
		for x in range(192):
			var u:float=(x+.5)/192.0
			var v:float=(y+.5)/192.0
			var wave:=sin(TAU*(8.0*u+.58*sin(5.0*v)+.42*v))
			var a:=1.0 if wave>.08+.31*v*v and v<.93-.05*cos(17.0*u) else 0.0
			im.set_pixel(x,y,Color(.94,.03,.93,a))
	return im

func make_view(dim:Vector2i,world:RID,cam:RID,parent:RID,is_2d:bool)->RID:
	var v:=own(RenderingServer.viewport_create())
	viewports.append(v)
	RenderingServer.viewport_set_parent_viewport(v,parent)
	RenderingServer.viewport_set_size(v,dim.x,dim.y)
	RenderingServer.viewport_set_clear_mode(v,RenderingServer.VIEWPORT_CLEAR_ALWAYS)
	RenderingServer.viewport_set_update_mode(v,RenderingServer.VIEWPORT_UPDATE_DISABLED)
	RenderingServer.viewport_set_use_hdr_2d(v,false)
	RenderingServer.viewport_set_transparent_background(v,false)
	RenderingServer.viewport_set_disable_3d(v,is_2d)
	RenderingServer.viewport_set_msaa_3d(v,RenderingServer.VIEWPORT_MSAA_DISABLED)
	RenderingServer.viewport_set_screen_space_aa(v,RenderingServer.VIEWPORT_SCREEN_SPACE_AA_DISABLED)
	RenderingServer.viewport_set_use_taa(v,false)
	RenderingServer.viewport_set_scaling_3d_mode(v,RenderingServer.VIEWPORT_SCALING_3D_MODE_BILINEAR)
	RenderingServer.viewport_set_scaling_3d_scale(v,1.0)
	RenderingServer.viewport_set_environment_mode(v,RenderingServer.VIEWPORT_ENVIRONMENT_DISABLED if is_2d else RenderingServer.VIEWPORT_ENVIRONMENT_ENABLED)
	if not is_2d:
		RenderingServer.viewport_set_scenario(v,world)
		RenderingServer.viewport_attach_camera(v,cam)
	RenderingServer.viewport_set_measure_render_time(v,true)
	return v

func create(owned_contract:bool)->bool:
	if not owned_contract or not owned.is_empty():
		return false
	var before:=failures.size()
	root_children=root.get_child_count()
	scenario=own(RenderingServer.scenario_create())
	env=own(RenderingServer.environment_create())
	RenderingServer.environment_set_background(env,RenderingServer.ENV_BG_COLOR)
	RenderingServer.environment_set_bg_color(env,Color(.10,.13,.16))
	RenderingServer.environment_set_ssr(env,false,64,.15,2.0,.2)
	RenderingServer.scenario_set_environment(scenario,env)
	quad=make_quad()
	hair_image=make_hair()
	hair_texture=own(RenderingServer.texture_2d_create(hair_image))
	hair_mat=raw_material("shader_type spatial; render_mode unshaded,cull_disabled; uniform sampler2D hair_tex:source_color,filter_nearest,repeat_disable; void fragment(){vec4 t=texture(hair_tex,UV); ALBEDO=t.rgb; ALPHA=t.a; ALPHA_SCISSOR_THRESHOLD=0.5;}",{"hair_tex":hair_texture})
	solid_hair=raw_material("shader_type spatial; render_mode unshaded,cull_disabled; uniform sampler2D hair_tex:source_color,filter_nearest,repeat_disable; void fragment(){ALBEDO=texture(hair_tex,UV).rgb;}",{"hair_tex":hair_texture})
	var green:=color_material(Color(.025,.91,.04))
	var red:=color_material(Color(.96,.025,.03))
	var blue:=color_material(Color(.06,.12,.95))
	instance_at(form(Vector3(0,0,-1.2),3.0,2.5),green)
	instance_at(form(Vector3(.08,.02,.0),.75,.65),blue)
	for i in range(3):
		var t:=form(Vector3(-.07+.15*i,.01,.28+.08*i),.34,.46,-21+21*i,0)
		cards.append(instance_at(t,hair_mat))
		card_transforms.append(t)
	bar=instance_at(form(Vector3(-.06,0,.89),.11,1.0,0,-25),red)
	main_camera=own(RenderingServer.camera_create())
	crop_camera=own(RenderingServer.camera_create())
	RenderingServer.camera_set_use_vertical_aspect(main_camera,false)
	RenderingServer.camera_set_use_vertical_aspect(crop_camera,false)
	# Parent relationships established before activation marks viewport ordering dirty.
	composition=make_view(SIZE,RID(),RID(),root.get_viewport_rid(),true)
	full=make_view(SIZE,scenario,main_camera,composition,false)
	crop=make_view(ROI.size*4,scenario,crop_camera,composition,false)
	canvas=own(RenderingServer.canvas_create())
	RenderingServer.viewport_attach_canvas(composition,canvas)
	var shader_code:="shader_type canvas_item; render_mode unshaded,blend_disabled; uniform sampler2D baseline_tex:filter_nearest,repeat_disable; uniform sampler2D crop_tex:filter_nearest,repeat_disable; uniform ivec2 origin; uniform ivec2 extent; uniform bool enable_crop=false; float dec(float x){return x<=0.04045?x/12.92:pow((x+0.055)/1.055,2.4);} float enc(float x){return x<=0.0031308?12.92*x:1.055*pow(x,1.0/2.4)-0.055;} void fragment(){ivec2 p=ivec2(floor(UV*vec2(256.0,192.0))); vec4 b=texelFetch(baseline_tex,p,0); ivec2 q=p-origin; if(enable_crop&&all(greaterThanEqual(q,ivec2(0)))&&all(lessThan(q,extent))){vec3 v=vec3(0.0);for(int j=0;j<4;j++){for(int i=0;i<4;i++){vec3 a=texelFetch(crop_tex,q*4+ivec2(i,j),0).rgb;v+=vec3(dec(a.r),dec(a.g),dec(a.b));}}v/=16.0;COLOR=vec4(enc(v.r),enc(v.g),enc(v.b),b.a);}else{COLOR=b;}}"
	borrowed_full_tex=RenderingServer.viewport_get_texture(full)
	borrowed_crop_tex=RenderingServer.viewport_get_texture(crop)
	check(borrowed_full_tex.is_valid() and borrowed_crop_tex.is_valid(),"borrowed viewport texture RIDs valid")
	canvas_mat=raw_material(shader_code,{"baseline_tex":borrowed_full_tex,"crop_tex":borrowed_crop_tex,"origin":ROI.position,"extent":ROI.size,"enable_crop":false})
	canvas_item=own(RenderingServer.canvas_item_create())
	RenderingServer.canvas_item_set_parent(canvas_item,canvas)
	RenderingServer.canvas_item_add_texture_rect(canvas_item,Rect2(Vector2.ZERO,Vector2(SIZE)),borrowed_full_tex)
	RenderingServer.canvas_item_set_material(canvas_item,canvas_mat)
	for v in viewports:
		RenderingServer.viewport_set_active(v,true)
	RenderingServer.viewport_set_update_mode(full,RenderingServer.VIEWPORT_UPDATE_ALWAYS)
	RenderingServer.viewport_set_update_mode(composition,RenderingServer.VIEWPORT_UPDATE_ALWAYS)
	allowed=true
	recipe_supported=true
	texture_verified=false
	revision=1
	sealed=-1
	check(root.get_child_count()==root_children,"no synthetic scene-tree node additions")
	return failures.size()==before

func bypass()->void:
	RenderingServer.material_set_param(canvas_mat,"enable_crop",false)
	RenderingServer.viewport_set_update_mode(crop,RenderingServer.VIEWPORT_UPDATE_DISABLED)

func mutate()->void:
	revision+=1
	bypass()

func phase(k:int)->void:
	mutate()
	var f:=float(k)
	fov=35.5+1.5*sin(.71*f)
	camera_transform=Transform3D(Basis(),Vector3(.18*cos(.71*f),.10*sin(.65*f),4.85+.12*sin(.4*f))).looking_at(Vector3(0,0,0),Vector3.UP)
	RenderingServer.camera_set_transform(main_camera,camera_transform)
	RenderingServer.camera_set_transform(crop_camera,camera_transform)
	RenderingServer.camera_set_perspective(main_camera,fov,NEAR,FAR)
	var nh:=2*NEAR*tan(deg_to_rad(fov)*.5)
	var delta:=Vector2(ROI.position)+Vector2(ROI.size)*.5-Vector2(SIZE)*.5
	RenderingServer.camera_set_frustum(crop_camera,nh*float(ROI.size.y)/SIZE.y,Vector2(delta.x,-delta.y)*nh/float(SIZE.y),NEAR,FAR)
	for i in range(cards.size()):
		var t:=form(Vector3(-.07+.15*i+.025*sin(f*.64+i),.01,.28+.08*i),.34,.46,-21+21*i+6*sin(f+i),7*cos(f*.7+i))
		card_transforms[i]=t
		RenderingServer.instance_set_transform(cards[i],t)
	RenderingServer.instance_set_transform(bar,form(Vector3(-.06+.10*sin(f*.83),0,.89),.11,1.0,0,-25+9*f))

func validate_geometry()->bool:
	if not allowed or not recipe_supported or not texture_verified or ROI.size.x*4>256 or ROI.size.y*4>192 or not Rect2i(Vector2i.ZERO,SIZE).encloses(ROI):
		return false
	var focal:=float(SIZE.y)*.5/tan(deg_to_rad(fov)*.5)
	var inv:=camera_transform.affine_inverse()
	for t in card_transforms:
		for v in QUAD:
			var p:Vector3=inv*(t*v)
			var depth:float=-p.z
			if not p.is_finite() or depth<1.0 or depth>=FAR-.01:
				return false
			var x:float=SIZE.x*.5+focal*p.x/depth
			var y:float=SIZE.y*.5-focal*p.y/depth
			if x<ROI.position.x+2 or x>ROI.end.x-2 or y<ROI.position.y+2 or y>ROI.end.y-2:
				return false
	return true

func project_matrix(p:Projection,v:Vector4,extent:Vector2)->Vector2:
	var q:Vector4=p.x*v.x+p.y*v.y+p.z*v.z+p.w*v.w
	return Vector2((q.x/q.w+1)*.5*extent.x,(1-q.y/q.w)*.5*extent.y)

# Raw Camera RID has no GDScript projection getter. Verify equivalent native
# Projection constructors independently, then require actual 1x image registration.
func projection_control()->Dictionary:
	var h:=2*NEAR*tan(deg_to_rad(fov)*.5)
	var d:=Vector2(ROI.position)+Vector2(ROI.size)*.5-Vector2(SIZE)*.5
	var p0:=Projection.create_perspective(fov,float(SIZE.x)/SIZE.y,NEAR,FAR,false)
	var p1:=Projection.create_frustum_aspect(h*float(ROI.size.y)/SIZE.y,float(ROI.size.x)/ROI.size.y,Vector2(d.x,-d.y)*h/float(SIZE.y),NEAR,FAR,false)
	var residual:=0.0
	var count:=0
	var tangent:=tan(deg_to_rad(fov)*.5)
	for depth in [NEAR*1.05,NEAR*2.5,1.5,3.0,5.0,11.0,FAR*.92]:
		for x in [.06,.38,.91]:
			for y in [.09,.51,.94]:
				var v:=Vector4((2*x-1)*tangent*float(SIZE.x)/SIZE.y*depth,(1-2*y)*tangent*depth,-depth,1)
				var expected:=Vector2(x,y)*Vector2(SIZE)
				residual=maxf(residual,maxf(project_matrix(p0,v,Vector2(SIZE)).distance_to(expected),(project_matrix(p1,v,Vector2(ROI.size))+Vector2(ROI.position)).distance_to(expected)))
				count+=1
	var depth_residual:=maxf(absf(p0.z.z-p1.z.z),maxf(absf(p0.z.w-p1.z.w),maxf(absf(p0.w.z-p1.w.z),absf(p0.w.w-p1.w.w))))
	return {"points":count,"max_pixel_residual":residual,"depth_residual":depth_residual}

func registration_rmse(b:Image,a:Image)->float:
	var e:=0.0
	for y in range(ROI.size.y):
		for x in range(ROI.size.x):
			var p:=Vector2i(x,y)
			e+=(lin(b.get_pixelv(ROI.position+p))-lin(a.get_pixelv(p))).length_squared()
	return sqrt(e/(3*ROI.size.x*ROI.size.y))

func seal()->bool:
	if not validate_geometry():
		bypass()
		return false
	sealed=revision
	return true

func enhance()->bool:
	if sealed!=revision or not allowed or RenderingServer.viewport_get_texture(full)!=borrowed_full_tex or RenderingServer.viewport_get_texture(crop)!=borrowed_crop_tex:
		bypass()
		return false
	RenderingServer.viewport_set_update_mode(crop,RenderingServer.VIEWPORT_UPDATE_ALWAYS)
	RenderingServer.material_set_param(canvas_mat,"enable_crop",true)
	return true

func set_full_size(dim:Vector2i)->void:
	RenderingServer.viewport_set_size(full,dim.x,dim.y)

func read_view(v:RID,dim:Vector2i)->Image:
	var im:Image=RenderingServer.texture_2d_get(RenderingServer.viewport_get_texture(v))
	if im==null or im.is_empty() or im.get_size()!=dim:
		check(false,"raw viewport image extent")
		return Image.create_empty(dim.x,dim.y,false,Image.FORMAT_RGBA8)
	return im

func lin(c:Color)->Vector3:
	var a:=c.srgb_to_linear()
	return Vector3(a.r,a.g,a.b)

func avg(im:Image,p:Vector2i,f:int)->Vector3:
	var sum:=Vector3.ZERO
	for y in range(f):
		for x in range(f):
			sum+=lin(im.get_pixel(p.x*f+x,p.y*f+y))
	return sum/float(f*f)

func cpu_oracle(b:Image,hi:Image)->Image:
	var out:=b.duplicate() as Image
	for y in range(ROI.size.y):
		for x in range(ROI.size.x):
			var p:=Vector2i(x,y)
			var a:=avg(hi,p,4)
			out.set_pixelv(ROI.position+p,Color(a.x,a.y,a.z).linear_to_srgb())
	return out

func cls(v:Vector3,kind:int,t:float)->bool:
	if kind==0:return v.x>v.y+t and v.x>v.z+t
	if kind==1:return v.y>v.x+t and v.y>v.z+t
	return v.x>v.y+t and v.z>v.y+t

func compare(b:Image,c:Image,hi:Image,r:Image)->Dictionary:
	var oracle:=cpu_oracle(b,hi)
	var outside:=0
	var worst:=0.0
	var e:=Vector2.ZERO
	var edge:=Vector2.ZERO
	var n:=ROI.size.x*ROI.size.y
	var count:=Vector3i.ZERO
	var wrong:=Vector3i.ZERO
	var mixed:=0
	for y in range(SIZE.y):
		for x in range(SIZE.x):
			var p:=Vector2i(x,y)
			var actual:=c.get_pixelv(p)
			if not ROI.has_point(p):
				if actual!=b.get_pixelv(p):outside+=1
				continue
			var expected:=oracle.get_pixelv(p)
			worst=maxf(worst,maxf(absf(actual.r-expected.r),maxf(absf(actual.g-expected.g),absf(actual.b-expected.b))))
			var bp:=lin(b.get_pixelv(p))
			var cp:=lin(actual)
			var rp:=avg(r,p,4)
			var err:=Vector2((bp-rp).length_squared(),(cp-rp).length_squared())
			e+=err
			var hits:=Vector3i.ZERO
			for j in range(4):
				for i in range(4):
					var v:=lin(r.get_pixel(p.x*4+i,p.y*4+j))
					if cls(v,0,.45):hits.x+=1
					if cls(v,1,.40):hits.y+=1
					if cls(v,2,.40):hits.z+=1
			for i in range(3):
				if hits[i]==16:
					count[i]+=1
					if not cls(cp,i,.30 if i==0 else .25):wrong[i]+=1
			if (hits.x>0 and hits.x<16) or (hits.y>0 and hits.y<16) or (hits.z>0 and hits.z<16):
				mixed+=1
				edge+=err
	return {"outside_wrong":outside,"max_rgb_code_error":worst,"baseline_rmse":sqrt(e.x/(3*n)),"candidate_rmse":sqrt(e.y/(3*n)),"ratio":sqrt(e.y/maxf(e.x,1e-20)),"mixed":mixed,"mixed_ratio":sqrt(edge.y/maxf(edge.x,1e-20)),"unanimous":[count.x,count.y,count.z],"wrong":[wrong.x,wrong.y,wrong.z]}

func alpha_control(r:Image)->void:
	mutate()
	recipe_supported=false
	for i in cards:
		RenderingServer.instance_geometry_set_material_override(i,solid_hair)
	check(not seal() and not enhance(),"changed recipe cannot enhance without seal")
	await frames(8)
	var solid:=read_view(full,SIZE*4)
	var holes:=0
	var locks:=0
	var red_unchanged:=0
	for y in range(ROI.position.y*4,ROI.end.y*4,3):
		for x in range(ROI.position.x*4,ROI.end.x*4,3):
			var a:=lin(r.get_pixel(x,y))
			var b:=lin(solid.get_pixel(x,y))
			if cls(b,2,.4) and not cls(a,2,.4):holes+=1
			if cls(b,2,.4) and cls(a,2,.4):locks+=1
			if cls(a,0,.45) and a.distance_to(b)<.01:red_unchanged+=1
	alpha_witness={"holes":holes,"locks":locks,"red_unchanged":red_unchanged}
	check(holes>100 and locks>100 and red_unchanged>100,"native raw alpha opens holes, foreground depth retained")
	for i in cards:
		RenderingServer.instance_geometry_set_material_override(i,hair_mat)
	recipe_supported=true
	mutate()

func timing(enabled:bool)->Dictionary:
	set_full_size(SIZE)
	if enabled:check(enhance(),"timing sealed enhance")
	else:bypass()
	await frames(18)
	var rows:Array[float]=[]
	var full_rows:Array[float]=[]
	var crop_rows:Array[float]=[]
	var comp_rows:Array[float]=[]
	for i in range(18):
		await frames(1)
		var a:=RenderingServer.viewport_get_measured_render_time_gpu(full)
		var b:=RenderingServer.viewport_get_measured_render_time_gpu(crop) if enabled else 0.0
		var c:=RenderingServer.viewport_get_measured_render_time_gpu(composition)
		if is_finite(a+b+c) and a>0 and c>0 and (not enabled or b>0):
			full_rows.append(a)
			comp_rows.append(c)
			rows.append(a+b+c)
			if enabled:crop_rows.append(b)
		else:timing_missing+=1
	return {"enabled":enabled,"full_gpu":stat(full_rows),"crop_gpu":stat(crop_rows),"composite_gpu":stat(comp_rows),"sum_proxy_gpu":stat(rows)}

func stat(a:Array[float])->Dictionary:
	if a.is_empty():return {"count":0}
	a.sort()
	return {"count":a.size(),"median":a[int(a.size()/2.0)],"p95":a[mini(a.size()-1,int(a.size()*.95))],"max":a[-1]}

func dispose()->void:
	var count:=owned.size()
	for v in viewports:
		if v.is_valid():
			RenderingServer.viewport_set_update_mode(v,RenderingServer.VIEWPORT_UPDATE_DISABLED)
			RenderingServer.viewport_set_active(v,false)
	if composition.is_valid() and canvas.is_valid():
		RenderingServer.viewport_remove_canvas(composition,canvas)
	for i in instances:
		if i.is_valid():
			RenderingServer.instance_set_scenario(i,RID())
			RenderingServer.instance_set_base(i,RID())
	for v in [full,crop]:
		if v.is_valid():
			RenderingServer.viewport_attach_camera(v,RID())
			RenderingServer.viewport_set_scenario(v,RID())
	if scenario.is_valid():
		RenderingServer.scenario_set_environment(scenario,RID())
	for n in range(owned.size()-1,-1,-1):
		RenderingServer.free_rid(owned[n])
	owned.clear()
	viewports.clear()
	instances.clear()
	cards.clear()
	card_transforms.clear()
	allowed=false
	sealed=-1
	lifetime_rows.append({"freed_by_owner":count,"tracked_remaining":owned.size(),"root_children_unchanged":root.get_child_count()==root_children})
	check(root.get_child_count()==root_children,"raw lifetime made no scene-tree nodes")

func run()->void:
	if DisplayServer.get_name()=="headless" or RenderingServer.get_current_rendering_method()!="forward_plus":
		quit(2)
		return
	Engine.max_fps=30
	check(not create(false),"unowned contract refusal")
	if not create(true):
		dispose()
		quit(1)
		return
	await frames(8)
	var actual:Image=RenderingServer.texture_2d_get(hair_texture)
	var bytes_match:bool=is_instance_valid(actual) and actual.get_size()==hair_image.get_size() and actual.get_format()==hair_image.get_format() and not actual.has_mipmaps() and actual.get_data()==hair_image.get_data()
	check(bytes_match,"native owned raw texture byte match")
	texture_verified=bytes_match
	var total_b:=0.0
	var total_c:=0.0
	for k in range(4):
		phase(k)
		set_full_size(SIZE)
		check(not enhance(),"dirty placement refuses")
		await frames(8)
		var b:=read_view(full,SIZE)
		var bypass_im:=read_view(composition,SIZE)
		check(bypass_im.get_data()==b.get_data(),"GPU bypass exact")
		var projection:=projection_control()
		check(projection.points==63 and projection.max_pixel_residual<=.001 and projection.depth_residual<=1e-5,"raw equivalent projection control")
		RenderingServer.viewport_set_size(crop,ROI.size.x,ROI.size.y)
		RenderingServer.viewport_set_update_mode(crop,RenderingServer.VIEWPORT_UPDATE_ALWAYS)
		await frames(8)
		var aligned:=read_view(crop,ROI.size)
		var registration:=registration_rmse(b,aligned)
		check(registration<=.01,"actual raw 1x crop registration")
		RenderingServer.viewport_set_size(crop,ROI.size.x*4,ROI.size.y*4)
		if not seal():
			check(false,"projected support outside fixed ROI")
			break
		check(enhance(),"sealed raw candidate")
		await frames(8)
		var hi:=read_view(crop,ROI.size*4)
		var c:=read_view(composition,SIZE)
		bypass()
		set_full_size(SIZE*4)
		await frames(8)
		var r:=read_view(full,SIZE*4)
		var row:=compare(b,c,hi,r)
		row["phase"]=k
		row["projection"]=projection
		row["registration_rmse"]=registration
		visual_rows.append(row)
		check(row.outside_wrong==0 and row.max_rgb_code_error<=2.0/255.0+.000001,"raw GPU oracle exterior and interior")
		check(row.unanimous[0]>30 and row.unanimous[1]>30 and row.unanimous[2]>30 and row.mixed>60,"populated foreground/background/hair")
		check(row.wrong==[0,0,0],"raw unanimous class agreement")
		check(row.mixed_ratio<=1.0,"raw mixed edge nonregression")
		total_b+=row.baseline_rmse*row.baseline_rmse
		total_c+=row.candidate_rmse*row.candidate_rmse
		if k==0:await alpha_control(r)
	check(visual_rows.size()==4 and total_b>1e-7 and total_c<=.85*.85*total_b,"raw aggregate quality >=15%")
	var timing_rows:Array[Dictionary]=[]
	if visual_rows.size()==4:
		phase(1)
		check(seal(),"timing static seal")
		for on in [false,true,true,false]:
			timing_rows.append(await timing(on))
		# Actual raw texture mutation, explicit revision invalidation and exact restore.
		mutate()
		texture_verified=false
		var altered:=hair_image.duplicate() as Image
		var p:=altered.get_pixel(0,0)
		p.a=1-p.a
		altered.set_pixel(0,0,p)
		RenderingServer.texture_2d_update(hair_texture,altered,0)
		await frames(2)
		var changed:Image=RenderingServer.texture_2d_get(hair_texture)
		check(is_instance_valid(changed) and changed.get_data()==altered.get_data() and not seal() and not enhance(),"owned raw mutation detected and refuses")
		RenderingServer.texture_2d_update(hair_texture,hair_image,0)
		await frames(2)
		var restored:Image=RenderingServer.texture_2d_get(hair_texture)
		texture_verified=is_instance_valid(restored) and restored.get_data()==hair_image.get_data()
		check(texture_verified and seal(),"raw texture restored and resealed")
	dispose()
	await frames(2)
	# Small repeated create/destroy lifetime smoke, no extra workload escalation.
	check(create(true),"second raw factory create")
	phase(0)
	set_full_size(SIZE)
	await frames(4)
	dispose()
	await frames(2)
	print("FOCUS_RID_ONLY=",JSON.stringify({"status":"PASS" if failures.is_empty() else "FAIL","texture_bytes_match":bytes_match,"rows":visual_rows,"alpha_witness":alpha_witness,"aggregate_ratio":sqrt(total_c/maxf(total_b,1e-20)),"timing_rows":timing_rows,"timing_status":"MEASURED" if timing_missing==0 and timing_rows.size()==4 else "INCONCLUSIVE","timing_missing":timing_missing,"lifetimes":lifetime_rows,"failures":failures}))
	quit(0 if failures.is_empty() else 1)
