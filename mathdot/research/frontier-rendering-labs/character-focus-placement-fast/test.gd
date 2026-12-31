extends SceneTree

# Fast bounded placement sibling, original visual and ownership gates retained.
const Seal=preload("res://sealed_compositor.gd")
const Tracked=preload("res://tracked_card.gd")
var owner:Seal
var seal_rows:Array[Dictionary]=[]
var full_check_us:Array[float]=[]
var placement_check_us:Array[float]=[]
var placement_geometry_us:Array[float]=[]
var structure_seal_us:Array[float]=[]
var cache_revision:=-1
var cache_builds:=0
var support_cache:Array[Dictionary]=[]
var fast_selector_us:Array[float]=[]
var warm_selector_us:Array[float]=[]
var cold_selector_us:Array[float]=[]
var fast_matrix_us:Array[float]=[]
var old_selector_us:Array[float]=[]
var diagnostic_projection_us:Array[float]=[]
var cache_build_us:Array[float]=[]
var placement_rows:Array[Dictionary]=[]
const SIZE := Vector2i(256, 192)
const BOX := Rect2i(57, 43, 128, 96)
const WORLD_HEIGHT := 3.0
var projection_verified := false
var special:=Rect2i()
var special_valid:=false
var composition:SubViewport
var compositor:ShaderMaterial
var timing_missing:=0
var guard_timings_us:Array[float]=[]
var gpu_composite_rows:Array[Dictionary]=[]
var timing_rows:Array[Dictionary]=[]
var dynamic_witness:Dictionary={}
var selection_reason:=""
const LOCAL_MAX:=Vector2i(256,192)
var manifest:Array[MeshInstance3D]=[]
var resource_snapshots:Dictionary={}
var authored_images:Dictionary={}
var canonical_diagnostics:Array[Dictionary]=[]
var texture_mutation_control:Dictionary={}
var environment_node:WorldEnvironment
var screen_probe:MeshInstance3D
var hair_material:StandardMaterial3D
var hairs:Array[MeshInstance3D]=[]
var guard_reason:=""
var base_actor_parts:Array[MeshInstance3D]=[]
var guard_rows:Array[Dictionary]=[]
var projection_max_px := 0.0
var projection_max_depth := 0.0
var full: SubViewport
var crop: SubViewport
var camera: Camera3D
var crop_cam: Camera3D
var actor: MeshInstance3D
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
	v.use_hdr_2d=false
	composition.add_child(v)
	RenderingServer.viewport_set_measure_render_time(v.get_viewport_rid(),true)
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

# Snapshots are factory-authored only. ImageTexture.image is a computed property
# returning a readback Image, whose object identity is not a content identity.
func bytes_hash(data:PackedByteArray)->String:
	var h:=HashingContext.new()
	if h.start(HashingContext.HASH_SHA256)!=OK:
		return ""
	if h.update(data)!=OK:
		return ""
	return h.finish().hex_encode()

func image_meta(im:Image)->Dictionary:
	if not is_instance_valid(im) or im.is_empty():
		return {"valid":false}
	var data:=im.get_data()
	var alpha_zero:=0
	var alpha_one:=0
	var alpha_other:=0
	if im.get_format()==Image.FORMAT_RGBA8 and not im.has_mipmaps():
		for i in range(3,data.size(),4):
			if data[i]==0: alpha_zero+=1
			elif data[i]==255: alpha_one+=1
			else: alpha_other+=1
	return {"valid":true,"width":im.get_width(),"height":im.get_height(),"format":im.get_format(),"mipmaps":im.has_mipmaps(),"bytes":data.size(),"sha256":bytes_hash(data),"alpha_zero":alpha_zero,"alpha_one":alpha_one,"alpha_other":alpha_other}

func skip_property(r:Resource,key:String)->bool:
	# Exact one computed ImageTexture property is compared by its stronger
	# metadata and byte content check, never by Ref<Image> identity.
	return key in ["resource_path","resource_name","resource_scene_unique_id"] or (r is ImageTexture and key=="image")

func remember(r:Resource)->void:
	if resource_snapshots.has(r.get_instance_id()):
		return
	var properties:Dictionary={}
	for p in r.get_property_list():
		if int(p.usage)&PROPERTY_USAGE_STORAGE:
			var key:String=p.name
			if skip_property(r,key):
				continue
			var value:Variant=r.get(key)
			if value is Array or value is Dictionary:
				value=value.duplicate(true)
			properties[key]=value
	var early:Dictionary={}
	var early_id:=0
	if r is ImageTexture:
		var im:Image=(r as ImageTexture).get_image()
		early=image_meta(im)
		if is_instance_valid(im): early_id=im.get_instance_id()
	resource_snapshots[r.get_instance_id()]={"object":r,"properties":properties,"early_native":early,"early_image_object_id":early_id,"canonical_ready":false,"invalidated":false}
	if r is ImageTexture:
		r.changed.connect(invalidate_texture.bind(r.get_instance_id()))

func invalidate_texture(id:int)->void:
	if resource_snapshots.has(id):
		resource_snapshots[id]["invalidated"]=true

func seal_textures()->bool:
	var all_ok:=true
	var hair_count:=0
	var opaque_count:=0
	for id in resource_snapshots:
		var rec:Dictionary=resource_snapshots[id]
		if not (rec.object is ImageTexture):
			continue
		var tex:=rec.object as ImageTexture
		var a:Image=tex.get_image()
		var b:Image=tex.get_image()
		var am:=image_meta(a)
		var bm:=image_meta(b)
		if not authored_images.has(id) or not am.get("valid",false) or not bm.get("valid",false):
			canonical_diagnostics.append({"id":id,"early_native":rec.early_native,"read0":am,"read1":bm,"accepted":false})
			all_ok=false
			continue
		var expected:Dictionary=authored_images[id]
		var authored:Dictionary=expected.meta
		var bytes:=a.get_data()
		var exact:bool=am==authored and bm==authored and bytes==expected.pixels and b.get_data()==expected.pixels
		var alpha_ok:bool=am.format==Image.FORMAT_RGBA8 and not am.mipmaps and am.width==192 and am.height==192 and am.bytes==192*192*4 and am.alpha_other==0 and am.alpha_one+am.alpha_zero==192*192
		if expected.hair:
			hair_count+=1
			alpha_ok=alpha_ok and am.alpha_zero>0 and am.alpha_one>0
		else:
			opaque_count+=1
			alpha_ok=alpha_ok and am.alpha_zero==0 and am.alpha_one==192*192
		var accepted:bool=exact and alpha_ok
		canonical_diagnostics.append({"hair":expected.hair,"authored":authored,"early_native":rec.early_native,"read0":am,"read1":bm,"early_image_object_id":rec.early_image_object_id,"read0_image_object_id":a.get_instance_id(),"read1_image_object_id":b.get_instance_id(),"read_objects_identical":a==b,"accepted":accepted})
		if accepted:
			rec.canonical_ready=true
			rec.invalidated=false
			rec.pixels=bytes.duplicate()
			rec.meta=am.duplicate(true)
		else:
			all_ok=false
		resource_snapshots[id]=rec
	return all_ok and hair_count==1 and opaque_count==1 and authored_images.size()==2

