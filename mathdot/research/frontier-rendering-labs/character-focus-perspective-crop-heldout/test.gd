extends SceneTree

# Perspective shared-world local-frustum heldout; no native renderer integration.
const SIZE := Vector2i(256, 192)
const BOX := Rect2i(56, 52, 128, 96)
const WORLD_HEIGHT := 3.0
var projection_verified := false
var projection_max_px := 0.0
var projection_max_depth := 0.0
var full: SubViewport
var crop: SubViewport
var camera: Camera3D
var crop_cam: Camera3D
var actor: Node3D
var limbs: Array[MeshInstance3D]=[]
var front_cross: MeshInstance3D
var occluder: MeshInstance3D
var transparent_object: MeshInstance3D
var failures: Array[String] = []

func _initialize() -> void:
	call_deferred("run")

func check(ok: bool, message: String) -> void:
	if not ok:
		failures.append(message)
		push_error(message)

func next_frames(count: int) -> void:
	for i in range(count):
		await process_frame
		await RenderingServer.frame_post_draw

func viewport(dim: Vector2i, own_world: bool) -> SubViewport:
	var v := SubViewport.new()
	v.size = dim
	v.own_world_3d = own_world
	v.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	v.scaling_3d_mode = Viewport.SCALING_3D_MODE_BILINEAR
	v.scaling_3d_scale = 1.0
	v.msaa_3d = Viewport.MSAA_DISABLED
	v.screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED
	v.use_taa = false
	root.add_child(v)
	return v

func cam(v: SubViewport, _height: float) -> Camera3D:
	var c := Camera3D.new()
	c.keep_aspect = Camera3D.KEEP_HEIGHT
	c.projection = Camera3D.PROJECTION_PERSPECTIVE
	c.fov = 38.0
	c.near = 0.1
	c.far = 30.0
	v.add_child(c)
	c.current = true
	return c

func material(col: Color) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.albedo_color = col
	return m

func box(pos: Vector3, extent: Vector3, mat: Material) -> MeshInstance3D:
	var b := BoxMesh.new()
	b.size = extent
	var n := MeshInstance3D.new()
	n.mesh = b
	n.position = pos
	n.material_override = mat
	full.add_child(n)
	return n

func make_part(mesh: Mesh, parent: Node3D, pos: Vector3, mat: Material) -> MeshInstance3D:
	var m := MeshInstance3D.new()
	m.mesh=mesh
	m.position=pos
	m.material_override=mat
	parent.add_child(m)
	return m

func setup() -> void:
	full=viewport(SIZE,true)
	crop=viewport(BOX.size,false)
	crop.world_3d=full.find_world_3d()
	camera=cam(full,WORLD_HEIGHT)
	crop_cam=cam(crop,WORLD_HEIGHT)
	var env:=WorldEnvironment.new()
	env.environment=Environment.new()
	env.environment.background_mode=Environment.BG_COLOR
	env.environment.background_color=Color(.16,.11,.19)
	full.add_child(env)
	# Multi-depth, independently moving opaque objects with curved and diagonal silhouettes.
	var shader:=Shader.new()
	shader.code="shader_type spatial; render_mode unshaded; void fragment(){float p=0.48+0.39*sin(6.28318530718*(49.0*UV.x+21.0*UV.y)); float q=0.52+0.29*cos(6.28318530718*(20.0*UV.x-39.0*UV.y)); ALBEDO=vec3(p,0.6*p+0.4*q,q);}"
	var proc:=ShaderMaterial.new()
	proc.shader=shader
	var green:=material(Color(.025,.91,.04))
	var red:=material(Color(.96,.025,.03))
	var blue:=material(Color(.11,.22,.66))
	box(Vector3(0,0,-2.2),Vector3(5.4,4.2,.14),blue)
	for i in range(5):
		var beam:=box(Vector3(-1.7+.8*i,0,-1.4-.14*(i%2)),Vector3(.36,3.1,.2),green)
		beam.rotation_degrees.z=16-9*i
	var back_cross:=box(Vector3(.05,-.12,-.9),Vector3(3.5,.34,.17),green)
	back_cross.rotation_degrees.z=-24
	actor=Node3D.new()
	full.add_child(actor)
	var body:=SphereMesh.new()
	body.radius=.43
	body.height=1.30
	body.radial_segments=48
	body.rings=24
	make_part(body,actor,Vector3(0,.0,0),proc)
	var head:=SphereMesh.new()
	head.radius=.24
	head.height=.5
	head.radial_segments=32
	head.rings=16
	make_part(head,actor,Vector3(.10,.67,-.1),proc)
	var limb:=BoxMesh.new()
	limb.size=Vector3(.24,.72,.25)
	for i in range(2):
		var sign_x:float=-1.0 if i==0 else 1.0
		limbs.append(make_part(limb,actor,Vector3(sign_x*.39,.0,.21),proc))
		limbs.append(make_part(limb,actor,Vector3(sign_x*.18,-.71,-.14),proc))
	# Close occluders at distinct depths, with crossings extending through crop boundary.
	occluder=box(Vector3(-.24,.03,1.24),Vector3(.15,2.2,.16),red)
	front_cross=box(Vector3(-.08,.11,.63),Vector3(3.0,.20,.15),red)
	var front_side:=box(Vector3(.56,.05,1.55),Vector3(.12,1.6,.14),red)
	front_side.rotation_degrees.z=-18
	var alpha:=material(Color(1,.5,.05,.35))
	alpha.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
	transparent_object=box(Vector3(.1,.1,1.8),Vector3(.5,.65,.09),alpha)
	transparent_object.visible=false

