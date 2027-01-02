extends SceneTree
const Authored=preload("spell_authored_four.gd")
func _initialize():
	var a=Authored.new()
	var faces:=0
	for k in range(3):
		var mesh:ArrayMesh=a.crystal_mesh(k)
		var arrays:=mesh.surface_get_arrays(0)
		var vertices:PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
		var normals:PackedVector3Array=arrays[Mesh.ARRAY_NORMAL]
		var volume:=0.0
		for i in range(0,vertices.size(),3):
			var x:=vertices[i];var y:=vertices[i+1];var z:=vertices[i+2]
			assert((y-x).cross(z-x).length()>.0001)
			assert(normals[i].dot((z-x).cross(y-x).normalized())>.999)
			volume+=x.dot(z.cross(y))/6.0
			faces+=1
		assert(volume>0.0)
		print("FACET_VARIANT ",k," faces=",vertices.size()/3," volume=",volume)
	a.free()
	print("FACET_CHECKS faces=",faces)
	quit()
