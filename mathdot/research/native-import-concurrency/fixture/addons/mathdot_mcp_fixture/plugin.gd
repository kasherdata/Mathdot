@tool
extends EditorPlugin
const MODEL="res://generated_triangle.gltf"
const SCENE="res://fixture_a.tscn"
const PHASE="res://.godot/mathdot_import_probe_phase.json"
const TMP="res://.godot/mathdot_import_probe_phase.tmp"
const RELEASE="res://.godot/mathdot_import_probe_release"
const DONE="res://.godot/mathdot_import_probe_done"
const GLTF="""{"asset":{"version":"2.0","generator":"Mathdot synthetic fixture"},"scene":0,"scenes":[{"nodes":[0]}],"nodes":[{"mesh":0,"name":"SyntheticTriangle"}],"meshes":[{"primitives":[{"attributes":{"POSITION":0},"indices":1,"mode":4}]}],"buffers":[{"byteLength":44,"uri":"data:application/octet-stream;base64,AAAAAAAAAAAAAAAAAACAPwAAAAAAAAAAAAAAAAAAgD8AAAAAAAABAAIAAAA="}],"bufferViews":[{"buffer":0,"byteOffset":0,"byteLength":36,"target":34962},{"buffer":0,"byteOffset":36,"byteLength":6,"target":34963}],"accessors":[{"bufferView":0,"componentType":5126,"count":3,"type":"VEC3","min":[0,0,0],"max":[1,1,0]},{"bufferView":1,"componentType":5123,"count":3,"type":"SCALAR","min":[0],"max":[2]}]}"""
var fs: EditorFileSystem
var scene_probe
var run_probe
var initial_scene: Dictionary={}
var run_id: String=""
var checks:=0
var failed:=0
var start_events:=0
var finish_events:=0
var active_capture_ok:=false
var signal_capture_ok:=false
var active_seen:=false
var signal_start_tick:=0
var signal_end_tick:=0
func _enter_tree() -> void:
	call_deferred("_test")
func expect(ok: bool,label: String) -> void:
	checks+=1
	if not ok:
		failed+=1
		push_error(label)
func heartbeat() -> int:
	if not FileAccess.file_exists("user://import_probe_heartbeat.txt"):
		return 0
	var s=FileAccess.get_file_as_string("user://import_probe_heartbeat.txt")
	return s.to_int() if s.is_valid_int() else 0
func connected_id() -> String:
	var r: Dictionary=run_probe.capture()
	if not r.get("ok",false) or not r.get("editor_playing",false) or r.get("tracked_launch_count",0)!=1:
		return ""
	var row: Dictionary=r.instances[0]
	return row.id if row.debugger_status=="reported_pid_match" else ""
func native_unchanged() -> bool:
	var c: Dictionary=scene_probe.capture()
	if not c.get("ok",false):
		return false
	return scene_probe.read(initial_scene.epoch,initial_scene.revision).mode=="unchanged" and connected_id()==run_id and not run_id.is_empty()
func phase(phase_name: String) -> void:
	var f=FileAccess.open(TMP,FileAccess.WRITE)
	if not f:
		return
	f.store_string(JSON.stringify({"phase":phase_name,"scanning":fs.is_scanning(),"importing":fs.is_importing(),"start_events":start_events,"finish_events":finish_events,"active_seen":active_seen,"active_capture_ok":active_capture_ok,"signal_capture_ok":signal_capture_ok,"heartbeat":heartbeat(),"import_start_tick":signal_start_tick,"import_finish_tick":signal_end_tick}))
	f.close()
	DirAccess.rename_absolute(ProjectSettings.globalize_path(TMP),ProjectSettings.globalize_path(PHASE))
func wait_for(predicate: Callable,ms: int) -> bool:
	var deadline=Time.get_ticks_msec()+ms
	while Time.get_ticks_msec()<deadline:
		if predicate.call():
			return true
		await get_tree().create_timer(.025).timeout
	return false
