extends RefCounted
## Side-layer synchronization: never save over an edited scene. Explicit per-import
## tracking, preview then apply. Unknown edits protect the entire generated node.
const Importer = preload("res://bridge_import.gd")
const TRACK := "mathdot_bridge_tracked_v1"
const BASE := "mathdot_bridge_baseline_v1"
const SOURCE := "mathdot_bridge_source_v1"
const INVENTORY := "mathdot_bridge_inventory_v1"
const TOMBS := "mathdot_bridge_tombstones_v1"
const MAX_DEPTH := 48
const MAX_PROPERTIES := 100000

func _fail(reason: String) -> Dictionary:
	return {"ok":false,"reason":reason}

func _keys(n: Node) -> Array:
	var ids: Array=[]
	if n is MultiMeshInstance3D and n.has_meta("sources"):
		for row in n.get_meta("sources"):
			if not row is Array or row.size()!=2: return []
			ids.append("placement:"+str(row[0])+":"+str(row[1]))
	elif n is MeshInstance3D and n.has_meta("source_component") and n.has_meta("source_instance"):
		ids.append("placement:"+str(n.get_meta("source_component"))+":"+str(n.get_meta("source_instance")))
	elif n.has_meta("bridge_source"):
		var src=n.get_meta("bridge_source")
		if src is Dictionary and src.has("id"): ids.append("component:"+str(src.id))
	ids.sort()
	return ids

func _stored(obj: Object, seen: Dictionary, depth: int, quota: Array) -> Dictionary:
	if depth>MAX_DEPTH: return _fail("property depth")
	var id:=obj.get_instance_id()
	if seen.has(id):return _fail("resource cycle")
	seen[id]=true
	var result:Array=[obj.get_class()]
	var props:Array=[]
	for p in obj.get_property_list():
		if int(p.usage)&PROPERTY_USAGE_STORAGE:
			var name_s:=str(p.name)
			# These internal bookkeeping values alone are excluded. User metadata
			# and all other stored node/resource state are tracked.
			if obj is Node and name_s in ["metadata/"+TRACK,"metadata/"+BASE,"metadata/"+SOURCE,"owner"]: continue
			props.append(name_s)
	props.sort()
	for key in props:
		quota[0]-=1
		if quota[0]<0:return _fail("property quota")
		var value=_value(obj.get(key),seen,depth+1,quota)
		if not value.ok: return value
		result.append([key,value.value])
	seen.erase(id)
	return {"ok":true,"value":result}

func _value(x, seen: Dictionary, depth: int, quota: Array) -> Dictionary:
	if depth>MAX_DEPTH: return _fail("variant depth")
	if x is Resource:
		# Script objects may have side effects / script state. Refuse automatic
		# replacement rather than introspecting/invoking any user scripts.
		if x is Script or x.get_script()!=null:return _fail("script resource")
		return _stored(x,seen,depth+1,quota)
	if x is Object or typeof(x) in [TYPE_RID,TYPE_CALLABLE,TYPE_SIGNAL]:return _fail("nonportable property")
	if x is Dictionary:
		var ks:Array=x.keys()
		# Do not depend on dictionary insertion order. Non-string/int keys are
		# unusual in generated property dictionaries: conservatively protect.
		for k in ks:
			if typeof(k) not in [TYPE_STRING,TYPE_STRING_NAME,TYPE_INT]:return _fail("nonportable dictionary key")
		ks.sort_custom(func(a,b):return str(typeof(a))+":"+str(a)<str(typeof(b))+":"+str(b))
		var out:Array=[]
		for k in ks:
			quota[0]-=1
			if quota[0]<0:return _fail("property quota")
			var v=_value(x[k],seen,depth+1,quota)
			if not v.ok:return v
			out.append([k,v.value])
		return {"ok":true,"value":["dict",out]}
	if x is Array:
		var out:Array=[]
		for v0 in x:
			quota[0]-=1
			if quota[0]<0:return _fail("property quota")
			var v=_value(v0,seen,depth+1,quota)
			if not v.ok:return v
			out.append(v.value)
		return {"ok":true,"value":["array",out]}
	return {"ok":true,"value":x}

func _mesh_of(n: Node) -> Mesh:
	if n is MeshInstance3D:return n.mesh
	if n is MultiMeshInstance3D and n.multimesh!=null:return n.multimesh.mesh
	return null

func _mesh_fingerprint(mesh:Mesh) -> String:
	if mesh==null or mesh.resource_local_to_scene or mesh.get_script()!=null:return ""
	var snap:=_stored(mesh,{},0,[MAX_PROPERTIES])
	if not snap.ok:return ""
	var hash:=HashingContext.new()
	hash.start(HashingContext.HASH_SHA256);hash.update(var_to_bytes(snap.value))
	return hash.finish().hex_encode()

