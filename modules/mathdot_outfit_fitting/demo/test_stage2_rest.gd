extends SceneTree
var checks:=0
var failures:=0
const VERTS: Array[Vector3]=[Vector3(-1,-1,-1),Vector3(1,-1,-1),Vector3(1,1,-1),Vector3(-1,1,-1),Vector3(-1,-1,1),Vector3(1,-1,1),Vector3(1,1,1),Vector3(-1,1,1)]
const FACES:Array[Vector3i]=[Vector3i(0,2,3),Vector3i(0,1,2),Vector3i(4,6,5),Vector3i(4,7,6),Vector3i(0,7,4),Vector3i(0,3,7),Vector3i(1,6,2),Vector3i(1,5,6),Vector3i(0,5,1),Vector3i(0,4,5),Vector3i(3,6,7),Vector3i(3,2,6)]
func _initialize()->void:
	call_deferred("run")
func ck(ok:bool,message:String)->void:
	checks+=1
	if not ok:
		failures+=1
		printerr("FAIL ",message)
func arrays(p:PackedVector3Array,ix:PackedInt32Array)->Array:
	var a:=[]
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX]=p
	a[Mesh.ARRAY_INDEX]=ix
	return a
func mesh(p:PackedVector3Array,ix:PackedInt32Array)->ArrayMesh:
	var m:=ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays(p,ix))
	return m
func cube(open:=false,inverted:=false)->ArrayMesh:
	var ix:=PackedInt32Array()
	for i in range(FACES.size()-(1 if open else 0)):
		var f:=FACES[i]
		ix.append_array(PackedInt32Array([f.x,f.z,f.y] if inverted else [f.x,f.y,f.z]))
	return mesh(PackedVector3Array(VERTS),ix)
func split_cube()->Dictionary:
	var m:=ArrayMesh.new()
	var ids:=PackedInt32Array()
	for f in FACES:
		m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays(PackedVector3Array([VERTS[f.x],VERTS[f.y],VERTS[f.z]]),PackedInt32Array([0,1,2])))
		ids.append_array(PackedInt32Array([f.x,f.y,f.z]))
	return {"mesh":m,"ids":ids}
func layer(h:float)->Dictionary:
	var f:=FACES[2]
	var bary:=PackedVector3Array([Vector3(.6,.2,.2),Vector3(.2,.6,.2),Vector3(.2,.2,.6)])
	var p:=PackedVector3Array()
	for b:Vector3 in bary:
		p.push_back(VERTS[f.x]*b.x+VERTS[f.y]*b.y+VERTS[f.z]*b.z+Vector3(0,0,h))
	return {"mesh":mesh(p,PackedInt32Array([0,1,2])),"charts":[{"body_face":2,"region":2,"bary":bary,"offset":PackedFloat32Array([h,h,h])}]}
func refuse(r:Dictionary,message:String)->void:
	ck(not r.get("ok",true) and r.has("reason") and not r.has("mesh"),message)
func run()->void:
	if not ClassDB.class_exists("MathdotOutfitRestQA"):
		printerr("Native MathdotOutfitRestQA missing; no substitute pass")
		quit(2)
		return
	var qa=ClassDB.instantiate("MathdotOutfitRestQA")
	var b:=cube()
	var before:=b.surface_get_arrays(0).duplicate(true)
	var regions:=PackedInt32Array()
	for j in range(12): regions.push_back(j)
	var recipe:Dictionary={"body_face_regions":regions,"body_gap":.005,"layer_gap":.005,"chart_gap":.005}
	var shirt:=layer(.02)
	var vest:=layer(.04)
	var coat:=layer(.06)
	var r:Dictionary=qa.audit(b,[shirt,vest,coat],recipe)
	ck(r.get("ok",false),"linked ordered rest QA: "+str(r.get("reason","")))
	ck(r.get("body_closed",false) and r.get("exterior_checked",false) and r.get("orientation_checked",false) and r.get("paired_chart_gap_certified",false),"scoped native report flags")
	ck(r.get("chart_pairs",0)==2 and r.get("exterior_components",0)==3 and r.get("contact_pairs",-1)==0 and r.get("unknown_pairs",-1)==0,"native report counts")
	ck(not r.has("mesh"),"QA is report-only")
	ck(b.surface_get_arrays(0)==before,"body immutable")
	var sb:=split_cube()
	var split_recipe:=recipe.duplicate(true)
	split_recipe.body_canonical_ids=sb.ids
	r=qa.audit(sb.mesh,[shirt,vest,coat],split_recipe)
	ck(r.get("ok",false),"explicit native multi-surface body seams: "+str(r.get("reason","")))
	refuse(qa.audit(sb.mesh,[shirt],recipe),"unwelded split body cannot certify closure")
	var ids:PackedInt32Array=sb.ids.duplicate()
	ids[1]=ids[0]
	split_recipe.body_canonical_ids=ids
	refuse(qa.audit(sb.mesh,[shirt],split_recipe),"seam cohort different positions refuses")
	refuse(qa.audit(b,[coat,shirt,vest],recipe),"swapped but separated layer order refuses")
	refuse(qa.audit(b,[shirt,shirt],recipe),"coincident layers refuse")
	var embedded:Dictionary={"mesh":mesh(PackedVector3Array([Vector3(-.1,-.1,0),Vector3(.1,-.1,0),Vector3(0,.1,0)]),PackedInt32Array([0,1,2]))}
	refuse(qa.audit(b,[embedded],recipe),"embedded island refuses")
	var outside:Dictionary={"mesh":mesh(PackedVector3Array([Vector3(-.1,-.1,1.2),Vector3(.1,-.1,1.2),Vector3(0,.1,1.2)]),PackedInt32Array([0,1,2]))}
	r=qa.audit(b,[outside],recipe)
	ck(r.get("ok",false) and r.get("exterior_checked",false) and not r.get("paired_chart_gap_certified",true) and not r.get("orientation_checked",true),"uncharted single layer only geometric QA")
	refuse(qa.audit(cube(false,true),[shirt],recipe),"inside-out closed body")
	var open_recipe:=recipe.duplicate(true)
	var open_regions:=regions.duplicate()
	open_regions.resize(11)
	open_recipe.body_face_regions=open_regions
	refuse(qa.audit(cube(true),[shirt],open_recipe),"open body no inside/outside certificate")
	var wrong:=vest.duplicate(true)
	wrong.charts[0].region=999
	refuse(qa.audit(b,[shirt,wrong],recipe),"wrong chart region")
	wrong=vest.duplicate(true)
	wrong.charts=[]
	refuse(qa.audit(b,[shirt,wrong],recipe),"missing matched chart")
	var tiny:=recipe.duplicate()
	tiny.max_nodes=1
	r=qa.audit(b,[shirt,vest],tiny)
	ck(not r.get("ok",true) and r.get("budget_exhausted",false),"budget refusal")
	refuse(qa.audit(b,[shirt],{"body_face_regions":regions,"body_gap":-1}),"negative margin")
	var excessive:=PackedVector3Array()
	excessive.resize(250001)
	excessive[0]=Vector3(0,0,2);excessive[1]=Vector3(0,1,2);excessive[2]=Vector3(1,0,2)
	var oversized:=mesh(excessive,PackedInt32Array([0,1,2]))
	ck(oversized.surface_get_array_len(0)==250001,"actual native oversize control")
	refuse(qa.audit(b,[{"mesh":oversized}],recipe),"native mesh count cap")

	print("OUTFIT_STAGE2_REST_NATIVE checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
