extends SceneTree
const Baker=preload("res://vat_baker.gd")
const Rig=preload("res://crowd_rig.gd")
const Layout=preload("res://layout.gd")
var check:=0
var fails:=0
func ok(value:bool,message:String):
	check+=1
	if not value:fails+=1;print("FAIL ",message)
func _initialize():
	call_deferred("_test")
func _test():
	var r=Rig.new();r.bake()
	ok(r.pos_texture.get_width()==r.verts.size() and r.pos_texture.get_height()==240,"actual VAT texture size")
	ok(r.static_mesh.surface_get_arrays(0)[Mesh.ARRAY_CUSTOM3]!=null,"custom3 atlas coordinates")
	var src:=ArrayMesh.new()
	var mat:=StandardMaterial3D.new()
	for surface in 2:
		var ar:Array=[];ar.resize(Mesh.ARRAY_MAX)
		ar[Mesh.ARRAY_VERTEX]=PackedVector3Array([Vector3(surface,0,0),Vector3(surface+1,0,0),Vector3(surface,1,0),Vector3(surface+1,1,0)])
		ar[Mesh.ARRAY_NORMAL]=PackedVector3Array([Vector3.FORWARD,Vector3.FORWARD,Vector3.FORWARD,Vector3.FORWARD])
		ar[Mesh.ARRAY_INDEX]=PackedInt32Array([0,1,2,2,1,3])
		ar[Mesh.ARRAY_TEX_UV2]=PackedVector2Array([Vector2(0,0),Vector2(1,0),Vector2(0,1),Vector2(1,1)])
		var b:=PackedInt32Array();var w:=PackedFloat32Array()
		for i in 4:b.append_array([0,1,0,0,0,0,0,0]);w.append_array([.25,.75,0,0,0,0,0,0])
		ar[Mesh.ARRAY_BONES]=b;ar[Mesh.ARRAY_WEIGHTS]=w
		src.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,ar,[],{5.0:PackedInt32Array([0,1,2])},Mesh.ARRAY_FLAG_USE_8_BONE_WEIGHTS)
		src.surface_set_material(surface,mat)
	var palettes:Array=[[Transform3D.IDENTITY,Transform3D(Basis.IDENTITY,Vector3(1,2,3))],[Transform3D(Basis.IDENTITY.scaled(Vector3(2,1,.5)),Vector3(0,0,0)),Transform3D(Basis.IDENTITY,Vector3(2,0,0))]]
	var out:=Baker.bake(src,palettes)
	ok(out.get("ok",false),"multi-surface 8 weight VAT")
	if out.get("ok",false):
		ok(out.mesh.get_surface_count()==2,"surface parity")
		for i in 2:
			ok(out.mesh.surface_get_material(i)==mat,"shared material source unchanged")
			ok(Baker.get_lods(out.mesh,i).lods.size()==1,"LOD retained")
			ok(out.mesh.surface_get_arrays(i)[Mesh.ARRAY_TEX_UV2]==src.surface_get_arrays(i)[Mesh.ARRAY_TEX_UV2],"UV2 retained")
			ok(src.surface_get_arrays(i)[Mesh.ARRAY_BONES].size()==32,"original bones preserved")
			ok(out.mesh.surface_get_arrays(i)[Mesh.ARRAY_BONES]==null,"batched mesh is static")
		var px:Color=out.position_image.get_pixel(0,0)
		ok(Vector3(px.r,px.g,px.b).distance_to(Vector3(1,2,3)*float(src.surface_get_arrays(0)[Mesh.ARRAY_WEIGHTS][1]))<1e-5,"actual weighted pose")
		ok(not Baker.bake(src,[[Transform3D.IDENTITY]]).ok,"missing palette bone diagnostic")
	var root:=Node3D.new();get_root().add_child(root)
	var layout:=Layout.new();root.add_child(layout);layout.position=Vector3(2,0,3);layout.scale=Vector3(2,1,2)
	var marker:=Marker3D.new();layout.add_child(marker);marker.position=Vector3(3,0,-1);marker.set_meta("crowd_kind",2);marker.set_meta("crowd_weight",4)
	var m:=layout.collect()
	ok(m.points.size()==1 and m.points[0].distance_to(Vector3(3,0,-1))<1e-6 and m.kinds[0]==2 and m.weights[0]==4,"author local scaled marker")
	var sk:Skeleton3D=r.setup_near(root)
	ok(sk.get_bone_count()==16 and sk.get_child(0).skin.get_bind_count()==16,"actual full shared skinned near rig")
	sk.get_child(0).mesh=null
	root.queue_free()
	print("ASSET_CHECK checks=",check," fails=",fails)
	quit(fails)
