extends SceneTree
const FACES:Array[Vector3i]=[Vector3i(0,2,3),Vector3i(0,1,2),Vector3i(4,6,5),Vector3i(4,7,6),Vector3i(0,7,4),Vector3i(0,3,7),Vector3i(1,6,2),Vector3i(1,5,6),Vector3i(0,5,1),Vector3i(0,4,5),Vector3i(3,6,7),Vector3i(3,2,6)]
const CO: Array[Vector3]=[Vector3(-1,-1,-1),Vector3(1,-1,-1),Vector3(1,1,-1),Vector3(-1,1,-1),Vector3(-1,-1,1),Vector3(1,-1,1),Vector3(1,1,1),Vector3(-1,1,1)]
const BARY: Array[Vector3]=[Vector3(.6,.2,.2),Vector3(.4,.4,.2),Vector3(.2,.4,.4),Vector3(.4,.2,.4)]
const TRIS:Array[Vector3i]=[Vector3i(0,1,3),Vector3i(1,2,3)]
var checks:=0
var failures:=0
func _initialize()->void:
	call_deferred("run")
func ck(ok:bool,s:String)->void:
	checks+=1
	if not ok:
		failures+=1
		printerr("FAIL ",s)
func array_data(v:PackedVector3Array,ix:PackedInt32Array)->Array:
	var a:Array=[]
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX]=v
	a[Mesh.ARRAY_INDEX]=ix
	return a
func body(scale:Vector3)->ArrayMesh:
	var v:=PackedVector3Array()
	var ix:=PackedInt32Array()
	var bones:=PackedInt32Array()
	var weights:=PackedFloat32Array()
	for p:Vector3 in CO:
		v.append(p*scale)
		bones.append_array(PackedInt32Array([0,1,0,0]))
		weights.append_array(PackedFloat32Array([.75,.25,0,0]))
	for f:Vector3i in FACES:
		ix.append_array(PackedInt32Array([f.x,f.y,f.z]))
	var a:=array_data(v,ix)
	a[Mesh.ARRAY_BONES]=bones
	a[Mesh.ARRAY_WEIGHTS]=weights
	var m:=ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a)
	return m
func regions()->PackedInt32Array:
	var r:=PackedInt32Array()
	for j in range(FACES.size()): r.append(j)
	return r
func frame(m:ArrayMesh,f:int)->Basis:
	var v:PackedVector3Array=m.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	var t:Vector3i=FACES[f]
	var x:Vector3=(v[t.y]-v[t.x]).normalized()
	var z:Vector3=(v[t.z]-v[t.x]).cross(v[t.y]-v[t.x]).normalized()
	return Basis(x,z.cross(x),z)
func anchor(m:ArrayMesh,f:int,b:Vector3,h:float)->Vector3:
	var v:PackedVector3Array=m.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	var t:Vector3i=FACES[f]
	return v[t.x]*b.x+v[t.y]*b.y+v[t.z]*b.z+frame(m,f).z*h
func recipe(maps:Array,groups:Array)->Dictionary:
	return {"source_face_regions":regions(),"target_face_regions":regions(),"surface_maps":maps,"rigid_groups":groups,"target_bind_map":PackedInt32Array([1,0]),"destination_bind_count":2,"max_influences":4,"max_dropped_mass":.005,"source_match_tolerance":.0001,"max_rigid_radius":.15}
func layer(src:ArrayMesh,h:float,f:int=2)->Dictionary:
	var g:=ArrayMesh.new()
	var maps:Array=[]
	var ids:=PackedInt32Array()
	for tri:Vector3i in TRIS:
		var b:=PackedVector3Array([BARY[tri.x],BARY[tri.y],BARY[tri.z]])
		var v:=PackedVector3Array()
		for k:Vector3 in b: v.append(anchor(src,f,k,h))
		var a:=array_data(v,PackedInt32Array([0,1,2]))
		a[Mesh.ARRAY_TEX_UV]=PackedVector2Array([Vector2(0,0),Vector2(1,0),Vector2(0,1)])
		a[Mesh.ARRAY_NORMAL]=PackedVector3Array([frame(src,f).z,frame(src,f).z,frame(src,f).z])
		g.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a)
		g.surface_set_name(g.get_surface_count()-1,"panel_%d" % g.get_surface_count())
		var mat:=StandardMaterial3D.new()
		g.surface_set_material(g.get_surface_count()-1,mat)
		maps.append({"face":PackedInt32Array([f,f,f]),"bary":b,"offset":PackedFloat32Array([h,h,h]),"region":PackedInt32Array([f,f,f]),"rigid_group":PackedInt32Array([-1,-1,-1])})
		ids.append_array(PackedInt32Array([tri.x,tri.y,tri.z]))
	return {"garment":g,"fit_recipe":recipe(maps,[]),"canonical_ids":ids}
