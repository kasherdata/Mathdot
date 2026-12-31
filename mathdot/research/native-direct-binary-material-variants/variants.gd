extends "res://common.gd"
const CAND=preload("res://candidate.gdshader")
func bake_mesh()->ArrayMesh:
	var a:Array=[]
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX]=PackedVector3Array([Vector3(-1,-1,0),Vector3(-1,1,0),Vector3(1,1,0),Vector3(1,-1,0)])
	a[Mesh.ARRAY_NORMAL]=PackedVector3Array([Vector3.BACK,Vector3.BACK,Vector3.BACK,Vector3.BACK])
	a[Mesh.ARRAY_TEX_UV]=PackedVector2Array([Vector2(0,1),Vector2(0,0),Vector2(1,0),Vector2(1,1)])
	a[Mesh.ARRAY_TEX_UV2]=PackedVector2Array([Vector2(.125,.875),Vector2(.125,.125),Vector2(.875,.125),Vector2(.875,.875)])
	a[Mesh.ARRAY_INDEX]=PackedInt32Array([0,1,2,0,2,3])
	var mesh:=ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a)
	return mesh
func baked(mesh:ArrayMesh,mat:ShaderMaterial,marker:float,mode:int)->Array:
	mat.set_shader_parameter("marker",marker)
	mat.set_shader_parameter("mode",mode)
	await frames(8)
	var overrides:Array[RID]=[mat.get_rid()]
	var images=RenderingServer.bake_render_uv2(mesh.get_rid(),overrides,Vector2i(64,64))
	if images.size()!=4:
		check(false,"UV2 native returned four images",images.size())
		return []
	for image in images:
		if image==null or image.get_size()!=Vector2i(64,64):
			check(false,"UV2 image size")
			return []
	return images
func run():
	if not setup_scene():
		finish()
		return
	var mat:=mat_config(CAND)
	var node:=quad(mat,Vector3.ZERO)
	await frames(100)
	await main_positive(node,mat)
	# UV2 material bake: real native API, four map outputs, positive endpoint maps.
	var mesh:=bake_mesh()
	var uv0:=await baked(mesh,mat,0.0,3)
	var uv1:=await baked(mesh,mat,1.0,3)
	var uv2:=await baked(mesh,mat,1.0,1)
	var uv3:=await baked(mesh,mat,1.0,2)
	if uv0.size()==4 and uv1.size()==4 and uv2.size()==4 and uv3.size()==4:
		var parity:=true
		for i in range(4):
			parity=parity and exact(uv0[i],uv1[i])
		check(parity,"UV2 albedo/normal/ORM/emission raw identity")
		var delta:=max_delta(uv2[0],uv3[0])
		var orm:=max_delta(uv2[2],uv3[2])
		check(delta>.05 and orm>.1,"UV2 positive endpoint albedo/ORM change",{"albedo":delta,"orm":orm})
	# Actual depth texture observer. View the native depth buffer separately.
	mat.set_shader_parameter("mode",3)
	var ds:=Shader.new()
	ds.code="""shader_type spatial;
render_mode unshaded,cull_disabled,depth_draw_never,depth_test_disabled;
uniform sampler2D depth_tex : hint_depth_texture,filter_nearest,repeat_disable;
void vertex(){POSITION=vec4(VERTEX.xy,1.0,1.0);}
void fragment(){float z=texture(depth_tex,SCREEN_UV).r; vec4 q=INV_PROJECTION_MATRIX*vec4(SCREEN_UV*2.0-1.0,z,1.0); ALBEDO=vec3(clamp(-q.z/q.w/10.0,0.0,1.0));}
"""
	var dm:=ShaderMaterial.new()
	dm.shader=ds
	var observer:=quad(dm,Vector3.ZERO,Vector2(2,2))
	observer.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mat.set_shader_parameter("marker",0.0)
	var dep0:=await capture()
	mat.set_shader_parameter("marker",1.0)
	var dep1:=await capture()
	check(exact(dep0,dep1),"actual depth buffer raw identity")
	node.position.z=-1.0
	var dep2:=await capture()
	check(max_delta(dep1,dep2)>.05,"depth observer geometry positive",max_delta(dep1,dep2))
	observer.visible=false
	node.position=Vector3.ZERO
	# Excluded modes, bound fixed test source variants only.
	var base:=FileAccess.get_file_as_string("res://candidate.gdshader")
	var additions:Dictionary={
		"AO":"AO=0.7;",
		"emission":"EMISSION=vec3(.04,.02,.01);",
		"normal-write":"NORMAL=normalize(NORMAL);",
		"clearcoat":"CLEARCOAT=.5;CLEARCOAT_ROUGHNESS=.4;",
		"F82":"METAL_F82=vec3(.6,.5,.4);",
		"custom-light":""
	}
	for label in additions:
		var shader:=Shader.new()
		var code:=base.replace("SPECULAR=0.5;","SPECULAR=0.5;"+str(additions[label]))
		if label=="custom-light":
			code+="\nvoid light(){DIFFUSE_LIGHT+=LIGHT_COLOR*max(dot(NORMAL,LIGHT),0.0)*ATTENUATION;}\n"
		shader.code=code
		var excluded:=mat_config(shader)
		node.material_override=excluded
		excluded.set_shader_parameter("marker",0.0)
		var excluded0:=await capture()
		excluded.set_shader_parameter("marker",1.0)
		var excluded1:=await capture()
		check(exact(excluded0,excluded1),"excluded shader raw fallback "+str(label))
	# Actual shadow-only caster, ordinary native receiver. Off->on only changes
	# caster's explicit palette marker; it must not affect shadow rendering.
	node.visible=false
	var receiver_mat:=StandardMaterial3D.new()
	receiver_mat.albedo_color=Color(.6,.6,.6)
	receiver_mat.roughness=.6
	var receiver:=quad(receiver_mat,Vector3.ZERO)
	var caster:=quad(mat,Vector3(0,0,.65),Vector2(.8,.8))
	caster.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	receiver.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	sun.basis=Basis.looking_at(Vector3(0,0,-1),Vector3.UP)
	sun.light_energy=.6
	sun.shadow_enabled=true
	caster.visible=false
	var lit:=await capture(Vector2i(128,128),40)
	caster.visible=true
	mat.set_shader_parameter("marker",0.0)
	var sh0:=await capture(Vector2i(128,128),40)
	mat.set_shader_parameter("marker",1.0)
	var sh1:=await capture(Vector2i(128,128),40)
	check(max_delta(lit,sh0)>.01,"actual caster shadow positive",max_delta(lit,sh0))
	check(exact(sh0,sh1),"shadow caster variant raw identity")
	finish()
