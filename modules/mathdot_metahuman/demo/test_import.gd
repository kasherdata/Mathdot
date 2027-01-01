extends SceneTree
const Importer=preload("../import/assemble_scene.gd")
const Report=preload("../import/report.gd")
var checks:=0
var failures:=0
func check(v: bool, message: String):
	checks+=1
	if not v:
		failures+=1
		push_error(message)

func fixture(name: String, head: bool) -> PackedScene:
	var root:=Node3D.new()
	root.name=name
	var s:=Skeleton3D.new()
	s.name="Rig"
	root.add_child(s);s.owner=root
	var b:=s.add_bone("root")
	s.set_bone_rest(b,Transform3D.IDENTITY)
	b=s.add_bone("neck_01")
	s.set_bone_parent(b,0)
	s.set_bone_rest(b,Transform3D(Basis.IDENTITY,Vector3.UP))
	b=s.add_bone("head" if head else "pelvis")
	s.set_bone_parent(b,1 if head else 0)
	s.set_bone_rest(b,Transform3D(Basis.IDENTITY,Vector3.UP*.2))
	var mesh:=ArrayMesh.new()
	var arrays: Array=[]
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX]=PackedVector3Array([Vector3.ZERO,Vector3.UP,Vector3.RIGHT])
	arrays[Mesh.ARRAY_BONES]=PackedInt32Array([0,0,0,0,0,0,0,0,0,0,0,0])
	arrays[Mesh.ARRAY_WEIGHTS]=PackedFloat32Array([1,0,0,0,1,0,0,0,1,0,0,0])
	arrays[Mesh.ARRAY_INDEX]=PackedInt32Array([0,1,2])
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
	var node:=MeshInstance3D.new()
	node.name="Mesh"
	root.add_child(node);node.owner=root
	node.mesh=mesh
	node.skin=Skin.new()
	node.skin.add_bind(2,s.get_bone_global_rest(2).affine_inverse())
	node.skeleton=node.get_path_to(s)
	var packed:=PackedScene.new()
	packed.pack(root)
	node.mesh=null
	root.free()
	return packed

func _initialize():
	var i=Importer.new()
	var body=fixture("Body",false)
	var head=fixture("Head",true)
	var parts=[{"scene":body,"skeleton_path":"Rig","id":"body"},{"scene":head,"skeleton_path":"Rig","id":"head"}]
	var mat:=StandardMaterial3D.new()
	var edits={"head:Mesh":{"transform":Transform3D(Basis.IDENTITY,Vector3.UP*.1),"surface_materials":{0:mat}}}
	var a=i.build(parts,{},edits)
	var b=i.build(parts,{},edits)
	check(not a.is_empty() and not b.is_empty(),"Assembly failed: "+i.last_error)
	if a.is_empty() or b.is_empty():
		quit(1)
		return
	check(a.report==b.report,"stable report")
	check(a.root.get_child(0).get_bone_count()==4,"four unique bones")
	check(a.root.get_child_count()==3,"two mesh instances")
	var author:=PackedScene.new()
	check(author.pack(a.root)==OK,"pack authored")
	var path:="user://mathdot_synthetic_reimport_"+str(OS.get_process_id())+".tscn"
	check(ResourceSaver.save(author,path)==OK,"save authored")
	var persisted:=ResourceLoader.load(path,"PackedScene",ResourceLoader.CACHE_MODE_IGNORE) as PackedScene
	check(persisted!=null,"load authored")
	var saved_edits=Report.new().capture_designer_overrides(persisted)
	var c=i.build(parts,{},saved_edits)
	check(not c.is_empty(),"loaded reimport")
	check(c.root.get_child(2).transform.origin.is_equal_approx(Vector3.UP*.1),"reimport saved transform")
	check(c.root.get_child(2).get_surface_override_material(0)!=null,"reimport saved material")
	c.root.get_child(1).mesh=null
	c.root.get_child(2).mesh=null
	c.root.free()
	DirAccess.remove_absolute(ProjectSettings.globalize_path(path))
	for n in [a.root,b.root]:
		var body_part=n.get_child(1)
		var head_part=n.get_child(2)
		check(body_part.skin.get_bind_bone(0)==2,"correct body bind")
		check(head_part.skin.get_bind_bone(0)==3,"correct head bind")
		check(head_part.transform.origin.is_equal_approx(Vector3.UP*.1),"designer transform")
		check(head_part.get_surface_override_material(0)==mat,"designer material")
		check(head_part.get_node(head_part.skeleton)==n.get_child(0),"new skeleton path")
		var out:=PackedScene.new()
		check(out.pack(n)==OK,"pack success")
		var copy=out.instantiate()
		check(copy.get_child(2).transform==head_part.transform,"packed scene preserved edits")
		copy.get_child(1).mesh=null
		copy.get_child(2).mesh=null
		copy.free()
		body_part.mesh=null
		head_part.mesh=null
		n.free()
	print("IMPORT checks=",checks," failures=",failures)
	quit(1 if failures else 0)

