extends SceneTree
const Sync=preload("res://bridge_reimport.gd")
const RefBackend=preload("res://test_import.gd").ReferenceBackend
var failed:=0
var checks:=0
func check(ok:bool,s:String)->void:
	checks+=1
	if not ok:failed+=1;push_error(s)
func _initialize()->void: call_deferred("run")
func _source_root(path:String, sync, opts:Dictionary, backend)->Dictionary:
	return sync.import_tracked(path,opts,backend)
func _write(path:String,data:Dictionary)->void:
	var f=FileAccess.open(path,FileAccess.WRITE);f.store_string(JSON.stringify(data));f.close()
func run()->void:
	var ref:bool="--reference" in OS.get_cmdline_user_args()
	var backend=RefBackend.new() if ref else null
	var s=Sync.new()
	var dir="res://fixture/"
	var original:Dictionary=JSON.parse_string(FileAccess.get_file_as_string(dir+"manifest.json"))
	var opts={"basis_confirmed":true,"approved_packages":["/Game/Original/Asym"],"group_static_components":JSON.parse_string(FileAccess.get_file_as_string(dir+"groups.json")),"fixture_record_transforms":true}
	var fresh:Dictionary=_source_root(dir+"manifest.json",s,opts,backend)
	if not fresh.ok:push_error(str(fresh));quit(2);return
	var previous:Node3D=fresh.root
	if DisplayServer.get_name()=="headless":
		var normal_opts=opts.duplicate(true);normal_opts.fixture_record_transforms=false
		var no_readback=s.preview(previous,dir+"manifest.json",normal_opts,backend)
		check(not no_readback.ok,"headless production grouped edit refused")
		if no_readback.ok:s.discard(no_readback)
	var singles:Array=[];var groups:Array=[]
	for n in previous.get_children():
		check(not s.fingerprint(n).is_empty(),"portable generated state "+str(n.name))
		check(s.fingerprint(n)==n.get_meta(Sync.BASE),"initial baseline matches")
		if n is MeshInstance3D:singles.append(n)
		elif n is MultiMeshInstance3D:groups.append(n)
	check(singles.size()==1 and groups.size()==12,"fixture topology")
	var ps=PackedScene.new();check(ps.pack(previous)==OK,"pack tracked scene")
	check(ResourceSaver.save(ps,"user://bridge_roundtrip.tscn")==OK,"save tracked scene separately")
	var loaded=ResourceLoader.load("user://bridge_roundtrip.tscn","PackedScene",ResourceLoader.CACHE_MODE_IGNORE).instantiate()
	var reopened=s.preview(loaded,dir+"manifest.json",opts,backend)
	check(reopened.ok and reopened.conflicts.is_empty() and reopened.remove.is_empty() and reopened.add.is_empty(),"serialized unchanged source retained without false conflicts: "+str(reopened.get("reason","")))
	if reopened.ok:s.discard(reopened)
	loaded.free()
	var hand:=Node3D.new();hand.name="HandAuthored";hand.position=Vector3(1,2,3);previous.add_child(hand);hand.owner=previous
	var edited:MeshInstance3D=singles[0];edited.position+=Vector3(0,2,0);edited.visible=false
	var extra:=Node3D.new();extra.name="AttachedDecoration";edited.add_child(extra);extra.owner=previous
	var old_position:=edited.position
	var material_edit:MultiMeshInstance3D=groups.back()
	var mat:=StandardMaterial3D.new();mat.albedo_color=Color(.1,.4,.9);material_edit.material_override=mat
	check(s.fingerprint(material_edit)!=material_edit.get_meta(Sync.BASE),"resource override fingerprint")
	var plan0:Dictionary=s.preview(previous,dir+"manifest.json",opts,backend)
	check(plan0.ok,"valid unchanged plan "+str(plan0.get("reason","")))
	if not plan0.ok:previous.free();quit(1);return
	check(plan0.preserve.has(edited),"explicit user edit retained")
	check(plan0.conflicts.size()==2,"edits named in plan")
	check(plan0.remove.is_empty() and plan0.add.is_empty(),"unchanged generated nodes retained")
	s.discard(plan0)
	var d=original.duplicate(true)
	# Update a grouped source and add one independent new prop outside old cells.
	d.actors[0].components[0].world.translation_cm[2]=75
	var new_actor=d.actors[0].duplicate(true);new_actor.id="new_actor";new_actor.components[0].id="new_component";new_actor.components[0].world.translation_cm=[8000,9000,0];d.actors.append(new_actor)
	_write(dir+"updated.json",d)
	var plan:Dictionary=s.preview(previous,dir+"updated.json",opts,backend)
	check(plan.ok,"changed source plan "+str(plan.get("reason","")))
	if not plan.ok:previous.free();quit(1);return
	var result:Dictionary=s.apply(plan)
	check(result.ok,"apply")
	if not result.ok:s.discard(plan);previous.free();quit(1);return
	check(hand.get_parent()==previous and hand.position==Vector3(1,2,3),"unmanaged child preserved")
	check(edited.get_parent()==previous and edited.position==old_position and not edited.visible and extra.get_parent()==edited,"edited node and child survive identity-preserving")
	check(material_edit.get_parent()==previous and material_edit.material_override==mat,"edited material resource retained")
	check(result.stats.placed==2001,"updated import count")
	var changed_found=false;var newly_found=false;var shared_meshes:Dictionary={}
	for n in previous.get_children():
		if n is MultiMeshInstance3D:
			shared_meshes[n.multimesh.mesh.get_instance_id()]=true
			var src:Array=n.get_meta("sources")
			for i in src.size():
				if src[i][0]==d.actors[0].components[0].id:
					var tr:Transform3D=n.get_meta("fixture_transforms")[i] if DisplayServer.get_name()=="headless" else n.multimesh.get_instance_transform(i)
					changed_found=absf(tr.origin.y-1.05)<.0001
		elif n is MeshInstance3D:
			shared_meshes[n.mesh.get_instance_id()]=true
			if n.get_meta("source_component","")=="new_component":newly_found=true
	check(changed_found and newly_found,"new and modified source placement")
	check(shared_meshes.size()==1,"unchanged/new/updated objects share equal mesh resource")
	for n in result.retired:n.free()
	# Source incomplete refusal must not touch previous.
	var denied=opts.duplicate(true);denied.approved_packages=[]
	var fail_plan=s.preview(previous,dir+"updated.json",denied,backend)
	check(not fail_plan.ok and hand.get_parent()==previous,"incomplete reimport refused")
	# Race: an untouched generated node is changed after preview, apply must refuse.
	var race=s.preview(previous,dir+"manifest.json",opts,backend)
	check(race.ok and race.remove.size()>0,"race fixture")
	if race.ok and race.remove.size()>0:
		var target:Node3D=race.remove[0];target.position+=Vector3(0,1,0)
		var before_count=previous.get_child_count()
		var refused=s.apply(race)
		check(not refused.ok and previous.get_child_count()==before_count and target.get_parent()==previous,"post-preview edit preserved")
		s.discard(race)
	# Protected group member crossing cells: refuse full transaction.
	var moved=original.duplicate(true);moved.actors[0].components[0].world.translation_cm=[8000,9000,0]
	_write(dir+"moved.json",moved)
	var first:Node=null
	for n in previous.get_children():
		if n is MultiMeshInstance3D:
			for row in n.get_meta("sources"):
				if row[0]==original.actors[0].components[0].id:first=n
	if first!=null:first.position+=Vector3(0,0,1)
	var rejected=s.preview(previous,dir+"moved.json",opts,backend)
	check(not rejected.ok,"edited group regroup refusal")
	if rejected.ok:s.discard(rejected)
	var orphan_result=s.import_tracked(dir+"manifest.json",opts,backend)
	var orphan_root:Node3D=orphan_result.root
	var orphan:Node3D=null
	for n in orphan_root.get_children():
		if n is MeshInstance3D:orphan=n;n.position+=Vector3(0,1,0);break
	var deleted=original.duplicate(true);deleted.actors.remove_at(1);_write(dir+"deleted.json",deleted)
	var op=s.preview(orphan_root,dir+"deleted.json",opts,backend)
	check(op.ok and op.conflicts.size()==1 and op.conflicts[0].reason.contains("orphan"),"edited source deletion named")
	if op.ok:
		var oa=s.apply(op);check(oa.ok and orphan.get_parent()==orphan_root,"edited orphan retained")
		for n in oa.retired:n.free()
	orphan_root.free()
	var tomb=s.import_tracked(dir+"manifest.json",opts,backend)
	var tombroot:Node3D=tomb.root
	for n in tombroot.get_children():
		if n is MeshInstance3D:n.free();break
	var tp=s.preview(tombroot,dir+"manifest.json",opts,backend)
	check(tp.ok and tp.conflicts.size()==1 and tp.add.is_empty(),"hand-deleted singleton stays deleted")
	if tp.ok:
		var ta=s.apply(tp);check(ta.ok and tombroot.get_child_count()==12,"apply tombstone")
		var tp2=s.preview(tombroot,dir+"manifest.json",opts,backend)
		check(tp2.ok and tp2.conflicts.size()==1 and tp2.add.is_empty(),"tombstone persists")
		if tp2.ok:s.discard(tp2)
	tombroot.free()
	previous.free()
	print("BRIDGE REIMPORT ","STOCK_REFERENCE" if ref else "NATIVE"," checks=",checks," failures=",failed)
	quit(0 if failed==0 else 1)
