extends SceneTree
const TYPES:Array[int]=[Animation.TYPE_POSITION_3D,Animation.TYPE_SCALE_3D,Animation.TYPE_BLEND_SHAPE]
const TOLS:Array[float]=[.0005,.002,.002]
func make_source(row:Dictionary)->Animation:
	var a:=Animation.new();a.length=float(row.length);a.loop_mode=Animation.LOOP_LINEAR if row.mode=="loop" else Animation.LOOP_NONE
	for k in range(3):
		var t:int=a.add_track(TYPES[k]);a.track_set_path(t,NodePath("Bone:%s"%["position","scale","blend"][k]));a.track_set_interpolation_loop_wrap(t,false)
		if row.mode=="nearest":a.track_set_interpolation_type(t,Animation.INTERPOLATION_NEAREST)
		elif row.mode=="cubic":a.track_set_interpolation_type(t,Animation.INTERPOLATION_CUBIC)
		else:a.track_set_interpolation_type(t,Animation.INTERPOLATION_LINEAR)
		for i in range(row.times.size()):
			var ti:float=row.times[i]
			if k==0:var p:Array=row.position[i];a.position_track_insert_key(t,ti,Vector3(p[0],p[1],p[2]))
			elif k==1:var p:Array=row.scale[i];a.scale_track_insert_key(t,ti,Vector3(p[0],p[1],p[2]))
			else:a.blend_shape_track_insert_key(t,ti,float(row.blend[i]))
			if row.mode=="ease" and i<row.times.size()-1:a.track_set_key_transition(t,i,2.0)
	return a
func sample(a:Animation,k:int,t:float)->Vector3:
	if k==0:return a.position_track_interpolate(k,t)
	if k==1:return a.scale_track_interpolate(k,t)
	return Vector3(a.blend_shape_track_interpolate(k,t),0,0)
func raw_key(a:Animation,k:int,i:int)->Vector3:
	if k==2:return Vector3(float(a.track_get_key_value(k,i)),0,0)
	return a.track_get_key_value(k,i)
func arr(v:Vector3)->Array:return [v.x,v.y,v.z]
func resample(src:Animation,fps:int,uniform:bool)->Animation:
	var a:=Animation.new();a.length=src.length;a.loop_mode=Animation.LOOP_NONE
	var last:int=roundi(src.length*fps)
	for k in range(3):
		var t:int=a.add_track(TYPES[k]);a.track_set_path(t,src.track_get_path(k));a.track_set_interpolation_loop_wrap(t,false);a.track_set_interpolation_type(t,Animation.INTERPOLATION_LINEAR)
		var frame_set:Dictionary={0:true,last:true}
		if uniform:
			for i in range(last+1):frame_set[i]=true
		else:
			for i in range(src.track_get_key_count(k)):
				var f:float=src.track_get_key_time(k,i)*fps
				frame_set[clampi(floori(f),0,last)]=true;frame_set[clampi(ceili(f),0,last)]=true
		var frames:Array=frame_set.keys();frames.sort()
		for frame in frames:
			var ti:float=float(frame)/fps
			var v:Vector3=sample(src,k,ti)
			if k==0:a.position_track_insert_key(t,ti,v)
			elif k==1:a.scale_track_insert_key(t,ti,v)
			else:a.blend_shape_track_insert_key(t,ti,v.x)
	return a
func save_reload(a:Animation)->Dictionary:
	var path:String="res://codec-temporary.res"
	var e:int=ResourceSaver.save(a,path)
	if e!=OK:return {}
	var size:int=FileAccess.get_file_as_bytes(path).size()
	var b:=ResourceLoader.load(path,"Animation",ResourceLoader.CACHE_MODE_IGNORE) as Animation
	if b==null:return {}
	return {"animation":b,"bytes":size}
func model(t:float,ts:Array[float],vs:Array[Vector3])->Vector3:
	if t<=ts[0]:return vs[0]
	if t>=ts[-1]:return vs[-1]
	var j:int=ts.bsearch(t)
	if ts[j]==t:return vs[j]
	var weight:float=(t-ts[j-1])/(ts[j]-ts[j-1])
	return vs[j-1].lerp(vs[j],weight)
func keys(a:Animation,k:int)->Dictionary:
	var ts:Array[float]=[];var vs:Array[Vector3]=[];var duplicate:int=0
	for i in range(a.track_get_key_count(k)):
		var t:float=a.track_get_key_time(k,i)
		if not ts.is_empty() and t<=ts[-1]:duplicate+=1
		ts.append(t);vs.append(raw_key(a,k,i))
	return {"ts":ts,"vs":vs,"duplicate":duplicate}
