extends SceneTree
## Exports original fixture arrays decoded by stock Godot for an independent standalone C++ replay.
const F = preload("res://fixtures.gd")
func _initialize() -> void:
	call_deferred("run")
func line(file: FileAccess, fields: Array) -> void:
	var words := PackedStringArray()
	for value: Variant in fields:
		words.push_back("%.12f" % value if typeof(value)==TYPE_FLOAT else str(value))
	file.store_line(" ".join(words))
func vf(p: Vector3) -> Array:
	return [p.x,p.y,p.z]
func run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size()!=1:
		printerr("Expect one explicit output path")
		quit(2)
		return
	var file:=FileAccess.open(args[0],FileAccess.WRITE)
	if file==null:
		quit(2)
		return
	line(file,[18])
	var source:=F.body()
	var sa:=source.surface_get_arrays(0)
	var sp: PackedVector3Array=sa[Mesh.ARRAY_VERTEX]
	var ix: PackedInt32Array=sa[Mesh.ARRAY_INDEX]
	for width in [4,8]:
		var f:=F.garment_and_recipe(source,width)
		var m: ArrayMesh=f.mesh
		var recipe: Dictionary=f.recipe
		for w in [0.8,1.0,1.2]:
			for h in [0.8,1.0,1.2]:
				var t:=F.body(w,h)
				var ta:=t.surface_get_arrays(0)
				var tp: PackedVector3Array=ta[Mesh.ARRAY_VERTEX]
				var tb: PackedInt32Array=ta[Mesh.ARRAY_BONES]
				var tw: PackedFloat32Array=ta[Mesh.ARRAY_WEIGHTS]
				line(file,[width,sp.size(),int(ix.size()/3)])
				for j in range(sp.size()):
					line(file,vf(sp[j])+vf(tp[j])+[tb[j*4],tw[j*4],tb[j*4+1],tw[j*4+1],tb[j*4+2],tw[j*4+2],tb[j*4+3],tw[j*4+3]])
				for j in range(int(ix.size()/3)):
					line(file,[ix[j*3],ix[j*3+1],ix[j*3+2],recipe.source_face_regions[j]])
				line(file,[3])
				for si in range(3):
					var ga:=m.surface_get_arrays(si)
					var gp: PackedVector3Array=ga[Mesh.ARRAY_VERTEX]
					var normals: PackedVector3Array=ga[Mesh.ARRAY_NORMAL]
					var uv: PackedVector2Array=ga[Mesh.ARRAY_TEX_UV]
					var ids: PackedInt32Array=ga[Mesh.ARRAY_INDEX]
					var maps: Dictionary=recipe.surface_maps[si]
					line(file,[gp.size(),int(ids.size()/3)])
					for j in range(gp.size()):
						var expected:=F.expected_vertex(sa,ta,ga,recipe,si,j)
						var ew:=F.expected_weight(ta,recipe,si,j)
						line(file,vf(gp[j])+vf(normals[j])+[uv[j].x,uv[j].y,maps.face[j]]+vf(maps.bary[j])+[maps.offset[j],maps.region[j],maps.rigid_group[j]]+vf(expected)+[ew[0],ew[1],ew[2]])
					for j in range(int(ids.size()/3)):
						line(file,[ids[3*j],ids[3*j+1],ids[3*j+2]])
				line(file,[recipe.rigid_groups.size()])
				for g: Dictionary in recipe.rigid_groups:
					line(file,[g.face]+vf(g.bary)+[g.offset,g.region,g.body_bind])
	file.close()
	print("EXPORTED_ORIGINAL_FIXTURE cases=18")
	quit(0)