func plate(src:ArrayMesh,h:float)->Dictionary:
	var g:=ArrayMesh.new()
	var b:=Vector3(.3,.3,.4)
	var f:=2
	var base:=anchor(src,f,b,h)
	var basis:=frame(src,f)
	var v:=PackedVector3Array()
	for p:Vector3 in [Vector3(-.02,-.015,0),Vector3(-.02,.015,0),Vector3(.02,-.015,0),Vector3(.02,.015,0)]: v.append(base+basis*p)
	var a:=array_data(v,PackedInt32Array([0,1,2,2,1,3]))
	a[Mesh.ARRAY_TEX_UV]=PackedVector2Array([Vector2(0,0),Vector2(0,1),Vector2(1,0),Vector2(1,1)])
	a[Mesh.ARRAY_NORMAL]=PackedVector3Array([basis.z,basis.z,basis.z,basis.z])
	g.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a)
	var mp:Dictionary={"face":PackedInt32Array([f,f,f,f]),"bary":PackedVector3Array([b,b,b,b]),"offset":PackedFloat32Array([h,h,h,h]),"region":PackedInt32Array([f,f,f,f]),"rigid_group":PackedInt32Array([0,0,0,0])}
	var grp:Dictionary={"face":f,"bary":b,"offset":h,"region":f,"body_bind":0}
	return {"garment":g,"fit_recipe":recipe([mp],[grp]),"canonical_ids":PackedInt32Array([0,1,2,3])}
func refuse(r:Dictionary,msg:String)->void:
	ck(not r.get("ok",true) and r.has("reason") and not r.has("meshes") and not r.has("mesh"),msg+": "+str(r.get("reason","missing reason")))
func snapshot(g:ArrayMesh)->Array:
	var a:Array=[]
	for s in range(g.get_surface_count()): a.append(g.surface_get_arrays(s).duplicate(true))
	return a
