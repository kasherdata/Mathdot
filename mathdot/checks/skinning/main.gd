extends Node3D
# Measures on the graphics card whether the normals of a stretched, animated mesh stay at right angles to its surface.
# A tilted square is moved by one bone. It paints its own normal, and is compared with the normal of its real shape.
# The mesh from bake_mesh_from_current_skeleton_pose() is checked too. It needs a graphics card, so the engine's own tests can't cover it.
const PAINT := "
shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled;
varying vec3 normal;
void vertex() {
	normal = NORMAL;
	POSITION = vec4(UV * 2.0 - 1.0, 0.5, 1.0);
}
void fragment() {
	ALBEDO = normalize(normal) * 0.25 + 0.5;
}
"
var worst := 0.0

func measure(pose: Transform3D, blend_shapes: bool) -> float:
	var view := SubViewport.new()
	view.size = Vector2i(16, 16)
	view.use_hdr_2d = true
	view.own_world_3d = true
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(view)
	var cam := Camera3D.new()
	cam.position.z = 10
	view.add_child(cam)
	var skeleton := Skeleton3D.new()
	skeleton.add_bone("bone")
	view.add_child(skeleton)

	var along := Vector3(1, 1, 0)
	var across := Vector3(0.3, 0, 1)
	var normal := along.cross(across).normalized()
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = PackedVector3Array([-along - across, along - across, along + across, -along + across])
	arrays[Mesh.ARRAY_NORMAL] = PackedVector3Array([normal, normal, normal, normal])
	arrays[Mesh.ARRAY_TEX_UV] = PackedVector2Array([Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)])
	arrays[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 1, 2, 0, 2, 3])
	arrays[Mesh.ARRAY_BONES] = PackedInt32Array([0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0])
	arrays[Mesh.ARRAY_WEIGHTS] = PackedFloat32Array([1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0])
	var mesh := ArrayMesh.new()
	var shapes := []
	if blend_shapes:
		mesh.blend_shape_mode = Mesh.BLEND_SHAPE_MODE_NORMALIZED
		mesh.add_blend_shape("same")
		shapes.append([arrays[Mesh.ARRAY_VERTEX], arrays[Mesh.ARRAY_NORMAL], null])
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, shapes)
	var paint := ShaderMaterial.new()
	paint.shader = Shader.new()
	paint.shader.code = PAINT
	mesh.surface_set_material(0, paint)
	var instance := MeshInstance3D.new()
	instance.mesh = mesh
	instance.custom_aabb = AABB(Vector3.ONE * -50, Vector3.ONE * 100)
	skeleton.add_child(instance)
	instance.skeleton = NodePath("..")
	if blend_shapes:
		instance.set_blend_shape_value(0, 0.5)
	skeleton.set_bone_pose(0, pose)
	for i in 5:
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	if not blend_shapes:
		var baked: Vector3 = instance.bake_mesh_from_current_skeleton_pose().surface_get_arrays(0)[Mesh.ARRAY_NORMAL][0]
		worst = maxf(worst, rad_to_deg(baked.angle_to(expected(pose, along, across))))
	var color := view.get_texture().get_image().get_pixel(8, 8)
	var painted := (Vector3(color.r, color.g, color.b) - Vector3.ONE * 0.5) * 4.0
	view.queue_free()
	return rad_to_deg(painted.angle_to(expected(pose, along, across)))

func expected(pose: Transform3D, along: Vector3, across: Vector3) -> Vector3:
	var normal := (pose.basis * along).cross(pose.basis * across).normalized()
	return -normal if pose.basis.determinant() < 0.0 else normal

func _ready() -> void:
	var turn := Basis(Vector3(1, 2, 3).normalized(), 1.0)
	var poses := {
		"not moved": Transform3D(),
		"turned": Transform3D(turn),
		"twice as large": Transform3D(turn.scaled(Vector3.ONE * 2.0)),
		"stretched to twice its length": Transform3D(Basis.from_scale(Vector3(2, 1, 1))),
		"squashed and turned": Transform3D(turn * Basis.from_scale(Vector3(1, 0.3, 1))),
		"mirrored and stretched": Transform3D(Basis.from_scale(Vector3(-1, 2, 1))),
	}
	print(RenderingServer.get_current_rendering_method())
	for blend_shapes: bool in [false, true]:
		for pose: String in poses:
			var off: float = await measure(poses[pose], blend_shapes)
			worst = maxf(worst, off)
			print("%s%s: normal is off by %.2f degrees" % [pose, ", with a blend shape" if blend_shapes else "", off])
	print("Worst of all, baked meshes included: %.2f degrees" % worst)
	print("OK" if worst < 0.5 else "FAILED: the normals are wrong")
	get_tree().quit(0 if worst < 0.5 else 1)
