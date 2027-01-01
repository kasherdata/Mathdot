extends SceneTree
# The caller is the trusted local launcher. No externally supplied resource paths.
const REVISIONS={
	"good":"7bc9f28a179c08f53a27225c59e9186c2a21627a5fbeceff78f54d1426a88d14",
	"diagnostic":"f808686416409658af6a581b9967c56e947fb78a5adc63ab2b2c7b213220a882"
}
const MAX_LIBRARIES=16
const MAX_CLIPS=32
const MAX_TRACKS=128
const MAX_KEYS=256
const MAX_BONES=128
const MAX_PATH=256
const MAX_CHILDREN=1024
const MAX_JSON_BYTES=65536
var checks:=0
var failures:=0

func _initialize()->void:
	call_deferred("_test")

func fail(reason:String)->Dictionary:
	return {"ok":false,"reason":reason}

func type_name(t:int)->String:
	match t:
		Animation.TYPE_VALUE:return "value"
		Animation.TYPE_POSITION_3D:return "position_3d"
		Animation.TYPE_ROTATION_3D:return "rotation_3d"
		Animation.TYPE_SCALE_3D:return "scale_3d"
		Animation.TYPE_BLEND_SHAPE:return "blend_shape"
		Animation.TYPE_METHOD:return "method"
		Animation.TYPE_BEZIER:return "bezier"
		Animation.TYPE_AUDIO:return "audio"
		Animation.TYPE_ANIMATION:return "animation"
		_:return "other"

func resolve_bone(scope:Node,p:NodePath,expected_skeleton:Skeleton3D)->Dictionary:
	if p.is_absolute() or p.get_name_count()==0 or p.get_name_count()>16 or p.get_subname_count()!=1:
		return {"warning":"UNSUPPORTED_BONE_PATH"}
	var node:=scope
	for i in range(p.get_name_count()):
		var part:=String(p.get_name(i))
		if part.is_empty() or part=="." or part==".." or part.length()>128 or part.contains("/") or part.contains(":"):
			return {"warning":"UNSAFE_TRACK_PATH"}
		if node.get_child_count()>MAX_CHILDREN:
			return {"warning":"CHILD_BOUND"}
		var next:Node=null
		for child in node.get_children():
			if String(child.name)==part:
				next=child
				break
		if next==null:
			return {"warning":"MISSING_TARGET"}
		node=next
	if not node is Skeleton3D:
		return {"warning":"NOT_SKELETON"}
	var sk:=node as Skeleton3D
	if sk!=expected_skeleton:
		return {"warning":"OTHER_SKELETON"}
	if sk.get_bone_count()>MAX_BONES:
		return {"warning":"BONE_BOUND"}
	var bone:=String(p.get_subname(0))
	if bone.length()>128:
		return {"warning":"BONE_NAME_BOUND"}
	var idx:=sk.find_bone(bone)
	if idx<0:
		return {"warning":"MISSING_BONE"}
	return {"bone":bone,"bone_index":idx}

func key_value_is_valid(clip:Animation,track:int,key:int,t:int)->bool:
	var v=clip.track_get_key_value(track,key)
	if t==Animation.TYPE_ROTATION_3D:
		return typeof(v)==TYPE_QUATERNION and v.is_finite() and abs(v.length()-1.0)<0.0001
	return typeof(v)==TYPE_VECTOR3 and v.is_finite()

