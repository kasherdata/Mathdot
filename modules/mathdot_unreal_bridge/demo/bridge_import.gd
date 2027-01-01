extends RefCounted
## Explicit editor import; callers select the manifest and approve packages.
const MAX_MANIFEST := 64 * 1024 * 1024
const MAX_PAYLOAD := 96 * 1024 * 1024
const MAX_PLACEMENTS := 1000000
const MAX_TOTAL_PAYLOAD := 1024 * 1024 * 1024

func fail(reason: String) -> Dictionary:
	return {"ok":false,"reason":reason}
func hash_bytes(bytes: PackedByteArray) -> String:
	var h := HashingContext.new()
	h.start(HashingContext.HASH_SHA256)
	h.update(bytes)
	return h.finish().hex_encode()

func read_bounded(path: String, limit: int) -> PackedByteArray:
	var f := FileAccess.open(path, FileAccess.READ)
	if f == null or f.get_length() < 1 or f.get_length() > limit: return PackedByteArray()
	return f.get_buffer(f.get_length())

func regular_path(base: String, relative: String) -> String:
	# Canonical payload location only; no path names sourced from material strings.
	var rx := RegEx.new()
	rx.compile("^assets/[0-9a-f]{64}-lod[0-9]+[.]glb$")
	if rx.search(relative) == null: return ""
	var dir := DirAccess.open(base)
	if dir == null or dir.is_link("assets"): return ""
	var asset_dir := DirAccess.open(base.path_join("assets"))
	if asset_dir == null or asset_dir.is_link(relative.get_file()): return ""
	return base.path_join(relative)

func convert_trs(trs, origin: Array, native) -> Dictionary:
	if not trs is Dictionary: return fail("missing transform")
	return native.convert_world(trs,origin)

