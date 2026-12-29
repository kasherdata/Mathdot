extends "res://common.gd"
func run():
	if not setup_scene():
		finish()
		return
	var target_mat:=mat_config(preload("res://candidate.gdshader"))
	var mirror_mat:=StandardMaterial3D.new()
	mirror_mat.albedo_color=Color.WHITE
	mirror_mat.metallic=1.0
	mirror_mat.roughness=.09
	var mirror:=quad(mirror_mat,Vector3.ZERO)
	mirror.layers=1
	mirror.gi_mode=GeometryInstance3D.GI_MODE_STATIC
	var target:=quad(target_mat,Vector3(0,0,2.8),Vector2(5.5,5.5))
	target.rotation.y=PI
	target.layers=2
	camera.cull_mask=1
	sun.light_cull_mask=2
	sun.basis=Basis.looking_at(Vector3(0,0,1),Vector3.UP)
	sun.light_energy=.4
	var probe:=ReflectionProbe.new()
	probe.position=Vector3(0,0,.3)
	probe.size=Vector3(8,8,8)
	probe.max_distance=12.0
	probe.blend_distance=0.0
	probe.intensity=1.0
	probe.box_projection=true
	probe.interior=true
	probe.ambient_mode=ReflectionProbe.AMBIENT_DISABLED
	probe.update_mode=ReflectionProbe.UPDATE_ALWAYS
	probe.enable_shadows=false
	probe.cull_mask=2
	probe.reflection_mask=1
	root.add_child(probe)
	target.visible=false
	var none:=await capture(Vector2i(128,128),160)
	target.visible=true
	target_mat.set_shader_parameter("marker",0.0)
	target_mat.set_shader_parameter("mode",3)
	var off:=await capture(Vector2i(128,128),160)
	var off_repeat:=await capture(Vector2i(128,128),160)
	target_mat.set_shader_parameter("marker",1.0)
	var on:=await capture(Vector2i(128,128),160)
	target_mat.set_shader_parameter("mode",1)
	var ep0:=await capture(Vector2i(128,128),160)
	target_mat.set_shader_parameter("mode",2)
	var ep1:=await capture(Vector2i(128,128),160)
	check(max_delta(none,off)>.01,"actual probe target visible via ordinary mirror",max_delta(none,off))
	check(max_delta(ep0,ep1)>.01,"actual probe target endpoint change via mirror",max_delta(ep0,ep1))
	check(exact(off,off_repeat),"reflection update repeated raw identity")
	check(exact(off,on),"reflection-capture marker fallback raw identity")
	finish()