func phase(k:int)->void:
	var kf:=float(k)
	camera.position=Vector3(.72*sin(.67*kf),.31*cos(.54*kf),4.7+.24*sin(.48*kf))
	camera.look_at(Vector3(.05*cos(.51*kf),.06*sin(.61*kf),0))
	camera.rotate_object_local(Vector3(0,0,1),.09*sin(.76*kf))
	camera.set_perspective(37.0+3.0*sin(.64*kf),.17+.03*cos(.43*kf),25.0+.7*kf)
	actor.position=Vector3(.13*cos(.73*kf),.04*sin(.49*kf),.13*sin(.38*kf))
	actor.rotation_degrees=Vector3(15*sin(.4*kf),-27+8*kf,8*cos(.71*kf))
	for i in range(limbs.size()):
		limbs[i].rotation_degrees.z=(32.0 if i==0 else -32.0 if i==2 else 8.0 if i==1 else -8.0)+13*sin(.91*kf+i)
	occluder.position.x=-.24+.12*cos(.82*kf)
	occluder.rotation_degrees.z=23-6*kf
	front_cross.rotation_degrees.z=-17+5*kf
	front_cross.position.y=.11+.06*sin(.94*kf)
	# Near-plane subrectangle of symmetric perspective projection.
	# Do NOT translate the camera: parallax across depth would invalidate registration.
	var near_height:=2.0*camera.near*tan(deg_to_rad(camera.fov)*.5)
	var units:=near_height/float(SIZE.y)
	var delta:=Vector2(BOX.position)+Vector2(BOX.size)*.5-Vector2(SIZE)*.5
	crop_cam.global_transform=camera.global_transform
	crop_cam.set_frustum(near_height*float(BOX.size.y)/SIZE.y,Vector2(delta.x,-delta.y)*units,camera.near,camera.far)
	projection_verified=false