func import_level(manifest_path: String, options: Dictionary, backend = null) -> Dictionary:
	# A reference backend is for explicit fixtures only; no implicit fallback.
	if not options.get("basis_confirmed",false): return fail("Confirm mesh exporter basis with asymmetric fixture first")
	if backend == null:
		if not ClassDB.class_exists("MathdotLevelBridge"): return fail("Native MathdotLevelBridge missing")
		backend=ClassDB.instantiate("MathdotLevelBridge")
	var bytes := read_bounded(manifest_path,MAX_MANIFEST)
	var d = JSON.parse_string(bytes.get_string_from_utf8())
	if not d is Dictionary or d.get("schema")!="mathdot-level-bridge/1": return fail("manifest schema")
	if not d.get("actors") is Array or not d.get("assets") is Array: return fail("manifest actor or asset table")
	var omissions: Array = []
	var supplied_omissions = d.get("omissions",[])
	if supplied_omissions is Array: omissions.append_array(supplied_omissions)
	var origin: Array = options.get("origin_cm",[])
	var packages: Array = options.get("approved_packages",[])
	var grouping: Array = options.get("group_static_components",[])
	var base := manifest_path.get_base_dir()
	var root := Node3D.new()
	root.name="ImportedLevel"
	var stats := {"requested":0,"placed":0,"individually_placed":0,"grouped":0,"groups":0,"mesh_assets":0,"lights":0,"cameras":0}
	var cache := {}
	var assets := {}
	var unique := {}
	var total := 0
	for asset in d.assets:
		if not asset is Dictionary or not asset.get("id") is String or assets.has(asset.id):
			root.free(); return fail("invalid or duplicate asset ID")
		assets[asset.id]=asset
		# Static mesh only; no blind authorization carried over from an untrusted manifest.
		if asset.get("kind")!="static_mesh": continue
		var dependencies = asset.get("dependencies")
		var prov = asset.get("provenance",{})
		if not dependencies is Array or not prov is Dictionary: continue
		var authorized: bool = packages.has(prov.get("package")) and prov.get("approved_by_owner",false) and not prov.get("epic_or_engine",true)
		for dep in dependencies:
			if not dep is Dictionary: authorized=false; break
			var pkg = dep.get("package","")
			if not pkg is String: authorized=false; break
			if not pkg.begins_with("/Script/") and (not packages.has(pkg) or not dep.get("approved_by_owner",false) or dep.get("epic_or_engine",true)):
				authorized=false; break
		if not authorized: continue
		var lods = asset.get("lods",[])
		if not lods is Array: continue
		for lod in lods:
			if not lod is Dictionary or lod.get("requested_lod")!=0: continue
			var path := regular_path(base,str(lod.get("path","")))
			if path.is_empty() or str(lod.get("path"))!="assets/"+asset.id+"-lod0.glb": break
			var b := read_bounded(path,MAX_PAYLOAD)
			total += b.size()
			if total>MAX_TOTAL_PAYLOAD:
				root.free(); return fail("total payload bound")
			if b.is_empty() or b.size()!=lod.get("bytes") or hash_bytes(b)!=lod.get("sha256"): break
			var result: Dictionary = backend.load_static_glb(b)
			if result.get("ok",false): cache[asset.id]=result
			else: omissions.append({"object":asset.id,"field":"payload","reason":result.get("reason","load failed")})
			if not lod.get("verified_lod_geometry",false): omissions.append({"object":asset.id,"field":"LOD","reason":"requested LOD0; actual exporter LOD unverified"})
			break
	stats.mesh_assets=cache.size()
	var groups := {}
	for actor in d.actors:
		if not actor is Dictionary or not actor.get("id") is String or unique.has(actor.id) or not actor.get("components") is Array:
			root.free(); return fail("invalid/duplicate actor")
		unique[actor.id]=true
		for c in actor.components:
			if not c is Dictionary or not c.get("id") is String or unique.has(c.id):
				root.free(); return fail("invalid/duplicate component")
			unique[c.id]=true
			var kind = c.get("kind","unsupported")
			if kind in ["mesh","instances"]:
				var aid = c.get("asset")
				var placements = [{"index":-1,"world":c.get("world")}] if kind=="mesh" else c.get("instances",[])
				if not placements is Array: root.free(); return fail("instance table malformed")
				var wanted: int = placements.size()
				if kind=="instances":
					wanted=maxi(wanted,int(c.get("instance_count",wanted)))
				stats.requested+=wanted
				if stats.requested>MAX_PLACEMENTS: root.free(); return fail("too many placements")
				if wanted>placements.size(): omissions.append({"object":c.id,"field":"placements","reason":"source instances missing","count":wanted-placements.size()})
				if not cache.has(aid):
					omissions.append({"object":c.id,"field":"placements","reason":"approved static GLB unavailable","count":placements.size()}); continue
				var cr: Dictionary=cache[aid]
				for item in placements:
					if not item is Dictionary: omissions.append({"object":c.id,"field":"placement","reason":"malformed instance","count":1}); continue
					var cv := convert_trs(item.get("world"),origin,backend)
					if not cv.get("ok",false): omissions.append({"object":c.id,"field":"placement","reason":cv.get("reason"),"count":1}); continue
					var xform: Transform3D=cv.transform * cr.local_transform
					# Explicit component author approval is required; do not infer hidden/static states.
					if grouping.has(c.id) and cv.get("group_safe_scale",false) and xform.basis.determinant()>0:
						var cell := Vector3i(floori(xform.origin.x/16),floori(xform.origin.y/16),floori(xform.origin.z/16))
						var key := str(aid)+":"+str(cell)
						if not groups.has(key): groups[key]={"mesh":cr.mesh,"transforms":[],"sources":[]}
						groups[key].transforms.append(xform)
						groups[key].sources.append([c.id,item.get("index")])
						stats.grouped+=1
					else:
						var node := MeshInstance3D.new()
						node.mesh=cr.mesh; node.transform=xform
						node.name="Placement_"+str(stats.individually_placed)
						node.set_meta("source_component",c.id);node.set_meta("source_instance",item.get("index"))
						root.add_child(node);node.owner=root
						stats.individually_placed+=1
					stats.placed+=1
				omissions.append({"object":c.id,"field":"collision/material overrides/visibility","reason":"static visual approximation; flags not inferred"})
			elif kind=="light" or kind=="camera" or kind=="fog":
				# Preserve unsupported units/settings, never guess brightness or mutate environment.
				var cv := convert_trs(c.get("world"),origin,backend)
				if not cv.get("ok",false): omissions.append({"object":c.id,"field":kind,"reason":"transform unavailable"}); continue
				var node: Node3D
				var fields = c.get("fields",{})
				if kind=="camera" and fields is Dictionary and str(fields.get("projection_mode","")).to_lower().contains("perspective"):
					var cam := Camera3D.new()
					cam.keep_aspect=Camera3D.KEEP_WIDTH
					cam.fov=clampf(float(fields.get("field_of_view",70)),1,179)
					node=cam; stats.cameras+=1
				elif kind=="light" and fields is Dictionary and options.get("source_light_rgb_8bit",false) and ProjectSettings.get_setting("rendering/lights_and_shadows/use_physical_light_units",false):
					var typ := str(c.get("type",""))
					var units := str(fields.get("intensity_units","")).to_lower()
					var col = fields.get("light_color")
					var l: Light3D
					if typ.contains("PointLight") and units.contains("lumen"): l=OmniLight3D.new()
					elif typ.contains("SpotLight") and units.contains("lumen"): l=SpotLight3D.new()
					if l != null and col is Array and col.size()>=3:
						l.light_color=Color8(clampi(int(col[0]),0,255),clampi(int(col[1]),0,255),clampi(int(col[2]),0,255))
						l.set_param(Light3D.PARAM_INTENSITY,maxf(0,float(fields.get("intensity",0))))
						l.set_param(Light3D.PARAM_RANGE,maxf(0.01,float(fields.get("attenuation_radius",100))*0.01))
						l.shadow_enabled=bool(fields.get("cast_shadows",false))
						if l is SpotLight3D: l.spot_angle=clampf(float(fields.get("outer_cone_angle",45)),.1,89.9)
						node=l;stats.lights+=1
					elif l != null: l.free()
				if node==null:
					node=Node3D.new()
					omissions.append({"object":c.id,"field":kind,"reason":"raw metadata only; units or model unsupported"})
				node.transform=cv.transform;node.set_meta("bridge_source",c.duplicate(true))
				node.name="Source_"+str(root.get_child_count())
				root.add_child(node);node.owner=root
				if kind=="camera" or kind=="light": omissions.append({"object":c.id,"field":kind,"reason":"postprocess, inner cone, temperature and exposure equivalence unverified"})
	for key in groups:
		var g: Dictionary=groups[key]
		var mm:=MultiMesh.new()
		mm.transform_format=MultiMesh.TRANSFORM_3D;mm.mesh=g.mesh
		mm.instance_count=g.transforms.size()
		for i in mm.instance_count: mm.set_instance_transform(i,g.transforms[i])
		var node:=MultiMeshInstance3D.new()
		node.multimesh=mm;node.name="Instances_"+str(stats.groups);node.set_meta("sources",g.sources)
		if options.get("fixture_record_transforms",false): node.set_meta("fixture_transforms",g.transforms.duplicate())
		root.add_child(node);node.owner=root;stats.groups+=1
	stats["omitted_placements"]=stats.requested-stats.placed
	return {"ok":true,"root":root,"stats":stats,"omissions":omissions}
