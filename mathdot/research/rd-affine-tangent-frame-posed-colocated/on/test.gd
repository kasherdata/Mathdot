extends SceneTree

const SETTING := "rendering/mathdot/rd_affine_tangent_frame"
const WIDTH := 320
const HEIGHT := 160
const ROI_RADIUS := 7
const CENTER_X := 160
const CENTER_Y := 80

var failures: Array[String] = []
var enabled := false

func check(ok: bool, label: String) -> void:
	if not ok:
		failures.append(label)

func _initialize() -> void:
	call_deferred("_run")

func make_materials() -> Array:
	var debug_shader := Shader.new()
	debug_shader.code = """
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;
void fragment() {
	// Exact analytic tangent-space green lobe. World/view-frame output
	// isolates the normal-map frame from light/BRDF or texture decoding.
	vec3 q = normalize(BINORMAL * 0.8 + NORMAL * 0.6);
	ALBEDO = q * 0.5 + 0.5;
}
"""
	var debug := ShaderMaterial.new()
	debug.shader = debug_shader
	var normal_image := Image.create_empty(1, 1, false, Image.FORMAT_RGBA8)
	# Linear tangent-space texture, approximately (0, .8, .6).
	normal_image.set_pixel(0, 0, Color(128.0/255.0, 230.0/255.0, 204.0/255.0, 1.0))
	var lit := StandardMaterial3D.new()
	lit.cull_mode = BaseMaterial3D.CULL_DISABLED
	lit.albedo_color = Color(0.65, 0.65, 0.65)
	lit.roughness = 1.0
	lit.metallic = 0.0
	lit.normal_enabled = true
	lit.normal_scale = 1.0
	lit.normal_texture = ImageTexture.create_from_image(normal_image)
	lit.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	var diffuse := lit.duplicate() as StandardMaterial3D
	diffuse.specular_mode = BaseMaterial3D.SPECULAR_DISABLED
	diffuse.metallic_specular = 0.0
	return [debug, lit, diffuse]

func make_quad(t: Vector3, w: float, weights_count: int, a: Basis, transformed: bool) -> ArrayMesh:
	var vertices := PackedVector3Array([Vector3(-0.55,-0.55,0.0), Vector3(0.55,-0.55,0.0), Vector3(0.55,0.55,0.0), Vector3(-0.55,0.55,0.0)])
	var n := Vector3(0,0,1)
	var b := n.cross(t) * w
	var uv := PackedVector2Array()
	for p in vertices:
		# Match authored UV gradients to tangent and handed bitangent.
		uv.append(Vector2(0.5 + p.dot(t) / 1.1, 0.5 + p.dot(b) / 1.1))
	var normal := n
	var tangent := t
	var handedness := w
	if transformed:
		for i in vertices.size():
			vertices[i] = a * vertices[i]
		normal = (a.inverse().transposed() * n).normalized()
		tangent = (a * t).normalized()
		handedness *= -1.0 if a.determinant() < 0.0 else 1.0
	var normals := PackedVector3Array()
	var tangents := PackedFloat32Array()
	for i in vertices.size():
		normals.append(normal)
		tangents.append_array(PackedFloat32Array([tangent.x, tangent.y, tangent.z, handedness]))
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = vertices
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_TANGENT] = tangents
	arrays[Mesh.ARRAY_TEX_UV] = uv
	# Godot front faces use clockwise winding. Both static and posed
	# geometry share indices, even when reflected to back-facing.
	arrays[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 2, 1, 0, 3, 2])
	var flags := 0
	if weights_count > 0:
		var joints := PackedInt32Array()
		var weights := PackedFloat32Array()
		for i in vertices.size():
			for j in weights_count:
				joints.append(0)
				# Eight-influence path deliberately uses full weight in group 1.
				weights.append(1.0 if j == (4 if weights_count == 8 else 0) else 0.0)
		arrays[Mesh.ARRAY_BONES] = joints
		arrays[Mesh.ARRAY_WEIGHTS] = weights
		if weights_count == 8:
			flags = Mesh.ARRAY_FLAG_USE_8_BONE_WEIGHTS
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, flags)
	return mesh

func patch(img: Image, cx: int, cy: int) -> Dictionary:
	var data := PackedByteArray()
	var means := [0.0,0.0,0.0]
	for y in range(cy-ROI_RADIUS,cy+ROI_RADIUS+1):
		for x in range(cx-ROI_RADIUS,cx+ROI_RADIUS+1):
			var c := img.get_pixel(x,y)
			var rgb := [roundi(c.r*255.0),roundi(c.g*255.0),roundi(c.b*255.0)]
			for j in 3:
				data.append(clampi(rgb[j],0,255))
				means[j] += rgb[j]
	var pixels := (ROI_RADIUS*2+1)*(ROI_RADIUS*2+1)
	for j in 3:
		means[j] /= pixels
	return {"hex":data.hex_encode(),"mean_rgb":means}

