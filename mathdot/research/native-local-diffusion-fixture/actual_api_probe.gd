extends SceneTree
const TOL:=0.0001
const REF:=0.000000001
const FAMILIES=["point","cluster","distributed","dense","stiff","cluster12","sparse8"]
const TARGET=[.45,.80,.90,.80,.995,.80,.90]
var failures:=0
func _initialize():
	call_deferred("run")
func fail(msg:String):
	printerr("DIFFUSION_API_FAIL: ",msg)
	quit(1)
func read_graph(path:String)->Dictionary:
	var f:=FileAccess.open(path,FileAccess.READ)
	if f==null:return {}
	var size:=f.get_length()
	if size<8:return {}
	var n:=f.get_32();var e:=f.get_32()
	if n<1 or n>250000 or e>2000000 or size!=8+n*8+(n+1)*4+e*4+e*8:return {}
	var mass:=PackedFloat64Array();mass.resize(n)
	var rows:=PackedInt32Array();rows.resize(n+1)
	var col:=PackedInt32Array();col.resize(e)
	var w:=PackedFloat64Array();w.resize(e)
	for i in n:mass[i]=f.get_double()
	for i in n+1:rows[i]=f.get_32()
	for i in e:col[i]=f.get_32()
	for i in e:w[i]=f.get_double()
	f.close()
	return {"n":n,"e":e,"m":mass,"rows":rows,"col":col,"w":w}
func fixture(g:Dictionary,fam:int,seed:int)->PackedFloat64Array:
	var n:int=g.n;var b:=PackedFloat64Array();b.resize(n)
	var rng:=RandomNumberGenerator.new();rng.seed=20261228+10000*fam+seed
	var start:=rng.randi_range(0,n-1)
	if fam==0 or fam==4:
		b[start]=g.m[start]
	elif fam==1 or fam==5:
		var q:Array[int]=[start];var depth:=PackedInt32Array();depth.resize(n);depth.fill(-1);depth[start]=0
		var h:=0
		while h<q.size():
			var i:int=q[h];h+=1
			if depth[i]>=3:continue
			for k in range(g.rows[i],g.rows[i+1]):
				var j:int=g.col[k]
				if depth[j]<0 and g.w[k]>0:
					depth[j]=depth[i]+1;q.append(j)
		var count:=mini(12 if fam==5 else 7,q.size())
		for k in count:
			var j:=rng.randi_range(k,q.size()-1);var tmp:=q[k];q[k]=q[j];q[j]=tmp
			var i:int=q[k];var value:=rng.randf_range(-1,1)
			b[i]=g.m[i]*(.25 if value==0 else value)
	elif fam==2 or fam==6:
		var selected:Dictionary={}
		var count:=mini(8 if fam==6 else 20,n)
		while selected.size()<count:selected[rng.randi_range(0,n-1)]=true
		for i in selected:
			var value:=rng.randf_range(-1,1)
			b[i]=g.m[i]*(.25 if value==0 else value)
	else:
		for i in n:
			var value:=rng.randf_range(-1,1)
			b[i]=g.m[i]*(.25 if value==0 else value)
	return b
func audited(g:Dictionary,x:PackedFloat64Array,b:PackedFloat64Array,tau:float)->float:
	var result:=0.0
	for i in g.n:
		var v:float=g.m[i]*x[i]
		for k in range(g.rows[i],g.rows[i+1]):
			v+=tau*g.w[k]*(x[i]-x[g.col[k]])
		result=maxf(result,absf(b[i]-v)/g.m[i])
	return result
func max_diff(x:PackedFloat64Array,y:PackedFloat64Array)->float:
	var m:=0.0
	for i in x.size():m=maxf(m,absf(x[i]-y[i]))
	return m
func quant(a:Array,q:float)->float:
	if a.is_empty():return 0
	a.sort()
	return a[maxi(0,ceili(q*a.size())-1)]