func fingerprint(n: Node) -> String:
	# Any attached child or script is a user edit because generated nodes are
	# leaf nodes. Keep its entire subtree, including script and external links.
	if n.get_child_count(true)!=0 or n.get_script()!=null:return ""
	var snap:=_stored(n,{},0,[MAX_PROPERTIES])
	if not snap.ok:return ""
	var hash:=HashingContext.new()
	hash.start(HashingContext.HASH_SHA256)
	hash.update(var_to_bytes(snap.value))
	return hash.finish().hex_encode()

func track_fresh(result: Dictionary) -> Dictionary:
	if not result.get("ok",false):return result
	var root: Node3D=result.root
	var index:Dictionary={}
	var inventory:Array=[]
	for n in root.get_children():
		var keys:=_keys(n)
		if keys.is_empty():root.free();return _fail("generated node lacks source identity")
		for k in keys:
			if index.has(k):root.free();return _fail("duplicate source placement "+k)
			index[k]=true
		inventory.append(keys.duplicate())
		# Deterministic names for ordinary singleton reference paths across inserts.
		# Group names depend on membership; callers should use source keys.
		n.name="Bridge_"+JSON.stringify(keys).sha256_text().substr(0,24)
		var fp:=fingerprint(n)
		# A blank fingerprint is protected forever until explicit manual
		# reconciliation. It must never be treated as unchanged.
		n.set_meta(TRACK,true)
		n.set_meta(SOURCE,keys)
		n.set_meta(BASE,fp)
	root.set_meta(TRACK,true)
	root.set_meta(INVENTORY,inventory)
	root.set_meta(TOMBS,[])
	return result

func import_tracked(manifest_path: String, options: Dictionary, backend = null) -> Dictionary:
	return track_fresh(Importer.new().import_level(manifest_path,options,backend))

func _index(root: Node3D) -> Dictionary:
	var entries:Array=[];var member:Dictionary={}
	for n in root.get_children():
		if not n.get_meta(TRACK,false):continue # local hand-authored root child
		var ids=n.get_meta(SOURCE,[])
		if not ids is Array or ids.is_empty():return _fail("invalid tracked identities")
		for k in ids:
			if not k is String or member.has(k):return _fail("duplicate tracked identity "+str(k))
			member[k]=n
		entries.append(n)
	return {"ok":true,"entries":entries,"member":member}

func preview(previous: Node3D, manifest_path: String, options: Dictionary, backend = null) -> Dictionary:
	if not is_instance_valid(previous) or not previous.get_meta(TRACK,false):return _fail("untracked scene; preserve it and import into a new root")
	var before:=_index(previous)
	if not before.ok:return before
	if DisplayServer.get_name()=="headless" and not options.get("fixture_record_transforms",false):
		for n in before.entries:
			if n is MultiMeshInstance3D:return _fail("grouped reimport requires actual rendering buffer; headless dummy cannot verify hand-edited instances")
	var fresh:=import_tracked(manifest_path,options,backend)
	if not fresh.ok:return fresh
	# Missing source placements may mean disallowed/missing payload, not a
	# deliberate deletion. Never apply a partial import over an existing scene.
	if int(fresh.stats.get("omitted_placements",0))!=0:
		fresh.root.free();return _fail("incomplete import; old scene untouched")
	var after:=_index(fresh.root)
	if not after.ok:fresh.root.free();return after
	if DisplayServer.get_name()=="headless" and not options.get("fixture_record_transforms",false):
		for n in after.entries:
			if n is MultiMeshInstance3D:fresh.root.free();return _fail("new grouped import requires actual rendering buffer")
	var preserve:Array=[];var remove:Array=[];var add:Array=[];var blocked:Dictionary={};var receipt:Array=[];var snapshots:Dictionary={}
	var tombs:Array=previous.get_meta(TOMBS,[]).duplicate(true)
	var inventory:Array=previous.get_meta(INVENTORY,[])
	for ids in inventory:
		if not ids is Array or ids.is_empty():fresh.root.free();return _fail("invalid inventory")
		var present:=0
		for k in ids:
			if before.member.has(k):present+=1
		if present==0 and not tombs.has(ids):tombs.append(ids.duplicate())
		elif present!=0 and present!=ids.size():fresh.root.free();return _fail("partially missing tracked group; old scene untouched")
	for ids in tombs:
		var matches:Dictionary={}
		for k in ids:
			if after.member.has(k):matches[after.member[k]]=true
		if matches.size()==1:
			var replacement:Node=matches.keys()[0]
			if replacement.get_meta(SOURCE)!=ids:fresh.root.free();return _fail("hand-deleted group membership changed; old scene untouched")
			blocked[replacement]=true
		elif not matches.is_empty():fresh.root.free();return _fail("hand-deleted group split; old scene untouched")
		if not matches.is_empty():receipt.append({"keys":ids.duplicate(),"reason":"hand-deleted source not recreated"})
	for old in before.entries:
		var actual:=fingerprint(old)
		var baseline:=str(old.get_meta(BASE,""))
		snapshots[old]=actual
		var ids:Array=old.get_meta(SOURCE)
		var matches:Dictionary={}
		for k in ids:
			if after.member.has(k):matches[after.member[k]]=true
		var protected_node:bool=actual.is_empty() or baseline.is_empty() or actual!=baseline or _keys(old)!=ids
		if not protected_node:
			if matches.size()==1:
				var same:Node=matches.keys()[0]
				if same.get_meta(SOURCE)==ids and fingerprint(same)==actual:
					blocked[same]=true;preserve.append(old);continue
			remove.append(old);continue
		# A modified group cannot be split/recombined safely (Unreal currently
		# provides indices, not persistent per-instance GUIDs). Abort the entire
		# transaction if membership would change, rather than dropping any props.
		if matches.size()==1:
			var replacement:Node=matches.keys()[0]
			if replacement.get_meta(SOURCE)!=ids:
				fresh.root.free();return _fail("edited group membership changed; old scene untouched")
			blocked[replacement]=true
		elif not matches.is_empty():
			fresh.root.free();return _fail("edited group split; old scene untouched")
		preserve.append(old)
		receipt.append({"keys":ids.duplicate(),"reason":"hand-edited or unverifiable source retained" if not matches.is_empty() else "hand-edited deleted source retained as orphan"})
	for n in after.entries:
		if not blocked.has(n):add.append(n)
	# Keep old scene unchanged until application. Plans are explicit, in-memory
	# and tied to the exact old node identities. Never save or free old nodes.
	return {"ok":true,"previous":previous,"fresh":fresh.root,"remove":remove,"add":add,"preserve":preserve,"snapshots":snapshots,"conflicts":receipt,"tombstones":tombs,"inventory":inventory.duplicate(true),"stats":fresh.stats,"omissions":fresh.omissions}

