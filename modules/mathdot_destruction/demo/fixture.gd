class_name BreakawayFixture
extends RefCounted

static func arch(parent: Node3D, location: Vector3, reference: bool, scale_value: Vector3=Vector3.ONE, heading: float=0.0) -> MathdotBreakaway:
	var node=MathdotBreakaway.new()
	node.stock_reference=reference
	node.release_budget=4
	node.dynamic_limit=20
	node.event_drift=Vector3(-2.0,0.4,0.8)
	node.position=location
	node.rotation.y=heading
	# Scale baked into block sizes/positions, never into rigid body parents.
	var masonry=Color(0.54,0.39,0.26)
	var post_size=Vector3(0.64,0.68,0.65)*scale_value
	var voussoir_size=Vector3(0.72,0.64,0.65)*scale_value
	var stone= MathdotDecorativeBlocks.chipped_mesh(post_size,masonry)
	var top= MathdotDecorativeBlocks.chipped_mesh(voussoir_size,masonry.lightened(0.08))
	var offsets=PackedInt32Array([0])
	var deps=PackedInt32Array()
	for side in [-1,1]:
		for level in 3:
			var index=node.ordered_pieces.size()
			var pos=Vector3(side*1.45,0.35+0.68*level,0)*scale_value
			var piece=MathdotDecorativeBlocks.piece(node,"Toy_%d"%index,pos,post_size,0,stone)
			node.ordered_pieces.append(NodePath(piece.name))
			if level>0:
				deps.append(index-1)
			offsets.append(deps.size())
	# Purely authored fantasy event sequence; not a structural/load-bearing model.
	for j in 7:
		var ang=PI-float(j)*PI/6.0
		var pos=Vector3(1.45*cos(ang),2.02+1.45*sin(ang),0)*scale_value
		var piece=MathdotDecorativeBlocks.piece(node,"Toy_%d"%node.ordered_pieces.size(),pos,voussoir_size,ang-PI/2.0,top)
		node.ordered_pieces.append(NodePath(piece.name))
		if j<6:
			deps.append(2)
		if j>0:
			deps.append(5)
		offsets.append(deps.size())
	node.offsets=offsets
	node.dependencies=deps
	parent.add_child(node)
	return node

static func floor_for(parent: Node3D, size: Vector3=Vector3(40,0.25,25)) -> void:
	var floor_node=StaticBody3D.new()
	var s=BoxShape3D.new()
	s.size=size
	var c=CollisionShape3D.new()
	c.shape=s
	floor_node.add_child(c)
	var mesh=BoxMesh.new()
	mesh.size=size
	var mat=StandardMaterial3D.new()
	mat.albedo_color=Color(0.32,0.30,0.26)
	mesh.material=mat
	var visual=MeshInstance3D.new()
	visual.mesh=mesh
	floor_node.add_child(visual)
	parent.add_child(floor_node)
	floor_node.position.y=-size.y/2.0

static func capture(group: MathdotBreakaway) -> Array:
	var out=[]
	for body in group.pieces:
		var visual=body.get_child(1) as MeshInstance3D
		var transforms=[]
		var t=visual.global_transform
		for v in [t.basis.x,t.basis.y,t.basis.z,t.origin]:
			transforms.append([v.x,v.y,v.z])
		var surfaces=[]
		for i in visual.mesh.get_surface_count():
			var arr=visual.mesh.surface_get_arrays(i)
			var verts=[]
			for v in arr[Mesh.ARRAY_VERTEX]:
				verts.append([v.x,v.y,v.z])
			var mat=visual.mesh.surface_get_material(i) as StandardMaterial3D
			var color=mat.albedo_color
			surfaces.append({"vertices":verts,"color":[color.r,color.g,color.b]})
		out.append({"transform":transforms,"surfaces":surfaces})
	return out
