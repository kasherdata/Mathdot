extends Node

# Public synthetic game-load adapter: no real game material admission.
const Seal=preload("sealed_compositor.gd")
const Tracked=preload("tracked_card.gd")
var focus_owner:Seal
var seal_diagnostics:Array[Dictionary]=[]
var environment_intended:Dictionary={}
var environment_seal_rows:Array[Dictionary]=[]
var environment_initial_sealed:=false
var allow_inert_ssr_steps:=false
var observed_guard_subject:Node
var observed_validator_result:=false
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


func check(ok: bool, message: String) -> void:
	if not ok:
		failures.append(message)
		push_error(message)

func next_frames(count: int) -> void:
	for i in range(count):
		await get_tree().process_frame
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
	focus_owner=Seal.new()
	check(focus_owner.create_views(self,true),"explicit owned compositor created")
	composition=focus_owner.composition
	full=focus_owner.full
	crop=focus_owner.crop
	compositor=focus_owner.compositor
	camera=cam(full,WORLD_HEIGHT)
	crop_cam=cam(crop,WORLD_HEIGHT)
	camera.physics_interpolation_mode=Node.PHYSICS_INTERPOLATION_MODE_OFF
	crop_cam.physics_interpolation_mode=Node.PHYSICS_INTERPOLATION_MODE_OFF
	environment_node=WorldEnvironment.new()
	environment_node.environment=Environment.new()
	environment_node.environment.background_mode=Environment.BG_COLOR
	environment_node.environment.background_color=Color(.10,.13,.16)
	# Detached authored baseline is captured BEFORE the application can observe this node.
	environment_intended=environment_properties(environment_node.environment)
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
	focus_owner.watch_structure(full)
	focus_owner.watch_structure(crop)
	for node in manifest:
		focus_owner.watch_visibility(node)
	for card in hairs:
		(card as Tracked).placement_changed.connect(focus_owner.begin_placement.bind("tracked card local transform"))
	for id in resource_snapshots:
		focus_owner.watch_resource(resource_snapshots[id].object)

func gpu_mode(enabled:bool)->void:
	if enabled:
		check(focus_owner.fast_apply(true),"owner has matching structure and placement seals")
	else:
		focus_owner.bypass()

func placement_ok()->bool:
	return special_valid and specialist_fits(special) and projection_verified and camera.projection==Camera3D.PROJECTION_PERSPECTIVE and crop_cam.projection==Camera3D.PROJECTION_FRUSTUM and camera.global_transform.is_equal_approx(crop_cam.global_transform)

# Compatibility-only one-time settlement of the isolated, authored Environment.
# This is not a generic metadata waiver; full exact snapshot after settlement.
func environment_properties(e:Environment)->Dictionary:
	var result:Dictionary={}
	for p in e.get_property_list():
		if int(p.usage)&PROPERTY_USAGE_STORAGE:
			var key:String=p.name
			if skip_property(e,key):
				continue
			var value:Variant=e.get(key)
			if value is Dictionary or value is Array:
				value=value.duplicate(true)
			result[key]=value
	return result

func environment_diff(expected:Dictionary,actual:Dictionary)->Array[Dictionary]:
	var differences:Array[Dictionary]=[]
	for key in expected:
		if not actual.has(key):
			differences.append({"field":key,"kind":"missing"})
		elif not is_same(expected[key],actual[key]) and expected[key]!=actual[key]:
			differences.append({"field":key,"kind":"changed","expected":observe_value(expected[key]),"actual":observe_value(actual[key])})
	for key in actual:
		if not expected.has(key):
			differences.append({"field":key,"kind":"added","actual":observe_value(actual[key])})
	return differences