func assess(src:Animation,compressed:Animation,eligible:bool)->Dictionary:
	var errs:Array=[];var valid:bool=eligible
	for k in range(3):
		var a:Dictionary=keys(src,k);var b:Dictionary=keys(compressed,k)
		var ts:Array[float]=[];ts.assign(a.ts);ts.append_array(b.ts);ts.append(0.0);ts.append(float(src.length));ts.sort()
		var knot:float=0.0;var dense:float=0.0;var midpoint:float=0.0;var moderr:float=0.0
		var usable:bool=a.duplicate==0 and b.duplicate==0 and not a.ts.is_empty() and not b.ts.is_empty()
		var last:float=-INF
		for t in ts:
			if t<0 or t>src.length or t==last:continue
			var x:Vector3=sample(src,k,t);var y:Vector3=sample(compressed,k,t)
			knot=maxf(knot,x.distance_to(y))
			if usable and eligible:moderr=maxf(moderr,maxf(x.distance_to(model(t,a.ts,a.vs)),y.distance_to(model(t,b.ts,b.vs))))
			if last>=0 and last<t:
				var mid:float=(last+t)*.5;x=sample(src,k,mid);y=sample(compressed,k,mid)
				midpoint=maxf(midpoint,x.distance_to(y))
				if usable and eligible:moderr=maxf(moderr,maxf(x.distance_to(model(mid,a.ts,a.vs)),y.distance_to(model(mid,b.ts,b.vs))))
			last=t
		for i in range(1025):
			var t:float=src.length*i/1024.0
			var x:Vector3=sample(src,k,t);var y:Vector3=sample(compressed,k,t)
			dense=maxf(dense,x.distance_to(y))
			if usable and eligible:moderr=maxf(moderr,maxf(x.distance_to(model(t,a.ts,a.vs)),y.distance_to(model(t,b.ts,b.vs))))
		if not usable or moderr>2e-6 or knot>TOLS[k]-2e-6 or dense>TOLS[k] or midpoint>TOLS[k]:valid=false
		errs.append({"keys":b.ts.size(),"duplicates":b.duplicate,"knot":knot,"dense":dense,"midpoint":midpoint,"model_residual":moderr,"endpoints":[sample(src,k,0).distance_to(sample(compressed,k,0)),sample(src,k,src.length).distance_to(sample(compressed,k,src.length))]})
	return {"eligible":eligible,"accepted":valid,"tracks":errs}
func _initialize()->void:
	var data:Dictionary=JSON.parse_string(FileAccess.get_file_as_string("res://fixture.json"))
	var out:Array=[];var failures:int=0
	for row in data.rows:
		var src:=make_source(row);var raw:Dictionary=save_reload(src)
		if raw.is_empty():failures+=1;continue
		var elig:bool=row.mode=="linear"
		var configs:Array=[]
		if elig:
			for fps in [120,240,480,960]:
				for mode in ["original","bracket","uniform"]:configs.append([fps,8192,mode])
			if row.family==5:
				for mode in ["original","bracket","uniform"]:configs.append([120,512,mode])
		else:configs.append([120,8192,"original"])
		var candidates:Array=[]
		for config in configs:
			var fps:int=config[0];var page:int=config[1];var kind:String=config[2]
			var a:Animation=src.duplicate(true) if kind=="original" else resample(src,fps,kind=="uniform")
			var before:Array=[]
			for k in range(3):before.append(a.track_get_key_count(k))
			a.compress(page,fps,4.0)
			if not a.track_is_compressed(0) or not a.track_is_compressed(1) or not a.track_is_compressed(2):failures+=1;continue
			var q:Dictionary=save_reload(a)
			if q.is_empty():failures+=1;continue
			var b:Animation=q.animation
			if not b.track_is_compressed(0):failures+=1;continue
			var result:Dictionary=assess(src,b,elig)
			result["mode"]=kind;result["fps"]=fps;result["page"]=page;result["bytes"]=q.bytes;result["before"]=before
			candidates.append(result)
		out.append({"name":row.name,"family":row.family,"mode":row.mode,"raw_bytes":raw.bytes,"candidates":candidates})
	var f:=FileAccess.open("res://native.json",FileAccess.WRITE);f.store_string(JSON.stringify({"rows":out,"failures":failures}));f.close()
	DirAccess.remove_absolute(ProjectSettings.globalize_path("res://codec-temporary.res"))
	print("native animation codec cases=",out.size()," failures=",failures)
	quit(0 if failures==0 else 1)
