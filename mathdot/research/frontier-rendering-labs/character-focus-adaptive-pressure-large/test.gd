extends SceneTree
const Budget=preload("res://budget.gd")
const LIMIT_GPU_MS=45.0
const LIMIT_WALL_MS=750
const MAX_STEPS=512
const EXTENT=Vector2i(2048,1536)
const CANDIDATES=[2,4,8,12,16,24,32,48,64,80,96,112,128,144,160,192,224,256,288,320,352,384,416,448,480,512]
var portrait:SubViewport
var background:SubViewport
var pm:ShaderMaterial
var bm:ShaderMaterial
var abort_reason=""
var missing=0
var all_rows=[]
var calibration_count=0

func _initialize()->void:
	call_deferred("run")

func panel(at:Vector2)->SubViewport:
	var v=SubViewport.new()
	v.size=EXTENT
	v.own_world_3d=true
	v.render_target_update_mode=SubViewport.UPDATE_ALWAYS
	v.scaling_3d_mode=Viewport.SCALING_3D_MODE_BILINEAR
	v.scaling_3d_scale=1.0
	v.msaa_3d=Viewport.MSAA_DISABLED
	v.screen_space_aa=Viewport.SCREEN_SPACE_AA_DISABLED
	v.use_taa=false
	root.add_child(v)
	var rect=TextureRect.new()
	rect.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
	rect.stretch_mode=TextureRect.STRETCH_SCALE
	rect.position=at
	rect.size=Vector2(256,192)
	rect.texture=v.get_texture()
	root.add_child(rect)
	var cam=Camera3D.new()
	cam.projection=Camera3D.PROJECTION_ORTHOGONAL
	cam.size=2.0
	cam.position=Vector3(0,0,3)
	v.add_child(cam)
	cam.current=true
	return v

func work(v:SubViewport)->ShaderMaterial:
	var shader=Shader.new()
	shader.code="""shader_type spatial;
render_mode unshaded,cull_disabled;
uniform int steps=2;
void fragment(){
	vec3 x=vec3(UV.x+0.21,UV.y+0.47,UV.x*UV.y+0.39);
	for(int i=0;i<512;i++){
		if(i>=steps) break;
		// Dependency chain; final state is observable in RGB, not dead arithmetic.
		x=fract(sin(x.yzx*vec3(4.93,6.87,9.83)+x.zxy*1.91+vec3(float(i)*.013))*4.17+x*.37);
	}
	ALBEDO=x*.75+.125;
}"""
	var mat=ShaderMaterial.new()
	mat.shader=shader
	var q=QuadMesh.new()
	q.size=Vector2(2.8,2.1)
	var mi=MeshInstance3D.new()
	mi.mesh=q
	mi.material_override=mat
	v.add_child(mi)
	return mat

func set_work(p:int,b:int,k:int)->void:
	pm.set_shader_parameter("steps",clampi(p,1,MAX_STEPS))
	bm.set_shader_parameter("steps",clampi(b,1,MAX_STEPS))
	portrait.scaling_3d_scale=Budget.SCALES[k]

func tick(watch:bool=true)->Vector3:
	var start=Time.get_ticks_msec()
	await process_frame
	await RenderingServer.frame_post_draw
	var elapsed=Time.get_ticks_msec()-start
	var a=RenderingServer.viewport_get_measured_render_time_gpu(portrait.get_viewport_rid())
	var b=RenderingServer.viewport_get_measured_render_time_gpu(background.get_viewport_rid())
	var c=RenderingServer.viewport_get_measured_render_time_gpu(root.get_viewport_rid())
	if watch and elapsed>LIMIT_WALL_MS:
		abort_reason="post-draw wall watchdog"
	if not is_finite(a+b+c) or minf(a,minf(b,c))<=0.0:
		missing+=1
		return Vector3.ZERO
	if watch and a+b+c>LIMIT_GPU_MS:
		abort_reason="measured viewport proxy exceeded safety cap"
	return Vector3(a,b,c)

