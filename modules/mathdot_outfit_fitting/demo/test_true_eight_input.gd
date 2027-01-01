extends SceneTree
const F = preload("res://fixtures.gd")
var checks := 0
var failures := 0

func ck(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		if failures <= 20:
			printerr("FAIL ", label)

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	if not ClassDB.class_exists("MathdotOutfitFitting"):
		printerr("Linked MathdotOutfitFitting required")
		quit(2)
		return
	var fitter = ClassDB.instantiate("MathdotOutfitFitting")
	var src := F.body()
	var fixture := F.garment_and_recipe(src, 8)
	var garment: ArrayMesh = fixture.mesh
	var recipe: Dictionary = fixture.recipe.duplicate(true)
	var perm := PackedInt32Array([5,2,7,0,4,1,6,3])
	recipe.target_bind_map = perm
	recipe.destination_bind_count = 8
	recipe.max_dropped_mass = 0.005
	var target_raw := F.body_arrays(1.2, 0.8)
	var tb := PackedInt32Array()
	var tw := PackedFloat32Array()
	var bottom := PackedFloat32Array([.31,.21,.15,.11,.08,.06,.05,.03])
	var top := PackedFloat32Array([.03,.06,.08,.11,.16,.18,.17,.21])
	var vp: PackedVector3Array = target_raw[Mesh.ARRAY_VERTEX]
	for i in range(vp.size()):
		tb.append_array(PackedInt32Array([0,1,2,3,4,5,6,7]))
		tw.append_array(bottom if i < F.SIDES else top)
	target_raw[Mesh.ARRAY_BONES] = tb
	target_raw[Mesh.ARRAY_WEIGHTS] = tw
	var target := ArrayMesh.new()
	target.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, target_raw, [], {}, Mesh.ARRAY_FLAG_USE_8_BONE_WEIGHTS)
	if target.get_surface_count() != 1:
		printerr("Target eight-wide native mesh construction failed")
		quit(1)
		return
	ck((target.surface_get_format(0) & Mesh.ARRAY_FLAG_USE_8_BONE_WEIGHTS) != 0, "true eight-wide input flag")
	var native := target.surface_get_arrays(0)
	var ni: PackedInt32Array = native[Mesh.ARRAY_INDEX]
	var nb: PackedInt32Array = native[Mesh.ARRAY_BONES]
	var nw: PackedFloat32Array = native[Mesh.ARRAY_WEIGHTS]
	ck(nb.size() == vp.size()*8 and nw.size() == nb.size(), "native target eight-slot arrays")
	if nb.size() != vp.size()*8 or nw.size() != nb.size():
		quit(1)
		return
	for i in range(vp.size()):
		var input_sum := 0.0
		var seen := {}
		for j in range(8):
			var slot := nb[i*8+j]
			ck(slot>=0 and slot<8 and not seen.has(slot) and nw[i*8+j]>0.0, "all eight active input slots")
			seen[slot]=true
			input_sum += nw[i*8+j]
		ck(absf(input_sum-1.0) < .0002, "input native UNORM16 norm")
	var strict4 := recipe.duplicate(true)
	strict4.max_influences = 4
	var bad: Dictionary = fitter.fit(src,target,garment,strict4)
	ck(not bad.get("ok",true) and not bad.has("mesh") and bad.get("reason","") == "target skin influence truncation exceeds budget", "strict4 refuses actual dropped mass")
	var good: Dictionary = fitter.fit(src,target,garment,recipe)
	ck(good.get("ok",false), "true eight input / output: %s" % good.get("reason",""))
	if not good.get("ok",false):
		quit(1)
		return
	var mesh: ArrayMesh = good.mesh
	ck(mesh.get_surface_count()==3 and good.vertex_count==26 and good.rigid_vertices==8 and absf(good.max_dropped_mass)<1e-12, "native result counters")
	if mesh.get_surface_count()!=3:
		quit(1)
		return
	var max_error := 0.0
	for si in range(3):
		var map: Dictionary = recipe.surface_maps[si]
		var a := mesh.surface_get_arrays(si)
		var ob: PackedInt32Array = a[Mesh.ARRAY_BONES]
		var ow: PackedFloat32Array = a[Mesh.ARRAY_WEIGHTS]
		var count: int = map.face.size()
		ck((mesh.surface_get_format(si) & Mesh.ARRAY_FLAG_USE_8_BONE_WEIGHTS)!=0 and ob.size()==count*8 and ow.size()==ob.size(), "true native eight output format")
		if ob.size()!=count*8 or ow.size()!=ob.size():
			quit(1)
			return
		for v in range(count):
			var expected := PackedFloat32Array([0,0,0,0,0,0,0,0])
			var gi: int = map.rigid_group[v]
			if gi>=0:
				var source_slot: int = recipe.rigid_groups[gi].body_bind
				expected[perm[source_slot]]=1.0
			else:
				var face: int = map.face[v]
				var bary: Vector3 = map.bary[v]
				bary /= bary.x+bary.y+bary.z
				for corner in range(3):
					var vi := ni[3*face+corner]
					var row_sum := 0.0
					for j in range(8):
						row_sum+=nw[vi*8+j]
					for j in range(8):
						expected[perm[nb[vi*8+j]]] += bary[corner]*nw[vi*8+j]/row_sum
			var got := PackedFloat32Array([0,0,0,0,0,0,0,0])
			var total := 0.0
			var active := 0
			for j in range(8):
				var slot := ob[v*8+j]
				var weight := ow[v*8+j]
				ck(slot>=0 and slot<8 and weight>=0.0, "output slot/weight range")
				if slot>=0 and slot<8:
					got[slot]+=weight
				total+=weight
				if weight>0.0:
					active+=1
			ck(absf(total-1.0)<.0002 and active==(1 if gi>=0 else 8), "normalized eight flex / one rigid")
			for slot in range(8):
				var e:=absf(expected[slot]-got[slot])
				max_error=maxf(max_error,e)
				ck(e<.00008, "decoded weights match permuted oracle")
	if "--pose" in OS.get_cmdline_user_args():
		if DisplayServer.get_name()=="headless" or RenderingServer.get_current_rendering_method()!="forward_plus":
			printerr("Pose regression requires a real Forward+ rendering backend")
			quit(2)
			return
		await check_pose(mesh,perm)
	print("OUTFIT_TRUE_EIGHT_INPUT checks=",checks," failures=",failures," max_weight_error=",max_error)
	quit(0 if failures==0 else 1)

