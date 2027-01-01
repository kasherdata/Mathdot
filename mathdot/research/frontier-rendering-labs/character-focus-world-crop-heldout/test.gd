extends SceneTree

# Held-out opaque world-crop fixture: different scene/camera path and preregistered spatial gates.
const SIZE := Vector2i(256, 192)
const BOX := Rect2i(72, 44, 128, 96)
const WORLD_HEIGHT := 3.0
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

func cam(v: SubViewport, height: float) -> Camera3D:
	var c := Camera3D.new()
	c.keep_aspect = Camera3D.KEEP_HEIGHT
	c.projection = Camera3D.PROJECTION_ORTHOGONAL
	c.size = height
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
	full = viewport(SIZE,true)
	crop = viewport(BOX.size,false)
	crop.world_3d = full.find_world_3d()
	camera = cam(full,WORLD_HEIGHT)
	crop_cam = cam(crop,WORLD_HEIGHT*float(BOX.size.y)/SIZE.y)
	var env := WorldEnvironment.new()
	env.environment=Environment.new()
	env.environment.background_mode=Environment.BG_COLOR
	env.environment.background_color=Color(.12,.09,.19)
	full.add_child(env)
	# Redesigned held-out scene. Rounded articulated silhouette, crossing foreground
	# lattice, partially hidden background lattice, diagonal geometry and edge activity.
	var shader := Shader.new()
	shader.code="shader_type spatial; render_mode unshaded; void fragment(){float p=0.47+0.37*cos(6.28318530718*(41.0*UV.x-31.0*UV.y)); float q=0.53+0.32*sin(6.28318530718*(17.0*UV.x+47.0*UV.y)); ALBEDO=vec3(p,q,0.65*p+0.35*q);}"
	var proc := ShaderMaterial.new()
	proc.shader=shader
	var green := material(Color(.025,.91,.04))
	var red := material(Color(.96,.025,.03))
	var blue := material(Color(.11,.22,.66))
	box(Vector3(0,0,-1.4),Vector3(3.8,2.8,.12),blue)
	for i in range(4):
		var beam := box(Vector3(-.94+.55*i,0,-.8),Vector3(.28,2.0,.17),green)
		beam.rotation_degrees.z=-17+8*i
	var back_cross := box(Vector3(.1,.12,-.63),Vector3(2.3,.24,.15),green)
	back_cross.rotation_degrees.z=22
	actor=Node3D.new()
	full.add_child(actor)
	var torso:=CapsuleMesh.new()
	torso.radius=.31
	torso.height=1.05
	torso.radial_segments=48
	torso.rings=16
	make_part(torso,actor,Vector3(0,-.09,0),proc)
	var head:=SphereMesh.new()
	head.radius=.23
	head.height=.46
	head.radial_segments=48
	head.rings=16
	make_part(head,actor,Vector3(0,.55,0),proc)
	var leg:=CapsuleMesh.new()
	leg.radius=.115
	leg.height=.73
	leg.radial_segments=24
	leg.rings=8
	for i in range(2):
		var side:float=-1.0 if i==0 else 1.0
		limbs.append(make_part(leg,actor,Vector3(side*.35,-.02,.04),proc))
		limbs.append(make_part(leg,actor,Vector3(side*.15,-.68,0),proc))
	# Red lattice is in front of both target and background; attachments cross each other.
	occluder=box(Vector3(-.16,.03,.75),Vector3(.16,1.95,.16),red)
	front_cross=box(Vector3(.08,-.14,.92),Vector3(2.3,.14,.14),red)
	var front_side:=box(Vector3(.68,.05,.68),Vector3(.11,1.4,.13),red)
	front_side.rotation_degrees.z=14
	var alpha:=material(Color(1,.5,.05,.35))
	alpha.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
	transparent_object=box(Vector3(.1,.1,1.1),Vector3(.5,.65,.09),alpha)
	transparent_object.visible=false

func phase(k: int) -> void:
	var kf:=float(k)
	camera.position=Vector3(.63*cos(.66*kf),.32*sin(.59*kf),4.7+.16*cos(.43*kf))
	camera.look_at(Vector3(.09*sin(.47*kf),.04*cos(.72*kf),0))
	actor.position=Vector3(.13*sin(.71*kf),.045*cos(.51*kf),.04*cos(.4*kf))
	actor.rotation_degrees=Vector3(6*cos(.39*kf),-24+7*kf,9*sin(.78*kf))
	for i in range(limbs.size()):
		limbs[i].rotation_degrees.z=(27.0 if i==0 else -27.0 if i==2 else 9.0 if i==1 else -9.0)+12*sin(.88*kf+i)
	occluder.position.x=-.16+.09*sin(.83*kf)
	occluder.rotation_degrees.z=-19+5*kf
	front_cross.rotation_degrees.z=24-5*kf
	front_cross.position.y=-.14+.08*cos(.91*kf)
	var transform:=camera.global_transform
	var units:=WORLD_HEIGHT/float(SIZE.y)
	var delta:=Vector2(BOX.position)+Vector2(BOX.size)*.5-Vector2(SIZE)*.5
	transform.origin+=transform.basis.x*delta.x*units-transform.basis.y*delta.y*units
	crop_cam.global_transform=transform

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
func admissible(known_opaque_scene: bool, orthographic: bool, independent_shading: bool) -> bool:
	return known_opaque_scene and orthographic and independent_shading and camera.projection==Camera3D.PROJECTION_ORTHOGONAL and not transparent_object.visible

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
		rows.append({"phase":k,"baseline_rmse":sqrt(error.x/(3*n)),"candidate_rmse":sqrt(error.y/(3*n)),"registration_rmse":sqrt(alignment_error/(3*n)),"mixed_samples":mixed,"mixed_error_ratio":sqrt(mixed_error.y/maxf(mixed_error.x,1e-20)),"border_error_ratio":sqrt(border_error.y/maxf(border_error.x,1e-20)),"seam_gradient_error_ratio":sqrt(seam.y/maxf(seam.x,1e-20)),"seam_peak_error":[sqrt(seam_peak.x),sqrt(seam_peak.y)],"foreground_unanimous":red,"foreground_wrong":red_wrong,"background_unanimous":green,"background_wrong":green_wrong,"outside_wrong":outside_wrong,"wrong_examples":misses})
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
	camera.projection=Camera3D.PROJECTION_PERSPECTIVE
	check(not admissible(true,true,true),"heldout actual perspective projection refusal")
	var perspective_base:=await shot(full,SIZE)
	check(composite(perspective_base,Image.new(),admissible(true,true,true)).get_data()==perspective_base.get_data(),"heldout perspective fallback byte identity")
	camera.projection=Camera3D.PROJECTION_ORTHOGONAL
	check(not admissible(false,true,true),"heldout unknown scene refused")
	check(not admissible(true,true,false),"heldout dependent shading refused")
	print("FOCUS_WORLD_CROP_HELDOUT=",JSON.stringify({"status":"PASS" if failures.is_empty() else "FAIL","rows":rows,"crop_rmse_ratio":sqrt(sum_error.y/maxf(sum_error.x,1e-20)),"mixed_edge_rmse_ratio":sqrt(sum_mixed.y/maxf(sum_mixed.x,1e-20)),"border_rmse_ratio":sqrt(sum_border.y/maxf(sum_border.x,1e-20)),"seam_gradient_rmse_ratio":sqrt(sum_seam.y/maxf(sum_seam.x,1e-20)),"motion_residual_ratio":sqrt(sum_temporal.y/maxf(sum_temporal.x,1e-20)),"failures":failures}))
	quit(0 if failures.is_empty() else 1)
