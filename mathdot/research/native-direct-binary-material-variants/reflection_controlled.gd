extends "res://common.gd"
func run():
	if not setup_scene(Vector2i(128,128),2.0):
		finish()
		return
	# Native receiver explicitly uses probe specular and no ambient-occlusion
	# suppression. Black environment is enabled as black color, not disabled IBL.
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color=Color.BLACK
	env.reflected_light_source=Environment.REFLECTION_SOURCE_BG
	var mirror_shader:=Shader.new()
	mirror_shader.code="""shader_type spatial;
render_mode specular_occlusion_disabled;
void fragment(){ALBEDO=vec3(.95);METALLIC=1.0;ROUGHNESS=.06;SPECULAR=.5;}
"""
	var mirror_mat:=ShaderMaterial.new()
	mirror_mat.shader=mirror_shader
	var mirror:=quad(mirror_mat,Vector3.ZERO,Vector2(1.55,1.55))
	mirror.layers=1
	mirror.gi_mode=GeometryInstance3D.GI_MODE_STATIC
	var target_mat:=mat_config(preload("res://candidate.gdshader"))
	var target:=quad(target_mat,Vector3(0,0,2.0),Vector2(5.5,5.5))
	target.rotation.y=PI
	target.layers=2
	target.gi_mode=GeometryInstance3D.GI_MODE_STATIC
	camera.cull_mask=1
	camera.position=Vector3(0,0,5)
	sun.light_cull_mask=2
	sun.basis=Basis.looking_at(Vector3(0,0,1),Vector3.UP)
	sun.light_energy=.7
	var probe:=ReflectionProbe.new()
	probe.position=Vector3(0,0,.5)
	probe.size=Vector3(8,8,8)
	probe.max_distance=12.0
	probe.blend_distance=0.0
	probe.intensity=1.0
	probe.box_projection=false
	probe.interior=true
	probe.ambient_mode=ReflectionProbe.AMBIENT_DISABLED
	probe.update_mode=ReflectionProbe.UPDATE_ALWAYS
	probe.enable_shadows=false
	probe.cull_mask=2
	probe.reflection_mask=1
	root.add_child(probe)
	# Independently verify that native probe capture and sample is actually
	# observable with a constant unshaded emitting panel before testing candidate.
	var control_shader:=Shader.new()
	control_shader.code="""shader_type spatial;
render_mode unshaded,cull_disabled;
uniform vec3 tint=vec3(.7,.1,.2);
void fragment(){ALBEDO=tint;}
"""
	var control:=ShaderMaterial.new()
	control.shader=control_shader
	target.material_override=control
	target.visible=false
	var none:=await capture(Vector2i(128,128),160)
	target.visible=true
	var emitted_a:=await capture(Vector2i(128,128),160)
	control.set_shader_parameter("tint",Vector3(.1,.8,.3))
	var emitted_b:=await capture(Vector2i(128,128),160)
	check(max_delta(none,emitted_a)>.01,"native probe visible emitting panel positive",max_delta(none,emitted_a))
	check(max_delta(emitted_a,emitted_b)>.01,"native probe emitting panel color positive",max_delta(emitted_a,emitted_b))
	# Direct observation of candidate endpoint lights from probe-facing side.
	target.material_override=target_mat
	mirror.visible=false
	probe.visible=false
	camera.cull_mask=2
	camera.position=Vector3(0,0,.5)
	camera.rotation.y=PI
	target_mat.set_shader_parameter("mode",1)
	var direct_a:=await capture(Vector2i(128,128),80)
	target_mat.set_shader_parameter("mode",2)
	var direct_b:=await capture(Vector2i(128,128),80)
	check(max_delta(direct_a,direct_b)>.01,"direct probe-facing native authored endpoint positive",max_delta(direct_a,direct_b))
	# Restore ordinary native receiving scene; no custom BRDF or cubemap sampling.
	camera.cull_mask=1
	camera.position=Vector3(0,0,5)
	camera.rotation=Vector3.ZERO
	mirror.visible=true
	probe.visible=true
	target_mat.set_shader_parameter("mode",1)
	var ep0:=await capture(Vector2i(128,128),160)
	target_mat.set_shader_parameter("mode",2)
	var ep1:=await capture(Vector2i(128,128),160)
	target_mat.set_shader_parameter("mode",3)
	target_mat.set_shader_parameter("marker",0.0)
	var off:=await capture(Vector2i(128,128),160)
	var off_repeat:=await capture(Vector2i(128,128),160)
	target_mat.set_shader_parameter("marker",1.0)
	var on:=await capture(Vector2i(128,128),160)
	target.visible=false
	var none_final:=await capture(Vector2i(128,128),160)
	check(max_delta(ep0,ep1)>.01,"native candidate endpoint change via probe positive",max_delta(ep0,ep1))
	check(max_delta(none_final,off)>.01,"native candidate target visible via probe positive",max_delta(none_final,off))
	check(exact(none,none_final),"empty probe repeat raw identity")
	check(exact(off,off_repeat),"native probe repeat raw identity")
	check(exact(off,on),"native reflection capture marker fallback raw identity")
	finish()