func discard(plan: Dictionary) -> void:
	if plan.has("fresh") and is_instance_valid(plan.fresh):plan.fresh.free()
	plan.clear()

func apply(plan: Dictionary) -> Dictionary:
	if not plan.get("ok",false) or not is_instance_valid(plan.get("previous")) or not is_instance_valid(plan.get("fresh")):return _fail("invalid preview")
	var previous:Node3D=plan.previous
	var fresh:Node3D=plan.fresh
	# Recheck fingerprints and membership before modifying anything; newly edited
	# nodes cannot be inadvertently replaced after preview. Manual root children
	# are not touched. Unfingerprintable nodes are never slated for removal.
	var current:=_index(previous)
	if not current.ok or current.entries.size()!=plan.snapshots.size() or previous.get_meta(INVENTORY,[])!=plan.inventory:return _fail("scene changed after preview")
	for n in current.entries:
		if not plan.snapshots.has(n):return _fail("new tracked node after preview")
		if n in plan.remove and (fingerprint(n)!=plan.snapshots[n] or _keys(n)!=n.get_meta(SOURCE)):return _fail("source edit after preview")
	for n in plan.add:
		if not is_instance_valid(n) or n.get_parent()!=fresh or fingerprint(n).is_empty() or fingerprint(n)!=n.get_meta(BASE,""):return _fail("fresh preview edited or unverifiable")
	# Reuse exactly equal old mesh resources for new nodes, so unchanged and
	# updated placements do not create duplicate copies of the same asset.
	# Only compare stored native mesh state; never reuse an unequal hand-edited mesh.
	var meshes:Dictionary={};var memo:Dictionary={}
	for n in plan.preserve:
		var mesh:=_mesh_of(n)
		if mesh==null:continue
		var id:=mesh.get_instance_id()
		if not memo.has(id):memo[id]=_mesh_fingerprint(mesh)
		if not str(memo[id]).is_empty():meshes[memo[id]]=mesh
	for n in plan.add:
		var mesh:=_mesh_of(n)
		if mesh==null:continue
		var id:=mesh.get_instance_id()
		if not memo.has(id):memo[id]=_mesh_fingerprint(mesh)
		if meshes.has(memo[id]):
			if n is MeshInstance3D:n.mesh=meshes[memo[id]]
			elif n is MultiMeshInstance3D:n.multimesh.mesh=meshes[memo[id]]
	var retired:Array=[]
	for n in plan.remove:
		n.owner=null
		previous.remove_child(n)
		retired.append(n) # caller controls disposal/rollback
	for n in plan.add:
		n.owner=null
		fresh.remove_child(n)
		previous.add_child(n,true)
		n.owner=previous
		# Godot may rename a node on a conflict with hand-authored nodes. Update
		# the stored baseline after the final generated scene name is known.
		n.set_meta(BASE,fingerprint(n))
	var next_inventory:Array=[]
	for n in previous.get_children():
		if n.get_meta(TRACK,false):next_inventory.append(n.get_meta(SOURCE).duplicate())
	previous.set_meta(INVENTORY,next_inventory)
	previous.set_meta(TOMBS,plan.tombstones.duplicate(true))
	var result:={"ok":true,"root":previous,"retired":retired,"preserved":plan.preserve.size(),"updated_or_added":plan.add.size(),"conflicts":plan.conflicts,"stats":plan.stats,"omissions":plan.omissions}
	fresh.free() # only blocked imported duplicates remain
	plan.clear()
	return result
