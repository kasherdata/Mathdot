@tool
extends Resource
## Save once from an editor tool; load without triangulation or landing searches.
@export var centers:PackedVector3Array
@export var areas:PackedFloat32Array
@export var boundaries:PackedFloat32Array
@export var cell_vertices:PackedInt32Array
@export var vertex_count:int
@export var endpoints:PackedInt32Array
@export var widths:PackedFloat32Array
@export var lengths:PackedFloat32Array
@export var kinds:PackedInt32Array
@export var mesh:ArrayMesh
func configure(node:Node)->bool:
	return node.configure(centers,areas,boundaries,cell_vertices,vertex_count,endpoints,widths,lengths,kinds)