func median(a:Array)->float:
	if a.is_empty():return -1.0
	a.sort()
	return a[int(a.size()*0.5)]

func stats(a:Array)->Dictionary:
	if a.is_empty():return {"count":0}
	a.sort()
	return {"count":a.size(),"median":a[int(a.size()*.5)],"p95":a[int(a.size()*.95)],"max":a[-1],"misses":a.filter(func(t):return t>Budget.TARGET).size()}

func probe(p:int,b:int,k:int)->Dictionary:
	calibration_count+=1
	set_work(p,b,k)
	# Let delayed GPU timestamps catch up; monitor safety throughout.
	for i in range(10):
		await tick()
		if abort_reason!="":return {}
	var total=[]
	var pa=[]
	var ba=[]
	for i in range(9):
		var m=await tick()
		if abort_reason!="":return {}
		if m.x>0:
			total.append(m.x+m.y+m.z)
			pa.append(m.x)
			ba.append(m.y)
	if total.size()<8:
		abort_reason="GPU timestamps missing in calibration"
		return {}
	var row={"p_steps":p,"b_steps":b,"scale":Budget.SCALES[k],"sum":stats(total),"portrait_median":median(pa),"background_median":median(ba)}
	all_rows.append(row)
	return row

func pair(p:int,b:int)->Dictionary:
	var low=await probe(p,b,0)
	if low.is_empty():return {}
	# A baseline that already exceeds the applicable eligibility cap
	# cannot qualify. Do not launch a more expensive 2x probe in that case.
	var baseline_cap=9.5 if b<=2 else 15.5
	if low.sum.median>baseline_cap:
		return {"p":p,"b":b,"base":low.sum.median,"focus":-1.0,"p0":low.portrait_median,"p2":-1.0,"high_skipped":true}
	var high=await probe(p,b,3)
	if high.is_empty():return {}
	return {"p":p,"b":b,"base":low.sum.median,"focus":high.sum.median,"p0":low.portrait_median,"p2":high.portrait_median,"high_skipped":false}

func calibrate()->Dictionary:
	var low={}
	# Keep background cheap while selecting a measurable portrait escalation.
	# Stop at focus >13ms to avoid trying still-heavier portrait workloads.
	for p in CANDIDATES:
		var q=await pair(p,2)
		if q.is_empty():return {}
		if q.focus<=12.5 and q.base<=9.5 and q.focus-q.base>=3.0 and q.p2-q.p0>=2.5:
			low=q
		if q.high_skipped or q.focus>12.5:break
	if low.is_empty():return {}
	# Look only for high background work where 1x fits, 2x does not.
	# Probe increasing coarse levels and at most five integer bisections
	# around a threshold crossing; no monotonicity claim or unbounded search.
	var high={}
	var prev=2
	var upper=-1
	for b in CANDIDATES:
		if b<=2:continue
		var q=await pair(low.p,b)
		if q.is_empty():return {}
		if q.base<=15.5 and q.focus>=18.0:
			high=q
			break
		if q.base>15.5 or q.focus>=18.0:
			upper=b
			break
		prev=b
	if high.is_empty() and upper>prev:
		for i in range(5):
			if upper-prev<=1:break
			var b=int((upper+prev)/2.0)
			var q=await pair(low.p,b)
			if q.is_empty():return {}
			if q.base<=15.5 and q.focus>=18.0:
				high=q
				break
			if q.base>15.5 or q.focus>=18.0:upper=b
			else:prev=b
	if high.is_empty():return {}
	return {"low":low,"high":high}