func _import_start(paths: PackedStringArray) -> void:
	if MODEL not in paths:
		return
	start_events+=1
	signal_start_tick=heartbeat()
	active_seen=active_seen or fs.is_scanning() or fs.is_importing()
	signal_capture_ok=native_unchanged()
	phase("importing_signal")
func _import_finish(paths: PackedStringArray) -> void:
	if MODEL not in paths:
		return
	finish_events+=1
	signal_end_tick=heartbeat()
func grid_gltf(n: int) -> String:
	var verts=(n+1)*(n+1)
	var indexes=n*n*6
	var off=verts*12
	var data:=PackedByteArray()
	data.resize(off+indexes*4)
	for y in range(n+1):
		for x in range(n+1):
			var k=(y*(n+1)+x)*12
			data.encode_float(k,float(x)/float(n))
			data.encode_float(k+4,float(y)/float(n))
			data.encode_float(k+8,0.0)
	var cursor=off
	for y in range(n):
		for x in range(n):
			var a=y*(n+1)+x
			var b=a+1
			var c=a+n+1
			var d=c+1
			for idx in [a,b,c,b,d,c]:
				data.encode_u32(cursor,idx)
				cursor+=4
	return JSON.stringify({"asset":{"version":"2.0","generator":"Mathdot synthetic grid"},"scene":0,"scenes":[{"nodes":[0]}],"nodes":[{"mesh":0,"name":"SyntheticGrid"}],"meshes":[{"primitives":[{"attributes":{"POSITION":0},"indices":1,"mode":4}]}],"buffers":[{"byteLength":data.size(),"uri":"data:application/octet-stream;base64,"+Marshalls.raw_to_base64(data)}],"bufferViews":[{"buffer":0,"byteOffset":0,"byteLength":off,"target":34962},{"buffer":0,"byteOffset":off,"byteLength":indexes*4,"target":34963}],"accessors":[{"bufferView":0,"componentType":5126,"count":verts,"type":"VEC3","min":[0,0,0],"max":[1,1,0]},{"bufferView":1,"componentType":5125,"count":indexes,"type":"SCALAR","min":[0],"max":[verts-1]}]})
func use_grid() -> bool:
	return ProjectSettings.get_setting("mathdot/import_probe/use_grid",false)
func check_mesh() -> bool:
	var packed=ResourceLoader.load(MODEL,"PackedScene",ResourceLoader.CACHE_MODE_IGNORE)
	if not packed is PackedScene:
		return false
	var root=packed.instantiate()
	if not root:
		return false
	var pending: Array[Node]=[root]
	var found:=false
	var walked:=0
	while not pending.is_empty() and walked<32:
		var n=pending.pop_back()
		walked+=1
		if n is MeshInstance3D and n.mesh is ArrayMesh and n.mesh.get_surface_count()==1:
			var arrays=n.mesh.surface_get_arrays(0)
			var v: PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
			var ix=arrays[Mesh.ARRAY_INDEX]
			if n.mesh.surface_get_primitive_type(0)==Mesh.PRIMITIVE_TRIANGLES:
				if use_grid():
					var indexed=ix!=null and ix.size()>0
					var index_count=ix.size() if indexed else v.size()
					if index_count==221184:
						var area:=0.0
						var valid:=true
						for i in range(0,index_count,3):
							var a=ix[i] if indexed else i
							var b=ix[i+1] if indexed else i+1
							var c=ix[i+2] if indexed else i+2
							if mini(a,mini(b,c))<0 or maxi(a,maxi(b,c))>=v.size():
								valid=false
								break
							area+=(v[b]-v[a]).cross(v[c]-v[a]).length()*.5
						found=valid and absf(area-1.0)<.01
				elif v.size()==3 and (ix==null or ix.size()==0 or ix.size()==3):
					found=absf((v[1]-v[0]).cross(v[2]-v[0]).length()*.5-.5)<.001
		for child in n.get_children():
			pending.append(child)
	root.free()
	return found