# Compare native Camera3D CPU projection to independent pinhole formula at nine screen
# positions x seven metric depths, including near/far and outside-crop positions.
func verify_projection()->Dictionary:
	var max_px:=0.0
	var max_z:=0.0
	var near_plane:=camera.near
	var far_plane:=camera.far
	var tangent:=tan(deg_to_rad(camera.fov)*.5)
	var points:=0
	for d in [near_plane*1.05,near_plane*2.5,1.5,3.0,5.0,11.0,far_plane*.92]:
		for x in [.06,.38,.91]:
			for y in [.09,.51,.94]:
				var full_uv:=Vector2(x,y)
				var local:=Vector3((2.0*x-1.0)*tangent*float(SIZE.x)/SIZE.y*d,(1.0-2.0*y)*tangent*d,-d)
				var world:=camera.global_transform*local
				var expected:=full_uv*Vector2(SIZE)
				var p_full:=camera.unproject_position(world)
				var p_crop:=crop_cam.unproject_position(world)
				max_px=maxf(max_px,maxf(p_full.distance_to(expected),(p_crop+Vector2(BOX.position)).distance_to(expected)))
				points+=1
	var p0:=camera.get_camera_projection()
	var p1:=crop_cam.get_camera_projection()
	max_z=maxf(absf(p0.z.z-p1.z.z),maxf(absf(p0.z.w-p1.z.w),maxf(absf(p0.w.z-p1.w.z),absf(p0.w.w-p1.w.w))))
	projection_verified=points==63 and is_finite(max_px+max_z) and max_px<=.001 and max_z<=1e-5 and camera.global_transform.is_equal_approx(crop_cam.global_transform)
	projection_max_px=maxf(projection_max_px,max_px)
	projection_max_depth=maxf(projection_max_depth,max_z)
	return {"points":points,"max_pixel_residual":max_px,"max_depth_coefficient_residual":max_z,"verified":projection_verified}

func linear(c: Color) -> Vector3:
	var a := c.srgb_to_linear()
	return Vector3(a.r,a.g,a.b)

func average(im: Image, pt: Vector2i, factor: int) -> Vector3:
	var v := Vector3.ZERO
	for j in range(factor):
		for i in range(factor):
			v += linear(im.get_pixel(pt.x*factor+i,pt.y*factor+j))
	return v/float(factor*factor)

func shot(v: SubViewport, extent: Vector2i) -> Image:
	v.size = extent
	await next_frames(8)
	var im := v.get_texture().get_image()
	check(im.get_size()==extent,"capture extent mismatch")
	return im

# This is explicitly a fixture allowlist, NOT a general engine scene classifier.
# A production dispatcher must establish camera/sample/state/dependency guarantees itself.
func admissible(known_opaque_scene: bool, symmetric_perspective: bool, independent_shading: bool) -> bool:
	return known_opaque_scene and symmetric_perspective and independent_shading and projection_verified and camera.projection==Camera3D.PROJECTION_PERSPECTIVE and crop_cam.projection==Camera3D.PROJECTION_FRUSTUM and camera.global_transform.is_equal_approx(crop_cam.global_transform) and not transparent_object.visible

func composite(base: Image, enhanced: Image, eligible: bool) -> Image:
	var result := base.duplicate() as Image
	if not eligible:
		return result
	for y in range(BOX.size.y):
		for x in range(BOX.size.x):
			var p := Vector2i(x,y)
			var c := average(enhanced,p,2)
			result.set_pixelv(BOX.position+p,Color(c.x,c.y,c.z).linear_to_srgb())
	return result

func cls(c: Vector3, kind: int, threshold: float) -> bool:
	if kind==0:
		return c.x>c.y+threshold and c.x>c.z+threshold
	return c.y>c.x+threshold and c.y>c.z+threshold

func counts(ref: Image,p: Vector2i)->Vector2i:
	var c:=Vector2i.ZERO
	for y in range(4):
		for x in range(4):
			var v:=linear(ref.get_pixel(p.x*4+x,p.y*4+y))
			if cls(v,0,.45): c.x+=1
			if cls(v,1,.40): c.y+=1
	return c

# Compare gradients across the actual compositing seam, including outside baseline pixels.
func seam_pair(b: Image,c: Image,r: Image,p: Vector2i,q: Vector2i)->Vector2:
	var reference:=average(r,p,4)-average(r,q,4)
	var baseline:=linear(b.get_pixelv(p))-linear(b.get_pixelv(q))
	var candidate:=linear(c.get_pixelv(p))-linear(c.get_pixelv(q))
	return Vector2((baseline-reference).length_squared(),(candidate-reference).length_squared())

