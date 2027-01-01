extends Node3D
const Terrain=preload("res://addons/mathdot_natural_ground/terrain_baker.gd")
const Dressing=preload("res://addons/mathdot_natural_ground/decorative_ground.gd")
const Author=preload("res://addons/mathdot_natural_ground/natural_ground.gd")
const N:=65
const EXTENT:=16.0
const SEED:=41
var modes: Array[Dictionary]=[]
func export_mesh(mesh:Mesh)->Dictionary:
	var a:=mesh.surface_get_arrays(0)
	var vertices:Array=[]
	var colors:Array=[]
	for p:Vector3 in a[Mesh.ARRAY_VERTEX]:vertices.append([p.x,p.y,p.z])
	for c:Color in a[Mesh.ARRAY_COLOR]:colors.append([c.r,c.g,c.b])
	var idx=a[Mesh.ARRAY_INDEX]
	if idx==null or idx.is_empty():idx=range(vertices.size())
	return {"verts":vertices,"indices":Array(idx),"colors":colors}
func make_mode(mode:int,h:PackedFloat64Array,flow:PackedFloat64Array)->Dictionary:
	var masks:=Terrain.make_masks(h,flow,N,EXTENT,Dressing.contact_rects(),mode==2,SEED)
	var stones:=Dressing.build(h,N,EXTENT,SEED,mode!=0,mode==2)
	var terrain:=Terrain.surface(h,N,EXTENT,masks.weights)
	return {"mode":mode,"terrain":terrain,"stones":Author.combine(stones.meshes),"mask":masks.image,"pieces":stones.meshes.size(),"removed":stones.removed}
func _ready()->void:
	var args:=OS.get_cmdline_user_args()
	var h:=Terrain.make_heights(N,EXTENT,SEED)
	var erosion:=Terrain.erosion(h,N,70)
	if not erosion.ok:push_error("Terrain generation failed");get_tree().quit(1);return
	var empty_flow:=PackedFloat64Array();empty_flow.resize(N*N)
	modes=[make_mode(0,h,empty_flow),make_mode(1,erosion.height,erosion.flow),make_mode(2,erosion.height,erosion.flow)]
	var active_mode:=0 if "--intact" in args else 1 if "--ordinary" in args else 2
	for key in ["terrain","stones"]:
		var m:=MeshInstance3D.new();m.mesh=modes[active_mode][key];add_child(m)
	var cam:=Camera3D.new();add_child(cam);cam.position=Vector3(7,9,10);cam.look_at(Vector3(-1.5,.9,0));cam.current=true;cam.fov=50
	var env:=WorldEnvironment.new();env.environment=Environment.new();env.environment.background_mode=Environment.BG_COLOR;env.environment.background_color=Color(.30,.40,.53);env.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR;env.environment.ambient_light_color=Color(.75,.82,.95);env.environment.ambient_light_energy=.50;add_child(env)
	var sun:=DirectionalLight3D.new();sun.rotation_degrees=Vector3(-32,-38,0);sun.shadow_enabled=true;sun.light_energy=2;add_child(sun)
	if "--export" in args:
		var output:Array=[]
		DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://visual_data"))
		for m in modes:
			m.mask.save_png("res://visual_data/mask_%d.png"%m.mode)
			output.append({"mode":m.mode,"terrain":export_mesh(m.terrain),"stones":export_mesh(m.stones)})
			print("MODE ",m.mode," pieces ",m.pieces," removed ",m.removed," triangles ",m.terrain.get_faces().size()/3+m.stones.get_faces().size()/3)
		var file:=FileAccess.open("res://visual_data/modes.json",FileAccess.WRITE)
		file.store_string(JSON.stringify(output));file.close()
		print("DEMO erosion solid_error ",erosion.solid_error," water_error ",erosion.water_error," max_height_change_m ",erosion.max_change)
		get_tree().quit()