func permitted_initial_environment(expected:Dictionary,actual:Dictionary)->bool:
	for d in environment_diff(expected,actual):
		if d.field=="metadata/art_look" and d.kind=="added" and actual[d.field] is Dictionary:
			continue
		# Optional explicit synthetic-only SSR parameter case, source-reviewed:
		# Forward+ never runs SSR or consumes max-step count if ssr_enabled is false.
		if allow_inert_ssr_steps and d.field=="ssr_max_steps" and d.kind=="changed" and actual.get("metadata/art_look") is Dictionary and expected.get("ssr_enabled",true)==false and actual.get("ssr_enabled",true)==false and actual[d.field] is int and actual[d.field]>=32 and actual[d.field]<=512:
			continue
		return false
	return true

func seal_initial_environment()->bool:
	if environment_initial_sealed:
		return false
	var e:=environment_node.environment
	var rec:Dictionary=resource_snapshots[e.get_instance_id()]
	var original:Dictionary=rec.properties
	# Two completed draw points; compare all storage fields, including metadata.
	var first:=environment_properties(e)
	await next_frames(2)
	var second:=environment_properties(e)
	var detached:=Environment.new()
	detached.background_mode=Environment.BG_COLOR
	detached.background_color=Color(.10,.13,.16)
	var independent:=environment_properties(detached)
	var intended_consistent:bool=environment_diff(environment_intended,independent).is_empty()
	var stable:bool=environment_diff(first,second).is_empty()
	var authored_initial:bool=permitted_initial_environment(environment_intended,original)
	var authored_settled:bool=permitted_initial_environment(environment_intended,second)
	# If the optional hook metadata already existed at attachment, it must not
	# have silently changed thereafter; no refresh of known sealed metadata.
	var prior_metadata_ok:bool=not original.has("metadata/art_look") or (second.has("metadata/art_look") and original["metadata/art_look"]==second["metadata/art_look"])
	var accepted:bool=intended_consistent and stable and authored_initial and authored_settled and prior_metadata_ok and e.background_mode==Environment.BG_COLOR and e.background_color==Color(.10,.13,.16) and not e.ssr_enabled
	var row:Dictionary={"stage":"initial synthetic environment seal","accepted":accepted,"independent_intended_match":intended_consistent,"stable_draw_snapshots":stable,"initial_matches_authored_domain":authored_initial,"settled_matches_authored_domain":authored_settled,"prior_metadata_stable":prior_metadata_ok,"inert_ssr_opt_in":allow_inert_ssr_steps,"ssr_enabled":e.ssr_enabled,"ssr_max_steps":e.ssr_max_steps,"initial_differences":environment_diff(environment_intended,original),"settled_differences":environment_diff(environment_intended,second),"draw_to_draw_differences":environment_diff(first,second),"independent_authored_differences":environment_diff(environment_intended,independent)}
	environment_seal_rows.append(row)
	print("FOCUS_REAL_LOAD_ENVIRONMENT_SEAL=",JSON.stringify(row))
	if not accepted:
		focus_owner.begin_structure("initial synthetic environment materially differs or unstable")
		return false
	# Exact complete settled snapshot including optional metadata and inert SSR steps.
	# Generic unchanged() still checks every registered property and will reject drift.
	rec.properties=second.duplicate(true)
	resource_snapshots[e.get_instance_id()]=rec
	environment_initial_sealed=true
	focus_owner.begin_structure("one-time exact owned Environment seal")
	return unchanged(e)

func environment_still_sealed()->bool:
	if environment_initial_sealed and unchanged(environment_node.environment):
		return true
	focus_owner.begin_structure("synthetic Environment outside settled seal")
	var e:=environment_node.environment
	var differences:Array[Dictionary]=[]
	if is_instance_valid(e) and resource_snapshots.has(e.get_instance_id()):
		differences=environment_diff(resource_snapshots[e.get_instance_id()].properties,environment_properties(e))
	else:
		differences.append({"kind":"unregistered or invalid Environment"})
	var row:Dictionary={"stage":"post-seal mutation","accepted":false,"differences":differences}
	environment_seal_rows.append(row)
	print("FOCUS_REAL_LOAD_ENVIRONMENT_SEAL=",JSON.stringify(row))
	return false

