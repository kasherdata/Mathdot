extends SceneTree
func _initialize():
	for t in ["brick","gravel","grass"]:
		for w in ["s_box","s_fit","box"]:
			var n=512 if w=="box" else 128; var by=FileAccess.get_file_as_bytes("res://%s_%s.bin"%[t,w]).slice(0,n*n*4); var im=Image.create_from_data(n,n,false,Image.FORMAT_RGBA8,by)
			var v=SubViewport.new(); v.size=Vector2i(512,512); v.own_world_3d=true; v.render_target_update_mode=SubViewport.UPDATE_ALWAYS; root.add_child(v); var c=Camera3D.new(); c.projection=Camera3D.PROJECTION_ORTHOGONAL; c.size=1; c.position.z=1; v.add_child(c)
			var q=MeshInstance3D.new(); q.mesh=QuadMesh.new(); var m=StandardMaterial3D.new(); m.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED; m.albedo_texture=ImageTexture.create_from_image(im); m.texture_filter=BaseMaterial3D.TEXTURE_FILTER_LINEAR; q.material_override=m; v.add_child(q)
			for k in 3: await process_frame
			var o=v.get_texture().get_image(); o.save_png("/tmp/m18/o/q_%s_%s.png"%[t,w]); v.queue_free()
	quit()
