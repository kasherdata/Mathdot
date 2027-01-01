# SPDX-License-Identifier: MIT
extends RefCounted
# A small ruin of plain shapes: a wall with a corner, an arch, a pillar and a statue.
const STONE := """shader_type spatial;
varying vec3 p; varying vec3 m;
float h(vec2 q){return fract(sin(dot(q,vec2(127.1,311.7)))*43758.5453);}
float n(vec2 q){vec2 i=floor(q);vec2 f=fract(q);f=f*f*(3.0-2.0*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}
uniform float blocks=1.0;
void vertex(){p=(MODEL_MATRIX*vec4(VERTEX,1.0)).xyz;m=normalize(MODEL_NORMAL_MATRIX*NORMAL);}
void fragment(){
	vec2 q=abs(m.y)>0.7?p.xz:(abs(m.x)>0.7?p.zy:p.xy);
	vec2 b=q/vec2(0.52,0.26);b.x+=0.5*mod(floor(b.y),2.0);
	vec2 e=min(fract(b),1.0-fract(b))*vec2(0.52,0.26);
	float joint=(1.0-smoothstep(0.004,0.016,min(e.x,e.y)))*blocks;
	float rough=0.5*n(q*9.0)+0.3*n(q*31.0)+0.2*n(q*83.0);
	ALBEDO=vec3(0.52,0.49,0.42)*(0.62+0.5*rough)*mix(1.0,0.82+0.36*h(floor(b)),blocks)*(1.0-0.55*joint);
	ROUGHNESS=0.92;
}"""
var stone := ShaderMaterial.new()
var smooth_stone: ShaderMaterial

func _init() -> void:
	stone.shader = Shader.new()
	stone.shader.code = STONE
	smooth_stone = stone.duplicate()
	smooth_stone.set_shader_parameter("blocks", 0.0)

func add(root: Node3D, mesh: Mesh, at: Vector3, size := Vector3.ONE, material: Material = stone) -> MeshInstance3D:
	var m := MeshInstance3D.new()
	m.mesh = mesh
	m.material_override = material
	root.add_child(m)
	m.position = at
	m.scale = size
	return m

func box(root: Node3D, at: Vector3, size: Vector3) -> MeshInstance3D:
	var b := BoxMesh.new()
	b.size = size
	return add(root, b, at)

func wall(root: Node3D) -> void:
	box(root, Vector3(0, 1.5, -0.2), Vector3(3.2, 3.0, 0.4))
	box(root, Vector3(-1.4, 1.2, 0.8), Vector3(0.4, 2.4, 1.6))

func arch(root: Node3D) -> void:
	for x in [-1.25, 1.25]:
		box(root, Vector3(x, 1.1, -0.25), Vector3(0.6, 2.2, 0.5))
	# The curve, as one mesh.
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	var steps := 16
	for i in steps:
		var q := []
		for a: float in [PI * i / steps, PI * (i + 1) / steps]:
			for r: float in [0.95, 1.55]:
				for z: float in [0.25, -0.25]:
					q.append(Vector3(cos(a) * r, sin(a) * r, z))
		# 0 in front, 1 in back, 2 out front, 3 out back; +4 the next step
		for f in [[0, 4, 6, 2], [1, 3, 7, 5], [2, 6, 7, 3], [0, 1, 5, 4]]:
			for k in [0, 1, 2, 0, 2, 3]:
				tool.add_vertex(q[f[k]])
	tool.generate_normals()
	add(root, tool.commit(), Vector3(0, 2.2, -0.25))

func pillar(root: Node3D) -> void:
	var c := CylinderMesh.new()
	c.top_radius = 0.38
	c.bottom_radius = 0.45
	c.height = 3.2
	c.radial_segments = 24
	add(root, c, Vector3(0, 1.8, 0))
	box(root, Vector3(0, 0.12, 0), Vector3(1.3, 0.24, 1.3))
	box(root, Vector3(0, 3.5, 0), Vector3(1.1, 0.22, 1.1))

func statue(root: Node3D) -> void:
	# A cloaked stone figure, turned on a lathe.
	box(root, Vector3(0, 0.35, 0), Vector3(1.1, 0.7, 1.1))
	var outline := [Vector2(0.40, 0), Vector2(0.37, 0.15), Vector2(0.30, 0.7), Vector2(0.27, 1.05), Vector2(0.31, 1.3), Vector2(0.27, 1.45), Vector2(0.10, 1.56), Vector2(0.09, 1.62), Vector2(0.14, 1.72), Vector2(0.145, 1.82), Vector2(0.09, 1.94), Vector2(0.0, 1.97)]
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	tool.set_smooth_group(0)
	var around := 28
	for i in outline.size() - 1:
		for k in around:
			var v := []
			for corner in [[i, k], [i + 1, k], [i + 1, k + 1], [i, k + 1]]:
				var a: float = TAU * corner[1] / around
				var fold: float = 1.0 + 0.05 * sin(a * 9.0) * clampf(1.3 - outline[corner[0]].y, 0, 1)
				var r: float = outline[corner[0]].x * fold
				v.append(Vector3(sin(a) * r * 1.15, outline[corner[0]].y, cos(a) * r * 0.85))
			for c in [0, 1, 2, 0, 2, 3]:
				tool.add_vertex(v[c])
	tool.index()
	tool.generate_normals()
	add(root, tool.commit(), Vector3(0, 0.7, 0), Vector3.ONE, smooth_stone)

const STARTS := [Vector3(0.5, 0.06, 0), Vector3(1.25, 0.06, 0), Vector3(0.1, 0.4, 0.44), Vector3(0.08, 0.76, 0.36)]
func build(scene: Node3D, kind: int, at: Vector3) -> Node3D:
	var root := Node3D.new()
	scene.add_child(root)
	root.position = at
	match kind:
		0: wall(root)
		1: arch(root)
		2: pillar(root)
		3: statue(root)
	return root