func compare_patches(a: Dictionary,b: Dictionary) -> Dictionary:
	var x: PackedByteArray = String(a.hex).hex_decode()
	var y: PackedByteArray = String(b.hex).hex_decode()
	var total := 0.0
	var sq := 0.0
	var mx := 0
	for i in x.size():
		var d := absi(int(x[i])-int(y[i]))
		total += d
		sq += d*d
		mx = maxi(mx,d)
	return {"mae":total/x.size(),"rmse":sqrt(sq/x.size()),"max":mx,"skin":a,"reference":b}

func capture_patch(view: SubViewport) -> Dictionary:
	for i in 4:
		await process_frame
		await RenderingServer.frame_post_draw
	var img := view.get_texture().get_image()
	if img == null or img.is_empty() or img.get_width()!=WIDTH or img.get_height()!=HEIGHT:
		return {}
	img.convert(Image.FORMAT_RGBA8)
	return patch(img,CENTER_X,CENTER_Y)

func sample_pair(view: SubViewport, skin: MeshInstance3D, reference: MeshInstance3D, material: Material) -> Dictionary:
	# Same world position, same camera pixel and same view/light vector.
	# Reference-before/after detects temporal drift or visibility contamination.
	skin.material_override = material
	reference.material_override = material
	skin.visible = false
	reference.visible = true
	var first := await capture_patch(view)
	reference.visible = false
	skin.visible = true
	var posed := await capture_patch(view)
	skin.visible = false
	reference.visible = true
	var second := await capture_patch(view)
	if first.is_empty() or posed.is_empty() or second.is_empty():
		return {}
	var result := compare_patches(posed, first)
	result["reference_repeat"] = compare_patches(second, first)
	return result

func make_view() -> SubViewport:
	var v := SubViewport.new()
	v.size = Vector2i(WIDTH,HEIGHT)
	v.own_world_3d = true
	v.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	v.msaa_3d = Viewport.MSAA_DISABLED
	v.use_taa = false
	v.screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED
	root.add_child(v)
	var world := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.02,0.02,0.02)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color.WHITE
	env.ambient_light_energy = 0.06
	env.ambient_light_sky_contribution = 0.0
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	world.environment = env
	v.add_child(world)
	var cam := Camera3D.new()
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	cam.keep_aspect = Camera3D.KEEP_HEIGHT
	cam.size = 2.0
	cam.position = Vector3(0,0,3)
	v.add_child(cam)
	cam.current = true
	var light := DirectionalLight3D.new()
	light.position = Vector3(2.4,2.8,1.0)
	light.light_energy = 1.0
	light.shadow_enabled = false
	v.add_child(light)
	light.look_at(Vector3.ZERO)
	return v

