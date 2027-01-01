extends SceneTree
const Materials = preload("../import/materials.gd")
var checks := 0
var failures := 0
func check(v: bool):
	if not v:
		push_error("Material fixture failed")
		failures+=1
	checks+=1
func _initialize():
	var adapter=Materials.new()
	var im=Image.create_empty(2,2,false,Image.FORMAT_RGBA8)
	im.fill(Color(.5,.2,1))
	var tex=ImageTexture.create_from_image(im)
	var m=adapter.make_material({"role":"hair","normal":tex,"normal_y_down":true})
	check(m.normal_enabled)
	check(absf(m.normal_texture.get_image().get_pixel(0,0).g-.8)<.01)
	check(absf(tex.get_image().get_pixel(0,0).g-.2)<.01)
	check(m.transparency==BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR)
	var eye=adapter.make_material({"role":"eyes","use_optional_eye":true})
	check(eye is Material)
	var mesh:=ArrayMesh.new()
	var a: Array=[]
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX]=PackedVector3Array([Vector3.ZERO,Vector3.UP,Vector3.RIGHT])
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a)
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a)
	var original:=StandardMaterial3D.new()
	mesh.surface_set_material(0,original)
	var x:=MeshInstance3D.new()
	var y:=MeshInstance3D.new()
	x.mesh=mesh
	y.mesh=mesh
	check(adapter.apply_surface_materials(x,[{"role":"skin"},{"role":"clothes"}]))
	check(x.get_surface_override_material(0)!=original)
	check(y.get_surface_override_material(0)==null)
	check(mesh.surface_get_material(0)==original)
	x.mesh=null
	y.mesh=null
	x.free()
	y.free()
	print("MATERIAL checks=",checks," failures=",failures)
	quit(1 if failures else 0)

