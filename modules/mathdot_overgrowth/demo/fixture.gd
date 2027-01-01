# SPDX-License-Identifier: MIT
extends RefCounted
const Baker=preload("addons/mathdot_overgrowth/baker.gd")

func material(color: Color)->StandardMaterial3D:
	var mat:=StandardMaterial3D.new()
	mat.albedo_color=color
	mat.roughness=0.87
	return mat

func box(root:Node3D, pos:Vector3,size:Vector3,mat:Material)->MeshInstance3D:
	var m:=MeshInstance3D.new()
	var b:=BoxMesh.new()
	b.size=size
	m.mesh=b
	m.material_override=mat
	root.add_child(m)
	m.position=pos
	return m

func wall(root:Node3D,mat:Material)->void:
	box(root,Vector3(0,1.65,-0.12),Vector3(2.2,3.3,0.24),mat)
	box(root,Vector3(-1.0,1.65,-0.70),Vector3(0.22,3.3,1.25),mat)

func pillar(root:Node3D,mat:Material)->void:
	var m:=MeshInstance3D.new()
	var c:=CylinderMesh.new()
	c.top_radius=0.51
	c.bottom_radius=0.63
	c.height=3.7
	c.radial_segments=12
	c.rings=0
	m.mesh=c
	m.material_override=mat
	root.add_child(m)
	m.position.y=1.85
	box(root,Vector3(0,0.12,0),Vector3(1.55,0.24,1.55),mat)
	box(root,Vector3(0,3.68,0),Vector3(1.36,0.22,1.36),mat)

func statue(root:Node3D,mat:Material)->void:
	# Stylized fully clothed, original low-poly stone figure.
	box(root,Vector3(0,.22,0),Vector3(1.4,.44,1.1),mat)
	var torso:=MeshInstance3D.new()
	var s:=SphereMesh.new()
	s.radial_segments=10
	s.rings=5
	torso.mesh=s
	torso.material_override=mat
	root.add_child(torso)
	torso.position=Vector3(0,1.5,0)
	torso.scale=Vector3(.75,1.9,.48)
	var head:=MeshInstance3D.new()
	head.mesh=s
	head.material_override=mat
	root.add_child(head)
	head.position=Vector3(0,2.72,0)
	head.scale=Vector3(.52,.65,.5)
	box(root,Vector3(-.54,1.7,0),Vector3(.35,1.3,.4),mat)
	box(root,Vector3(.54,1.7,0),Vector3(.35,1.3,.4),mat)

func populate(scene:Node3D,reference:bool,clean:=false)->Dictionary:
	var baker:=Baker.new()
	var stone:=material(Color(.49,.46,.39))
	var totals:=0
	var results:Array=[]
	for kind in 3:
		for age_ix in 2:
			var root:=Node3D.new()
			scene.add_child(root)
			root.position=Vector3((kind-1)*4.6+(age_ix-.5)*2.1,0,0)
			match kind:
				0: wall(root,stone)
				1: pillar(root,stone)
				2: statue(root,stone)
			var label:=Label3D.new()
			root.add_child(label)
			label.position=Vector3(0,4.2,0)
			label.text=["WALL","PILLAR","STATUE"][kind]+("\nYOUNG" if age_ix==0 else "\nOLD")
			label.font_size=44
			label.pixel_size=.005
			label.modulate=Color(1,.94,.78)
			if clean: continue
			var snap:=baker.snapshot(root,root.global_position)
			if not snap.ok:return snap
			var start:=Vector3(.06,.40,0.0) if kind==0 else Vector3(.1,.55 if kind==1 else .85,.61 if kind==1 else .38)
			var hit:=baker.pick(snap.triangles,start+Vector3(0,0,2),Vector3.FORWARD)
			if hit.is_empty(): return {"ok":false,"error":"Missing fixture start kind %d age %d" % [kind,age_ix]}
			var settings:Dictionary={"length":1.5 if age_ix==0 else 5.0,"seed":17+kind*93+age_ix*11,"radius":.018,"step":.14,"branching":.4 if age_ix==0 else .85,"age":.25 if age_ix==0 else 1.0,"budget":4500,"light":Vector3(.3,1,.9)}
			var result:=baker.generate(snap.triangles,hit.point,hit.normal,settings,reference)
			var baked:=baker.build(result,settings)
			if not baked.ok:return {"ok":false,"error":"kind %d age %d: %s" % [kind,age_ix,baked.error]}
			root.add_child(baked.node)
			totals+=baked.triangles
			results.append({"source":kind,"age":age_ix,"triangles":baked.triangles,"lod_triangles":baked.lod_triangles,"main_length":result.main_length,"hanging":result.hanging,"attached":result.attached,"truncated":result.truncated})
	return {"ok":true,"total":totals,"results":results}