# Observational variant: no eligibility or ticket condition changes.
func observe_value(v:Variant)->Variant:
	if v is Resource:
		return {"class":v.get_class(),"id":v.get_instance_id()}
	if v is Array or v is Dictionary:
		return {"type":type_string(typeof(v)),"size":v.size()}
	if typeof(v) in [TYPE_PACKED_BYTE_ARRAY,TYPE_PACKED_INT32_ARRAY,TYPE_PACKED_INT64_ARRAY,TYPE_PACKED_FLOAT32_ARRAY,TYPE_PACKED_FLOAT64_ARRAY,TYPE_PACKED_STRING_ARRAY,TYPE_PACKED_VECTOR2_ARRAY,TYPE_PACKED_VECTOR3_ARRAY,TYPE_PACKED_COLOR_ARRAY]:
		return {"type":type_string(typeof(v)),"size":v.size()}
	if v==null or v is bool or v is int or v is float:
		return v
	return {"type":type_string(typeof(v)),"text":str(v).left(180)}

# Exact same comparisons as unchanged(), but identify first mismatched field.
# Only synthetic registered resources; no game-resource traversal, no image readback.
func snapshot_delta(r:Resource)->Dictionary:
	if not is_instance_valid(r):
		return {"match":false,"reason":"invalid resource"}
	if not resource_snapshots.has(r.get_instance_id()):
		return {"match":false,"reason":"unregistered resource","class":r.get_class()}
	var rec:Dictionary=resource_snapshots[r.get_instance_id()]
	var result:Dictionary={"class":r.get_class(),"id":r.get_instance_id()}
	if rec.object!=r:
		result.merge({"match":false,"reason":"identity"})
		return result
	var seen:=0
	for p in r.get_property_list():
		if int(p.usage)&PROPERTY_USAGE_STORAGE:
			var key:String=p.name
			if skip_property(r,key):
				continue
			if not rec.properties.has(key):
				result.merge({"match":false,"reason":"new storage property","field":key,"actual":observe_value(r.get(key))})
				return result
			if not is_same(r.get(key),rec.properties[key]) and r.get(key)!=rec.properties[key]:
				result.merge({"match":false,"reason":"storage property differs","field":key,"actual":observe_value(r.get(key)),"expected":observe_value(rec.properties[key])})
				return result
			seen+=1
	if seen!=rec.properties.size():
		result.merge({"match":false,"reason":"storage count","actual":seen,"expected":rec.properties.size()})
		return result
	if r is ImageTexture:
		var tex:=r as ImageTexture
		result.merge({"canonical_ready":rec.canonical_ready,"invalidated":rec.invalidated,"actual":[tex.get_width(),tex.get_height(),tex.get_format()]})
		if rec.canonical_ready:
			result["expected"]=[rec.meta.width,rec.meta.height,rec.meta.format]
		if not rec.canonical_ready or rec.invalidated:
			result.merge({"match":false,"reason":"canonical seal"})
			return result
		if tex.get_width()!=rec.meta.width or tex.get_height()!=rec.meta.height or tex.get_format()!=rec.meta.format:
			result.merge({"match":false,"reason":"image metadata"})
			return result
	result["match"]=true
	return result

