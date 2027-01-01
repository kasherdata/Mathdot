extends SceneTree
const Importer=preload("res://bridge_import.gd")
class ReferenceBackend:
	extends RefCounted
	func convert_world(trs: Dictionary, origin: Array) -> Dictionary:
		var t: Array=trs.translation_cm;var s: Array=trs.scale;var q: Array=trs.quaternion_xyzw
		var o: Array=origin if not origin.is_empty() else [0,0,0]
		if absf(float(s[0]*s[1]*s[2]))<1e-8: return {"ok":false,"reason":"zero axis"}
		var p:=Basis(Vector3(0,0,-1),Vector3(1,0,0),Vector3(0,1,0))
		var b:=p*Basis(Quaternion(q[0],q[1],q[2],q[3]).normalized()).scaled_local(Vector3(s[0],s[1],s[2]))*p.transposed()
		return {"ok":true,"transform":Transform3D(b,Vector3((t[1]-o[1])*.01,(t[2]-o[2])*.01,-(t[0]-o[0])*.01)),"group_safe_scale":s[0]>0 and s[1]>0 and s[2]>0}
	func load_static_glb(bytes: PackedByteArray) -> Dictionary:
		var g:=GLTFDocument.new();var s:=GLTFState.new()
		if g.append_from_buffer(bytes,"",s)!=OK:return {"ok":false,"reason":"reference glTF error"}
		var root:=g.generate_scene(s)
		var nodes:=root.find_children("*","MeshInstance3D",true,false)
		if root is MeshInstance3D:nodes.push_front(root)
		if nodes.size()!=1:root.free();return {"ok":false,"reason":"fixture expected one mesh"}
		var n: MeshInstance3D=nodes[0]
		var t:=n.transform;var parent:=n.get_parent()
		while parent is Node3D:t=parent.transform*t;parent=parent.get_parent()
		var result:={"ok":true,"mesh":n.mesh,"local_transform":t}
		root.free();return result
var failed:=0
var checks:=0
func check(v:bool, label:String)->void:
	checks+=1
	if not v:
		failed+=1;push_error(label)
func _initialize()->void:call_deferred("run")
func run()->void:
	var reference: bool="--reference" in OS.get_cmdline_user_args()
	var b=ReferenceBackend.new() if reference else null
	if not reference and not ClassDB.class_exists("MathdotLevelBridge"):
		push_error("Native class required");quit(2);return
	var imp=Importer.new()
	var groups=JSON.parse_string(FileAccess.get_file_as_string("res://fixture/groups.json"))
	var opts={"basis_confirmed":true,"approved_packages":["/Game/Original/Asym"],"group_static_components":groups,"fixture_record_transforms":true}
	var result: Dictionary=imp.import_level("res://fixture/manifest.json",opts,b)
	if not result.get("ok",false):push_error(str(result));quit(2);return
	var stats: Dictionary=result.stats;var root: Node3D=result.root
	check(stats.requested==2000 and stats.placed==2000 and stats.omitted_placements==0,"all placements")
	check(stats.grouped==1999 and stats.individually_placed==1,"negative scale remains individual")
	check(stats.mesh_assets==1,"shared mesh resource")
	var ids:={}
	var expected:={}
	var manifest = JSON.parse_string(FileAccess.get_file_as_string("res://fixture/manifest.json"))
	for actor in manifest.actors:
		for c in actor.components:
			var rows: Array=[{"index":-1,"world":c.world}] if c.kind=="mesh" else c.instances
			for item in rows:
				var t: Array=item.world.translation_cm
				var scale: Array=item.world.scale
				expected[c.id+":"+str(item.index)]=Vector3(float(t[1])*.01+.25*float(scale[1]),float(t[2])*.01+.3*float(scale[2]),-float(t[0])*.01-.1*float(scale[0]))
	var actual_count:=0
	for n in root.get_children():
		if n is MultiMeshInstance3D:
			ids[n.multimesh.mesh.get_instance_id()]=true
			var sources: Array=n.get_meta("sources")
			for i in n.multimesh.instance_count:
				var x: Transform3D=n.get_meta("fixture_transforms")[i] if DisplayServer.get_name()=="headless" else n.multimesh.get_instance_transform(i)
				check(x.basis.determinant()>0,"positive group scale")
				check(sources[i].size()==2,"source association")
				var key: String=str(sources[i][0])+":"+str(sources[i][1])
				check(expected.has(key) and x.origin.distance_to(expected.get(key,Vector3.ZERO))<.0001,"placement world plus local pivot")
				actual_count+=1
		elif n is MeshInstance3D:
			ids[n.mesh.get_instance_id()]=true
			check(n.transform.basis.determinant()<0,"mirror individual")
			var key:=str(n.get_meta("source_component"))+":"+str(n.get_meta("source_instance"))
			check(expected.has(key) and n.transform.origin.distance_to(expected.get(key,Vector3.ZERO))<.0001,"mirrored pivot")
			var aabb: AABB=n.mesh.get_aabb()
			check(aabb.position.is_equal_approx(Vector3(0,0,-.31)) and aabb.size.is_equal_approx(Vector3(.65,.42,.31)),"asset local vertices not converted twice")
			actual_count+=1
	check(actual_count==2000 and ids.size()==1,"exact instance total and one shared RID")
	var t: Dictionary=(b if reference else ClassDB.instantiate("MathdotLevelBridge")).convert_world({"translation_cm":[100,200,300],"quaternion_xyzw":[0,0,0,1],"scale":[1,2,3]},[])
	check(t.ok and t.transform.origin.is_equal_approx(Vector3(2,3,-1)),"basis cm to m")
	root.free()
	var denied: Dictionary=imp.import_level("res://fixture/manifest.json",{"basis_confirmed":true,"approved_packages":[]},b)
	check(denied.ok and denied.stats.placed==0 and denied.stats.omitted_placements==2000,"separate approval refuses")
	denied.root.free()
	print("BRIDGE ", "STOCK_REFERENCE" if reference else "NATIVE", " buffer=", "staged_headless" if DisplayServer.get_name()=="headless" else "native_render_buffer", " checks=",checks," failures=",failed," stats=",stats)
	quit(0 if failed==0 else 1)