func _test() -> void:
	fs=EditorInterface.get_resource_filesystem()
	if fs==null or not ClassDB.class_exists("MathdotEditorSnapshot") or not ClassDB.class_exists("MathdotEditorRunSnapshot") or FileAccess.file_exists(MODEL) or FileAccess.file_exists(MODEL+".import") or FileAccess.file_exists(RELEASE) or FileAccess.file_exists(DONE) or FileAccess.file_exists("user://import_probe_started.txt"):
		push_error("fixture prerequisites; use fresh project/profile")
		get_tree().quit(1)
		return
	scene_probe=ClassDB.instantiate("MathdotEditorSnapshot")
	run_probe=ClassDB.instantiate("MathdotEditorRunSnapshot")
	fs.resources_reimporting.connect(_import_start)
	fs.resources_reimported.connect(_import_finish)
	# Wait until the editor auto-opens its main scene, then switch explicitly.
	expect(await wait_for(func(): return EditorInterface.get_edited_scene_root()!=null and not fs.is_scanning() and not fs.is_importing(),30000),"initial editor startup completed")
	EditorInterface.open_scene_from_path(SCENE)
	expect(await wait_for(func(): return EditorInterface.get_edited_scene_root()!=null and EditorInterface.get_edited_scene_root().scene_file_path==SCENE and not fs.is_scanning() and not fs.is_importing(),15000),"editor scene loaded and idle")
	if failed:
		print("NATIVE_IMPORT_CHECKS=",checks," FAILED=",failed)
		get_tree().quit(1)
		return
	EditorInterface.play_main_scene()
	expect(await wait_for(func(): return not connected_id().is_empty() and FileAccess.file_exists("user://import_probe_started.txt") and heartbeat()>0,15000),"actual separate game active")
	run_id=connected_id()
	expect(scene_probe.capture().get("ok",false),"initial native scene capture")
	initial_scene=scene_probe.read()
	var saved_before=FileAccess.get_file_as_string(SCENE)
	expect(not fs.is_scanning() and not fs.is_importing() and fs.get_file_type(MODEL).is_empty(),"model absent before pending barrier")
	phase("pending_fixture_barrier")
	if not await wait_for(func(): return FileAccess.file_exists(RELEASE),15000):
		expect(false,"host did not observe pending barrier")
	else:
		var f=FileAccess.open(MODEL,FileAccess.WRITE)
		expect(f!=null,"stage synthetic model")
		if f:
			f.store_string(grid_gltf(192) if use_grid() else GLTF)
			f.close()
			fs.scan()
			active_seen=active_seen or fs.is_scanning() or fs.is_importing()
			if fs.is_scanning() or fs.is_importing():
				active_capture_ok=native_unchanged()
			phase("scan_requested")
			expect(await wait_for(func(): return finish_events>0 and not fs.is_scanning() and not fs.is_importing(),20000),"native model import completes")
			expect(start_events>=1 and finish_events>=1,"exact import start and completion signals")
			expect(active_seen and (active_capture_ok or signal_capture_ok),"actual scanning/import active read on main thread")
			expect(fs.get_file_type(MODEL)=="PackedScene" and FileAccess.file_exists(MODEL+".import"),"native imported resource type and metadata")
			expect(check_mesh(),"actual imported mesh area and triangle count")
			expect(native_unchanged(),"scene revision and connected game id unchanged")
			expect(FileAccess.get_file_as_string(SCENE)==saved_before,"import not scene disk modification")
			expect(not FileAccess.file_exists("user://import_probe_finished.txt"),"game still active after import")
	phase("ready" if failed==0 else "failed")
	expect(await wait_for(func(): return FileAccess.file_exists(DONE),15000),"host observed final phase")
	print("NATIVE_IMPORT_CHECKS=",checks," FAILED=",failed," import_start_tick=",signal_start_tick," import_finish_tick=",signal_end_tick," active_seen=",active_seen," active_capture=",active_capture_ok," signal_capture=",signal_capture_ok)
	EditorInterface.stop_playing_scene()
	for i in range(10):
		await get_tree().process_frame
	get_tree().quit(0 if failed==0 else 1)