func run_case(c: Dictionary, materials: Array) -> Dictionary:
	var v := make_view()
	var left := Node3D.new()
	left.position = Vector3.ZERO
	v.add_child(left)
	var a := Basis.IDENTITY
	var skinned := MeshInstance3D.new()
	skinned.name = "Skinned"
	var count := int(c.count)
	var t: Vector3 = c.tangent
	var w := float(c.w)
	if count > 0:
		var skeleton := Skeleton3D.new()
		skeleton.name = "Skeleton"
		left.add_child(skeleton)
		skeleton.add_bone("Synthetic")
		skeleton.set_bone_rest(0, Transform3D.IDENTITY)
		skeleton.set_bone_pose_scale(0, c.scale)
		skeleton.keep_volume = bool(c.keep_volume)
		skeleton.force_update_all_bone_transforms()
		a = skeleton.get_bone_global_pose(0).basis
		var skin := Skin.new()
		skin.add_bind(0,Transform3D.IDENTITY)
		skinned.mesh = make_quad(t,w,count,Basis.IDENTITY,false)
		skinned.skin = skin
		left.add_child(skinned)
		skinned.skeleton = NodePath("../Skeleton")
		var skin_mesh := skinned.mesh as ArrayMesh
		check(((skin_mesh.surface_get_format(0) & Mesh.ARRAY_FLAG_USE_8_BONE_WEIGHTS) != 0) == (count == 8), String(c.name)+" influence flag")
	else:
		left.add_child(skinned)
		skinned.mesh = make_quad(t,w,0,Basis.IDENTITY,false)
	var reference := MeshInstance3D.new()
	reference.name = "StaticReference"
	reference.position = Vector3.ZERO
	reference.mesh = make_quad(t,w,0,a,true)
	v.add_child(reference)
	var exp_a: Vector3 = c.scale
	var expected_det := exp_a.x * exp_a.y * exp_a.z
	var actual_det := a.determinant()
	check(is_finite(actual_det) and signf(actual_det)==signf(expected_det) and absf(actual_det-expected_det)<=absf(expected_det)*0.001+0.000000000001, String(c.name)+" pose determinant mismatch")
	var normal := (a.inverse().transposed()*Vector3(0,0,1)).normalized()
	var tangent := (a*t).normalized()
	var handedness := w * (-1.0 if a.determinant()<0.0 else 1.0)
	var bitangent := normal.cross(tangent).normalized()*handedness
	var dom := 0 if absf(bitangent.x)>absf(bitangent.y) else 1
	var expected_sign := signf(bitangent[dom])
	var diagnostic := await sample_pair(v, skinned, reference, materials[0])
	var lit := await sample_pair(v, skinned, reference, materials[1])
	var diffuse := await sample_pair(v, skinned, reference, materials[2])
	v.queue_free()
	await process_frame
	if diagnostic.is_empty() or lit.is_empty() or diffuse.is_empty():
		check(false,String(c.name)+" empty readback")
		return {"name": c.name, "error":"empty readback"}
	for result in [diagnostic,lit,diffuse]:
		check(float(result.reference_repeat.mae)==0.0,String(c.name)+" temporal reference drift")
	var delta := float(diagnostic.skin.mean_rgb[dom])-float(diagnostic.reference.mean_rgb[dom])
	var expects_mismatch := bool(c.get("baseline_mismatch",false))
	var expects_match := bool(c.get("match_always",false)) or (enabled and bool(c.get("corrected",false)))
	# Interior diagnostic direction, not absolute sRGB/tonemap colors.
	if expects_match:
		check(float(diagnostic.mae)<=2.0,String(c.name)+" expected frame match, got MAE "+str(diagnostic.mae))
		check(float(lit.mae)<=3.0,String(c.name)+" expected actual normal-map match, got MAE "+str(lit.mae))
		check(float(diffuse.mae)<=3.0,String(c.name)+" expected diffuse-only normal-map match, got MAE "+str(diffuse.mae))
	elif expects_mismatch and not enabled:
		check(delta*expected_sign < -20.0,String(c.name)+" expected baseline green-lobe reversal")
		check(float(lit.mae)>5.0,String(c.name)+" expected actual normal-map mismatch")
		check(float(diffuse.mae)>5.0,String(c.name)+" expected diffuse-only normal-map mismatch")
	return {"name": c.name, "count":count, "keep_volume":bool(c.keep_volume), "det":a.determinant(), "matrix":[[a.x.x,a.y.x,a.z.x],[a.x.y,a.y.y,a.z.y],[a.x.z,a.y.z,a.z.z]], "expected_b":[bitangent.x,bitangent.y,bitangent.z],"dominant_axis":dom,"expected_sign":expected_sign,"signed_debug_delta":delta*expected_sign,"diagnostic":diagnostic,"lit":lit,"diffuse":diffuse}

func _run() -> void:
	if RenderingServer.get_rendering_device() == null:
		printerr("A real RenderingDevice is required. Do not use a dummy headless renderer.")
		quit(2)
		return
	enabled = bool(ProjectSettings.get_setting(SETTING,false))
	var mode := "on" if enabled else "off"
	var materials := make_materials()
	var cases := [
		{"name":"proper4","count":4,"scale":Vector3(1,.8,1),"tangent":Vector3.RIGHT,"w":1.0,"keep_volume":false,"match_always":true},
		{"name":"reflected4","count":4,"scale":Vector3(1,-1,1),"tangent":Vector3.RIGHT,"w":1.0,"keep_volume":false,"corrected":true,"baseline_mismatch":true},
		{"name":"reflected8_negative_w","count":8,"scale":Vector3(1,-1,1),"tangent":Vector3.RIGHT,"w":-1.0,"keep_volume":false,"corrected":true,"baseline_mismatch":true},
		{"name":"reflected8_encoder_seam","count":8,"scale":Vector3(1,-1,1),"tangent":Vector3.UP,"w":-1.0,"keep_volume":false,"corrected":true,"baseline_mismatch":true},
		{"name":"near_singular_refused8","count":8,"scale":Vector3(1,-1,pow(2.0,-24.0)),"tangent":Vector3.RIGHT,"w":1.0,"keep_volume":false},
		{"name":"keep_volume_reflected4","count":4,"scale":Vector3(1,-1,1),"tangent":Vector3.RIGHT,"w":1.0,"keep_volume":true},
		{"name":"no_skeleton","count":0,"scale":Vector3.ONE,"tangent":Vector3.RIGHT,"w":1.0,"keep_volume":false,"match_always":true}
	]
	var rows: Array = []
	for c in cases:
		rows.append(await run_case(c,materials))
	var summary := {"schema":1,"setting_present":ProjectSettings.has_setting(SETTING),"enabled":enabled,"mode":mode,"renderer":RenderingServer.get_current_rendering_method(),"adapter":RenderingServer.get_video_adapter_name(),"rows":rows,"failures":failures}
	print("MATHDOT_POSED_TANGENT_JSON ",JSON.stringify(summary))
	quit(0 if failures.is_empty() else 1)