func replay(mode:String,plan:Dictionary)->Dictionary:
	var ctl=Budget.new()
	var level=0
	var p=int(plan.low.p)
	var phases=[]
	set_work(p,int(plan.low.b),0)
	for i in range(12):
		await tick()
		if abort_reason!="":return {}
	for phase in range(3):
		var b=int(plan.high.b) if phase==1 else int(plan.low.b)
		var values=[]
		var levels=[]
		var settled_values=[]
		var settled_levels=[]
		# No reset at a background pressure step: force the controller to
		# respond to measured GPU workload itself, not a synthetic cut signal.
		for i in range(96):
			var applied=3 if mode=="always2" else (0 if mode=="off" else level)
			set_work(p,b,applied)
			var m=await tick()
			if abort_reason!="":return {}
			if m.x>0:
				values.append(m.x+m.y+m.z)
				levels.append(applied)
				if i>=48:
					settled_values.append(m.x+m.y+m.z)
					settled_levels.append(applied)
			if mode=="auto":
				level=ctl.observe(m.x,m.x+m.y+m.z,true)
		phases.append({"phase":phase,"load":b,"all":stats(values),"settled":stats(settled_values),"level_median":median(levels),"settled_level_median":median(settled_levels),"settled_levels":settled_levels})
	return {"mode":mode,"phases":phases}

func finish(status:String,detail:String,plan:Dictionary={},rows:Array=[])->void:
	if is_instance_valid(pm) and is_instance_valid(bm):set_work(1,1,0)
	print("FOCUS_PRESSURE_RESULT=",JSON.stringify({"status":status,"reason":detail,"calibration_count":calibration_count,"calibration":all_rows,"plan":plan,"replay":rows,"missing_samples":missing,"extent":[EXTENT.x,EXTENT.y],"max_steps":MAX_STEPS,"max_internal_pixels":5*EXTENT.x*EXTENT.y,"watchdog_gpu_ms":LIMIT_GPU_MS,"watchdog_wall_ms":LIMIT_WALL_MS}))
	quit(0 if status=="PASS" else (2 if status=="INCONCLUSIVE" else 1))

func run()->void:
	if DisplayServer.get_name()=="headless" or RenderingServer.get_current_rendering_method()!="forward_plus":
		finish("INCONCLUSIVE","actual visible Forward+ required")
		return
	Engine.max_fps=0
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	root.size=Vector2i(544,224)
	portrait=panel(Vector2(8,16))
	background=panel(Vector2(280,16))
	pm=work(portrait)
	bm=work(background)
	for v in [portrait,background,root]:
		RenderingServer.viewport_set_measure_render_time(v.get_viewport_rid(),true)
	set_work(2,2,0)
	for i in range(24):
		await tick(i>=4)
		if abort_reason!="":
			finish("INCONCLUSIVE",abort_reason)
			return
	# Startup may legitimately have missing measurements. All measured
	# calibration and replay samples are separately counted from here.
	missing=0
	var plan=await calibrate()
	if plan.is_empty():
		finish("INCONCLUSIVE",abort_reason if abort_reason!="" else "no bounded measured low/high pressure pair")
		return
	var rows=[]
	for mode in ["off","always2","auto","auto","always2","off"]:
		var r=await replay(mode,plan)
		if r.is_empty():
			finish("INCONCLUSIVE",abort_reason,plan,rows)
			return
		rows.append(r)
	if missing>0:
		finish("INCONCLUSIVE","missing GPU timing samples",plan,rows)
		return
	for pass_index in [0,1]:
		var off=rows[0 if pass_index==0 else 5].phases
		var fixed=rows[1 if pass_index==0 else 4].phases
		var auto=rows[2 if pass_index==0 else 3].phases
		if off[1].settled.median>15.5 or fixed[1].settled.median<18.0 or fixed[0].settled.median>13.0 or fixed[2].settled.median>13.0:
			finish("INCONCLUSIVE","replay did not maintain calibrated real pressure separation",plan,rows)
			return
		if auto[0].settled_level_median<1 or auto[2].settled_level_median<1 or auto[1].settled_level_median>=minf(auto[0].settled_level_median,auto[2].settled_level_median):
			finish("FAIL","controller did not promote, demote on load, and recover",plan,rows)
			return
		if auto[1].settled.misses>=fixed[1].settled.misses:
			finish("FAIL","controller did not lower settled high-pressure proxy deadline misses",plan,rows)
			return
	finish("PASS","bounded two-pass measured pressure and controller response",plan,rows)
