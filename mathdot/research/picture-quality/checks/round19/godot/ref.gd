extends SceneTree
# mirror-metal balls at five roughness values. args: out, surroundings
var a=OS.get_cmdline_user_args()
func _initialize():
	var v=SubViewport.new(); v.size=Vector2i(640,128); v.use_hdr_2d=true; v.own_world_3d=true; v.render_target_update_mode=SubViewport.UPDATE_ALWAYS; root.add_child(v)
	var cam=Camera3D.new(); cam.projection=Camera3D.PROJECTION_ORTHOGONAL; cam.size=2.; cam.far=50; v.add_child(cam); cam.look_at_from_position(Vector3(0,0,8),Vector3.ZERO)
	var R=Node3D.new(); v.add_child(R)
	for i in 5:
		var m=StandardMaterial3D.new(); m.albedo_color=Color.WHITE; m.metallic=1.; m.roughness=[.2,.35,.5,.65,.8][i]
		var b=MeshInstance3D.new(); b.mesh=SphereMesh.new(); b.mesh.radius=.98; b.mesh.height=1.96; b.mesh.radial_segments=128; b.mesh.rings=64; b.material_override=m; b.position=Vector3(i*2-4,0,0); R.add_child(b)
	var W=WorldEnvironment.new(); var e=Environment.new(); W.environment=e; e.background_mode=Environment.BG_SKY; e.sky=Sky.new(); e.sky.radiance_size=Sky.RADIANCE_SIZE_256; e.sky.process_mode=Sky.PROCESS_MODE_QUALITY
	var pm=PanoramaSkyMaterial.new(); pm.panorama=ImageTexture.create_from_image(Image.create_from_data(256,128,false,Image.FORMAT_RGBF,FileAccess.get_file_as_bytes("res://%s.env"%a[1]))); e.sky.sky_material=pm; e.ambient_light_source=Environment.AMBIENT_SOURCE_SKY; e.reflected_light_source=Environment.REFLECTION_SOURCE_SKY; R.add_child(W)
	for k in 16: await RenderingServer.frame_post_draw
	var im=v.get_texture().get_image(); im.convert(Image.FORMAT_RGBF); var fo=FileAccess.open(a[0],FileAccess.WRITE); fo.store_buffer(im.get_data()); fo.close(); quit()
