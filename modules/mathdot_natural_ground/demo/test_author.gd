extends SceneTree
const Author=preload("res://addons/mathdot_natural_ground/natural_ground.gd")
var checks:=0
var fail:=0
func check(ok:bool,label:String)->void:
	checks+=1
	if not ok:fail+=1;printerr("FAIL ",label)
func _initialize()->void:call_deferred("run")
func run()->void:
	var node:=Author.new()
	root.add_child(node)
	node.resolution=25
	node.erosion_iterations=15
	var source:=Image.create_empty(32,32,false,Image.FORMAT_RGBA8)
	for y in 32:
		for x in 32:source.set_pixel(x,y,Color(float(x+y)/62,0,0,1))
	node.source_heightmap=ImageTexture.create_from_image(source)
	var saved:=node.source_heightmap.get_image().get_data()
	var result:=node.generate()
	check(result.ok,"actual node generate")
	if result.ok:
		check(result.mask.get_size()==Vector2i(25,25),"mask dimensions")
		check(result.terrain.get_surface_count()==1 and result.stones.get_surface_count()==1,"two combined surfaces")
		check(result.terrain.get_faces().size()/3==1152,"25x25 heightfield triangle count")
		check(result.stones.get_faces().size()>0,"static ruin geometry")
		check(node.source_heightmap.get_image().get_data()==saved,"source texture unchanged")
		check(node.get_child_count()==0,"generate has no implicit scene edit")
		var m:=MeshInstance3D.new();m.mesh=result.terrain
		node.add_child(m);m.owner=node
		var rocks:=MeshInstance3D.new();rocks.mesh=result.stones;node.add_child(rocks);rocks.owner=node
		var scene:=PackedScene.new()
		check(scene.pack(node)==OK,"pack two surfaces")
		var path:="res://test_serialized_ground.tscn"
		check(ResourceSaver.save(scene,path)==OK,"save generated scene")
		var loaded:=ResourceLoader.load(path,"PackedScene",ResourceLoader.CACHE_MODE_IGNORE) as PackedScene
		check(loaded!=null,"reload generated scene")
		if loaded:
			var inst:=loaded.instantiate()
			check(inst.get_child_count()==2,"serialized meshes")
			inst.free()
		DirAccess.remove_absolute(ProjectSettings.globalize_path(path))
	node.resolution=500
	check(not node.generate().ok,"refuse oversized resolution")
	print("AUTHOR CHECKS ",checks," FAILURES ",fail)
	quit(1 if fail else 0)