func run():
	var args:=OS.get_cmdline_user_args()
	if args.size()<2 or args.size()%2!=0:
		fail("expected label/CSR path pairs");return
	if not ClassDB.class_exists("MathdotLocalDiffusion"):
		fail("native ClassDB type missing");return
	var all:Dictionary={}
	for h in range(0,args.size(),2):
		var label:String=args[h];var g:=read_graph(args[h+1])
		if g.is_empty():
			fail("bad graph "+label);return
		var degree_ratio:=0.0
		for i in g.n:
			var z:=0.0
			for k in range(g.rows[i],g.rows[i+1]):z+=g.w[k]
			degree_ratio=maxf(degree_ratio,z/g.m[i])
		var records:Dictionary={}
		for fam in FAMILIES.size():
			var solver=ClassDB.instantiate("MathdotLocalDiffusion")
			var tau:float=(TARGET[fam]/(1-TARGET[fam]))/degree_ratio if degree_ratio>0 else 0.0
			var timing_start:=Time.get_ticks_usec()
			if not solver.configure(g.rows,g.col,g.w,g.m,tau):
				fail("configure failed "+label);return
			var setup_us:=Time.get_ticks_usec()-timing_start
			var times_a:Array=[];var times_b:Array=[];var accept:=0;var maxerr:=0.0;var maxbound:=0.0;var maxref:=0.0;var maxaud:=0.0;var maxmargin:=0.0;var route_counts:Dictionary={}
			var pwork:=0;var hwork:=0
			var warm:=fixture(g,fam,0)
			var wa:Dictionary=solver.solve(warm,TOL,true);var wb:Dictionary=solver.solve(warm,TOL,false)
			if not wa.get("ok",false) or not wb.get("ok",false):
				fail("warm failure "+label+" "+FAMILIES[fam]);return
			for seed in range(1,7):
				var b:=fixture(g,fam,seed+8000)
				var ref:Dictionary=solver.solve(b,REF,true)
				if not ref.get("ok",false):
					fail("reference solve failed "+label+" "+str(ref));return
				maxref=maxf(maxref,ref.error_bound)
				for repeat in range(4):
					var forced:Dictionary;var hybrid:Dictionary
					if (seed+repeat)%2==0:
						var t:=Time.get_ticks_usec();forced=solver.solve(b,TOL,true);times_a.append(Time.get_ticks_usec()-t)
						t=Time.get_ticks_usec();hybrid=solver.solve(b,TOL,false);times_b.append(Time.get_ticks_usec()-t)
					else:
						var t:=Time.get_ticks_usec();hybrid=solver.solve(b,TOL,false);times_b.append(Time.get_ticks_usec()-t)
						t=Time.get_ticks_usec();forced=solver.solve(b,TOL,true);times_a.append(Time.get_ticks_usec()-t)
					if not forced.get("ok",false) or not hybrid.get("ok",false):
						fail("native solve failed "+label+" "+FAMILIES[fam]);return
					if forced.used_local or hybrid.error_bound>TOL or forced.error_bound>TOL:
						fail("route/bound failure "+label);return
					var ea:=max_diff(forced.solution,ref.solution);var eb:=max_diff(hybrid.solution,ref.solution)
					if ea>forced.error_bound+ref.error_bound+1e-10 or eb>hybrid.error_bound+ref.error_bound+1e-10:
						fail("point error bound failure "+label);return
					maxerr=maxf(maxerr,eb);maxbound=maxf(maxbound,hybrid.error_bound);maxmargin=maxf(maxmargin,hybrid.rounding_allowance)
					if repeat==0:
						var residual:=audited(g,hybrid.solution,b,tau)
						if residual>hybrid.error_bound+1e-10:
							fail("independent residual exceeded bound "+label);return
						maxaud=maxf(maxaud,residual)
						var key:String=hybrid.route+":"+hybrid.fallback_reason
						route_counts[key]=route_counts.get(key,0)+1
						accept+=1 if hybrid.used_local else 0
						pwork+=forced.edge_work;hwork+=hybrid.edge_work
			records[FAMILIES[fam]]={"accepted":accept,"tested":6,"routes":route_counts,"setup_us":setup_us,"max_bound":maxbound,"max_error_ref":maxerr,"max_ref_bound":maxref,"max_independent_residual":maxaud,"max_rounding_allowance":maxmargin,"baseline_edges":pwork,"hybrid_edges":hwork,"pcg_p50_us":quant(times_a,.5),"pcg_p95_us":quant(times_a,.95),"hybrid_p50_us":quant(times_b,.5),"hybrid_p95_us":quant(times_b,.95)}
			print("DIFFUSION_API_CASE="+JSON.stringify({"label":label,"family":FAMILIES[fam],"n":g.n,"results":records[FAMILIES[fam]]}))
		all[label]={"n":g.n,"edges":g.e,"records":records}
	print("DIFFUSION_API_ALL="+JSON.stringify({"graphs":all,"violations":0,"pairs":int(args.size()/2)*7*6*4}))
	quit(0)