func run()->void:
	if not ClassDB.class_exists("MathdotOutfitFitting"):
		printerr("Native fitting class absent")
		quit(2)
		return
	var fit:Object=ClassDB.instantiate("MathdotOutfitFitting")
	if not fit.has_method("fit_layered"):
		printerr("Native fit_layered absent")
		quit(2)
		return
	var src:=body(Vector3(.2,.2,.2))
	var tgt:=body(Vector3(.224,.184,.214))
	var inner:=layer(src,.002)
	var outer:=layer(src,.004)
	var inputs:Array=[inner,outer]
	var s0:=snapshot(src)
	var t0:=snapshot(tgt)
	var gi:=snapshot(inner.garment)
	var go:=snapshot(outer.garment)
	var rec0:Dictionary=inner.fit_recipe.duplicate(true)
	var rec1:Dictionary=outer.fit_recipe.duplicate(true)
	var q:Dictionary={"body_face_regions":regions(),"body_gap":.005,"layer_gap":.005,"chart_gap":.005,"match_tolerance":.0001}
	var rot:=Basis(Vector3(0,0,-1),Vector3(0,1,0),Vector3(1,0,0))
	var moved:=Transform3D(rot,Vector3(.03,-.05,.07))
	var p:Dictionary={"step_m":.002,"max_addition_m":.024,"max_candidates":16,"max_audits":64,"pose_transforms":[[Transform3D.IDENTITY,Transform3D.IDENTITY],[moved,moved]]}
	var r:Dictionary=fit.call("fit_layered",src,tgt,inputs,q,p)
	ck(r.get("ok",false),"linked matched-layer adjustment: "+str(r.get("reason","")))
	if r.get("ok",false):
		var meshes:Array=r.get("meshes",[])
		var adds:PackedFloat32Array=r.get("offset_additions",PackedFloat32Array())
		ck(meshes.size()==2 and adds.size()==2,"two output meshes and offsets")
		ck(r.get("rest_audit",{}).get("paired_chart_gap_certified",false),"rest matched chart certificate")
		var poses:Array=r.get("pose_audits",[])
		ck(poses.size()==2,"two actual native CPU-LBS pose audits")
		for z:Dictionary in poses: ck(z.get("ok",false) and not z.get("paired_chart_gap_certified",true),"pose geometry scoped report")
		if meshes.size()==2 and adds.size()==2:
			ck(adds[0]>0 and adds[1]>0,"both offsets increased")
			var minimum_heights:Array[float]=[]
			for l in range(2):
				ck(adds[l]<=.024001 and absf(adds[l]/.002-roundf(adds[l]/.002))<1e-4,"bounded offset grid")
				var m:ArrayMesh=meshes[l]
				var orig:ArrayMesh=inputs[l].garment
				ck(m.get_surface_count()==2,"both panels retained")
				var hmin:=INF
				var cohort:Dictionary={}
				var ids:PackedInt32Array=inputs[l].canonical_ids
				for si in range(m.get_surface_count()):
					var a:Array=m.surface_get_arrays(si)
					var old:Array=orig.surface_get_arrays(si)
					var v:PackedVector3Array=a[Mesh.ARRAY_VERTEX]
					var w:PackedFloat32Array=a[Mesh.ARRAY_WEIGHTS]
					var j:PackedInt32Array=a[Mesh.ARRAY_BONES]
					var map:Dictionary=inputs[l].fit_recipe.surface_maps[si]
					ck(a[Mesh.ARRAY_INDEX]==old[Mesh.ARRAY_INDEX] and a[Mesh.ARRAY_TEX_UV]==old[Mesh.ARRAY_TEX_UV] and m.surface_get_material(si)==orig.surface_get_material(si),"index/UV/material preserved")
					for k in range(v.size()):
						var want:=anchor(tgt,2,map.bary[k],map.offset[k]+adds[l])
						ck(v[k].distance_to(want)<.000002,"independent target chart position")
						hmin=minf(hmin,v[k].z-.214)
						var canonical:int=ids[si*3+k]
						if cohort.has(canonical): ck(v[k]==cohort[canonical],"exact shared seam position")
						cohort[canonical]=v[k]
						var sums:PackedFloat32Array=PackedFloat32Array([0,0])
						for b in range(4):
							if w[k*4+b]>0: sums[j[k*4+b]]+=w[k*4+b]
						ck(absf(sums[0]-.25)<.00005 and absf(sums[1]-.75)<.00005,"independent reversed skin bind weights")
				minimum_heights.append(hmin)
			ck(minimum_heights[0]>.005 and minimum_heights[1]-minimum_heights[0]>.005,"independent planar clearance")
	var small:=p.duplicate(true)
	small.max_addition_m=.002
	refuse(fit.call("fit_layered",src,tgt,inputs,q,small),"insufficient addition budget")
	var mismatch:Array=[inner,layer(src,.004,0)]
	refuse(fit.call("fit_layered",src,tgt,mismatch,q,p),"different paired chart face")
	var wrong:Dictionary=outer.duplicate(true)
	wrong.canonical_ids=PackedInt32Array([0,1,3,1,2,2])
	refuse(fit.call("fit_layered",src,tgt,[inner,wrong],q,p),"invalid canonical seam")
	var scale_pose:=p.duplicate(true)
	var bad:=Transform3D(Basis(Vector3(2,0,0),Vector3(0,1,0),Vector3(0,0,1)),Vector3.ZERO)
	scale_pose.pose_transforms=[[bad,bad]]
	refuse(fit.call("fit_layered",src,tgt,inputs,q,scale_pose),"nonrigid pose refusal")
	var rigid:=plate(src,.002)
	var rr:Dictionary=fit.call("fit_layered",src,tgt,[rigid],q,p)
	ck(rr.get("ok",false),"single rigid plate: "+str(rr.get("reason","")))
	if rr.get("ok",false):
		var mm:Array=rr.get("meshes",[])
		ck(mm.size()==1,"one rigid mesh")
		if mm.size()==1:
			var a:Array=mm[0].surface_get_arrays(0)
			var vv:PackedVector3Array=a[Mesh.ARRAY_VERTEX]
			var ww:PackedFloat32Array=a[Mesh.ARRAY_WEIGHTS]
			var jj:PackedInt32Array=a[Mesh.ARRAY_BONES]
			var original:PackedVector3Array=rigid.garment.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
			for i in range(vv.size()):
				ck(vv[i].z-.214>.005,"rigid clearance")
				for k in range(i): ck(absf(vv[i].distance_to(vv[k])-original[i].distance_to(original[k]))<.000002,"rigid dimension preserved")
				var one:=0.0
				for k in range(4):
					if jj[i*4+k]==1: one+=ww[i*4+k]
				ck(absf(one-1.0)<.00001,"one-hot destination rigid bind")
	ck(snapshot(src)==s0 and snapshot(tgt)==t0 and snapshot(inner.garment)==gi and snapshot(outer.garment)==go,"inputs immutable")
	ck(inner.fit_recipe==rec0 and outer.fit_recipe==rec1,"recipes immutable")
	print("OUTFIT_STAGE2_LAYER_NATIVE checks=",checks," failures=",failures," scope=matched-planar-and-rigid-controls-only")
	quit(0 if failures==0 else 1)