func unchanged(r:Resource)->bool:
	if not is_instance_valid(r) or not resource_snapshots.has(r.get_instance_id()):
		return false
	var rec:Dictionary=resource_snapshots[r.get_instance_id()]
	if rec.object!=r:
		return false
	var seen:=0
	for p in r.get_property_list():
		if int(p.usage)&PROPERTY_USAGE_STORAGE:
			var key:String=p.name
			if skip_property(r,key):
				continue
			if not rec.properties.has(key) or not is_same(r.get(key),rec.properties[key]):
				if not rec.properties.has(key) or r.get(key)!=rec.properties[key]:
					return false
			seen+=1
	if seen!=rec.properties.size():
		return false
	if r is ImageTexture:
		if not rec.canonical_ready or rec.invalidated:
			return false
		var tex:=r as ImageTexture
		return tex.get_width()==rec.meta.width and tex.get_height()==rec.meta.height and tex.get_format()==rec.meta.format
	return true

func register(mesh:Mesh,pos:Vector3,mat:Material,tracked:bool=false)->MeshInstance3D:
	var instance:MeshInstance3D=Tracked.new() if tracked else MeshInstance3D.new()
	instance.mesh=mesh
	instance.position=pos
	instance.material_override=mat
	instance.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	full.add_child(instance)
	manifest.append(instance)
	remember(mesh)
	remember(mat)
	if mat is StandardMaterial3D and (mat as StandardMaterial3D).albedo_texture is ImageTexture:
		remember((mat as StandardMaterial3D).albedo_texture)
	return instance

func box(pos:Vector3,extent:Vector3,mat:Material)->MeshInstance3D:
	var b:=BoxMesh.new()
	b.size=extent
	return register(b,pos,mat)

func authored_texture(hair:bool)->ImageTexture:
	var image:=Image.create_empty(192,192,false,Image.FORMAT_RGBA8)
	for y in range(192):
		for x in range(192):
			var u:float=(x+.5)/192.0
			var v:float=(y+.5)/192.0
			if hair:
				var wave:=sin(TAU*(9.0*u+.58*sin(5.0*v)+.4*v))
				var threshold:=.06+.35*pow(v,2.0)
				var a:=1.0 if wave>threshold and v<.93-.05*cos(17.0*u) else 0.0
				image.set_pixel(x,y,Color(.94,.03,.93,a))
			else:
				var p:=.50+.44*cos(TAU*(32.0*u+21.0*v))
				var q:=.52+.35*sin(TAU*(21.0*u-35.0*v))
				image.set_pixel(x,y,Color(p,.66*p+.34*q,q,1))
	var tex:=ImageTexture.create_from_image(image)
	authored_images[tex.get_instance_id()]={"meta":image_meta(image),"pixels":image.get_data().duplicate(),"hair":hair}
	return tex

func textured(hair:bool)->StandardMaterial3D:
	var m:=material(Color.WHITE)
	m.albedo_texture=authored_texture(hair)
	m.texture_filter=BaseMaterial3D.TEXTURE_FILTER_NEAREST
	m.texture_repeat=false
	m.cull_mode=BaseMaterial3D.CULL_DISABLED
	if hair:
		m.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
		m.alpha_scissor_threshold=.5
		m.alpha_antialiasing_mode=BaseMaterial3D.ALPHA_ANTIALIASING_OFF
	return m

func setup()->void:
	owner=Seal.new()
	check(owner.create_views(root,true),"explicit owned compositor created")
	composition=owner.composition
	full=owner.full
	crop=owner.crop
	compositor=owner.compositor
	camera=cam(full,WORLD_HEIGHT)
	crop_cam=cam(crop,WORLD_HEIGHT)
	camera.physics_interpolation_mode=Node.PHYSICS_INTERPOLATION_MODE_OFF
	crop_cam.physics_interpolation_mode=Node.PHYSICS_INTERPOLATION_MODE_OFF
	environment_node=WorldEnvironment.new()
	environment_node.environment=Environment.new()
	environment_node.environment.background_mode=Environment.BG_COLOR
	environment_node.environment.background_color=Color(.10,.13,.16)
	full.add_child(environment_node)
	remember(environment_node.environment)
	var green:=material(Color(.025,.91,.04))
	var red:=material(Color(.96,.025,.03))
	var blue:=material(Color(.06,.12,.95))
	var proc:=textured(false)
	box(Vector3(0,0,-2.0),Vector3(5.1,3.9,.14),blue)
	for i in range(4):
		var beam:=box(Vector3(-1.3+.82*i,0,-1.25),Vector3(.32,2.7,.19),green)
		beam.rotation_degrees.z=10-8*i
	var back_cross:=box(Vector3(.1,.05,-.8),Vector3(3.1,.27,.17),green)
	back_cross.rotation_degrees.z=-22
	var torso:=CapsuleMesh.new()
	torso.radius=.31
	torso.height=1.08
	torso.radial_segments=48
	torso.rings=20
	actor=register(torso,Vector3(0,-.28,0),proc)
	var head:=SphereMesh.new()
	head.radius=.33
	head.height=.66
	head.radial_segments=40
	head.rings=20
	base_actor_parts.append(register(head,Vector3(0,.48,.03),blue))
	hair_material=textured(true)
	# Three overlapping binary-cutout cards. Native alpha test preserves underlying geometry.
	for i in range(3):
		var quad:=QuadMesh.new()
		quad.size=Vector2(.36,.46)
		var hair:=register(quad,Vector3(-.15+.15*i,.53,.38+.06*i),hair_material,true)
		hair.physics_interpolation_mode=Node.PHYSICS_INTERPOLATION_MODE_OFF
		hair.rotation_degrees.y=-21+21*i
		hairs.append(hair)
	occluder=box(Vector3(-.31,.0,1.12),Vector3(.14,2.0,.12),red)
	front_cross=box(Vector3(.06,-.22,.78),Vector3(2.7,.13,.13),red)
	var alpha:=material(Color(1,.55,.05,.38))
	alpha.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
	transparent_object=box(Vector3(.12,.18,1.45),Vector3(.6,.7,.1),alpha)
	transparent_object.visible=false
	var screen_shader:=Shader.new()
	screen_shader.code="shader_type spatial; render_mode unshaded; uniform sampler2D captured : hint_screen_texture, filter_nearest; void fragment(){ALBEDO=vec3(1.0)-texture(captured,SCREEN_UV).rgb;}"
	var screen_mat:=ShaderMaterial.new()
	screen_mat.shader=screen_shader
	var quad:=QuadMesh.new()
	quad.size=Vector2(.62,.72)
	screen_probe=register(quad,Vector3(.14,.16,1.52),screen_mat)
	screen_probe.visible=false
	owner.watch_structure(full)
	owner.watch_structure(crop)
	for node in manifest:
		owner.watch_visibility(node)
	for card in hairs:
		(card as Tracked).placement_changed.connect(owner.begin_placement.bind("tracked card local transform"))
	for id in resource_snapshots:
		owner.watch_resource(resource_snapshots[id].object)

func gpu_mode(enabled:bool)->void:
	if enabled:
		check(owner.fast_apply(true),"owner has matching structure and placement seals")
	else:
		owner.bypass()

func placement_ok()->bool:
	return special_valid and specialist_fits(special) and projection_verified and camera.projection==Camera3D.PROJECTION_PERSPECTIVE and crop_cam.projection==Camera3D.PROJECTION_FRUSTUM and camera.global_transform.is_equal_approx(crop_cam.global_transform)

