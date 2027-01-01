@tool
extends Resource
# Explicit rig/profile coordinates in a rigid wrist authoring frame, in metres.
@export var bases:PackedVector3Array
@export var forwards:PackedVector3Array
@export var curls:PackedVector3Array
@export var lengths:PackedVector3Array
@export var radii:PackedFloat32Array
@export var limits:PackedVector3Array
@export var angles:PackedVector3Array
@export var contact_errors:PackedFloat32Array
@export var sample_clearances:PackedFloat32Array
@export var admitted:PackedByteArray
@export var source_description:String