func subject_details()->Dictionary:
	if not is_instance_valid(observed_guard_subject):
		return {}
	var node:=observed_guard_subject as MeshInstance3D
	if node==null:
		return {"class":observed_guard_subject.get_class(),"registered":manifest.has(observed_guard_subject)}
	var m:=node.material_override
	var details:Dictionary={"index":manifest.find(node),"class":node.get_class(),"parent_is_full":node.get_parent()==full,"children":node.get_child_count(),"visible":node.visible,"visible_in_tree":node.is_visible_in_tree(),"script_is_tracked":node.get_script()==Tracked,"has_script":node.get_script()!=null,"is_hair":hairs.has(node),"overlay":node.material_overlay!=null,"transparency":node.transparency,"layers":node.layers,"shadow":node.cast_shadow,"visibility_range_begin":node.visibility_range_begin,"visibility_range_end":node.visibility_range_end,"mesh_snapshot":snapshot_delta(node.mesh),"material_snapshot":snapshot_delta(m)}
	if node.mesh!=null:
		details["surfaces"]=node.mesh.get_surface_count()
		if node.mesh.get_surface_count()>0:
			details["surface_material"]=node.mesh.surface_get_material(0)!=null
			details["surface_override"]=node.get_surface_override_material(0)!=null
	if m is StandardMaterial3D:
		var typed:=m as StandardMaterial3D
		details.merge({"material_class":typed.get_class(),"material_script":typed.get_script()!=null,"mode":typed.transparency,"shading":typed.shading_mode,"next_pass":typed.next_pass!=null,"refraction":typed.refraction_enabled,"alpha_aa":typed.alpha_antialiasing_mode,"alpha_threshold":typed.alpha_scissor_threshold,"hair_material_identity":typed==hair_material,"image_snapshot":snapshot_delta(typed.albedo_texture)})
	elif m!=null:
		details["material_class"]=m.get_class()
	return details

func describe_camera(c:Camera3D)->Dictionary:
	return {"projection":c.projection,"keep_aspect":c.keep_aspect,"fov":c.fov,"near":c.near,"far":c.far,"offset":[c.h_offset,c.v_offset],"transform":str(c.global_transform),"adjusted_transform":str(c.get_camera_transform()),"interpolation":c.physics_interpolation_mode,"process_mode":c.process_mode,"current":c.current}

func describe_view(v:Viewport)->Dictionary:
	return {"visible_size":str(v.get_visible_rect().size),"process_mode":v.process_mode,"can_process":v.can_process(),"hdr2d":v.use_hdr_2d,"disable_3d":v.disable_3d,"scaling_3d_mode":v.scaling_3d_mode,"scaling_3d_scale":v.scaling_3d_scale}

func seal_context(stage:String,before:Dictionary)->void:
	var children:Array[Dictionary]=[]
	for child in full.get_children():
		children.append({"class":child.get_class(),"registered":manifest.has(child),"camera":child==camera,"environment":child==environment_node})
	var row:Dictionary={"stage":stage,"guard_reason":guard_reason,"validator_result":observed_validator_result,"owner_before":before,"owner_after":focus_owner.summary(),"structure_dirty":focus_owner.structure_dirty(),"placement_ok":placement_ok(),"speciality_valid":special_valid,"speciality_fits":specialist_fits(special),"special":[special.position.x,special.position.y,special.size.x,special.size.y],"selection_reason":selection_reason,"cache_revision":cache_revision,"projection_verified":projection_verified,"paused":get_tree().paused,"probe_process_mode":process_mode,"probe_can_process":can_process(),"full":describe_view(full),"crop":describe_view(crop),"composition":describe_view(composition),"game_view":describe_view(game_view),"camera":describe_camera(camera),"crop_camera":describe_camera(crop_cam),"camera_transform_equal":camera.global_transform.is_equal_approx(crop_cam.global_transform),"shared_synthetic_world":full.find_world_3d()==crop.find_world_3d(),"separate_game_world":full.find_world_3d()!=game_view.find_world_3d(),"environment_snapshot":snapshot_delta(environment_node.environment),"children_count":full.get_child_count(),"expected_children":manifest.size()+2,"children":children,"subject":subject_details()}
	seal_diagnostics.append(row)
	print("FOCUS_REAL_LOAD_SEAL_DIAGNOSTIC=",JSON.stringify(row))

func observed_structure()->bool:
	observed_validator_result=admissible(true,true,true)
	return observed_validator_result

