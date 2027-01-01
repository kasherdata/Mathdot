extends RefCounted
const ROOT_SHADER="res://window_shader.h"
static func shader_source() -> String:
	var v=FileAccess.get_file_as_string(ROOT_SHADER)
	return v.split('R"WINDOW(')[1].split(')WINDOW"')[0]
static func style(seed_value: int) -> Vector4:
	var v=(seed_value & 0xffffffff)%65521
	var s=Vector4()
	for k in 4:
		v=(v*251+13849)%65521
		s[k]=float(v)/65521.0
	return s
static func shared_aperture() -> ArrayMesh:
	var mesh=ArrayMesh.new()
	for side in 2:
		var a=[]
		a.resize(Mesh.ARRAY_MAX)
		var x0=-0.55+float(side)*0.55
		var x1=x0+0.55
		a[Mesh.ARRAY_VERTEX]=PackedVector3Array([Vector3(x0,-0.725,0),Vector3(x0,0.725,0),Vector3(x1,0.725,0),Vector3(x1,-0.725,0),Vector3((x0+x1)*0.5,0,0)])
		a[Mesh.ARRAY_NORMAL]=PackedVector3Array([Vector3.BACK,Vector3.BACK,Vector3.BACK,Vector3.BACK,Vector3.BACK])
		a[Mesh.ARRAY_TEX_UV]=PackedVector2Array([Vector2(0,1),Vector2(0,0),Vector2(1,0),Vector2(1,1),Vector2(0.5,0.5)])
		a[Mesh.ARRAY_INDEX]=PackedInt32Array([0,1,4,1,2,4,2,3,4,3,0,4])
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a,[],{20.0:PackedInt32Array([0,1,2,0,2,3])})
	return mesh
static func make_window(parent: Node3D, aperture: Mesh, shader_mat: ShaderMaterial, idx: int, pos: Vector3, sc: Vector3, flipped: bool, native_mode: bool, flat: bool=false) -> MeshInstance3D:
	var w: MeshInstance3D=ClassDB.instantiate("MathdotWindow3D") if native_mode else MeshInstance3D.new()
	w.name="Window_%02d"%idx
	w.mesh=aperture
	w.position=pos
	w.scale=sc
	w.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if flipped:
		w.rotation.y=PI
	var seed_value=997+idx*47
	var depth=2.0+float(idx%7)*0.19
	var dirt=0.15+float(idx%5)*0.055
	var energy=0.18 if idx%12<6 and idx%3==0 else 0.0
	if native_mode:
		w.set("street_energy",energy)
		w.set("room_seed",seed_value)
		w.set("room_depth",depth)
		w.set("reverse_face",flipped)
		w.set("dirt",dirt)
		w.set("dusk",0.72)
		w.set("flat_comparator",flat)
	parent.add_child(w)
	if not native_mode:
		w.material_override=shader_mat
		w.set_instance_shader_parameter("window_layout",Vector4(1.1,1.45,depth,-1.0 if flipped else 1.0))
		w.set_instance_shader_parameter("room_style",style(seed_value))
		w.set_instance_shader_parameter("room_control",Vector4(0.72,1,dirt,1 if flat else 0))
	if not native_mode and energy>0.0:
		var light=OmniLight3D.new()
		light.position=Vector3(0,-1.45*0.25,-0.32 if flipped else 0.32)
		light.light_color=Color(1,0.64,0.32)
		light.omni_range=2.6
		var schedule=style(seed_value).x
		light.light_energy=energy*smoothstep(0.10+0.65*schedule,0.22+0.65*schedule,0.72)
		w.add_child(light)
	w.set_meta("street_energy",energy)
	w.set_meta("layout",Vector4(1.1,1.45,depth,-1 if flipped else 1))
	w.set_meta("style",style(seed_value))
	w.set_meta("control",Vector4(0.72,1,dirt,1 if flat else 0))
	return w
static func v3(v: Vector3) -> Array:
	return [v.x,v.y,v.z]
static func v4(v: Vector4) -> Array:
	return [v.x,v.y,v.z,v.w]
static func matrix(t: Transform3D) -> Array:
	return [v3(t.basis.x),v3(t.basis.y),v3(t.basis.z),v3(t.origin)]
static func box(root: Node3D,pos: Vector3,size: Vector3,c: Color,records: Array,angle: float=0.0) -> MeshInstance3D:
	var unit=BoxMesh.new()
	unit.size=size
	var mat=StandardMaterial3D.new()
	mat.albedo_color=c
	mat.roughness=0.93
	var b=MeshInstance3D.new()
	b.mesh=unit
	b.material_override=mat
	b.position=pos
	b.rotation.z=angle
	root.add_child(b)
	records.append({"kind":"box","matrix":matrix(b.global_transform),"size":v3(unit.size),"color":[c.r,c.g,c.b]})
	return b
