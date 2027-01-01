@tool
class_name MathdotNaturalGround
extends Node3D
const Terrain=preload("res://addons/mathdot_natural_ground/terrain_baker.gd")
const Dressing=preload("res://addons/mathdot_natural_ground/decorative_ground.gd")
@export_range(9,129,2) var resolution:=65
@export_range(16,100,.5) var extent_m:=16.0
@export var seed_value:=41
@export_range(0,120,1) var erosion_iterations:=50
@export var source_heightmap:Texture2D
@export var decorative_ruin:=true
@export var blend_contacts:=true
## Optional extra local X/Z footprints for existing walls, rock bases or tree roots.
@export var contact_footprints:Array[Rect2]=[]
@export var terrain_collision:=false
@export var output_masks:Texture2D
@export_tool_button("Bake decorative ground", "MeshInstance3D") var bake_action=bake
@export_tool_button("Clear generated ground", "Remove") var clear_action=clear_bake
@export_multiline var last_report:="Not baked"
static func combine(meshes:Array)->ArrayMesh:
	var st:=SurfaceTool.new()
	for mesh in meshes:st.append_from(mesh,0,Transform3D.IDENTITY)
	return Dressing.set_material(st.commit())
func generate()->Dictionary:
	if resolution<9 or resolution>129 or extent_m<16 or extent_m>100:return {"ok":false,"error":"Resolution/extent refused"}
	var image:Image=source_heightmap.get_image() if source_heightmap else null
	if image and image.is_compressed() and image.decompress()!=OK:return {"ok":false,"error":"Heightmap decode failed"}
	var h:=Terrain.make_heights(resolution,extent_m,seed_value,image)
	var erosion:=Terrain.erosion(h,resolution,erosion_iterations)
	if not erosion.ok:return {"ok":false,"error":"Erosion refused"}
	var footprints:=Dressing.contact_rects()
	footprints.append_array(contact_footprints)
	var masks:=Terrain.make_masks(erosion.height,erosion.flow,resolution,extent_m,footprints,blend_contacts,seed_value)
	var stone:=Dressing.build(erosion.height,resolution,extent_m,seed_value,decorative_ruin,blend_contacts)
	var terrain:=Terrain.surface(erosion.height,resolution,extent_m,masks.weights)
	return {"ok":true,"terrain":terrain,"stones":combine(stone.meshes),"mask":masks.image,"stats":{"solid_error":erosion.solid_error,"water_error":erosion.water_error,"pieces":stone.meshes.size(),"removed":stone.removed}}
func bake()->void:
	if not Engine.is_editor_hint():return
	var result:=generate()
	if not result.ok:
		last_report=result.error
		return
	clear_bake()
	var root:=get_tree().edited_scene_root
	for key in ["terrain","stones"]:
		var instance:=MeshInstance3D.new()
		instance.name="Natural_"+key
		instance.mesh=result[key];instance.set_meta("mathdot_ground",true)
		add_child(instance);instance.owner=root
		if key=="terrain" and terrain_collision:
			var body:=StaticBody3D.new();var shape:=CollisionShape3D.new()
			shape.shape=instance.mesh.create_trimesh_shape()
			body.add_child(shape);instance.add_child(body);body.owner=root;shape.owner=root
	output_masks=ImageTexture.create_from_image(result.mask)
	last_report=str(result.stats)
func clear_bake()->void:
	for child in get_children():
		if child.has_meta("mathdot_ground"):
			remove_child(child);child.queue_free()
