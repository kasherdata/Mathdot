extends SceneTree
const Budget=preload("res://budget.gd")
func run(mode:String, seed_value:int)->Dictionary:
	var rng=RandomNumberGenerator.new();rng.seed=seed_value
	var ctl=Budget.new()
	var levels=[1.0,1.25,1.5,2.0]
	var late=0;var added=0;var baseline_miss=0;var visible=0;var cuts=0;var cut_bad=0;var scale_sum=0.0
	var levels_seen=[0,0,0,0];var times=[];var timings=[]
	var last=0;var switches=0
	var area_previous=0.0
	for t in range(3600):
		var phase=t%900
		var vis=phase<720
		var area=0.12 if phase<180 else (0.25 if phase<350 else (0.48 if phase<520 else (0.18 if vis else 0.0)))
		if vis:area+=0.01*sin(t/17.0)
		var cut=phase==0 or phase==350
		var changed=vis and abs(area-area_previous)>0.12
		var base=8.5 if phase<180 else (11.0 if phase<350 else (12.8 if phase<520 else (9.0 if vis else 13.2)))
		base+=.45*sin(t/21.0)+.3*rng.randf_range(-1,1)
		var spike=rng.randf()<.018
		if spike:base+=3.7
		var multiplier=rng.randf_range(.9,1.1)
		var p0=.2+6.8*area
		var level=0
		if mode=="controller":
			if cut or changed or not vis:ctl.reset()
			elif timings.size()>=2:
				var prior=timings[timings.size()-2]
				ctl.observe(prior[0],prior[1],true)
			level=ctl.level
		elif mode=="max" and vis:level=3
		if cut:
			cuts+=1
			cut_bad+=int(level!=0)
		var extra=0.0 if level==0 else (.2+(p0-.2)*(levels[level]*levels[level]-1.0))*multiplier
		var total=base+extra
		timings.append([p0+extra,total]);times.append(total)
		baseline_miss+=int(base>Budget.TARGET);late+=int(total>Budget.TARGET);added+=int(total>Budget.TARGET and base<=Budget.TARGET)
		if vis:visible+=1;scale_sum+=levels[level];levels_seen[level]+=1
		switches+=int(level!=last);last=level;area_previous=area
	times.sort()
	return {"mode":mode,"seed":seed_value,"misses":late,"incremental_misses":added,"baseline_misses":baseline_miss,"p99":times[int(.99*times.size())],"average_visible_scale":scale_sum/visible,"stages":levels_seen,"cuts":cuts,"cut_violations":cut_bad,"switches":switches}
func _initialize()->void:
	var rows=[]
	for seed_value in [197710,987654321,31]:
		for mode in ["baseline","max","controller"]:rows.append(run(mode,seed_value))
	print("FOCUS_NATIVE_SIM=",JSON.stringify(rows))
	quit(0)
