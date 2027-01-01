@tool
class_name MathdotDecorativeBlocks
extends RefCounted
## Original chamfered, varied triangles with separate exterior/chipped-face materials.
static func chipped_mesh(size: Vector3, tint: Color, grain: bool=false) -> ArrayMesh:
	var outer=StandardMaterial3D.new()
	outer.albedo_color=tint
	outer.roughness=0.92
	var inside=StandardMaterial3D.new()
	inside.albedo_color=tint.darkened(0.32)
	inside.roughness=0.99
	var mesh=ArrayMesh.new()
	var a=SurfaceTool.new()
	var b=SurfaceTool.new()
	a.begin(Mesh.PRIMITIVE_TRIANGLES)
	b.begin(Mesh.PRIMITIVE_TRIANGLES)
	var h=size*0.5
	var bevel=minf(size.x,minf(size.y,size.z))*(0.06 if grain else 0.10)
	for axis in 3:
		for sign_value in [-1,1]:
			var normal=Vector3.ZERO
			normal[axis]=sign_value
			var x=Vector3.ZERO
			x[(axis+1)%3]=h[(axis+1)%3]-bevel
			var y=Vector3.ZERO
			y[(axis+2)%3]=h[(axis+2)%3]-bevel
			if sign_value<0:
				y=-y
			var center=normal*h[axis]
			var p=[center-x-y,center+x-y,center+x+y,center-x+y]
			# Godot clockwise front face.
			for idx in [0,2,1,0,3,2]:
				a.set_normal(normal)
				a.add_vertex(p[idx])
	# Twelve bevel edges, then eight corner facets. Closed original mesh.
	for axis in 3:
		var axis_b=(axis+1)%3
		var axis_c=(axis+2)%3
		for sign_a in [-1,1]:
			for sign_b in [-1,1]:
				var quad=[]
				for endpoint in [-1,1]:
					var v=Vector3.ZERO
					v[axis]=sign_a*h[axis]
					v[axis_b]=sign_b*(h[axis_b]-bevel)
					v[axis_c]=endpoint*(h[axis_c]-bevel)
					var w=v
					w[axis]=sign_a*(h[axis]-bevel)
					w[axis_b]=sign_b*h[axis_b]
					quad.append(v)
					quad.append(w)
				for t in [[quad[0],quad[1],quad[3]],[quad[0],quad[3],quad[2]]]:
					chip_triangle(b,t)
	for sx in [-1,1]:
		for sy in [-1,1]:
			for sz in [-1,1]:
				var inner=Vector3(sx,sy,sz)*(h-Vector3.ONE*bevel)
				var t=[]
				for k in 3:
					var v=inner
					v[k]=signf(v[k])*h[k]
					t.append(v)
				chip_triangle(b,t)
	a.set_material(outer)
	a.commit(mesh)
	b.set_material(inside)
	b.commit(mesh)
	return mesh

static func chip_triangle(surface: SurfaceTool, triangle: Array) -> void:
	var n: Vector3=(triangle[2]-triangle[0]).cross(triangle[1]-triangle[0]).normalized()
	if n.dot((triangle[0]+triangle[1]+triangle[2])/3.0)<0.0:
		triangle.reverse()
		n=-n
	for v in triangle:
		surface.set_normal(n)
		surface.add_vertex(v)

static func piece(parent: Node3D, id_name: String, position_value: Vector3, size: Vector3, rotation_value: float, material_mesh: Mesh) -> RigidBody3D:
	var body=RigidBody3D.new()
	body.name=id_name
	body.freeze=true
	body.can_sleep=true
	body.linear_damp=0.9
	body.angular_damp=1.4
	var pm=PhysicsMaterial.new()
	pm.friction=0.95
	pm.bounce=0.02
	body.physics_material_override=pm
	var collision=CollisionShape3D.new()
	var box=BoxShape3D.new()
	box.size=size*0.94
	collision.shape=box
	body.add_child(collision)
	var visual=MeshInstance3D.new()
	visual.mesh=material_mesh
	body.add_child(visual)
	parent.add_child(body)
	body.position=position_value
	body.rotation.z=rotation_value
	return body