func seal_current()->bool:
	if owner.structure_dirty():
		var structure_start:=Time.get_ticks_usec()
		var accepted:bool=owner.seal_structure(admissible.bind(true,true,true))
		structure_seal_us.append(float(Time.get_ticks_usec()-structure_start))
		if not accepted:
			return false
	var t:=Time.get_ticks_usec()
	var ok:bool=owner.seal_placement(special,placement_ok)
	placement_check_us.append(float(Time.get_ticks_usec()-t))
	return ok

func unstable_validator()->bool:
	owner.begin_structure("deliberate revision change during validator")
	return true

func phase(k:int)->void:
	owner.begin_placement("owned camera and object motion")
	var kf:=float(k)
	camera.position=Vector3(.39*cos(.76*kf),.19*sin(.56*kf),4.9+.18*sin(.47*kf))
	camera.look_at(Vector3(.02*sin(.51*kf),.19+.04*cos(.63*kf),0))
	camera.rotate_object_local(Vector3(0,0,1),.07*sin(.78*kf))
	camera.set_perspective(36.0+2.0*sin(.58*kf),.17+.02*cos(.43*kf),25.0+.7*kf)
	actor.position.x=.09*cos(.73*kf)
	actor.rotation_degrees=Vector3(12*sin(.4*kf),-19+5*kf,6*cos(.7*kf))
	base_actor_parts[0].position.x=actor.position.x
	for i in range(hairs.size()):
		hairs[i].position.x=actor.position.x-.15+.15*i+.018*sin(.79*kf+i)
		hairs[i].rotation_degrees.y=-21+21*i+6*sin(.83*kf+i)
		hairs[i].rotation_degrees.z=6*cos(.72*kf+i)
	occluder.position.x=-.28+.08*sin(.85*kf)
	occluder.rotation_degrees.z=-20+5*kf
	front_cross.rotation_degrees.z=19-4*kf
	projection_verified=false
	special_valid=false

func specialist_fits(r:Rect2i)->bool:
	return r.size.x>0 and r.size.y>0 and BOX.encloses(r) and r.size.x*4<=LOCAL_MAX.x and r.size.y*4<=LOCAL_MAX.y and r.size.x*r.size.y*16<=LOCAL_MAX.x*LOCAL_MAX.y

# Conservative support of exact native mesh vertices. Positive camera depth for
# every vertex implies extrema of homogeneous divide over each triangle occur at vertices.
# 2-pixel outward pad is fixed before testing, not driven by reference images.
func old_reference_rect()->Rect2i:
	var lo:=Vector2(INF,INF)
	var hi:=Vector2(-INF,-INF)
	var total:=0
	for card in hairs:
		if not is_instance_valid(card) or not card.is_visible_in_tree() or not (card.mesh is QuadMesh) or not unchanged(card.mesh):
			selection_reason="unsupported card geometry"
			return Rect2i()
		var arr:Array=card.mesh.surface_get_arrays(0)
		var vertices:PackedVector3Array=arr[Mesh.ARRAY_VERTEX]
		if vertices.size()<4:
			selection_reason="invalid card vertices"
			return Rect2i()
		for v in vertices:
			var w:=card.global_transform*v
			var local:=camera.global_transform.affine_inverse()*w
			var depth:float=-local.z
			if not is_finite(depth) or depth<=camera.near or depth>=camera.far:
				selection_reason="card intersects unsupported depth"
				return Rect2i()
			var p:=camera.unproject_position(w)
			if not is_finite(p.x+p.y):
				selection_reason="nonfinite projection"
				return Rect2i()
			lo=Vector2(minf(lo.x,p.x),minf(lo.y,p.y))
			hi=Vector2(maxf(hi.x,p.x),maxf(hi.y,p.y))
			total+=1
	if total<12:
		selection_reason="insufficient vertices"
		return Rect2i()
	var low:=Vector2i(floori(lo.x)-2,floori(lo.y)-2)
	var high:=Vector2i(ceili(hi.x)+2,ceili(hi.y)+2)
	return Rect2i(low,high-low)

func rigid(b:Basis)->bool:
	var x:=b.x
	var y:=b.y
	var z:=b.z
	return x.is_finite() and y.is_finite() and z.is_finite() and absf(x.length_squared()-1.0)<=.00001 and absf(y.length_squared()-1.0)<=.00001 and absf(z.length_squared()-1.0)<=.00001 and absf(x.dot(y))<=.00001 and absf(x.dot(z))<=.00001 and absf(y.dot(z))<=.00001 and absf(b.determinant()-1.0)<=.00002

func bounded(p:Vector3,limit:float)->bool:
	return p.is_finite() and maxf(absf(p.x),maxf(absf(p.y),absf(p.z)))<=limit

# Cache actual local native vertex array on structural revision change only.
# The owning structural seal still validates the entire registered manifest before enable.
func prepare_support()->bool:
	if cache_revision==owner.structure_revision:
		return support_cache.size()==hairs.size()
	var t:=Time.get_ticks_usec()
	var built:Array[Dictionary]=[]
	for card in hairs:
		if not is_instance_valid(card) or card.get_script()!=Tracked or not (card.mesh is QuadMesh) or not unchanged(card.mesh):
			return false
		var arr:Array=card.mesh.surface_get_arrays(0)
		var vertices:PackedVector3Array=arr[Mesh.ARRAY_VERTEX]
		if vertices.size()<4 or vertices.size()>8:
			return false
		for v in vertices:
			if not bounded(v,2.0) or absf(v.z)>.000001:
				return false
		built.append({"card":card,"mesh":card.mesh,"vertices":vertices.duplicate()})
	support_cache=built
	cache_revision=owner.structure_revision
	cache_builds+=1
	cache_build_us.append(float(Time.get_ticks_usec()-t))
	return support_cache.size()==3

