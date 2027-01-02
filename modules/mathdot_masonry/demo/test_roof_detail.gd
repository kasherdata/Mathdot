extends SceneTree
const R=preload("res://addons/mathdot_masonry/masonry_roof_detail.gd")
var checks:=0
var failures:=0
func ck(ok:bool,m:String)->void:
	checks+=1
	if not ok:
		failures+=1
		if failures<30:printerr("ROOF FAIL ",m)
func _initialize()->void:
	call_deferred("run")
func key(p:Vector3)->String:
	var q:=Vector3i((p*100000.0).round())
	return "%d,%d,%d"%[q.x,q.y,q.z]
func edge(a:Vector3,b:Vector3)->String:
	var x:=key(a);var y:=key(b)
	return x+"|"+y if x<y else y+"|"+x
func test(w:float,d:float,p:float,tw:float,tl:float,seed:int)->void:
	var m:=StandardMaterial3D.new();m.albedo_color=Color(.48,.22,.13);m.roughness=.88
	var r:=R.build(w,d,5.15,p,.20,.35,m,seed,tw,tl,.075,.018,1,128)
	ck(r.ok,"roof accepted "+str(r.get("error","")))
	if not r.ok:return
	ck(r.detail.parts.size()==2 and r.flat.parts.size()==2,"two slope pairs")
	ck(r.meta.tile_count*36==r.meta.roof_tile_triangles,"36 triangles/tile")
	ck(r.meta.chipped_eave_tiles>0 and r.meta.sunken_tiles>0,"variation")
	ck(r.meta.eave_overhang_max-r.meta.eave_overhang_min>.035,"meaningful varied edge")
	ck(r.meta.atlas_covered_pixels>r.meta.atlas_pixels/2 and r.meta.atlas_bytes>0,"atlas coverage")
	var pitch:=deg_to_rad(p)
	var length:float=(d*.5+.35)/cos(pitch)
	var ridge:float=5.15+d*.5*tan(pitch)+.20/cos(pitch)
	var total:=0
	for q in 2:
		var mesh:ArrayMesh=r.detail.parts[q].mesh
		var flat:ArrayMesh=r.flat.parts[q].mesh
		var arrays:Array=mesh.surface_get_arrays(0)
		var verts:PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
		var norms:PackedVector3Array=arrays[Mesh.ARRAY_NORMAL]
		var uv:PackedVector2Array=arrays[Mesh.ARRAY_TEX_UV]
		ck(verts.size()%108==0,"tile blocks")
		ck(verts.size()==norms.size() and verts.size()==uv.size(),"matching arrays")
		var dm:=mesh.surface_get_material(0) as StandardMaterial3D
		var fm:=flat.surface_get_material(0) as StandardMaterial3D
		ck(not dm.normal_enabled and fm.normal_enabled and dm.albedo_texture==fm.albedo_texture,"matched ordinary normal+pigment")
		var sign:float=-1.0 if q==0 else 1.0
		var down:=Vector3(0,-sin(pitch),sign*cos(pitch))
		var hi:float=-INF
		for a:Vector3 in verts:hi=maxf(hi,(a-Vector3(0,ridge,0)).dot(down))
		ck(hi>length+.03 and hi<length+.114,"physical eave beyond structural slab")
		for start in range(0,verts.size(),108):
			var edges:Dictionary={}
			var balance:Dictionary={}
			var volume:=0.0
			var o:Vector3=verts[start]
			for i in range(start,start+108,3):
				var a:Vector3=verts[i];var b:Vector3=verts[i+1];var c:Vector3=verts[i+2]
				var n:Vector3=(c-a).cross(b-a)
				ck(n.length_squared()>1e-14 and n.normalized().dot(norms[i])>.999,"clockwise outward triangle")
				volume+=(a-o).dot((b-o).cross(c-o))/6.0
				for pair:Array in [[a,b],[b,c],[c,a]]:
					var k:=edge(pair[0],pair[1])
					edges[k]=int(edges.get(k,0))+1
					balance[k]=int(balance.get(k,0))+(1 if key(pair[0])<key(pair[1]) else -1)
			for k:String in edges:ck(edges[k]==2 and balance[k]==0,"closed directed edge")
			ck(volume<-.00000001,"clockwise solid positive physical volume")
		total+=verts.size()/3
	ck(total==r.meta.roof_tile_triangles,"actual triangle budget")
	print("ROOF_META ",JSON.stringify(r.meta))
func run()->void:
	test(8,7,32,.48,.44,57)
	test(4,3,20,.48,.44,4)
	test(12,5,47,.60,.60,19)
	var bad:=StandardMaterial3D.new();bad.normal_enabled=true
	ck(not R.build(8,7,5.15,32,.2,.35,bad).ok,"rich input refused")
	ck(not R.build(30,30,5.15,32,.2,.35,StandardMaterial3D.new(),1,.25,.25).ok,"budget refusal")
	print("ROOF_REPAIR_CHECKS ",checks," failures ",failures)
	quit(0 if failures==0 else 1)

