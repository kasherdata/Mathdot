extends "res://common.gd"
const CAND=preload("res://candidate.gdshader")
const ORD=preload("res://standard.gdshader")
const RED=Vector3(.8,.08,.04)
const GREEN=Vector3(.04,.78,.12)
func stats(im:Image)->Dictionary:
	if im==null:
		return {}
	var lo:=Vector3(INF,INF,INF)
	var hi:=Vector3(-INF,-INF,-INF)
	var total:=Vector3.ZERO
	var count:=0
	var w:=im.get_width()
	var h:=im.get_height()
	for y in range(h/4,3*h/4):
		for x in range(w/4,3*w/4):
			var c:=im.get_pixel(x,y)
			var v:=Vector3(c.r,c.g,c.b)
			lo=Vector3(minf(lo.x,v.x),minf(lo.y,v.y),minf(lo.z,v.z))
			hi=Vector3(maxf(hi.x,v.x),maxf(hi.y,v.y),maxf(hi.z,v.z))
			total+=v
			count+=1
	var mid:=im.get_pixel(w/2,h/2)
	var avg:=total/maxi(1,count)
	return {"center":[mid.r,mid.g,mid.b],"region_min":[lo.x,lo.y,lo.z],"region_max":[hi.x,hi.y,hi.z],"region_mean":[avg.x,avg.y,avg.z],"region_pixels":count}
func observed(label:String,n:=120)->Image:
	var im:=await capture(Vector2i(128,128),n)
	records.append({"name":label,"data":stats(im)})
	return im
func palette(mat:ShaderMaterial):
	mat.set_shader_parameter("c0",RED)
	mat.set_shader_parameter("c1",GREEN)
	mat.set_shader_parameter("m0",0.0)
	mat.set_shader_parameter("m1",.65)
	mat.set_shader_parameter("r0",.45)
	mat.set_shader_parameter("r1",.45)