func select_special()->bool:
	special_valid=false
	projection_verified=false
	selection_reason=""
	var t:=Time.get_ticks_usec()
	if not is_finite(camera.fov+camera.near+camera.far) or camera.physics_interpolation_mode!=Node.PHYSICS_INTERPOLATION_MODE_OFF or camera.projection!=Camera3D.PROJECTION_PERSPECTIVE or camera.keep_aspect!=Camera3D.KEEP_HEIGHT or camera.h_offset!=0.0 or camera.v_offset!=0.0 or camera.fov<20.0 or camera.fov>80.0 or camera.near<.1 or camera.near>.5 or camera.far<10.0 or camera.far>40.0:
		selection_reason="unsupported camera constraints"
		return false
	var warm:bool=cache_revision==owner.structure_revision
	if not prepare_support():
		selection_reason="unsupported immutable cached card geometry"
		return false
	var ct:=camera.get_camera_transform()
	if not rigid(camera.global_transform.basis) or not rigid(ct.basis) or not bounded(ct.origin,16.0):
		selection_reason="nonrigid or unbounded camera"
		return false
	var cx:=ct.basis.x
	var cy:=ct.basis.y
	var cz:=ct.basis.z
	var focal:=float(SIZE.y)*.5/tan(deg_to_rad(camera.fov)*.5)
	var min_x:=INF
	var min_y:=INF
	var max_x:=-INF
	var max_y:=-INF
	for item in support_cache:
		var card:MeshInstance3D=item.card
		if not is_instance_valid(card) or not card.is_visible_in_tree() or card.physics_interpolation_mode!=Node.PHYSICS_INTERPOLATION_MODE_OFF or card.mesh!=item.mesh or card.get_parent()!=full:
			selection_reason="unsupported cached card identity"
			return false
		var tr:=card.global_transform
		if not rigid(tr.basis) or not bounded(tr.origin,16.0):
			selection_reason="nonrigid or unbounded card"
			return false
		var ax:=tr.basis.x
		var ay:=tr.basis.y
		var az:=tr.basis.z
		var origin:=tr.origin
		var vertices:PackedVector3Array=item.vertices
		for v in vertices:
			# Scalar GDScript double arithmetic, no repeated float Transform3D inverse
			# or Camera3D.unproject_position allocation/dispatch per vertex.
			var dx:float=float(origin.x)-ct.origin.x+float(ax.x)*v.x+float(ay.x)*v.y+float(az.x)*v.z
			var dy:float=float(origin.y)-ct.origin.y+float(ax.y)*v.x+float(ay.y)*v.y+float(az.y)*v.z
			var dz:float=float(origin.z)-ct.origin.z+float(ax.z)*v.x+float(ay.z)*v.y+float(az.z)*v.z
			var x:float=float(cx.x)*dx+float(cx.y)*dy+float(cx.z)*dz
			var y:float=float(cy.x)*dx+float(cy.y)*dy+float(cy.z)*dz
			var depth:float=-(float(cz.x)*dx+float(cz.y)*dy+float(cz.z)*dz)
			# Strict separation from clip planes, and shallow-depth amplification refused.
			if not is_finite(x+y+depth) or depth<=camera.near+.01 or depth>=camera.far-.01 or depth<1.0:
				selection_reason="card intersects unsupported depth"
				return false
			var px:float=float(SIZE.x)*.5+focal*x/depth
			var py:float=float(SIZE.y)*.5-focal*y/depth
			min_x=minf(min_x,px)
			min_y=minf(min_y,py)
			max_x=maxf(max_x,px)
			max_y=maxf(max_y,py)
	# Prior fixed 2 px geometric pad plus conservative 0.002px outward arithmetic cushion.
	# The independent original native-corner path still must be contained each heldout phase.
	var low:=Vector2i(floori(min_x-.002)-2,floori(min_y-.002)-2)
	var high:=Vector2i(ceili(max_x+.002)+2,ceili(max_y+.002)+2)
	special=Rect2i(low,high-low)
	if not specialist_fits(special):
		selection_reason="projected union exceeds ROI or fixed native pixel budget"
		return false
	var near_height:=2.0*camera.near*tan(deg_to_rad(camera.fov)*.5)
	var units:=near_height/float(SIZE.y)
	var delta:=Vector2(special.position)+Vector2(special.size)*.5-Vector2(SIZE)*.5
	crop_cam.global_transform=camera.global_transform
	crop_cam.set_frustum(near_height*float(special.size.y)/SIZE.y,Vector2(delta.x,-delta.y)*units,camera.near,camera.far)
	crop.size=special.size
	special_valid=true
	selection_reason="bounded support"
	var elapsed:=float(Time.get_ticks_usec()-t)
	fast_selector_us.append(elapsed)
	if warm:
		warm_selector_us.append(elapsed)
	else:
		cold_selector_us.append(elapsed)
	return true

func close4(a:Vector4,b:Vector4)->bool:
	return a.is_finite() and b.is_finite() and absf(a.x-b.x)<=.00001*maxf(1.0,absf(b.x)) and absf(a.y-b.y)<=.00001*maxf(1.0,absf(b.y)) and absf(a.z-b.z)<=.00001*maxf(1.0,absf(b.z)) and absf(a.w-b.w)<=.00001*maxf(1.0,absf(b.w))

# Verify actual CPU projection matrices against exact homogeneous viewport subrectangle
# relation. Independent 63-point witness is outside the timed production-like path.
func verify_projection_fast()->bool:
	var t:=Time.get_ticks_usec()
	projection_verified=false
	if not special_valid or camera.projection!=Camera3D.PROJECTION_PERSPECTIVE or crop_cam.projection!=Camera3D.PROJECTION_FRUSTUM or camera.physics_interpolation_mode!=Node.PHYSICS_INTERPOLATION_MODE_OFF or crop_cam.physics_interpolation_mode!=Node.PHYSICS_INTERPOLATION_MODE_OFF or not camera.global_transform.is_equal_approx(crop_cam.global_transform) or camera.keep_aspect!=Camera3D.KEEP_HEIGHT or crop_cam.keep_aspect!=Camera3D.KEEP_HEIGHT or camera.h_offset!=0.0 or camera.v_offset!=0.0 or crop_cam.h_offset!=0.0 or crop_cam.v_offset!=0.0 or camera.near!=crop_cam.near or camera.far!=crop_cam.far or full.size!=SIZE or crop.size!=special.size:
		return false
	var p0:=camera.get_camera_projection()
	var p1:=crop_cam.get_camera_projection()
	var delta:=Vector2(special.position)+Vector2(special.size)*.5-Vector2(SIZE)*.5
	var sx:float=float(SIZE.x)/special.size.x
	var sy:float=float(SIZE.y)/special.size.y
	var tangent:=tan(deg_to_rad(camera.fov)*.5)
	var ex:=Vector4(float(SIZE.y)/(SIZE.x*tangent),0,0,0)
	var ey:=Vector4(0,1.0/tangent,0,0)
	var ez:=Vector4(0,0,-(camera.far+camera.near)/(camera.far-camera.near),-1)
	var ew:=Vector4(0,0,-2.0*camera.far*camera.near/(camera.far-camera.near),0)
	projection_verified=close4(p0.x,ex) and close4(p0.y,ey) and close4(p0.z,ez) and close4(p0.w,ew) and close4(p1.x,Vector4(ex.x*sx,0,0,0)) and close4(p1.y,Vector4(0,ey.y*sy,0,0)) and close4(p1.z,Vector4(2.0*delta.x/special.size.x,-2.0*delta.y/special.size.y,ez.z,-1)) and close4(p1.w,ew)
	fast_matrix_us.append(float(Time.get_ticks_usec()-t))
	return projection_verified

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
				max_px=maxf(max_px,maxf(p_full.distance_to(expected),(p_crop+Vector2(special.position)).distance_to(expected)))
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
func refuse(reason:String)->bool:
	guard_reason=reason
	return false

