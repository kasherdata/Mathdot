extends SceneTree
var checks=0
var failures=0
var max_error=0.0
var max_range_error=0.0
func _initialize():
	var rng=RandomNumberGenerator.new()
	rng.seed=194867
	var N=1024
	for j in range(160):
		var p:Array[int]=[]
		for i in range(4): p.append(rng.randi_range(-4096,4096))
		if j%5==0: p=[0,4096,-4096,0]
		if j%5==1: p=[2,2,2,2]
		if j%5==2: p.sort()
		var a=Animation.new()
		a.length=3.0
		var tr=a.add_track(Animation.TYPE_BEZIER)
		var i0=a.bezier_track_insert_key(tr,0.0,float(p[0]),Vector2.ZERO,Vector2(1,p[1]-p[0]))
		var i1=a.bezier_track_insert_key(tr,3.0,float(p[3]),Vector2(-1,p[2]-p[3]),Vector2.ZERO)
		if i0!=0 or i1!=1: failures+=1
		var ideal=[]
		var lo=INF
		var hi=-INF
		for k in range(N+1):
			var z=N-k
			var v=float(p[0]*z*z*z+3*p[1]*z*z*k+3*p[2]*z*k*k+p[3]*k*k*k)/float(N*N*N)
			ideal.append(v)
			lo=min(lo,v)
			hi=max(hi,v)
		var native_lo=INF
		var native_hi=-INF
		for k in range(2*N+1):
			var t=float(k)*3.0/float(2*N)
			var g=float(k)/2.0
			var b=int(floor(g))
			var ref=float(ideal[b]) if b==N else lerpf(ideal[b],ideal[b+1],g-b)
			var v=a.bezier_track_interpolate(tr,t)
			checks+=1
			var e=absf(v-ref)
			if not is_finite(v) or e>0.03: failures+=1
			max_error=max(max_error,e)
			native_lo=min(native_lo,v)
			native_hi=max(native_hi,v)
		max_range_error=max(max_range_error,absf(native_lo-lo),absf(native_hi-hi))
	var controls={}
	for kind in ["strict_nonlinear","zero_slope","folded","wrong_sign","tiny_duration","duplicate_time"]:
		var a=Animation.new()
		var dur=3.0 if kind!="tiny_duration" else 1e-12
		a.length=3.0
		var tr=a.add_track(Animation.TYPE_BEZIER)
		var x1=0.25
		var x2=2.5
		if kind=="zero_slope": x1=0.0; x2=3.0
		if kind=="folded": x1=9.0; x2=-6.0
		if kind=="wrong_sign": x1=-1.0; x2=4.0
		if kind=="tiny_duration": x1=dur/3; x2=2*dur/3
		a.bezier_track_insert_key(tr,0.0,0.0,Vector2.ZERO,Vector2(x1,2048))
		a.bezier_track_insert_key(tr,dur,1.0,Vector2(x2-dur,-1024),Vector2.ZERO)
		if kind=="duplicate_time": a.bezier_track_insert_key(tr,0.0,5.0)
		var n=a.track_get_key_count(tr)
		var outx=a.bezier_track_get_key_out_handle(tr,0).x
		var actual_x2=dur+a.bezier_track_get_key_in_handle(tr,n-1).x
		var admitted=n==2 and dur>=0.001 and dur<=1000.0 and outx>=dur/16.0 and actual_x2-outx>=dur/16.0 and dur-actual_x2>=dur/16.0 and kind!="duplicate_time"
		var want=kind=="strict_nonlinear"
		if admitted!=want: failures+=1
		var endpoints=[a.bezier_track_interpolate(tr,-1.0),a.bezier_track_interpolate(tr,0.0),a.bezier_track_interpolate(tr,dur),a.bezier_track_interpolate(tr,4.0)]
		if kind=="strict_nonlinear" and endpoints!=[0.0,0.0,1.0,1.0]: failures+=1
		if kind=="wrong_sign" and (outx!=0.0 or actual_x2!=dur): failures+=1
		var range_lo=INF
		var range_hi=-INF
		var nonfinite=0
		for k in range(2049):
			var s=float(k)/2048.0
			var value=a.bezier_track_interpolate(tr,s*dur)
			if not is_finite(value): nonfinite+=1
			else: range_lo=min(range_lo,value); range_hi=max(range_hi,value)
		if admitted:
			var il=INF
			var ih=-INF
			for k in range(1025):
				var z=1024-k
				var y=float(3*2048*z*z*k + 3*(-1023)*z*k*k + k*k*k)/1073741824.0
				il=min(il,y); ih=max(ih,y)
			if range_lo<il-0.03 or range_hi>ih+0.03: failures+=1
		controls[kind]={"admit":admitted,"key_count":n,"outx":outx,"x2":actual_x2,"endpoints":endpoints,"sample_nonfinite":nonfinite,"sample_range":[range_lo,range_hi]}
	print(JSON.stringify({"controls":controls,"checks":checks,"failures":failures,"max_error":max_error,"max_range_error":max_range_error,"engine":Engine.get_version_info()}))
	quit(0 if failures==0 else 1)