func seal_current()->bool:
	if focus_owner.structure_dirty():
		var before:Dictionary=focus_owner.summary()
		var structure_start:=Time.get_ticks_usec()
		var accepted:bool=focus_owner.seal_structure(observed_structure)
		structure_seal_us.append(float(Time.get_ticks_usec()-structure_start))
		if not accepted:
			seal_context("structural",before)
			return false
	var pbefore:Dictionary=focus_owner.summary()
	var t:=Time.get_ticks_usec()
	var ok:bool=focus_owner.seal_placement(special,placement_ok)
	placement_check_us.append(float(Time.get_ticks_usec()-t))
	if not ok:
		seal_context("placement",pbefore)
	return ok

func unstable_validator()->bool:
	focus_owner.begin_structure("deliberate revision change during validator")
	return true

func phase(k:int)->void:
	focus_owner.begin_placement("owned camera and object motion")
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
	if cache_revision==focus_owner.structure_revision:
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
	cache_revision=focus_owner.structure_revision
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
	var warm:bool=cache_revision==focus_owner.structure_revision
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
	observed_guard_subject=null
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
			observed_guard_subject=child
			return refuse("unknown fixture child")
	for node in manifest:
		observed_guard_subject=node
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
		var ok:bool=focus_owner.fast_apply(enabled)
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


var game_view:Viewport
var prepared:=false
var game_world_refused:=false
var profile_rows:Array[Dictionary]=[]
var final_rows:Array[Dictionary]=[]

# Caller passes the actual game viewport. Never pass its world to the synthetic focus_owner.
func prepare_probe(actual_game_viewport:Viewport,synthetic_inert_ssr_opt_in:bool=false)->bool:
	if prepared or actual_game_viewport==null or DisplayServer.get_name()=="headless" or RenderingServer.get_current_rendering_method()!="forward_plus":
		return false
	process_mode=Node.PROCESS_MODE_ALWAYS
	game_view=actual_game_viewport
	allow_inert_ssr_steps=synthetic_inert_ssr_opt_in
	setup()
	RenderingServer.viewport_set_measure_render_time(game_view.get_viewport_rid(),true)
	await next_frames(8)
	var rejector:=Seal.new()
	game_world_refused=not rejector.create_views(self,false) and full.find_world_3d()!=game_view.find_world_3d()
	check(game_world_refused,"arbitrary actual game world refused; distinct synthetic World3D")
	var initial_environment_ok:bool=await seal_initial_environment()
	check(initial_environment_ok,"initial synthetic environment must retain authored renderer properties and stable metadata")
	if not initial_environment_ok:
		set_profile("real_only")
		return false
	check(seal_textures(),"exact authored/no-mip texture seal")
	phase(1)
	full.size=SIZE
	await next_frames(1)
	check(select_special(),"bounded synthetic placement")
	await next_frames(1)
	var direct_ok:=verify_projection_fast()
	var reference:=old_reference_rect()
	var diagnostic:=verify_projection()
	check(direct_ok and diagnostic.verified and special.encloses(reference),"independent projected support/63-point witness")
	projection_verified=direct_ok and diagnostic.verified
	check(seal_current(),"owned synthetic validation seals")
	crop.size=special.size*4
	prepared=failures.is_empty()
	set_profile("real_only")
	return prepared

func set_profile(profile:String)->bool:
	if profile=="real_only":
		focus_owner.bypass()
		full.render_target_update_mode=SubViewport.UPDATE_DISABLED
		crop.render_target_update_mode=SubViewport.UPDATE_DISABLED
		composition.render_target_update_mode=SubViewport.UPDATE_DISABLED
		return true
	if not prepared or profile not in ["bypass","enhanced"]:
		return false
	if not environment_still_sealed():
		set_profile("real_only")
		return false
	full.render_target_update_mode=SubViewport.UPDATE_ALWAYS
	composition.render_target_update_mode=SubViewport.UPDATE_ALWAYS
	if profile=="bypass":
		focus_owner.bypass()
		return focus_owner.ready()
	return focus_owner.fast_apply(true)

