extends SceneTree
## Real linked engine fixture, original procedural materials. No user game assets.
const Arch = preload("res://addons/mathdot_masonry/masonry_architecture.gd")
const Baker=preload("res://addons/mathdot_masonry/masonry_baker.gd")
const Roof=preload("res://addons/mathdot_masonry/masonry_roof_detail.gd")
var scene := Node3D.new()
var failures := 0
var stats: Dictionary = {}
func _initialize() -> void:
	call_deferred("_run")
func material(color:Color,_seed:int)->StandardMaterial3D:
	var m:=StandardMaterial3D.new()
	m.albedo_color=color
	m.roughness=.88
	return m
func assembly(result: Dictionary, label: String, pos: Vector3) -> Node3D:
	if not result.ok:
		push_error(label+": "+str(result.error))
		failures+=1
		return null
	stats[label]=result.triangles
	return Arch.add_to(scene,result,label,Transform3D(Basis.IDENTITY,pos))
func box(label: String,pos: Vector3,size: Vector3,mat: Material) -> void:
	var n := MeshInstance3D.new()
	n.name=label
	var b := BoxMesh.new()
	b.size=size
	b.material=mat
	n.mesh=b
	n.position=pos
	scene.add_child(n)
func wall_chart(w:float,h:float,z:float,opening:Rect2,keep:float,frame:float,mat:Material)->Dictionary:
	var left:float=-w*.5+keep
	var right:float=w*.5-keep
	if right-left<.1:return Arch.fail("Reserved chart too narrow")
	var xs:Array[float]=[left,right]
	var ys:Array[float]=[0.0,h]
	var reject:Rect2=opening.grow(frame) if opening.has_area() else Rect2()
	if reject.has_area():
		for v:float in [reject.position.x,reject.end.x]:
			if v>left+.001 and v<right-.001:xs.append(v)
		for v:float in [reject.position.y,reject.end.y]:
			if v>.001 and v<h-.001:ys.append(v)
	xs.sort();ys.sort()
	var b:=Arch.MeshBuild.new(1.0)
	for j in range(ys.size()-1):
		for i in range(xs.size()-1):
			var a:float=xs[i];var q:float=xs[i+1];var y:float=ys[j];var t:float=ys[j+1]
			if reject.has_point(Vector2((a+q)*.5,(y+t)*.5)):continue
			b.polygon("front",[Vector3(a,y,z),Vector3(q,y,z),Vector3(q,t,z),Vector3(a,t,z)],Vector3.BACK,mat,"wall")
	return Arch.complete([b.part("ReservedExterior")])
func wall_finish(w:float,h:float,z:float,opening:Rect2,keep:float,frame:float,mat:Material,t:Transform3D,normal_only:bool,seed:int)->Dictionary:
	var chart:=wall_chart(w,h,z,opening,keep,frame,mat)
	if not chart.ok:return chart
	var temp:=Arch.add_to(scene,chart,"TransientWallChart",t)
	if temp==null:return Arch.fail("Chart installation refused")
	var src:=temp.get_child(0) as MeshInstance3D
	var s:Dictionary={"surface":0,"style":0,"width":.52,"height":.31,"depth":.11,"gap":.038,"missing":.02,"wear":.12,"seed":seed,"grain":0.0,"res":512,"triangle_limit":22000,"memory_limit":96*1048576,"finish_repair":true}
	var r:=Baker.generate(src,s)
	if not r.ok or not r.fallback_supported:
		temp.free()
		return Arch.fail("Wall control refused: "+str(r.get("error","unsupported")))
	var n:=MeshInstance3D.new()
	n.name="NormalWall" if normal_only else "RealWall"
	n.mesh=r.flat if normal_only else r.detail
	scene.add_child(n,true);n.global_transform=src.global_transform
	temp.free()
	return {"ok":true,"stats":r.stats}