func admissible(known_opaque_scene:bool,symmetric_perspective:bool,independent_shading:bool)->bool:
	guard_reason=""
	if not known_opaque_scene or not symmetric_perspective or not independent_shading:
		return refuse("unsupported caller contract")
	if not special_valid or not specialist_fits(special):
		return refuse("specialist bounds")
	if not projection_verified or camera.projection!=Camera3D.PROJECTION_PERSPECTIVE or crop_cam.projection!=Camera3D.PROJECTION_FRUSTUM or not camera.global_transform.is_equal_approx(crop_cam.global_transform):
		return refuse("projection")
	if not unchanged(environment_node.environment) or crop.find_world_3d()!=full.find_world_3d():
		return refuse("world/environment")
	# Direct children of this explicitly owned fixture only; never recurse an arbitrary game.
	if full.get_child_count()!=manifest.size()+2:
		return refuse("unregistered fixture child")
	for child in full.get_children():
		if child!=camera and child!=environment_node and not manifest.has(child):
			return refuse("unknown fixture child")
	for node in manifest:
		if not is_instance_valid(node) or node.get_parent()!=full or node.get_child_count()!=0:
			return refuse("manifest topology")
		if not node.is_visible_in_tree():
			continue
		if (node.get_script()!=null and (node.get_script()!=Tracked or not hairs.has(node))) or node.material_overlay!=null or node.transparency!=0.0 or node.layers!=1 or node.cast_shadow!=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF or node.visibility_range_begin!=0.0 or node.visibility_range_end!=0.0:
			return refuse("instance state")
		if node.mesh==null or node.mesh.get_surface_count()!=1 or node.mesh.surface_get_material(0)!=null or node.get_surface_override_material(0)!=null or not unchanged(node.mesh):
			return refuse("mesh/surface mutation")
		var m:=node.material_override
		if not (m is StandardMaterial3D) or m.get_class()!="StandardMaterial3D" or m.get_script()!=null:
			return refuse("unclassified material, including ShaderMaterial")
		var typed:=m as StandardMaterial3D
		if typed.transparency!=BaseMaterial3D.TRANSPARENCY_DISABLED and typed.transparency!=BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR:
			return refuse("unsupported transparency mode")
		if typed.shading_mode!=BaseMaterial3D.SHADING_MODE_UNSHADED or typed.next_pass!=null or typed.refraction_enabled or typed.alpha_antialiasing_mode!=BaseMaterial3D.ALPHA_ANTIALIASING_OFF:
			return refuse("dependent shading/material")
		if typed.transparency==BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR and (typed!=hair_material or typed.alpha_scissor_threshold!=.5 or typed.albedo_texture==null):
			return refuse("unregistered cutout recipe")
		if not unchanged(typed):
			return refuse("material mutation")
		if typed.albedo_texture!=null and (not (typed.albedo_texture is ImageTexture) or not unchanged(typed.albedo_texture)):
			return refuse("image mutation")
	return true

func composite(base: Image, enhanced: Image, eligible: bool) -> Image:
	var result := base.duplicate() as Image
	if not eligible:
		return result
	for y in range(special.size.y):
		for x in range(special.size.x):
			var p := Vector2i(x,y)
			var c := average(enhanced,p,4)
			result.set_pixelv(special.position+p,Color(c.x,c.y,c.z).linear_to_srgb())
	return result

func cls(c: Vector3, kind: int, threshold: float) -> bool:
	if kind==0:
		return c.x>c.y+threshold and c.x>c.z+threshold
	if kind==1:
		return c.y>c.x+threshold and c.y>c.z+threshold
	return c.x>c.y+threshold and c.z>c.y+threshold

func counts(ref: Image,p: Vector2i)->Vector3i:
	var c:=Vector3i.ZERO
	for y in range(4):
		for x in range(4):
			var v:=linear(ref.get_pixel(p.x*4+x,p.y*4+y))
			if cls(v,0,.45): c.x+=1
			if cls(v,1,.40): c.y+=1
			if cls(v,2,.40): c.z+=1
	return c

# Compare gradients across the actual compositing seam, including outside baseline pixels.
func seam_pair(b: Image,c: Image,r: Image,p: Vector2i,q: Vector2i)->Vector2:
	var reference:=average(r,p,4)-average(r,q,4)
	var baseline:=linear(b.get_pixelv(p))-linear(b.get_pixelv(q))
	var candidate:=linear(c.get_pixelv(p))-linear(c.get_pixelv(q))
	return Vector2((baseline-reference).length_squared(),(candidate-reference).length_squared())

func compare_gpu(base:Image,actual:Image,oracle:Image)->Dictionary:
	var outside:=0
	var worst:=0.0
	var e:=0.0
	check(actual.get_size()==SIZE,"GPU composition extent")
	for y in range(SIZE.y):
		for x in range(SIZE.x):
			var p:=Vector2i(x,y)
			var got:=actual.get_pixelv(p)
			if not special.has_point(p):
				if got!=base.get_pixelv(p):outside+=1
			else:
				var expected:=oracle.get_pixelv(p)
				worst=maxf(worst,maxf(absf(got.r-expected.r),maxf(absf(got.g-expected.g),absf(got.b-expected.b))))
				e+=(linear(got)-linear(expected)).length_squared()
	return {"outside_wrong":outside,"max_rgb_code_error":worst,"interior_linear_rmse":sqrt(e/(3*special.size.x*special.size.y))}

func stats(v:Array[float])->Dictionary:
	if v.is_empty():return {"count":0}
	v.sort()
	return {"count":v.size(),"median":v[int(v.size()/2.0)],"p95":v[mini(v.size()-1,int(v.size()*.95))],"maximum":v[-1]}

func measure_mode(enabled:bool)->Dictionary:
	crop.render_target_update_mode=SubViewport.UPDATE_ALWAYS if enabled else SubViewport.UPDATE_DISABLED
	gpu_mode(enabled)
	await next_frames(24)
	var full_gpu:Array[float]=[]
	var crop_gpu:Array[float]=[]
	var comp_gpu:Array[float]=[]
	var sum_gpu:Array[float]=[]
	var full_cpu:Array[float]=[]
	var crop_cpu:Array[float]=[]
	var comp_cpu:Array[float]=[]
	for i in range(24):
		var t:=Time.get_ticks_usec()
		var ok:bool=owner.fast_apply(enabled)
		guard_timings_us.append(float(Time.get_ticks_usec()-t))
		if not ok:
			gpu_mode(false)
			crop.render_target_update_mode=SubViewport.UPDATE_DISABLED
			check(false,"timed typed guard unexpectedly refused")
			break
		await next_frames(1)
		var a:=RenderingServer.viewport_get_measured_render_time_gpu(full.get_viewport_rid())
		var b:=RenderingServer.viewport_get_measured_render_time_gpu(crop.get_viewport_rid()) if enabled else 0.0
		var c:=RenderingServer.viewport_get_measured_render_time_gpu(composition.get_viewport_rid())
		var ac:=RenderingServer.viewport_get_measured_render_time_cpu(full.get_viewport_rid())
		var bc:=RenderingServer.viewport_get_measured_render_time_cpu(crop.get_viewport_rid()) if enabled else 0.0
		var cc:=RenderingServer.viewport_get_measured_render_time_cpu(composition.get_viewport_rid())
		if is_finite(a+b+c+ac+bc+cc) and a>0 and c>0 and ac>0 and cc>0 and (not enabled or (b>0 and bc>0)):
			full_gpu.append(a)
			comp_gpu.append(c)
			sum_gpu.append(a+b+c)
			full_cpu.append(ac)
			comp_cpu.append(cc)
			if enabled:
				crop_gpu.append(b)
				crop_cpu.append(bc)
		else:
			timing_missing+=1
	return {"enabled":enabled,"full_gpu_ms":stats(full_gpu),"crop_gpu_ms":stats(crop_gpu),"composite_gpu_ms":stats(comp_gpu),"gpu_sum_proxy_ms":stats(sum_gpu),"full_cpu_ms":stats(full_cpu),"crop_cpu_ms":stats(crop_cpu),"composite_cpu_ms":stats(comp_cpu)}