# Fixed profile order suggested: real_only, bypass, enhanced, enhanced, bypass, real_only.
# Caller must preserve identical real-game scene state, resolution and frame cap.
# No Image.get_data/get_image/CPU composition appears in this timed path.
func measure_profile(profile:String,settle_frames:int=20,sample_frames:int=24)->Dictionary:
	if not prepared or not set_profile(profile) or settle_frames<1 or sample_frames<1 or settle_frames>120 or sample_frames>120:
		return {"profile":profile,"status":"REFUSED"}
	await next_frames(settle_frames)
	var game_gpu:Array[float]=[]
	var game_cpu:Array[float]=[]
	var full_gpu:Array[float]=[]
	var crop_gpu:Array[float]=[]
	var comp_gpu:Array[float]=[]
	var all_proxy:Array[float]=[]
	var synth_proxy:Array[float]=[]
	var frame_wall:Array[float]=[]
	var fast_us:Array[float]=[]
	var setup_cpu:Array[float]=[]
	var primitives:Array[float]=[]
	var draws:Array[float]=[]
	var invalid:=0
	var validations_before:int=focus_owner.structure_validations
	var placements_before:int=focus_owner.placement_validations
	var active:bool=profile!="real_only"
	var enhanced:bool=profile=="enhanced"
	for i in range(sample_frames):
		var begin:=Time.get_ticks_usec()
		if active:
			var guard_t:=Time.get_ticks_usec()
			var ready:bool=environment_still_sealed() and focus_owner.fast_apply(enhanced)
			fast_us.append(float(Time.get_ticks_usec()-guard_t))
			if not ready:
				focus_owner.bypass()
				check(false,"owned synthetic seal unexpectedly dirty in static timing")
				break
		await next_frames(1)
		frame_wall.append(float(Time.get_ticks_usec()-begin)/1000.0)
		var g:=RenderingServer.viewport_get_measured_render_time_gpu(game_view.get_viewport_rid())
		var gc:=RenderingServer.viewport_get_measured_render_time_cpu(game_view.get_viewport_rid())
		var f:=RenderingServer.viewport_get_measured_render_time_gpu(full.get_viewport_rid()) if active else 0.0
		var c:=RenderingServer.viewport_get_measured_render_time_gpu(crop.get_viewport_rid()) if enhanced else 0.0
		var p:=RenderingServer.viewport_get_measured_render_time_gpu(composition.get_viewport_rid()) if active else 0.0
		if not is_finite(g+gc+f+c+p) or g<=0 or gc<=0 or (active and (f<=0 or p<=0)) or (enhanced and c<=0):
			invalid+=1
			continue
		game_gpu.append(g)
		game_cpu.append(gc)
		all_proxy.append(g+f+c+p)
		if active:
			full_gpu.append(f)
			comp_gpu.append(p)
			synth_proxy.append(f+c+p)
		if enhanced:
			crop_gpu.append(c)
		setup_cpu.append(RenderingServer.get_frame_setup_time_cpu())
		primitives.append(float(game_view.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE,Viewport.RENDER_INFO_PRIMITIVES_IN_FRAME)))
		draws.append(float(game_view.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE,Viewport.RENDER_INFO_DRAW_CALLS_IN_FRAME)))
	var exact_environment:bool=environment_still_sealed()
	var unchanged:bool=focus_owner.structure_validations==validations_before and focus_owner.placement_validations==placements_before
	check(unchanged,"unchanged real-load samples do not repeat validation")
	var row:Dictionary={"profile":profile,"status":"MEASURED" if invalid==0 and game_gpu.size()==sample_frames and unchanged and exact_environment else "INCONCLUSIVE","environment_exact":exact_environment,"invalid_samples":invalid,"expected_samples":sample_frames,"game_gpu_ms":stats(game_gpu),"game_render_cpu_ms":stats(game_cpu),"game_visible_primitives":stats(primitives),"game_draw_calls":stats(draws),"frame_wall_ms":stats(frame_wall),"frame_setup_cpu_ms":stats(setup_cpu),"synthetic_full_gpu_ms":stats(full_gpu),"synthetic_crop_gpu_ms":stats(crop_gpu),"synthetic_canvas_gpu_ms":stats(comp_gpu),"synthetic_sum_proxy_ms":stats(synth_proxy),"combined_sum_proxy_ms":stats(all_proxy),"fast_guard_us":stats(fast_us),"no_revalidation":unchanged,"game_world_refused":game_world_refused,"game_size":[game_view.get_visible_rect().size.x,game_view.get_visible_rect().size.y],"specialist_pixels":special.size.x*special.size.y*16}
	profile_rows.append(row)
	return row