func run()->void:
	if DisplayServer.get_name()=="headless" or RenderingServer.get_current_rendering_method()!="forward_plus":
		push_error("Visible Forward+ required")
		quit(2)
		return
	Engine.max_fps=30
	setup()
	await next_frames(8)
	var rows:Array[Dictionary]=[]
	var sum_error:=Vector2.ZERO
	var sum_mixed:=Vector2.ZERO
	var sum_seam:=Vector2.ZERO
	var sum_border:=Vector2.ZERO
	var sum_temporal:=Vector2.ZERO
	var old_b:=PackedVector3Array()
	var old_c:=PackedVector3Array()
	var old_r:=PackedVector3Array()
	var eligible:=true
	var n:=BOX.size.x*BOX.size.y
	for k in range(8):
		phase(k)
		full.size=SIZE
		crop.size=BOX.size
		await next_frames(1)
		var projection:=verify_projection()
		check(projection_verified,"perspective analytic registration phase "+str(k))
		if not projection_verified:
			break
		var before:=failures.size()
		var b:=await shot(full,SIZE)
		var alignment:=await shot(crop,BOX.size)
		var hi:=await shot(crop,BOX.size*2)
		var r:=await shot(full,SIZE*4)
		eligible=admissible(true,true,true)
		check(eligible,"heldout opaque eligible")
		if failures.size()!=before:
			break
		var c:=composite(b,hi,eligible)
		var error:=Vector2.ZERO
		var mixed_error:=Vector2.ZERO
		var border_error:=Vector2.ZERO
		var temporal:=Vector2.ZERO
		var alignment_error:=0.0
		var red:=0
		var green:=0
		var red_wrong:=0
		var green_wrong:=0
		var mixed:=0
		var outside_wrong:=0
		var misses:Array=[]
		var new_b:=PackedVector3Array()
		var new_c:=PackedVector3Array()
		var new_r:=PackedVector3Array()
		for y in range(SIZE.y):
			for x in range(SIZE.x):
				var p:=Vector2i(x,y)
				if not BOX.has_point(p) and c.get_pixelv(p)!=b.get_pixelv(p):
					outside_wrong+=1
		for y in range(BOX.size.y):
			for x in range(BOX.size.x):
				var p:=Vector2i(x,y)
				var full_p:=BOX.position+p
				var bp:=linear(b.get_pixelv(full_p))
				var cp:=linear(c.get_pixelv(full_p))
				var rp:=average(r,full_p,4)
				var e:=Vector2((bp-rp).length_squared(),(cp-rp).length_squared())
				error+=e
				alignment_error+=(bp-linear(alignment.get_pixelv(p))).length_squared()
				var classes:=counts(r,full_p)
				if classes.x==16:
					red+=1
					if not cls(cp,0,.30):
						red_wrong+=1
						if misses.size()<12: misses.append({"pixel":[full_p.x,full_p.y],"class":"red"})
				if classes.y==16:
					green+=1
					if not cls(cp,1,.25):
						green_wrong+=1
						if misses.size()<12: misses.append({"pixel":[full_p.x,full_p.y],"class":"green"})
				if (classes.x>0 and classes.x<16) or (classes.y>0 and classes.y<16):
					mixed+=1
					mixed_error+=e
				if x<2 or y<2 or x>=BOX.size.x-2 or y>=BOX.size.y-2:
					border_error+=e
				var idx:=y*BOX.size.x+x
				if k>0:
					temporal+=Vector2(((bp-old_b[idx])-(rp-old_r[idx])).length_squared(),((cp-old_c[idx])-(rp-old_r[idx])).length_squared())
				new_b.append(bp)
				new_c.append(cp)
				new_r.append(rp)
		old_b=new_b
		old_c=new_c
		old_r=new_r
		var seam:=Vector2.ZERO
		var seam_peak:=Vector2.ZERO
		for y in range(BOX.position.y,BOX.end.y):
			for x in [BOX.position.x,BOX.end.x-1]:
				var pair:=seam_pair(b,c,r,Vector2i(x,y),Vector2i(x+(-1 if x==BOX.position.x else 1),y))
				seam+=pair
				seam_peak=Vector2(maxf(seam_peak.x,pair.x),maxf(seam_peak.y,pair.y))
		for x in range(BOX.position.x,BOX.end.x):
			for y in [BOX.position.y,BOX.end.y-1]:
				var pair:=seam_pair(b,c,r,Vector2i(x,y),Vector2i(x,y+(-1 if y==BOX.position.y else 1)))
				seam+=pair
				seam_peak=Vector2(maxf(seam_peak.x,pair.x),maxf(seam_peak.y,pair.y))
		sum_error+=error
		sum_mixed+=mixed_error
		sum_border+=border_error
		sum_seam+=seam
		sum_temporal+=temporal
		check(outside_wrong==0,"heldout outside unchanged phase "+str(k))
		check(red>50 and green>50 and mixed>100,"heldout control populations phase "+str(k))
		check(red_wrong==0 and green_wrong==0,"heldout unanimous interior class phase "+str(k))
		check(sqrt(alignment_error/(3*n))<=.01,"heldout native registration phase "+str(k))
		check(error.y<=error.x,"heldout no ROI regression per phase "+str(k))
		rows.append({"phase":k,"projection":projection,"baseline_rmse":sqrt(error.x/(3*n)),"candidate_rmse":sqrt(error.y/(3*n)),"registration_rmse":sqrt(alignment_error/(3*n)),"mixed_samples":mixed,"mixed_error_ratio":sqrt(mixed_error.y/maxf(mixed_error.x,1e-20)),"border_error_ratio":sqrt(border_error.y/maxf(border_error.x,1e-20)),"seam_gradient_error_ratio":sqrt(seam.y/maxf(seam.x,1e-20)),"seam_peak_error":[sqrt(seam_peak.x),sqrt(seam_peak.y)],"foreground_unanimous":red,"foreground_wrong":red_wrong,"background_unanimous":green,"background_wrong":green_wrong,"outside_wrong":outside_wrong,"wrong_examples":misses})
	check(rows.size()==8,"heldout completed all phases")
	if rows.size()==8:
		check(sum_error.x>1e-7 and sum_error.y<=.85*.85*sum_error.x,"heldout aggregate ROI improvement >=15%")
		check(sum_mixed.x>1e-7 and sum_mixed.y<=sum_mixed.x,"heldout aggregate mixed-edge nonregression")
		check(sum_border.y<=sum_border.x,"heldout aggregate inside border nonregression")
		check(sum_seam.y<=sum_seam.x,"heldout aggregate cross-seam gradient nonregression")
		check(sum_temporal.x>1e-7 and sum_temporal.y<=sum_temporal.x,"heldout aggregate motion residual nonregression")
	transparent_object.visible=true
	check(not admissible(true,true,true),"heldout actual translucent object refusal")
	var alpha_base:=await shot(full,SIZE)
	check(composite(alpha_base,Image.new(),admissible(true,true,true)).get_data()==alpha_base.get_data(),"heldout alpha fallback byte identity")
	transparent_object.visible=false
	camera.projection=Camera3D.PROJECTION_ORTHOGONAL
	check(not admissible(true,true,true),"heldout actual orthographic projection refusal")
	var perspective_base:=await shot(full,SIZE)
	check(composite(perspective_base,Image.new(),admissible(true,true,true)).get_data()==perspective_base.get_data(),"heldout unsupported projection fallback byte identity")
	camera.projection=Camera3D.PROJECTION_PERSPECTIVE
	crop_cam.position.x+=.1
	check(not admissible(true,true,true),"non-coincident camera refusal")
	crop_cam.global_transform=camera.global_transform
	check(admissible(true,true,true),"restore coincident supported fixture")
	check(not admissible(false,true,true),"heldout unknown scene refused")
	check(not admissible(true,true,false),"heldout dependent shading refused")
	print("FOCUS_PERSPECTIVE_CROP_HELDOUT=",JSON.stringify({"status":"PASS" if failures.is_empty() else "FAIL","rows":rows,"projection_max_px":projection_max_px,"projection_max_depth":projection_max_depth,"crop_rmse_ratio":sqrt(sum_error.y/maxf(sum_error.x,1e-20)),"mixed_edge_rmse_ratio":sqrt(sum_mixed.y/maxf(sum_mixed.x,1e-20)),"border_rmse_ratio":sqrt(sum_border.y/maxf(sum_border.x,1e-20)),"seam_gradient_rmse_ratio":sqrt(sum_seam.y/maxf(sum_seam.x,1e-20)),"motion_residual_ratio":sqrt(sum_temporal.y/maxf(sum_temporal.x,1e-20)),"failures":failures}))
	quit(0 if failures.is_empty() else 1)
