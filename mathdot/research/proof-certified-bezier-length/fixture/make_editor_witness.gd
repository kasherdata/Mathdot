extends SceneTree
# Build an isolated editor witness, not installed in any real user project.
const OPT := "mathdot_quality_bake_enabled"
const STATUS := "get_mathdot_quality_bake_status"
func _initialize() -> void:
	call_deferred("_run")
func attach(parent: Node3D, label: String, c: Curve3D, offset: Vector3) -> void:
	var p := Path3D.new()
	p.name = label
	p.position=offset
	p.curve=c
	parent.add_child(p)
	p.owner=parent
func straight() -> Curve3D:
	var c := Curve3D.new()
	c.add_point(Vector3.ZERO,Vector3.ZERO,Vector3(1,0,0))
	c.add_point(Vector3(3,0,0),Vector3(-1,0,0),Vector3.ZERO)
	c.set_point_tilt(0,0.35)
	return c
func _run() -> void:
	var out := "res://editor_quality_witness.tscn"
	if FileAccess.file_exists(out):
		push_error("Refusing to overwrite existing fixture")
		quit(2)
		return
	var valid := straight()
	valid.set(OPT,true)
	var legacy := straight()
	var finite_refused := Curve3D.new()
	finite_refused.bake_interval=0.01
	finite_refused.add_point(Vector3.ZERO,Vector3.ZERO,Vector3(7,0,0))
	finite_refused.add_point(Vector3(20,0,0),Vector3(-7,0,0),Vector3.ZERO)
	finite_refused.set_point_tilt(0,0.35)
	finite_refused.set(OPT,true)
	var raw_refused := Curve3D.new()
	raw_refused.add_point(Vector3.ZERO,Vector3.ZERO,Vector3(INF,0,0))
	raw_refused.add_point(Vector3(INF,0,0))
	raw_refused.add_point(Vector3(3,0,0),Vector3(-1,0,0),Vector3.ZERO)
	raw_refused.set_point_tilt(0,0.35)
	raw_refused.set_point_tilt(2,-0.25)
	raw_refused.set(OPT,true)
	if valid.call(STATUS)!=1 or finite_refused.call(STATUS)!=4 or raw_refused.call(STATUS)!=3 or legacy.call(STATUS)!=0:
		push_error("Editor witness control setup wrong")
		quit(1)
		return
	var scene := Node3D.new()
	scene.name="QualityEditorWitness"
	attach(scene,"ValidQuality",valid,Vector3(0,0,0))
	attach(scene,"Legacy",legacy,Vector3(0,0,3))
	attach(scene,"FiniteBudgetRefused",finite_refused,Vector3(0,0,6))
	attach(scene,"RawNonfiniteRefused",raw_refused,Vector3(0,0,9))
	var packed := PackedScene.new()
	var err := packed.pack(scene)
	if err==OK:
		err=ResourceSaver.save(packed,out)
	scene.free()
	print("EDITOR_QUALITY_WITNESS="+JSON.stringify({"ok":err==OK,"path":out,"valid":1,"legacy":0,"finite_refused":4,"raw_refused":3}))
	quit(0 if err==OK else 1)