# CPU mesh bake reads the renderer-owned skeleton transforms. This is NOT
# a GPU-skinned vertex readback; the separate showcase images are actual Forward+.
func check_pose(mesh: ArrayMesh,perm: PackedInt32Array) -> void:
	var node:=Node3D.new()
	root.add_child(node)
	var sk:=Skeleton3D.new()
	sk.name="Rig"
	var shifts:=PackedVector3Array()
	for i in range(8):
		var b:=sk.add_bone("Bind_%d" % i)
		sk.set_bone_rest(b,Transform3D.IDENTITY)
		shifts.append(Vector3(.003*(i-3), .002*((i*3)%5), -.0025*(i%4)))
		sk.set_bone_pose_position(b,shifts[i])
	node.add_child(sk)
	var inverse:=PackedInt32Array([0,0,0,0,0,0,0,0])
	for source_slot in range(8):
		inverse[perm[source_slot]]=source_slot
	var skin:=Skin.new()
	for dest_slot in range(8):
		skin.add_bind(inverse[dest_slot],Transform3D.IDENTITY)
	var mi:=MeshInstance3D.new()
	mi.mesh=mesh
	node.add_child(mi)
	mi.skeleton=NodePath("../Rig")
	mi.skin=skin
	var cam:=Camera3D.new()
	node.add_child(cam)
	cam.position=Vector3(0,1.2,3)
	cam.look_at(Vector3(0,1.2,0),Vector3.UP)
	cam.current=true
	sk.force_update_all_bone_transforms()
	for i in range(5):
		await process_frame
		await RenderingServer.frame_post_draw
	var baked:=mi.bake_mesh_from_current_skeleton_pose()
	ck(baked!=null,"renderer-owned pose CPU bake")
	if baked==null:
		return
	ck(baked.get_surface_count()==mesh.get_surface_count(),"pose source surface count")
	if baked.get_surface_count()!=mesh.get_surface_count():
		return
	var max_error:=0.0
	var n:=0
	for si in range(mesh.get_surface_count()):
		var a:=mesh.surface_get_arrays(si)
		var p:=baked.surface_get_arrays(si)
		var original:PackedVector3Array=a[Mesh.ARRAY_VERTEX]
		var posed:PackedVector3Array=p[Mesh.ARRAY_VERTEX]
		var bones:PackedInt32Array=a[Mesh.ARRAY_BONES]
		var weights:PackedFloat32Array=a[Mesh.ARRAY_WEIGHTS]
		ck(posed.size()==original.size(),"native posed array size")
		if posed.size()!=original.size():
			return
		for j in range(original.size()):
			var expected:=Vector3.ZERO
			var total:=0.0
			for k in range(8):
				var slot:=bones[j*8+k]
				var weight:=weights[j*8+k]
				if slot<0 or slot>=8:
					ck(false,"pose input bind range")
					return
				expected+=(original[j]+shifts[inverse[slot]])*weight
				total+=weight
			expected+=original[j]*(1.0-total)
			var error:=posed[j].distance_to(expected)
			max_error=maxf(max_error,error)
			ck(error<.0002,"eight-influence CPU pose with permuted Skin")
			n+=1
	ck(n==26,"all eight-input fixture vertices posed")
	print("OUTFIT_TRUE_EIGHT_POSE vertices=",n," max_error_m=",max_error)
