extends "res://common.gd"
func run():
	if not setup_scene():
		finish()
		return
	var receiver_mat:=StandardMaterial3D.new()
	receiver_mat.albedo_color=Color(.65,.65,.65)
	receiver_mat.roughness=.65
	var receiver:=quad(receiver_mat,Vector3.ZERO,Vector2(3,3))
	receiver.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	# A closed solid caster avoids planar shadow backface/cull ambiguity.
	var bm:=BoxMesh.new()
	bm.size=Vector3(.8,.8,.45)
	var caster:=MeshInstance3D.new()
	caster.mesh=bm
	caster.position=Vector3(-.25,0,1.0)
	caster.gi_mode=GeometryInstance3D.GI_MODE_DISABLED
	caster.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	root.add_child(caster)
	var control:=StandardMaterial3D.new()
	var candidate:=mat_config(preload("res://candidate.gdshader"))
	var ordinary:=mat_config(preload("res://standard.gdshader"))
	caster.material_override=control
	sun.basis=Basis.looking_at(-Vector3(.45,.25,1).normalized(),Vector3.UP)
	sun.light_energy=.8
	sun.directional_shadow_max_distance=15.0
	sun.shadow_bias=.01
	sun.shadow_normal_bias=0.0
	camera.far=25.0
	sun.shadow_enabled=false
	var unshadowed:=await capture(Vector2i(128,128),80)
	sun.shadow_enabled=true
	var control_shadow:=await capture(Vector2i(128,128),80)
	check(max_delta(unshadowed,control_shadow)>.01,"native standard solid caster shadow positive",max_delta(unshadowed,control_shadow))
	caster.visible=false
	var hidden:=await capture(Vector2i(128,128),80)
	check(max_delta(hidden,control_shadow)>.01,"native solid caster visibility positive",max_delta(hidden,control_shadow))
	caster.visible=true
	caster.material_override=ordinary
	var standard:=await capture(Vector2i(128,128),80)
	caster.material_override=candidate
	candidate.set_shader_parameter("marker",0.0)
	var off:=await capture(Vector2i(128,128),80)
	var repeat_off:=await capture(Vector2i(128,128),80)
	candidate.set_shader_parameter("marker",1.0)
	var on:=await capture(Vector2i(128,128),80)
	check(max_delta(hidden,off)>.01,"actual authored candidate caster shadow positive",max_delta(hidden,off))
	check(exact(standard,off),"ordinary authored shadow vs marker0 raw identity")
	check(exact(off,repeat_off),"repeat marker0 shadow raw identity")
	check(exact(off,on),"marker1 native shadow caster fallback raw identity")
	finish()