func _run() -> void:
	var args := OS.get_cmdline_user_args()
	var validation := "--validate" in args
	var normal_only := "--normal" in args
	var prior := "--prior" in args
	var night := "--night" in args
	if not validation and RenderingServer.get_current_rendering_method()!="forward_plus":
		push_error("Forward+ required")
		quit(2)
		return
	root.add_child(scene)
	var stone := material(Color(.56,.51,.42),17)
	var plaster := material(Color(.69,.61,.48),21)
	var roof := material(Color(.44,.18,.115),31)
	var trim := material(Color(.30,.21,.13),37)
	var floor_mat := material(Color(.39,.41,.36),39)
	box("Ground",Vector3(0,-.15,-4),Vector3(36,.30,36),floor_mat)
	var opening := Rect2(-.8,0,1.6,2.3)
	var lower:=assembly(Arch.walls(8,7,2.8,.45,opening,stone,stone,stone),"Lower",Vector3(0,0,-6))
	assembly(Arch.walls(8,7,2.35,.4,Rect2(),plaster,plaster,plaster),"Upper",Vector3(0,2.8,-6))
	assembly(Arch.roof(8,7,5.15,32,.2,.35,.4,roof,plaster,roof,17),"Roof",Vector3(0,0,-6))
	assembly(Arch.door_frame(opening,3.5,.22,.34,.12,.025,trim,21),"Frame",Vector3(0,0,-6))
	assembly(Arch.corner_quoins(8,7,2.8,.33,.11,.026,stone,23),"Quoins",Vector3(0,0,-6))
	assembly(Arch.arch(1.3,2.05,.65,.72,13,.02,stone,stone,17),"Arch",Vector3(7,1.7,-8))
	var stair:=assembly(Arch.staircase(2.4,5.2,1.7,8,.8,stone),"Stairs",Vector3(7,0,-2))
	box("Landing",Vector3(7,.85,-9.5),Vector3(5,1.7,3),stone)
	# Ordinary painted-window dressing. Separate from roof/door geometry.
	for x in [-2.25,2.25]:
		box("Window",Vector3(x,3.9,-2.475),Vector3(.95,1.05,.055),trim)
		box("Sill",Vector3(x,3.34,-2.40),Vector3(1.18,.10,.22),stone)
	if not prior and lower!=null and stair!=null:
		var house:=Vector3(0,0,-6)
		var records:Array=[]
		records.append(wall_finish(8,2.8,.225,opening,.52,.245,stone,Transform3D(Basis.IDENTITY,house+Vector3(0,0,3.275)),normal_only,34))
		records.append(wall_finish(8,2.8,.225,Rect2(),.52,.245,stone,Transform3D(Basis(Vector3.UP,PI),house+Vector3(0,0,-3.275)),normal_only,35))
		records.append(wall_finish(6.1,2.8,.225,Rect2(),.07,.245,stone,Transform3D(Basis(Vector3.UP,PI*.5),house+Vector3(3.775,0,0)),normal_only,36))
		records.append(wall_finish(6.1,2.8,.225,Rect2(),.07,.245,stone,Transform3D(Basis(Vector3.UP,-PI*.5),house+Vector3(-3.775,0,0)),normal_only,37))
		for row:Dictionary in records:
			if not row.ok:push_error(str(row.error));quit(1);return
		stats["WallControls"]=records
		var risers:=Arch.bake_relief(stair,{"riser":{"style":0,"width":.44,"height":.17,"depth":.05,"gap":.021,"missing":0.0,"wear":.12,"seed":7,"grain":0.0,"res":128,"finish_repair":true}},30000,64*1048576,null,normal_only)
		if not risers.ok:push_error(str(risers.error));quit(1);return
		stats["RiserControls"]=risers
		var tiles:=Roof.build(8.0,7.0,5.15,32.0,.20,.35,roof,57,.48,.44,.075,.018,1.0,512)
		if not tiles.ok:push_error(str(tiles.error));quit(1);return
		var mode:Dictionary=tiles.flat if normal_only else tiles.detail
		if Arch.add_to(scene,mode,"TileControl",Transform3D(Basis.IDENTITY,house))==null:quit(1);return
		stats["RoofTiles"]=tiles.meta
	if failures>0 or lower==null:
		quit(1)
		return
	var env := WorldEnvironment.new()
	env.environment=Environment.new()
	env.environment.background_mode=Environment.BG_COLOR
	env.environment.background_color=Color(.10,.13,.19) if night else Color(.37,.5,.67)
	env.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color=Color(.34,.45,.65) if night else Color(.75,.84,1.0)
	env.environment.ambient_light_energy=.42 if night else .48
	scene.add_child(env)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees=Vector3(-32,-28,0) if night else Vector3(-35,-42,0)
	sun.light_color=Color(.60,.73,1.0) if night else Color(1,.86,.68)
	sun.light_energy=.24 if night else 1.25
	sun.shadow_enabled=true
	scene.add_child(sun)
	if night:
		var lamp := OmniLight3D.new()
		lamp.position=Vector3(0,2.5,-1.7)
		lamp.light_color=Color(1,.64,.31)
		lamp.light_energy=4.0
		lamp.omni_range=8
		lamp.shadow_enabled=true
		scene.add_child(lamp)
	var cam := Camera3D.new()
	scene.add_child(cam)
	cam.current=true
	cam.fov=49
	print("ARCHITECTURE_FIXTURE ",JSON.stringify(stats))
	if validation:
		quit()
		return
	var out := OS.get_environment("DOTS_ARTIFACT_DIR")
	if out.is_empty():
		quit(2)
		return
	DirAccess.make_dir_recursive_absolute(out)
	var tag := ("prior" if prior else "normal" if normal_only else "detail")+("_night" if night else "_day")
	var target := Vector3(1.8,2.0,-5.0)
	var dir := Vector3(0.19,.32,1).normalized()
	var shots := [
		["14m",target+14*dir,target],
		["close",Vector3(3.8,2.4,2.3),Vector3(0,2,-2.5)],
		["arch",Vector3(9.0,3.2,-.3),Vector3(7,2.5,-7.2)],
		["roof_14m",Vector3(0,5.5,-5)+14*Vector3(.56,.22,1).normalized(),Vector3(0,5.5,-5)],
		["roof_close",Vector3(5.2,6.7,1.0),Vector3(2,5.65,-3)],
		["motion_1",target+14*dir.rotated(Vector3.UP,.08),target],
		["motion_2",target+14*dir.rotated(Vector3.UP,.16),target]]
	for shot in shots:
		cam.position=shot[1]
		cam.look_at(shot[2])
		for i in range(5):
			await process_frame
			await RenderingServer.frame_post_draw
		var img := root.get_texture().get_image()
		if img==null or img.is_empty() or img.get_size()!=Vector2i(960,540):
			push_error("Missing real buffer")
			quit(2)
			return
		var path := "%s/%s_%s.png"%[out,tag,shot[0]]
		if img.save_png(path)!=OK:
			quit(2)
			return
		print("FORWARD_PLUS_CAPTURE ",path)
	quit()