func inspect(scope:Node,player:AnimationPlayer,skeleton:Skeleton3D)->Dictionary:
	# A trusted caller provides already obtained authorized objects.
	# The fixture instantiates only exact known script-free scenes; nothing plays.
	if scope==null or player==null or skeleton==null or not scope.is_ancestor_of(player) or not scope.is_ancestor_of(skeleton) or player.is_playing() or player.get_script()!=null or skeleton.get_script()!=null:
		return fail("scope or native player")
	if player.get_parent()!=scope or player.root_node!=NodePath(".."):
		return fail("unsupported animation root")
	if skeleton.get_bone_count()>MAX_BONES:
		return fail("bone count bound")
	var bones=[]
	for i in range(skeleton.get_bone_count()):
		var name:=String(skeleton.get_bone_name(i))
		if name.length()>128:
			return fail("bone name bound")
		bones.append({"index":i,"name":name,"parent":skeleton.get_bone_parent(i)})
	var libraries=player.get_animation_library_list()
	if libraries.size()>MAX_LIBRARIES:
		return fail("library count bound")
	libraries.sort_custom(func(a,b):return String(a)<String(b))
	var clips=[]
	var all_track_count:=0
	var seen={}
	for lib_name in libraries:
		if String(lib_name).length()>128:
			return fail("library name bound")
		var lib:=player.get_animation_library(lib_name)
		var names:=lib.get_animation_list()
		names.sort_custom(func(a,b):return String(a)<String(b))
		if clips.size()+names.size()>MAX_CLIPS:
			return fail("clip count bound")
		for clip_name in names:
			if String(clip_name).length()>128:
				return fail("clip name bound")
			var clip:=lib.get_animation(clip_name)
			if clip==null or not is_finite(clip.length) or clip.length<=0:
				return fail("invalid clip duration")
			all_track_count+=clip.get_track_count()
			if all_track_count>MAX_TRACKS:
				return fail("track count bound")
			var clip_id:=clip.get_instance_id()
			seen[clip_id]=int(seen.get(clip_id,0))+1
			var resource_kind:="embedded" if "::" in clip.resource_path else ("local" if clip.resource_path.is_empty() else "external")
			var tracks=[]
			for i in range(clip.get_track_count()):
				var path:=clip.track_get_path(i)
				if String(path).length()>MAX_PATH:
					return fail("track path bound")
				var t:=clip.track_get_type(i)
				var keys:=clip.track_get_key_count(i)
				var supported:=t in [Animation.TYPE_POSITION_3D,Animation.TYPE_ROTATION_3D,Animation.TYPE_SCALE_3D]
				var warnings=[]
				var bone_data={}
				if not supported:
					warnings.append("UNSUPPORTED_TRACK_TYPE")
				else:
					bone_data=resolve_bone(scope,path,skeleton)
					if bone_data.has("warning"):
						warnings.append(bone_data.warning)
				if clip.track_is_imported(i):
					warnings.append("IMPORTED_TRACK")
				if not clip.track_is_enabled(i):
					warnings.append("DISABLED_TRACK")
				if clip.get_script()!=null or resource_kind=="external":
					warnings.append("UNSUPPORTED_RESOURCE_OWNERSHIP")
				if keys==0:
					warnings.append("NO_KEYS")
				elif keys>MAX_KEYS:
					warnings.append("KEY_INSPECTION_BOUND")
				elif supported:
					var last:=-1.0
					for k in range(keys):
						var time:=clip.track_get_key_time(i,k)
						if not is_finite(time) or time<0.0 or time>clip.length or time<=last:
							warnings.append("KEY_TIME_RANGE_OR_ORDER")
							break
						if not key_value_is_valid(clip,i,k,t):
							warnings.append("INVALID_KEY_VALUE")
							break
						last=time
				var row={"index":i,"path":String(path),"type":type_name(t),"key_count":keys,
					"enabled":clip.track_is_enabled(i),"imported":clip.track_is_imported(i),
					"candidate_typed_key_edit":warnings.is_empty(),"warnings":warnings}
				if bone_data.has("bone"):
					row["bone"]=bone_data.bone
					row["bone_index"]=bone_data.bone_index
				tracks.append(row)
			clips.append({"library":String(lib_name),"name":String(clip_name),"duration":clip.length,
				"loop_mode":clip.loop_mode,"resource_kind":resource_kind,"track_count":tracks.size(),"tracks":tracks,"_identity":clip_id})
	# A shared Animation resource is a warning, not an instruction to mutate it.
	for row in clips:
		if seen[row._identity]>1:
			for track in row.tracks:
				track.warnings.append("SHARED_CLIP")
				track.candidate_typed_key_edit=false
		row.erase("_identity")
	var result={"ok":true,"read_only":true,"native_write_available":false,"bones":bones,"clips":clips,"track_count":all_track_count}
	if JSON.stringify(result).to_utf8_buffer().size()>MAX_JSON_BYTES:
		return fail("output byte bound")
	return result