static func build(root: Node3D,native_mode: bool,flat: bool=false) -> Dictionary:
	var records=[]
	var aperture=shared_aperture()
	var mat=ShaderMaterial.new()
	var shader=Shader.new()
	shader.code=shader_source()
	mat.shader=shader
	var windows=[]
	# Five row houses, each containing twelve apertures. All geometries are original.
	for h in 5:
		var center=-17.0+8.5*h
		var wall=Color(0.27+0.038*(h%3),0.215+0.026*(h%2),0.18+0.025*(h%3))
		box(root,Vector3(center,3.35,-0.60),Vector3(8.25,6.7,1.2),wall,records)
		box(root,Vector3(center,6.73,-0.04),Vector3(8.4,0.26,0.55),Color(0.11,0.067,0.045),records)
		for k in 3:
			box(root,Vector3(center,6.86+0.30*k,-0.26),Vector3(8.15-1.05*k,0.31,0.42),Color(0.082,0.046,0.035),records)
		box(root,Vector3(center,3.08,0.02),Vector3(8.28,0.22,0.27),Color(0.085,0.052,0.031),records)
		box(root,Vector3(center,0.22,0.03),Vector3(8.28,0.34,0.28),Color(0.12,0.104,0.088),records)
		for k in 7:
			box(root,Vector3(center-4.0+1.33*k,3.45,0.025),Vector3(0.12,6.64,0.20),Color(0.13,0.078,0.045),records)
		for row in 2:
			for k in 6:
				var idx=h*12+row*6+k
				var pos=Vector3(center-3.32+1.33*k,1.65+3.05*row,0.155)
				var sc=Vector3(0.82+0.05*(idx%3),0.91+0.035*(idx%4),1.0+0.04*(idx%4))
				var w=make_window(root,aperture,mat,idx,pos,sc,idx%2==1,native_mode,flat)
				windows.append(w)
				var wh=Vector2(1.1*sc.x,1.45*sc.y)
				var frame=Color(0.16,0.097,0.051)
				# Actual frame and glazing bars retain occlusion at oblique viewpoints.
				for s in [-1,1]:
					box(root,pos+Vector3(s*(wh.x*0.5+0.045),0,0.036),Vector3(0.09,wh.y+0.18,0.14),frame,records)
					box(root,pos+Vector3(0,s*(wh.y*0.5+0.045),0.036),Vector3(wh.x+0.18,0.09,0.14),frame,records)
				box(root,pos+Vector3(0,0,0.054),Vector3(0.036,wh.y,0.085),frame,records)
				box(root,pos+Vector3(0,0.16,0.052),Vector3(wh.x,0.036,0.085),frame,records)
				var measured_vertices=[]
				for surface_id in aperture.get_surface_count():
					var arrays=aperture.surface_get_arrays(surface_id)
					for p in arrays[Mesh.ARRAY_VERTEX]:
						measured_vertices.append(v3(p))
				records.append({"kind":"window","matrix":matrix(w.global_transform),"layout":v4(w.get_meta("layout")),"style":v4(w.get_meta("style")),"control":v4(w.get_meta("control")),"vertices":measured_vertices,"street_energy":w.get_meta("street_energy")})
	box(root,Vector3(0,-0.10,7.0),Vector3(46,0.18,15),Color(0.12,0.108,0.095),records)
	var env=WorldEnvironment.new()
	var setting=Environment.new()
	setting.background_mode=Environment.BG_COLOR
	setting.background_color=Color(0.025,0.034,0.065)
	setting.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	setting.ambient_light_color=Color(0.37,0.48,0.76)
	setting.ambient_light_energy=0.32
	env.environment=setting
	root.add_child(env)
	var moon=DirectionalLight3D.new()
	moon.rotation_degrees=Vector3(-44,-30,0)
	moon.light_color=Color(0.48,0.61,0.86)
	moon.light_energy=0.35
	root.add_child(moon)
	var camera=Camera3D.new()
	camera.fov=54.0
	root.add_child(camera)
	camera.position=Vector3(0,7.5,14.0)
	camera.look_at(Vector3(0,3.2,0))
	camera.current=true
	return {"records":records,"windows":windows,"shader":shader,"material":mat,"aperture":aperture,"camera":camera}
