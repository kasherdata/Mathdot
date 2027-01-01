@tool
extends Resource
const DIM=24
@export var features:PackedFloat32Array
@export var scales:PackedFloat32Array
@export var clips:PackedStringArray
@export var times:PackedFloat32Array
@export var durations:PackedFloat32Array
# 1 eligible, 2 protected until completed, 4 looping; bits 3/4 foot contacts, 32 contact data valid.
@export var flags:PackedByteArray
@export var sample_rate:float
@export var horizons:PackedFloat32Array=PackedFloat32Array([0.2,0.4,0.6])
func row_count()->int:return clips.size()
func row_features(row:int)->PackedFloat32Array:
 return features.slice(row*DIM,(row+1)*DIM) if row>=0 and row<clips.size() else PackedFloat32Array()
func make_native()->RefCounted:
 if not ClassDB.class_exists("MathdotMotionMatchTable"):return null
 var table:RefCounted=ClassDB.instantiate("MathdotMotionMatchTable")
 if not table.call("configure",features,scales,clips,times,durations,flags):
  push_error(table.call("get_last_error"))
  return null
 return table

