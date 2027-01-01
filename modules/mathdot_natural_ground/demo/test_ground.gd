extends SceneTree
const Terrain=preload("res://addons/mathdot_natural_ground/terrain_baker.gd")
const Dressing=preload("res://addons/mathdot_natural_ground/decorative_ground.gd")
var checks:=0
var fails:=0
var max_solid:=0.0
var max_water:=0.0
var max_change:=0.0
var unique:=0
var contact_gain:=0.0
var total_rubble:=0
func check(ok:bool,msg:String)->void:
	checks+=1
	if not ok:
		fails+=1
		if fails<16:printerr("FAIL ",msg)
func _initialize()->void:call_deferred("run")
func run()->void:
	var patch_rects:=Dressing.contact_rects()
	for n:int in [25,49]:
		for seed_value:int in [41,92,205]:
			var h:=Terrain.make_heights(n,16.0,seed_value)
			var original:=h.duplicate()
			var result:=Terrain.erosion(h,n,50)
			check(result.ok,"erosion")
			if not result.ok:continue
			check(h==original,"source height unchanged")
			max_solid=maxf(max_solid,absf(result.solid_error))
			max_water=maxf(max_water,absf(result.water_error))
			max_change=maxf(max_change,result.max_change)
			check(absf(result.solid_error)<1e-8,"solid conservation")
			check(absf(result.water_error)<1e-8,"water conservation")
			check(result.min_water>=0,"nonnegative water")
			check(result.max_change>.005,"real erosion change")
			check(Terrain.erosion(h,n,50).height==result.height,"seed deterministic")
			var ordinary:=Terrain.make_masks(result.height,result.flow,n,16,patch_rects,false,seed_value)
			var improved:=Terrain.make_masks(result.height,result.flow,n,16,patch_rects,true,seed_value)
			var dx:=16.0/(n-1)
			for y in n:
				for x in n:
					var k:=y*n+x
					var p:=Vector2(x,y)*dx-Vector2.ONE*8
					var w:Vector3=improved.weights[k]
					check(absf(w.x+w.y+w.z-1)<1e-6 and minf(w.x,minf(w.y,w.z))>=0,"finite normalized mask")
					check(absf(Terrain.sample(result.height,n,16,p)-result.height[k])<1e-5,"terrain query at vertices")
					if patch_rects[0].has_point(p):contact_gain=maxf(contact_gain,ordinary.weights[k].z-w.z)
			var mesh:=Terrain.surface(result.height,n,16,improved.weights)
			var arrays:=mesh.surface_get_arrays(0)
			check(arrays[Mesh.ARRAY_INDEX].size()==6*(n-1)*(n-1),"triangle count")
			for norm:Vector3 in arrays[Mesh.ARRAY_NORMAL]:check(norm.y>0,"terrain winding")
			var after:=Dressing.build(result.height,n,16,seed_value,true,true)
			check(after.kept+after.removed==72 and after.removed>0,"decorative wall tally")
			var fingerprints:Dictionary={}
			var occupied:Dictionary={}
			var rubble_positions:Array=[]
			for i in after.meshes.size():
				var m:Dictionary=after.metadata[i]
				var data:Array=after.meshes[i].surface_get_arrays(0)
				var center:=Vector3(m.p.x,m.y,m.p.y)
				var local:=PackedVector3Array()
				for vert:Vector3 in data[Mesh.ARRAY_VERTEX]:
					var l:Vector3=vert-center
					local.append(l)
					check(vert.is_finite(),"finite stone")
				if m.kind=="wall":
					if m.row>0:check(occupied.has(Vector2i(m.col,m.row-1)),"no unsupported floating block")
					occupied[Vector2i(m.col,m.row)]=true
				if m.kind!="wall":
					var fingerprint:=str(local).sha256_text()
					check(not fingerprints.has(fingerprint),"no repeated cliff/rubble mesh")
					fingerprints[fingerprint]=true
					check(m.y<=Terrain.sample(result.height,n,16,m.p),"no floating root")
					if m.kind=="rubble":
						total_rubble+=1
						for prior in rubble_positions:
							check(m.p.distance_to(prior.p)>=m.reserve_radius+prior.reserve_radius+.034,"rubble scatter reservation")
						rubble_positions.append(m)
			unique+=fingerprints.size()
			# Refuse oversized / invalid user inputs.
			check(not Terrain.erosion(h,n,201).ok,"bounded iteration count")
	print("GROUND CHECKS ",checks," FAILURES ",fails," solid_error_max ",max_solid," water_error_max ",max_water," max_height_change_m ",max_change," max_contact_grass_reduction ",contact_gain," unique_rocks ",unique," rubble ",total_rubble)
	quit(1 if fails else 0)
