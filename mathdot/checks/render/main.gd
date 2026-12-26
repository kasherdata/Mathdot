extends Node3D
# Draws a distant black and white checker with each texture and reports the brightness on screen.
# The light that leaves a half white surface is 0.5, which is 188 on an sRGB screen.
func _ready() -> void:
	print(RenderingServer.get_video_adapter_name(), ", ", RenderingServer.get_current_rendering_method())
	var cam := Camera3D.new()
	add_child(cam)
	var x := -1.0
	for n: String in ["checker_default", "checker_linear"]:
		var mesh := MeshInstance3D.new()
		mesh.mesh = QuadMesh.new()
		(mesh.mesh as QuadMesh).size = Vector2(1.6, 1.6)
		mesh.position = Vector3(x, 0, -8)
		x += 2.0
		var mat := StandardMaterial3D.new()
		mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		mat.albedo_texture = load("res://%s.png" % n)
		mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		mesh.material_override = mat
		add_child(mesh)
	for i in 10:
		await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	x = -1.0
	for n: String in ["checker_default", "checker_linear"]:
		var at := cam.unproject_position(Vector3(x, 0, -8))
		print(n, ": on screen ", img.get_pixelv(Vector2i(at)).r8, " of 255")
		x += 2.0
	get_tree().quit()
