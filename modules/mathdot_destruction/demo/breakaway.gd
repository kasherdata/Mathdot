@tool
class_name MathdotBreakaway
extends Node3D
## Opt-in controller for editor-authored decorative toy blocks.
## Children are RigidBody3D, initially frozen, named in ordered_pieces.
@export var ordered_pieces: Array[NodePath]=[]
@export var offsets: PackedInt32Array=PackedInt32Array([0])
@export var dependencies: PackedInt32Array
@export_range(1, 8, 1) var release_budget: int=4
@export_range(1, 64, 1) var dynamic_limit: int=24
@export_range(1, 10, 0.25) var cosmetic_timeout: float=5.0
@export var stock_reference: bool=false
## Cosmetic fictional event directional motion; never an inferred structural value.
@export var event_drift: Vector3=Vector3.ZERO
signal released_piece(piece: int)
var states: PackedByteArray
var pieces: Array[RigidBody3D]=[]
var pending: Array[int]=[]
var active: Dictionary={}
var initiating: Dictionary={}
var elapsed: float=0.0
var finished: int=0
var error: String=""
var graph: Object
static var global_active: int=0
static var budget_frame: int=-1
static var budget_left: int=8
const GLOBAL_DYNAMIC_CAP=64

func _ready() -> void:
	set_physics_process(false)
	if Engine.is_editor_hint():
		return
	if ordered_pieces.size()>512 or dependencies.size()>4096 or offsets.size()!=ordered_pieces.size()+1 or offsets[0]!=0 or offsets[-1]!=dependencies.size():
		error="Graph bounds or offsets invalid"
		return
	for i in ordered_pieces.size():
		var body=get_node_or_null(ordered_pieces[i]) as RigidBody3D
		if body==null or body in pieces or offsets[i]<0 or offsets[i+1]<offsets[i] or offsets[i+1]>dependencies.size():
			error="Invalid ordered piece or offset"
			return
		for k in range(offsets[i],offsets[i+1]):
			if dependencies[k]<0 or dependencies[k]>=i:
				error="Graph not topologically ordered"
				return
		pieces.append(body)
	if not stock_reference:
		if not ClassDB.class_exists("MathdotBreakGraph"):
			error="Native class absent; use explicit stock reference"
			return
		graph=ClassDB.instantiate("MathdotBreakGraph")
	if not global_basis.get_scale().is_equal_approx(Vector3.ONE):
		error="Bake scale into mesh and collision shapes before runtime"
		return
	for body in pieces:
		# Frozen authored nodes retain opaque material references, LODs and transforms.
		body.freeze=true
	states.resize(pieces.size())
	states.fill(0)

func release_event(index: int) -> bool:
	if Engine.is_editor_hint() or not error.is_empty() or index<0 or index>=states.size():
		return false
	var next: PackedByteArray
	if stock_reference:
		next=states.duplicate()
		next[index]=1
		for i in next.size():
			for j in range(offsets[i],offsets[i+1]):
				if next[dependencies[j]]!=0:
					next[i]=1
	else:
		next=graph.propagate(offsets,dependencies,states,index)
	if next.size()!=states.size():
		return false
	if states[index]==0:
		initiating[index]=true
	for i in states.size():
		if states[i]==0 and next[i]!=0:
			pending.push_back(i)
	states=next
	if not pending.is_empty():
		set_physics_process(true)
	return true

func _physics_process(delta: float) -> void:
	elapsed+=delta
	for index in active.keys():
		var body=pieces[index]
		if body.sleeping or elapsed-float(active[index])>=cosmetic_timeout:
			# Cosmetic budget fallback: retain pose, stop simulation. Never delete visible rubble.
			body.freeze=true
			active.erase(index)
			global_active-=1
			finished+=1
	var frame=Engine.get_physics_frames()
	if budget_frame!=frame:
		budget_frame=frame
		budget_left=8
	var take=mini(mini(release_budget,budget_left),mini(GLOBAL_DYNAMIC_CAP-global_active,mini(dynamic_limit-active.size(),pending.size())))
	budget_left-=take
	global_active+=take
	for j in take:
		var index: int=pending.pop_front()
		var body=pieces[index]
		body.freeze=false
		body.sleeping=false
		if initiating.has(index):
			initiating.erase(index)
			if event_drift.is_finite():
				body.linear_velocity=global_basis*event_drift.limit_length(4.0)
		active[index]=elapsed
		released_piece.emit(index)
	if pending.is_empty() and active.is_empty():
		set_physics_process(false)

func _exit_tree() -> void:
	global_active=maxi(0,global_active-active.size())
	active.clear()