func record(kind:String)->Dictionary:
	if not REVISIONS.has(kind):
		return fail("unknown fixture")
	var path:="res://inventory_"+kind+".tscn"
	if FileAccess.get_sha256(path)!=REVISIONS[kind]:
		return fail("fixture revision")
	var packed:=load(path) as PackedScene
	var scene:=packed.instantiate() as Node3D
	var player:=scene.get_node("AnimationPlayer") as AnimationPlayer
	var skeleton:=scene.get_node("Rig") as Skeleton3D
	var result:=inspect(scene,player,skeleton)
	scene.free()
	if result.ok:
		result["fixture"]=kind
		result["revision"]=REVISIONS[kind]
		result["source_unchanged"]=FileAccess.get_sha256(path)==REVISIONS[kind]
	return result

func check(ok:bool,label:String)->void:
	checks+=1
	if not ok:
		failures+=1
		push_error(label)

func _test()->void:
	var good:=record("good")
	var diagnostic:=record("diagnostic")
	check(good.ok and diagnostic.ok,"native scene inventory")
	if failures:
		quit(1)
		return
	check(good==record("good") and diagnostic==record("diagnostic"),"deterministic reports")
	check(good.bones==[{"index":0,"name":"Root","parent":-1},{"index":1,"name":"Tip","parent":0}],"native bone hierarchy")
	check(good.clips.size()==2 and good.track_count==3,"two libraries and clips")
	check(good.clips[0].library=="" and good.clips[0].name=="Idle" and good.clips[0].duration==1.0,"default library Idle")
	check(good.clips[1].library=="combat" and good.clips[1].name=="Wave" and good.clips[1].duration==2.0,"named library Wave")
	check(good.clips[0].tracks[0].type=="position_3d" and good.clips[0].tracks[0].key_count==2 and good.clips[0].tracks[0].bone=="Root","position track")
	check(good.clips[0].tracks[1].type=="rotation_3d" and good.clips[0].tracks[1].key_count==3 and good.clips[0].tracks[1].bone_index==0,"rotation track")
	check(good.clips[1].tracks[0].type=="scale_3d" and good.clips[1].tracks[0].bone_index==1,"scale track")
	for clip in good.clips:
		for track in clip.tracks:
			check(track.candidate_typed_key_edit and track.warnings.is_empty(),"eligible candidate")
	check(diagnostic.clips.size()==4 and diagnostic.track_count==10,"diagnostic inventory sizes")
	var tracks:Array=diagnostic.clips[0].tracks
	var expected=["MISSING_BONE","UNSAFE_TRACK_PATH","MISSING_TARGET","IMPORTED_TRACK","DISABLED_TRACK","UNSUPPORTED_TRACK_TYPE","KEY_TIME_RANGE_OR_ORDER"]
	for i in range(expected.size()):
		check(expected[i] in tracks[i].warnings and not tracks[i].candidate_typed_key_edit,"warning "+expected[i])
	var many:Dictionary=diagnostic.clips[1].tracks[0]
	check(many.key_count==257 and "KEY_INSPECTION_BOUND" in many.warnings and not many.candidate_typed_key_edit,"key count bound")
	for i in [2,3]:
		check("SHARED_CLIP" in diagnostic.clips[i].tracks[0].warnings and not diagnostic.clips[i].tracks[0].candidate_typed_key_edit,"shared clip alias guarded")
	check(good.read_only and not good.native_write_available and diagnostic.read_only and not diagnostic.native_write_available,"capability flags")
	check(not record("untrusted").ok,"unknown fixture refused")
	check(good.source_unchanged and diagnostic.source_unchanged,"fixture bytes unchanged")
	check(JSON.stringify(good).to_utf8_buffer().size()<MAX_JSON_BYTES and JSON.stringify(diagnostic).to_utf8_buffer().size()<MAX_JSON_BYTES,"output bounded")
	print("ANIMATION_INVENTORY_EVIDENCE="+JSON.stringify({"good":good,"diagnostic":diagnostic}))
	print("NATIVE_ANIMATION_INVENTORY_CHECKS=",checks," FAILED=",failures)
	quit(0 if failures==0 else 1)