# Final out-of-timing acceptance only. Under same actual heavy scene, compare
# GPU texture-backed composition to independent CPU oracle and one dirty motion/reseal.
func final_acceptance()->Dictionary:
	if not prepared or not set_profile("enhanced"):
		return {"status":"REFUSED"}
	await next_frames(8)
	var b:=full.get_texture().get_image()
	var hi:=crop.get_texture().get_image()
	var out:=composition.get_texture().get_image()
	var baseline_compare:=compare_gpu(b,out,composite(b,hi,true))
	check(baseline_compare.outside_wrong==0 and baseline_compare.max_rgb_code_error<=2.0/255.0+.000001,"real-load final synthetic GPU oracle and exterior exact")
	var structure_before:int=focus_owner.structure_validations
	focus_owner.begin_placement("owned final acceptance movement under real load")
	occluder.position.x+=.19
	check(not focus_owner.fast_apply(true),"dirty candidate refuses immediately")
	await next_frames(1)
	var bypass_b:=full.get_texture().get_image()
	var bypass_o:=composition.get_texture().get_image()
	var exact:bool=bypass_b.get_data()==bypass_o.get_data()
	check(exact,"dirty synthetic GPU bypass exact under real load")
	check(select_special(),"selected moved synthetic support under real load")
	await next_frames(1)
	var direct_ok:=verify_projection_fast()
	var reference:=old_reference_rect()
	var diagnostic:=verify_projection()
	projection_verified=direct_ok and diagnostic.verified
	check(projection_verified and special.encloses(reference),"moved independent projection witness")
	check(seal_current() and focus_owner.structure_validations==structure_before,"movement reseals only placement")
	crop.size=special.size*4
	check(focus_owner.fast_apply(true),"moved synthetic enhancement admitted")
	await next_frames(1)
	var mb:=full.get_texture().get_image()
	var mh:=crop.get_texture().get_image()
	var mo:=composition.get_texture().get_image()
	var moved:=compare_gpu(mb,mo,composite(mb,mh,true))
	var changed:bool=b.get_data()!=mb.get_data()
	check(changed and moved.outside_wrong==0 and moved.max_rgb_code_error<=2.0/255.0+.000001,"moved GPU oracle and exterior exact under real load")
	check(environment_still_sealed(),"exact settled synthetic Environment retained through final visual oracle")
	set_profile("real_only")
	var row:Dictionary={"status":"PASS" if failures.is_empty() else "FAIL","initial_oracle":baseline_compare,"dirty_bypass_exact":exact,"changed":changed,"moved_oracle":moved,"game_world_refused":game_world_refused,"failures":failures.duplicate()}
	final_rows.append(row)
	return row

func report()->Dictionary:
	return {"status":"PASS" if prepared and failures.is_empty() and not final_rows.is_empty() else "FAIL","seal_diagnostics":seal_diagnostics,"environment_seal_rows":environment_seal_rows,"profiles":profile_rows,"final_acceptance":final_rows,"game_world_refused":game_world_refused,"owner_summary":focus_owner.summary() if prepared else {},"failures":failures}
