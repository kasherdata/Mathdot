extends SceneTree
const F = preload("res://fixtures.gd")
var checks := 0
var failures := 0

func ck(v: bool, message: String) -> void:
	checks += 1
	if not v:
		failures += 1
		if failures < 40:
			printerr("FAIL ",message)

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	var reference_only := "--reference-only" in OS.get_cmdline_user_args()
	if not reference_only and not ClassDB.class_exists("MathdotOutfitFitting"):
		printerr("Native MathdotOutfitFitting missing; pass --reference-only only to test the stock fixture")
		quit(2)
		return
	var fitter = null if reference_only else ClassDB.instantiate("MathdotOutfitFitting")
	var source := F.body()
	var sa := source.surface_get_arrays(0)
	ck(sa.size()==Mesh.ARRAY_MAX,"native source body arrays")
	var expected_cases:=0
	var max_position_error:=0.0
	var max_weight_error:=0.0
	var max_rigid_error:=0.0
	for width in [4,8]:
		var f := F.garment_and_recipe(source,width)
		var garment: ArrayMesh = f.mesh
		var recipe: Dictionary = f.recipe
		var originals := []
		for k in range(3):
			originals.push_back(garment.surface_get_arrays(k).duplicate(true))
		for w in [0.8,1.0,1.2]:
			for h in [0.8,1.0,1.2]:
				var target := F.body(w,h)
				var ta := target.surface_get_arrays(0)
				var mesh: ArrayMesh
				if not reference_only:
					var r: Dictionary = fitter.fit(source,target,garment,recipe)
					ck(r.get("ok",false),"native fit %s" % r.get("reason",""))
					if not r.get("ok",false):
						continue
					mesh=r.mesh
					ck(r.vertex_count==26 and r.rigid_vertices==8 and r.max_dropped_mass<=0.005,"native counters")
					ck(mesh.get_surface_count()==3,"native ordinary ArrayMesh")
				for si in range(3):
					var ga: Array = originals[si]
					var gp: PackedVector3Array=ga[Mesh.ARRAY_VERTEX]
					var expected := PackedVector3Array()
					for j in range(gp.size()):
						var e := F.expected_vertex(sa,ta,ga,recipe,si,j)
						var ew := F.expected_weight(ta,recipe,si,j)
						expected.push_back(e)
						ck(e.is_finite() and abs(ew[0]+ew[1]+ew[2]-1.0)<0.00001,"reference finite and normalized")
						if w==1.0 and h==1.0:
							ck(e.distance_to(gp[j])<0.0003,"identity correspondence")
					if si>0:
						for j in range(gp.size()):
							for k in range(gp.size()):
								ck(abs(expected[j].distance_to(expected[k])-gp[j].distance_to(gp[k]))<0.000001,"reference rigid plate pairwise distance")
					else:
						ck(expected[0].distance_to(expected[16])<1e-8 and expected[1].distance_to(expected[17])<1e-8,"expected UV seam closed")
					if reference_only:
						continue
					var out := mesh.surface_get_arrays(si)
					ck(mesh.surface_get_name(si)==garment.surface_get_name(si),"name continuity")
					ck(mesh.surface_get_material(si)==garment.surface_get_material(si),"same material resource")
					for attribute in [Mesh.ARRAY_INDEX,Mesh.ARRAY_TEX_UV,Mesh.ARRAY_TEX_UV2,Mesh.ARRAY_COLOR]:
						ck(out[attribute]==ga[attribute],"index/UV/color preservation %s" % attribute)
					var op: PackedVector3Array=out[Mesh.ARRAY_VERTEX]
					var normal: PackedVector3Array=out[Mesh.ARRAY_NORMAL]
					var tangents: PackedFloat32Array=out[Mesh.ARRAY_TANGENT]
					var ob: PackedInt32Array=out[Mesh.ARRAY_BONES]
					var ow: PackedFloat32Array=out[Mesh.ARRAY_WEIGHTS]
					ck(ob.size()==gp.size()*width and ow.size()==ob.size(),"actual skin array width")
					ck(tangents.size()==gp.size()*4,"fitted tangent size")
					for j in range(gp.size()):
						var err := op[j].distance_to(expected[j])
						max_position_error=maxf(max_position_error,err)
						ck(err<0.00002,"fit position in native buffer")
						var ew := F.expected_weight(ta,recipe,si,j)
						var got := PackedFloat32Array([0,0,0])
						for k in range(width):
							ck(ob[j*width+k]>=0 and ob[j*width+k]<3 and ow[j*width+k]>=0,"actual mapped bind range")
							if ob[j*width+k]>=0 and ob[j*width+k]<3:
								got[ob[j*width+k]]+=ow[j*width+k]
						for k in range(3):
							max_weight_error=maxf(max_weight_error,absf(got[k]-ew[k]))
							ck(absf(got[k]-ew[k])<0.00008,"native weight matches barycentric oracle")
						var tangent:=Vector3(tangents[4*j],tangents[4*j+1],tangents[4*j+2])
						ck(absf(normal[j].length()-1)<0.0002 and absf(tangent.length()-1)<0.0002 and absf(tangent.dot(normal[j]))<0.0003,"native tangent frame")
						ck(absf(absf(tangents[4*j+3])-1)<0.0001,"native tangent sign")
						if si>0:
							for k in range(gp.size()):
								var rigid_err:=absf(op[j].distance_to(op[k])-gp[j].distance_to(gp[k]))
								max_rigid_error=maxf(max_rigid_error,rigid_err)
								ck(rigid_err<0.00001,"actual rigid distances")
					if si==0:
						ck(op[0]==op[16] and op[1]==op[17],"closed native UV seam")
						ck(normal[0]==normal[16] and normal[1]==normal[17],"smooth seam preserved")
					ck(garment.surface_get_arrays(si)==ga,"source garment resource immutable")
				ck(source.surface_get_arrays(0)==sa,"source body immutable")
				expected_cases+=1
				if not reference_only and width==8 and w==1.2 and h==0.8:
					var path := "user://mathdot_outfit_stage1_fixture.tres"
					ck(ResourceSaver.save(mesh,path)==OK,"save ordinary mesh")
					var reloaded:=ResourceLoader.load(path,"ArrayMesh",ResourceLoader.CACHE_MODE_IGNORE) as ArrayMesh
					ck(reloaded!=null and reloaded.get_surface_count()==3,"ordinary mesh reload")
					if reloaded!=null:
						for i in range(3):
							ck(reloaded.surface_get_arrays(i)==mesh.surface_get_arrays(i),"reloaded native arrays unchanged")
		if not reference_only:
			var bad := recipe.duplicate(true)
			bad.erase("surface_maps")
			refuse(fitter.fit(source,source,garment,bad),"missing surface map")
			bad=recipe.duplicate(true)
			bad.target_bind_map=PackedInt32Array([2,2,1])
			refuse(fitter.fit(source,source,garment,bad),"noninjective bind map")
			bad=recipe.duplicate(true)
			var rr: PackedInt32Array=bad.target_face_regions.duplicate()
			rr[0]=999
			bad.target_face_regions=rr
			refuse(fitter.fit(source,source,garment,bad),"mismatched face regions")
			bad=recipe.duplicate(true)
			bad.rigid_groups[0].offset=0.21
			refuse(fitter.fit(source,source,garment,bad),"inconsistent rigid anchor")
			var inverted := F.body(-1.0,1.0)
			refuse(fitter.fit(source,inverted,garment,recipe),"inverted body")
			var lod := ArrayMesh.new()
			var a: Array=originals[0]
			lod.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a,[],{0.1:PackedInt32Array([0,2,1])})
			refuse(fitter.fit(source,source,lod,recipe),"unsupported LOD")
			var morph := ArrayMesh.new()
			morph.add_blend_shape("Unsupported")
			refuse(fitter.fit(source,source,morph,recipe),"unsupported blendshape")
	print("OUTFIT_STAGE1_NATIVE" if not reference_only else "OUTFIT_STAGE1_REFERENCE_ONLY", " checks=",checks," failures=",failures," cases=",expected_cases," max_position_error=",max_position_error," max_weight_error=",max_weight_error," max_rigid_error=",max_rigid_error)
	quit(0 if failures==0 and expected_cases==18 else 1)

func refuse(r: Dictionary,message: String) -> void:
	ck(not r.get("ok",true) and not r.has("mesh") and r.has("reason"),message)
