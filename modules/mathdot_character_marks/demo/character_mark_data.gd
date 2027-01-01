@tool
extends Resource
## Save one preparation resource per authored mesh in the editor/loading step.
@export var mesh: ArrayMesh
@export var rest: PackedVector3Array
@export var bones: PackedInt32Array
@export var weights: PackedFloat32Array
@export var triangles: PackedInt32Array
var last_error := ""

func prepare(source: ArrayMesh, allow_script_reference := false) -> bool:
	var helper: Object
	if ClassDB.class_exists("MathdotCharacterMarkGeometry"):
		helper = ClassDB.instantiate("MathdotCharacterMarkGeometry")
	elif allow_script_reference:
		helper = preload("geometry_reference.gd").new()
	else:
		last_error = "MathdotCharacterMarkGeometry is not compiled in."
		return false
	var result: Dictionary = helper.prepare(source)
	if not result.get("ok",false):
		last_error = result.get("error","Preparation refused.")
		return false
	mesh = result.mesh
	rest = result.rest
	bones = result.bones
	weights = result.weights
	triangles = result.triangles
	last_error = ""
	return true