func run():
	if not setup_scene():
		finish()
		return
	# Reverse the entire mirror rig instead of rotating the target: target
	# and direct observation camera now have the exact +Z front orientation
	# already witnessed in the original successful native main fixture.
	var ms:=Shader.new()
	ms.code="""shader_type spatial;
render_mode specular_occlusion_disabled,cull_disabled;
void fragment(){ALBEDO=vec3(.95);METALLIC=1.0;ROUGHNESS=.06;SPECULAR=.5;}
"""
	var mm:=ShaderMaterial.new()
	mm.shader=ms
	var mirror:=quad(mm,Vector3.ZERO,Vector2(1.55,1.55))
	mirror.rotation.y=PI
	mirror.layers=1
	mirror.gi_mode=GeometryInstance3D.GI_MODE_STATIC
	var candidate:=mat_config(CAND)
	var ordinary:=mat_config(ORD)
	palette(candidate)
	palette(ordinary)
	var target:=quad(candidate,Vector3(0,0,-2),Vector2(5.5,5.5))
	# Replace planar target with solid slab; front face +Z is unchanged.
	var slab:=BoxMesh.new()
	slab.size=Vector3(5.5,5.5,.15)
	target.mesh=slab
	target.layers=2
	target.gi_mode=GeometryInstance3D.GI_MODE_STATIC
	# Native directional inclusion is a separate VisualInstance3D layer mask;
	# renderer_scene_cull.cpp filters E->layer_mask & p_visible_layers (3390).
	# Layer2 keeps sun in target/probe views and out of ordinary mirror view.
	sun.layers=2
	sun.light_cull_mask=2
	sun.basis=Basis.looking_at(-Vector3(.3,.1,1).normalized(),Vector3.UP)
	sun.light_energy=.7
	var probe:=ReflectionProbe.new()
	probe.position=Vector3(0,0,-.5)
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
	var cs:=Shader.new()
	cs.code="""shader_type spatial;
render_mode unshaded,cull_disabled;
uniform vec3 tint;
void fragment(){ALBEDO=tint;}
"""
	var cm:=ShaderMaterial.new()
	cm.shader=cs
	# Direct camera has the native baseline orientation, sees only target.
	mirror.visible=false
	probe.visible=false
	camera.cull_mask=2
	camera.position=Vector3(0,0,-.5)
	camera.rotation=Vector3.ZERO
	target.material_override=cm
	cm.set_shader_parameter("tint",RED)
	var direct_control_a:=await observed("direct unshaded RED")
	cm.set_shader_parameter("tint",GREEN)
	var direct_control_b:=await observed("direct unshaded GREEN")
	check(max_delta(direct_control_a,direct_control_b)>.01,"direct unshaded target visibility/color positive",max_delta(direct_control_a,direct_control_b))
	target.material_override=ordinary
	ordinary.set_shader_parameter("mode",1)
	var direct_ord_a:=await observed("direct ordinary authored mode1")
	# Negative test changes only the sun's instance layer, not its light mask.
	sun.layers=1
	var direct_layer_excluded:=await observed("direct native directional excluded by instance layer")
	sun.layers=2
	var direct_layer_restored:=await observed("direct native directional layer restored")
	check(max_delta(direct_ord_a,direct_layer_excluded)>.01,"directional VISUAL layer exclusion positive",max_delta(direct_ord_a,direct_layer_excluded))
	check(exact(direct_ord_a,direct_layer_restored),"directional VISUAL layer restoration raw identity")
	ordinary.set_shader_parameter("mode",2)
	var direct_ord_b:=await observed("direct ordinary authored mode2")
	check(max_delta(direct_ord_a,direct_ord_b)>.01,"direct ordinary lit endpoint positive",max_delta(direct_ord_a,direct_ord_b))
	target.material_override=candidate
	candidate.set_shader_parameter("marker",0.0)
	candidate.set_shader_parameter("mode",1)
	var direct_a:=await observed("direct candidate mode1")
	candidate.set_shader_parameter("mode",2)
	var direct_b:=await observed("direct candidate mode2")
	check(max_delta(direct_a,direct_b)>.01,"direct candidate lit endpoint positive",max_delta(direct_a,direct_b))
	check(exact(direct_a,direct_ord_a) and exact(direct_b,direct_ord_b),"direct ordinary/candidate endpoint equality")
	# Additional orthogonal uniform witness: mode fixed to1, c0 changes.
	candidate.set_shader_parameter("mode",1)
	candidate.set_shader_parameter("c0",GREEN)
	var forced:=await observed("direct fixed mode1 changed c0 to GREEN")
	check(max_delta(direct_a,forced)>.01,"direct candidate palette uniform positive",max_delta(direct_a,forced))
	palette(candidate)
	# Restore native probe receiver. Background set to enabled black,
	# receiving specular does not depend on black ambient occlusion.
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color=Color.BLACK
	env.reflected_light_source=Environment.REFLECTION_SOURCE_BG
	mirror.visible=true
	probe.visible=true
	camera.cull_mask=1
	camera.position=Vector3(0,0,-5)
	camera.rotation.y=PI
	target.material_override=cm
	target.visible=false
	var none:=await observed("probe empty",160)
	target.visible=true
	cm.set_shader_parameter("tint",RED)
	var pa:=await observed("probe unshaded RED",160)
	cm.set_shader_parameter("tint",GREEN)
	var pb:=await observed("probe unshaded GREEN",160)
	check(max_delta(none,pa)>.01 and max_delta(pa,pb)>.01,"probe native visibility/color wiring positive",{"visibility":max_delta(none,pa),"color":max_delta(pa,pb)})
	target.material_override=ordinary
	ordinary.set_shader_parameter("mode",1)
	var poa:=await observed("probe ordinary authored mode1",160)
	sun.layers=1
	var probe_layer_excluded:=await observed("probe native directional excluded by instance layer",160)
	sun.layers=2
	var probe_layer_restored:=await observed("probe native directional layer restored",160)
	check(max_delta(poa,probe_layer_excluded)>.01,"probe directional VISUAL layer exclusion positive",max_delta(poa,probe_layer_excluded))
	check(exact(poa,probe_layer_restored),"probe directional VISUAL layer restoration raw identity")
	ordinary.set_shader_parameter("mode",2)
	var pob:=await observed("probe ordinary authored mode2",160)
	check(max_delta(poa,pob)>.01,"probe ordinary lit endpoint positive",max_delta(poa,pob))
	target.material_override=candidate
	candidate.set_shader_parameter("marker",0.0)
	candidate.set_shader_parameter("mode",1)
	var ep0:=await observed("probe candidate mode1",160)
	candidate.set_shader_parameter("mode",2)
	var ep1:=await observed("probe candidate mode2",160)
	check(max_delta(ep0,ep1)>.01,"probe candidate lit endpoint positive",max_delta(ep0,ep1))
	check(exact(poa,ep0) and exact(pob,ep1),"probe ordinary/candidate endpoint equality")
	candidate.set_shader_parameter("mode",1)
	candidate.set_shader_parameter("c0",GREEN)
	var pf:=await observed("probe fixed mode1 changed c0 to GREEN",160)
	check(max_delta(ep0,pf)>.01,"probe candidate palette uniform positive",max_delta(ep0,pf))
	palette(candidate)
	target.material_override=ordinary
	ordinary.set_shader_parameter("mode",3)
	var plain:=await observed("probe ordinary mixed",160)
	target.material_override=candidate
	candidate.set_shader_parameter("mode",3)
	var off:=await observed("probe candidate mixed marker0",160)
	var repeat_off:=await observed("probe candidate mixed marker0 repeat",160)
	candidate.set_shader_parameter("marker",1.0)
	var on:=await observed("probe candidate mixed marker1",160)
	target.visible=false
	var none_final:=await observed("probe empty repeat",160)
	check(max_delta(none_final,off)>.01,"actual candidate mixed target visibility positive",max_delta(none_final,off))
	check(exact(none,none_final),"empty native probe repeat raw identity")
	check(exact(plain,off),"ordinary mixed vs marker0 raw identity")
	check(exact(off,repeat_off),"native probe repeat raw identity")
	check(exact(off,on),"native probe capture marker fallback raw identity")
	finish()