func run()->void:
	if DisplayServer.get_name()=="headless" or RenderingServer.get_current_rendering_method()!="forward_plus":
		push_error("Visible Forward+ required")
		quit(2)
		return
	Engine.max_fps=30
	setup()
	await next_frames(8)
	var sealed:=seal_textures()
	print("ALPHA_TEXTURE_CANONICAL=",JSON.stringify({"accepted":sealed,"images":canonical_diagnostics}))
	check(sealed,"canonical native metadata and bytes must exactly match two independent authored images")
	if not sealed:
		crop.render_target_update_mode=SubViewport.UPDATE_DISABLED
		print("FOCUS_PLACEMENT_FAST=",JSON.stringify({"status":"FAIL","rows":[],"failures":failures,"canonical_images":canonical_diagnostics}))
		quit(1)
		return
	var rows:Array[Dictionary]=[]
	var sum_error:=Vector2.ZERO
	var sum_mixed:=Vector2.ZERO
	var sum_hair_mixed:=Vector2.ZERO
	var alpha_control:Dictionary={}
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
		await next_frames(1)
		var placement_t:=Time.get_ticks_usec()
		var expected_cache_miss:bool=cache_revision!=owner.structure_revision
		var builds_before:=cache_builds
		var selected:=select_special()
		check(not selected or (cache_revision==owner.structure_revision and cache_builds==builds_before+(1 if expected_cache_miss else 0)),"one cache build only per structural revision")
		var selection_us:=Time.get_ticks_usec()-placement_t
		check(selected,"specialist geometry phase "+str(k)+": "+selection_reason)
		if not selected:
			crop.render_target_update_mode=SubViewport.UPDATE_DISABLED
			break
		await next_frames(1)
		placement_t=Time.get_ticks_usec()
		var fast_verified:=verify_projection_fast()
		placement_geometry_us.append(float(selection_us+Time.get_ticks_usec()-placement_t))
		var old_start:=Time.get_ticks_usec()
		var old_rect:=old_reference_rect()
		old_selector_us.append(float(Time.get_ticks_usec()-old_start))
		var diag_start:=Time.get_ticks_usec()
		var projection:=verify_projection()
		diagnostic_projection_us.append(float(Time.get_ticks_usec()-diag_start))
		projection_verified=fast_verified and projection_verified
		check(old_rect.size.x>0 and special.encloses(old_rect),"fast support contains old native corner reference")
		placement_rows.append({"phase":k,"fast_rect":[special.position.x,special.position.y,special.size.x,special.size.y],"reference_rect":[old_rect.position.x,old_rect.position.y,old_rect.size.x,old_rect.size.y],"extra_pixels":special.size.x*special.size.y-old_rect.size.x*old_rect.size.y,"fast_verified":fast_verified,"cache_builds":cache_builds})
		check(projection_verified,"perspective analytic registration phase "+str(k))
		if not projection_verified:
			break
		var before:=failures.size()
		eligible=seal_current()
		check(eligible,"revision seal before candidate: "+guard_reason)
		seal_rows.append(owner.summary())
		if not eligible:
			crop.render_target_update_mode=SubViewport.UPDATE_DISABLED
			break
		crop.render_target_update_mode=SubViewport.UPDATE_ALWAYS
		var b:=await shot(full,SIZE)
		var alignment:=await shot(crop,special.size)
		var hi:=await shot(crop,special.size*4)
		gpu_mode(true)
		await next_frames(2)
		var c:=composition.get_texture().get_image()
		var cpu_oracle:=composite(b,hi,true)
		var comparison:=compare_gpu(b,c,cpu_oracle)
		comparison["phase"]=k
		gpu_composite_rows.append(comparison)
		check(comparison.outside_wrong==0 and comparison.max_rgb_code_error<=2.0/255.0+.000001,"GPU composite agrees CPU acceptance oracle and exterior exact")
		gpu_mode(false)
		crop.render_target_update_mode=SubViewport.UPDATE_DISABLED
		var r:=await shot(full,SIZE*4)
		eligible=admissible(true,true,true)
		check(eligible,"typed eligibility after capture: "+guard_reason)
		if failures.size()!=before:
			break
		if k==0:
			# Mutate actual registered ImageTexture with one alpha-byte change, not a material swap.
			crop.render_target_update_mode=SubViewport.UPDATE_DISABLED
			var tex:=hair_material.albedo_texture as ImageTexture
			var rec:Dictionary=resource_snapshots[tex.get_instance_id()]
			var altered:PackedByteArray=rec.pixels.duplicate()
			altered[3]=255-altered[3]
			tex.update(Image.create_from_data(192,192,false,Image.FORMAT_RGBA8,altered))
			await next_frames(2)
			var altered_native:Image=tex.get_image()
			var altered_meta:=image_meta(altered_native)
			check(owner.structure_dirty() and not owner.fast_apply(true),"actual texture signal invalidates owner")
			var rejected_image:=not admissible(true,true,true)
			var reason_image:=guard_reason
			check(is_instance_valid(altered_native) and altered_native.get_data()==altered and altered_meta.get("sha256","")!=rec.meta.sha256 and rejected_image and reason_image=="image mutation","canonical guard detects actual single-alpha-byte update")
			tex.update(Image.create_from_data(192,192,false,Image.FORMAT_RGBA8,rec.pixels.duplicate()))
			await next_frames(2)
			var restored_meta:=image_meta(tex.get_image())
			var restored:bool=seal_textures() and admissible(true,true,true)
			check(restored_meta==rec.meta and restored,"canonical texture restoration recognized")
			texture_mutation_control={"before":rec.meta,"mutated":altered_meta,"restored":restored_meta,"refused":rejected_image,"reason":reason_image,"accepted_restoration":restored}
			crop.render_target_update_mode=SubViewport.UPDATE_DISABLED
			owner.begin_structure("owned native alpha control mode change")
			hair_material.transparency=BaseMaterial3D.TRANSPARENCY_DISABLED
			check(not admissible(true,true,true) and guard_reason=="material mutation","cutout mode mutation refused")
			var solid:=await shot(full,SIZE*4)
			owner.begin_structure("restore native alpha control mode")
			hair_material.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
			check(admissible(true,true,true),"cutout restore recognized")
			var holes:=0
			var locks:=0
			var foreground_static:=0
			for yy in range(BOX.position.y*4,BOX.end.y*4,3):
				for xx in range(BOX.position.x*4,BOX.end.x*4,3):
					var v:=linear(r.get_pixel(xx,yy))
					var v_solid:=linear(solid.get_pixel(xx,yy))
					if cls(v_solid,2,.4) and not cls(v,2,.4): holes+=1
					if cls(v_solid,2,.4) and cls(v,2,.4): locks+=1
					if cls(v,0,.45) and v.distance_to(v_solid)<.01: foreground_static+=1
			alpha_control={"holes_vs_solid":holes,"cutout_locks":locks,"unchanged_red_foreground":foreground_static}
			check(holes>100 and locks>100 and foreground_static>100,"native binary alpha opens holes with visible locks and foreground depth")
		var error:=Vector2.ZERO
		var mixed_error:=Vector2.ZERO
		var border_error:=Vector2.ZERO
		var temporal:=Vector2.ZERO
		var alignment_error:=0.0
		var red:=0
		var green:=0
		var red_wrong:=0
		var green_wrong:=0
		var hair_count:=0
		var hair_wrong:=0
		var hair_mixed:=0
		var outside_hair:=0
		var hair_mixed_error:=Vector2.ZERO
		var mixed:=0
		var outside_wrong:=0
		var misses:Array=[]
		var new_b:=PackedVector3Array()
		var new_c:=PackedVector3Array()
		var new_r:=PackedVector3Array()
		for y in range(SIZE.y):
			for x in range(SIZE.x):
				var p:=Vector2i(x,y)
				if not special.has_point(p) and c.get_pixelv(p)!=b.get_pixelv(p):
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
				if special.has_point(full_p):
					alignment_error+=(bp-linear(alignment.get_pixelv(full_p-special.position))).length_squared()
				var classes:=counts(r,full_p)
				if classes.z>0 and not special.has_point(full_p): outside_hair+=1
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
				if classes.z==16:
					hair_count+=1
					if not cls(cp,2,.25): hair_wrong+=1
				if classes.z>0 and classes.z<16:
					hair_mixed+=1
					hair_mixed_error+=e
				if (classes.x>0 and classes.x<16) or (classes.y>0 and classes.y<16) or (classes.z>0 and classes.z<16):
					mixed+=1
					mixed_error+=e
				if special.has_point(full_p) and (full_p.x<special.position.x+2 or full_p.y<special.position.y+2 or full_p.x>=special.end.x-2 or full_p.y>=special.end.y-2):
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
		for y in range(special.position.y,special.end.y):
			for x in [special.position.x,special.end.x-1]:
				var pair:=seam_pair(b,c,r,Vector2i(x,y),Vector2i(x+(-1 if x==special.position.x else 1),y))
				seam+=pair
				seam_peak=Vector2(maxf(seam_peak.x,pair.x),maxf(seam_peak.y,pair.y))
		for x in range(special.position.x,special.end.x):
			for y in [special.position.y,special.end.y-1]:
				var pair:=seam_pair(b,c,r,Vector2i(x,y),Vector2i(x,y+(-1 if y==special.position.y else 1)))
				seam+=pair
				seam_peak=Vector2(maxf(seam_peak.x,pair.x),maxf(seam_peak.y,pair.y))
		sum_error+=error
		sum_mixed+=mixed_error
		sum_hair_mixed+=hair_mixed_error
		sum_border+=border_error
		sum_seam+=seam
		sum_temporal+=temporal
		check(outside_wrong==0,"heldout outside unchanged phase "+str(k))
		check(red>50 and green>50 and mixed>100,"heldout control populations phase "+str(k))
		check(red_wrong==0 and green_wrong==0 and hair_wrong==0,"heldout unanimous interior class phase "+str(k))
		check(hair_count>30 and hair_mixed>60,"heldout hair control population phase "+str(k))
		check(outside_hair==0,"all reference hair-class coverage in ROI contained by specialist phase "+str(k))
		check(sqrt(alignment_error/(3*special.size.x*special.size.y))<=.01,"heldout native registration phase "+str(k))
		check(error.y<=error.x,"heldout no ROI regression per phase "+str(k))
		rows.append({"phase":k,"projection":projection,"baseline_rmse":sqrt(error.x/(3*n)),"candidate_rmse":sqrt(error.y/(3*n)),"registration_rmse":sqrt(alignment_error/(3*special.size.x*special.size.y)),"specialist_rect":[special.position.x,special.position.y,special.size.x,special.size.y],"specialist_native_pixels":special.size.x*special.size.y*16,"outside_specialist_hair_pixels":outside_hair,"mixed_samples":mixed,"mixed_error_ratio":sqrt(mixed_error.y/maxf(mixed_error.x,1e-20)),"border_error_ratio":sqrt(border_error.y/maxf(border_error.x,1e-20)),"seam_gradient_error_ratio":sqrt(seam.y/maxf(seam.x,1e-20)),"seam_peak_error":[sqrt(seam_peak.x),sqrt(seam_peak.y)],"hair_unanimous":hair_count,"hair_wrong":hair_wrong,"hair_mixed":hair_mixed,"hair_mixed_error_ratio":sqrt(hair_mixed_error.y/maxf(hair_mixed_error.x,1e-20)),"foreground_unanimous":red,"foreground_wrong":red_wrong,"background_unanimous":green,"background_wrong":green_wrong,"outside_wrong":outside_wrong,"wrong_examples":misses})
	check(rows.size()==8,"heldout completed all phases")
	if rows.size()==8:
		check(sum_error.x>1e-7 and sum_error.y<=.85*.85*sum_error.x,"heldout aggregate ROI improvement >=15%")
		check(sum_mixed.x>1e-7 and sum_mixed.y<=sum_mixed.x,"heldout aggregate mixed-edge nonregression")
		check(sum_hair_mixed.x>1e-7 and sum_hair_mixed.y<=sum_hair_mixed.x,"heldout aggregate cutout mixed-edge nonregression")
		check(sum_border.y<=sum_border.x,"heldout aggregate inside border nonregression")
		check(sum_seam.y<=sum_seam.x,"heldout aggregate cross-seam gradient nonregression")
		check(sum_temporal.x>1e-7 and sum_temporal.y<=sum_temporal.x,"heldout aggregate motion residual nonregression")
	# Timing and one-draw final acceptance witness. No texture readbacks inside timed blocks.
	full.size=SIZE
	crop.size=special.size*4
	if rows.size()==8 and seal_current():
		for j in range(12):
			var full_start:=Time.get_ticks_usec()
			check(admissible(true,true,true),"full comparison validator accepts static scene")
			full_check_us.append(float(Time.get_ticks_usec()-full_start))
		var validations_before:int=owner.structure_validations
		var placements_before:int=owner.placement_validations
		for mode in [false,true,true,false]:
			timing_rows.append(await measure_mode(mode))
		check(owner.structure_validations==validations_before and owner.placement_validations==placements_before,"unchanged timed frames require no revalidation")
		seal_rows.append(owner.summary())
		gpu_mode(true)
		await next_frames(8)
		var before_b:=full.get_texture().get_image()
		owner.begin_placement("owned moving foreground")
		occluder.position.x+=.19
		check(not owner.fast_apply(true),"owned placement dirty immediately bypasses")
		await next_frames(1)
		var bypass_b:=full.get_texture().get_image()
		check(composition.get_texture().get_image().get_data()==bypass_b.get_data(),"dirty placement GPU bypass exact")
		check(select_special(),"owned placement selected")
		await next_frames(1)
		check(verify_projection_fast(),"cheap actual matrix relation on changed placement")
		var diagnostic:=verify_projection()
		check(diagnostic.verified,"independent changed projection witness")
		check(seal_current() and owner.structure_validations==validations_before and owner.placement_validations==placements_before+1,"placement reseals without structural scan")
		crop.size=special.size*4
		gpu_mode(true)
		await next_frames(1)
		var after_b:=full.get_texture().get_image()
		var after_hi:=crop.get_texture().get_image()
		var after_out:=composition.get_texture().get_image()
		dynamic_witness=compare_gpu(after_b,after_out,composite(after_b,after_hi,true))
		dynamic_witness["source_changed"]=before_b.get_data()!=after_b.get_data()
		var old_card:Vector3=hairs[0].position
		hairs[0].position.x+=.02
		check(not owner.fast_apply(true),"unexpected tracked card local transform invalidates placement immediately")
		hairs[0].position=old_card
		check(select_special(),"tracked card restored support")
		await next_frames(1)
		verify_projection()
		check(seal_current(),"tracked card reseal")
		crop.size=special.size*4
		seal_rows.append(owner.summary())
		check(dynamic_witness.source_changed and dynamic_witness.outside_wrong==0 and dynamic_witness.max_rgb_code_error<=2.0/255.0+.000001,"one-draw final GPU/source agreement")
	gpu_mode(false)
	# Native visible probes: actual blend and screen read must be refused byte-for-byte,
	# and must have a visible effect relative to same-camera ordinary opaque/cutout baseline.
	crop.render_target_update_mode=SubViewport.UPDATE_DISABLED
	var accepted_baseline:=await shot(full,SIZE)
	transparent_object.visible=true
	check(not owner.fast_apply(true),"visibility signal invalidates structural seal")
	var rejected:=not owner.seal_structure(admissible.bind(true,true,true))
	check(owner.structure_dirty(),"rejected structure remains dirty")
	var direct_rejected:=not admissible(true,true,true)
	check(direct_rejected,"full validator also rejects alpha")
	var reason:=guard_reason
	var alpha_base:=await shot(full,SIZE)
	var exact_fallback:bool=rejected and composition.get_texture().get_image().get_data()==alpha_base.get_data()
	check(rejected and reason=="unsupported transparency mode" and exact_fallback and accepted_baseline.get_data()!=alpha_base.get_data(),"actual alpha refused with exact fallback and visible effect")
	guard_rows.append({"probe":"alpha_blend","reason":reason,"refused":rejected,"byte_identity":exact_fallback})
	transparent_object.visible=false
	screen_probe.visible=true
	rejected=not admissible(true,true,true)
	reason=guard_reason
	var screen_base:=await shot(full,SIZE)
	exact_fallback=rejected and composition.get_texture().get_image().get_data()==screen_base.get_data()
	check(rejected and reason=="unclassified material, including ShaderMaterial" and exact_fallback and accepted_baseline.get_data()!=screen_base.get_data(),"actual screen read refused with exact fallback and visible effect")
	guard_rows.append({"probe":"screen_read","reason":reason,"refused":rejected,"byte_identity":exact_fallback})
	screen_probe.visible=false
	owner.begin_structure("owned unsupported material negative controls")
	for mode in [BaseMaterial3D.TRANSPARENCY_ALPHA_HASH,BaseMaterial3D.TRANSPARENCY_ALPHA_DEPTH_PRE_PASS]:
		hair_material.transparency=mode
		rejected=not admissible(true,true,true)
		reason=guard_reason
		check(rejected and reason=="unsupported transparency mode","hash and prepass rejected")
		guard_rows.append({"probe":"unsupported transparency "+str(mode),"reason":reason,"refused":rejected})
	hair_material.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	hair_material.alpha_scissor_threshold=.62
	check(not admissible(true,true,true) and guard_reason=="unregistered cutout recipe","cutout recipe mutation refused")
	hair_material.alpha_scissor_threshold=.5
	hair_material.albedo_color=Color(.8,.8,.8,1)
	check(not admissible(true,true,true) and guard_reason=="material mutation","registered resource mutation refused")
	hair_material.albedo_color=Color.WHITE
	check(seal_current() and not owner.structure_dirty(),"owner clean before unexpected child probe")
	crop.size=special.size*4
	var extra:=MeshInstance3D.new()
	extra.mesh=BoxMesh.new()
	full.add_child(extra)
	check(owner.structure_dirty() and not owner.fast_apply(true),"unexpected direct child invalidates sealed owner")
	check(not admissible(true,true,true) and guard_reason=="unregistered fixture child","unregistered direct instance refused")
	full.remove_child(extra)
	extra.free()
	check(admissible(true,true,true),"restored registered cutout world accepted")
	check(not owner.seal_structure(unstable_validator),"stale structural validator ticket refused")
	check(not owner.fast_apply(true),"stale seal cannot enable")
	check(seal_current(),"restored structural and placement seal accepted")
	crop.size=special.size*4
	seal_rows.append(owner.summary())
	var unknown_owner:=Seal.new()
	check(not unknown_owner.create_views(root,false),"unowned world cannot opt in")
	owner.begin_placement("owned unsupported projection negative control")
	camera.projection=Camera3D.PROJECTION_ORTHOGONAL
	check(not admissible(true,true,true),"unsupported projection refusal")
	camera.projection=Camera3D.PROJECTION_PERSPECTIVE
	crop_cam.position.x+=.1
	check(not admissible(true,true,true),"non-coincident camera refusal")
	crop_cam.global_transform=camera.global_transform
	check(admissible(true,true,true),"restored perspective fixture accepted")
	check(not admissible(false,true,true),"unknown scene refused")
	check(not admissible(true,true,false),"dependent shading refused")
	var saved_special:=special
	special=Rect2i(BOX.position,BOX.size)
	check(not admissible(true,true,true) and guard_reason=="specialist bounds","over-budget specialist refused")
	special=saved_special
	var old_fov:float=camera.fov
	owner.begin_placement("unsupported FOV control")
	camera.fov=95.0
	check(not select_special() and selection_reason=="unsupported camera constraints","out-of-domain camera refused")
	camera.fov=old_fov
	var old_position:=hairs[0].global_position
	hairs[0].global_position=camera.global_position
	check(not select_special() and selection_reason=="card intersects unsupported depth","near-plane card refused")
	hairs[0].global_position=old_position
	print("FOCUS_PLACEMENT_FAST=",JSON.stringify({"status":"PASS" if failures.is_empty() else "FAIL","rows":rows,"canonical_images":canonical_diagnostics,"texture_mutation_control":texture_mutation_control,"gpu_composite_rows":gpu_composite_rows,"dynamic_witness":dynamic_witness,"timing_rows":timing_rows,"timing_status":"MEASURED" if timing_missing==0 and timing_rows.size()==4 else "INCONCLUSIVE","timing_missing":timing_missing,"fast_guard_us":stats(guard_timings_us),"full_comparison_guard_us":stats(full_check_us),"placement_seal_us":stats(placement_check_us),"placement_geometry_us":stats(placement_geometry_us),"cache_build_us":stats(cache_build_us),"cache_builds":cache_builds,"fast_selector_us":stats(fast_selector_us),"warm_selector_us":stats(warm_selector_us),"cold_selector_us":stats(cold_selector_us),"fast_matrix_us":stats(fast_matrix_us),"old_selector_us":stats(old_selector_us),"diagnostic_projection_us":stats(diagnostic_projection_us),"placement_rows":placement_rows,"structure_seal_us":stats(structure_seal_us),"seal_rows":seal_rows,"owner_summary":owner.summary(),"native_alpha_control":alpha_control,"guard_rows":guard_rows,"hair_mixed_rmse_ratio":sqrt(sum_hair_mixed.y/maxf(sum_hair_mixed.x,1e-20)),"projection_max_px":projection_max_px,"projection_max_depth":projection_max_depth,"crop_rmse_ratio":sqrt(sum_error.y/maxf(sum_error.x,1e-20)),"mixed_edge_rmse_ratio":sqrt(sum_mixed.y/maxf(sum_mixed.x,1e-20)),"border_rmse_ratio":sqrt(sum_border.y/maxf(sum_border.x,1e-20)),"seam_gradient_rmse_ratio":sqrt(sum_seam.y/maxf(sum_seam.x,1e-20)),"motion_residual_ratio":sqrt(sum_temporal.y/maxf(sum_temporal.x,1e-20)),"failures":failures}))
	quit(0 if failures.is_empty() else 1)
