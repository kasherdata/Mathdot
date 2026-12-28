extends SceneTree
const KIND = "micro"
const W = 960
const H = 540
const PHASES = [0.0, 0.137, 0.271]
const GX = [-0.8611363115940526,-0.3399810435848563,0.3399810435848563,0.8611363115940526]
const GW = [0.3478548451374538,0.6521451548625461,0.6521451548625461,0.3478548451374538]
var mat: ShaderMaterial
var ramp: Array[Color] = []
func _initialize():
	call_deferred("run")
func fail(message: String):
	printerr("FIXED_GPU_FAIL: ",message)
	quit(1)
func frame_draw():
	await process_frame
	await RenderingServer.frame_post_draw
func capture(name: String) -> Image:
	await frame_draw()
	await frame_draw()
	var image: Image = root.get_texture().get_image()
	if image == null or image.is_empty() or image.get_width()!=W or image.get_height()!=H:
		fail("Missing readback or wrong exact viewport size")
		return null
	if image.save_png("res://"+name+".png") != OK:
		fail("Failed to save rendered image")
		return null
	return image
func expected(value: float) -> Color:
	var u: float=clampf(.5+.5*value,0.0,1.0)*(W-1)
	var i: int=floori(u)
	return ramp[i].lerp(ramp[mini(i+1,W-1)],u-i)
func square_rgb(c: Color) -> float:
	return (c.r*c.r+c.g*c.g+c.b*c.b)/3.0
func peak_rgb(c: Color) -> float:
	return maxf(absf(c.r),maxf(absf(c.g),absf(c.b)))
func coefficients(x: int,y: int,f: float,c: float,a: float,m: float) -> Array:
	if KIND=="micro":
		var px: float=(x+.5)/(W*.5)-.5
		var py: float=(y+.5)/H-.5
		return [TAU*(f*(cos(a)*px+sin(a)*py)+c*px*py+m),TAU*(f*cos(a)+c*py)*2.0/W,TAU*(f*sin(a)+c*px)/H,0.0,TAU*c*2.0/(W*H),0.0]
	var qx: float=(floor((x+.5)/(W*.5)*80.0)+.5)/80.0
	var qy: float=(floor((y+.5)/H*45.0)+.5)/45.0
	var t: float=a+2.0*qx
	var k: float=c*qy
	return [TAU*(3.0*qx+2.0*qy+m),f*cos(t),f*sin(t),k*(2.0*qx-1.0),k*cos(TAU*qx),k*.8]
func reference(p: Array,n: int) -> float:
	var theta: float=p[0]
	var gu: float=p[1]
	var gv: float=p[2]
	var hu: float=p[3]
	var hm: float=p[4]
	var hv: float=p[5]
	var total: float=0.0
	for i in range(n):
		for k in range(4):
			var u: float=(i+(1.0+GX[k])*.5)/n-.5
			var first: float=theta+gu*u+.5*hu*u*u
			var second: float=gv+hm*u
			for j in range(n):
				for l in range(4):
					var v: float=(j+(1.0+GX[l])*.5)/n-.5
					total+=GW[k]*GW[l]*cos(first+second*v+.5*hv*v*v)
	return total/(4.0*n*n)
func sd(x: float) -> Array:
	var z: float=x*x
	if absf(x)<.1:
		return [1.0+z*(-1.0/6.0+z*(1.0/120.0+z*(-1.0/5040.0+z/362880.0))),x*(-1.0/3.0+z*(1.0/30.0+z*(-1.0/840.0+z/45360.0))),-1.0/3.0+z*(1.0/10.0+z*(-1.0/168.0+z/6480.0))]
	var s: float=sin(x)/x
	var d: float=(cos(x)-s)/x
	return [s,d,-s-2.0*d/x]
func phase(p: Array,u: float,v: float) -> float:
	return p[0]+p[1]*u+p[2]*v+.5*(p[3]*u*u+2.0*p[4]*u*v+p[5]*v*v)
func estimate(p: Array,n: int,corrected: bool) -> float:
	var total: float=0.0
	for i in range(n):
		for j in range(n):
			var u: float=(i+.5)/n-.5
			var v: float=(j+.5)/n-.5
			var theta: float=phase(p,u,v)
			var s: Array=sd((p[1]+p[3]*u+p[4]*v)/(2.0*n))
			var t: Array=sd((p[2]+p[4]*u+p[5]*v)/(2.0*n))
			var r: float=-(p[3]*s[2]*t[0]+2.0*p[4]*s[1]*t[1]+p[5]*s[0]*t[2])/(8.0*n*n)
			total+=cos(theta)*s[0]*t[0]-(sin(theta)*r if corrected else 0.0)
	return total/(n*n)
func midpoint16(p: Array) -> float:
	var total: float=0.0
	for i in range(4):
		for j in range(4):
			total+=cos(phase(p,(i+.5)/4.0-.5,(j+.5)/4.0-.5))
	return total/16.0
func bound_for(p: Array,n: int,corr: bool) -> float:
	var a: float=p[3]
	var b: float=p[4]
	var d: float=p[5]
	if not corr:
		return ((absf(a)+absf(d))/24.0+absf(b)/16.0)/(n*n)
	return ((a*a+d*d)/5.0+(4.0*b*b+2.0*a*d)/9.0)/(128.0*pow(n,4))
func route(p: Array) -> Array:
	var best: Array=[]
	var cost: int=100
	for n: int in [1,2,4]:
		for k: int in [0,1]:
			var trial: int=n*n*(2 if k==1 else 1)
			var b: float=bound_for(p,n,k==1)
			if trial<cost and b<=.019998:
				best=[n,k==1,b]
				cost=trial
	return best
func compare_frame(image: Image,cfg: Dictionary,m: float,previous: Array) -> Array:
	var s0: float=0.0
	var s1: float=0.0
	var model_peak: float=0.0
	var peak0: float=0.0
	var peak1: float=0.0
	var reference_delta: float=0.0
	var ts0: float=0.0
	var ts1: float=0.0
	var n: int=0
	var accepted: int=0
	var refusal: int=0
	var envelope_fail: int=0
	var rows: Array=[]
	for j in range(6):
		for i in range(12):
			var x: int=12+i*40 if KIND=="micro" else (i*6+2)*6+3
			var y: int=24+j*84 if KIND=="micro" else (j*7+1)*12+6
			var q: Array=coefficients(x,y,float(cfg["f"]),float(cfg["c"]),float(cfg["a"]),m)
			var low: float=reference(q,8 if KIND=="micro" else 20)
			var high: float=reference(q,16 if KIND=="micro" else 32)
			reference_delta=maxf(reference_delta,absf(low-high))
			var actual0: Color=image.get_pixel(x,y)
			var actual1: Color=image.get_pixel(x+(W>>1),y)
			var model0: float=0.0
			var model1: float=0.0
			if KIND=="micro":
				model0=cos(q[0]) if cfg["point"] else midpoint16(q)
				model1=estimate(q,2,false)
			else:
				model0=estimate(q,4,false)
				var chosen: Array=route(q)
				if chosen.is_empty():
					refusal+=1
					model1=model0
				else:
					accepted+=1
					model1=estimate(q,chosen[0],chosen[1])
					var margin: float=chosen[2]+absf(low-high)
					if actual1.r<expected(high-margin).r-3.0/255.0 or actual1.r>expected(high+margin).r+3.0/255.0:
						envelope_fail+=1
			var e0: Color=actual0-expected(high)
			var e1: Color=actual1-expected(high)
			model_peak=maxf(model_peak,maxf(peak_rgb(actual0-expected(model0)),peak_rgb(actual1-expected(model1))))
			s0+=square_rgb(e0)
			s1+=square_rgb(e1)
			peak0=maxf(peak0,peak_rgb(e0))
			peak1=maxf(peak1,peak_rgb(e1))
			if not previous.is_empty():
				ts0+=square_rgb(e0-previous[n][0])
				ts1+=square_rgb(e1-previous[n][1])
			rows.append([e0,e1])
			n+=1
	var report: Dictionary={"phase_cycles":m,"samples":n,"reference_delta":reference_delta,"baseline_rgb_rms":sqrt(s0/n),"variant_rgb_rms":sqrt(s1/n),"baseline_rgb_peak":peak0,"variant_rgb_peak":peak1,"shader_vs_cpu_model_rgb_peak":model_peak,"color_model_within_3_levels":model_peak<=3.0/255.0,"accepted_cpu_routes":accepted,"refused_cpu_routes":refusal,"accepted_raw_red_envelope_flags":envelope_fail}
	if not previous.is_empty():
		report["baseline_temporal_residual_rms"]=sqrt(ts0/n)
		report["variant_temporal_residual_rms"]=sqrt(ts1/n)
	return [report,rows]
func configure(cfg: Dictionary):
	mat.set_shader_parameter("curvature",cfg["c"])
	mat.set_shader_parameter("angle",cfg["a"])
	if KIND=="micro":
		mat.set_shader_parameter("cycles",cfg["f"])
		mat.set_shader_parameter("compare_point",cfg["point"])
	else:
		mat.set_shader_parameter("frequency",cfg["f"])
		mat.set_shader_parameter("show_refusal",false)
func timed_mode(mode: int) -> Dictionary:
	mat.set_shader_parameter("capture_mode",mode)
	var rid: RID=root.get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(rid,true)
	var gpu_times: Array[float]=[]
	var invalid: int=0
	for i in range(180):
		await frame_draw()
		if i>=60:
			var t: float=RenderingServer.viewport_get_measured_render_time_gpu(rid)
			if is_finite(t) and t>0.0:
				gpu_times.append(t)
			else:
				invalid+=1
	var report: Dictionary={"mode":"baseline" if mode==0 else "variant","warmup":60,"requested":120,"positive_timestamps":gpu_times.size(),"invalid_timestamps":invalid,"viewport_gpu_timestamps_available":invalid==0}
	if invalid==0 and not gpu_times.is_empty():
		gpu_times.sort()
		report["viewport_gpu_median_ms"]=.5*(gpu_times[59]+gpu_times[60])
		report["viewport_gpu_p95_ms"]=gpu_times[113]
	return report
func run():
	if DisplayServer.get_name().to_lower()=="headless":
		fail("Headless display is not real render evidence")
		return
	root.size=Vector2i(W,H)
	Engine.max_fps=0
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	var packed: PackedScene=load("res://main.tscn") as PackedScene
	if packed==null:
		fail("Failed fixed scene load")
		return
	var scene: Node=packed.instantiate()
	root.add_child(scene)
	scene.get_node("LeftCaption").hide()
	scene.get_node("RightCaption").hide()
	mat=scene.get_node("Pattern").material as ShaderMaterial
	if mat==null:
		fail("Missing fixed material")
		return
	mat.set_shader_parameter("capture_phase",0.0)
	mat.set_shader_parameter("capture_mode",2)
	var calibrate: Image=await capture("calibration")
	if calibrate==null:
		return
	for x in range(W):
		var cc: Color=calibrate.get_pixel(x,H>>1)
		if x>0 and cc.r+1.0/255.0<ramp[-1].r:
			fail("Calibration nonmonotonic")
			return
		ramp.append(cc)
	if ramp[-1].r-ramp[0].r<.2:
		fail("Calibration lacks contrast")
		return
	var cases: Array=[]
	if KIND=="micro":
		cases=[{"label":"point_curved","f":420.0,"c":280.0,"a":.35,"point":true},{"label":"mid_affine","f":420.0,"c":0.0,"a":.35,"point":false},{"label":"mid_curved","f":420.0,"c":280.0,"a":.35,"point":false}]
	else:
		cases=[{"label":"flat","f":35.0,"c":0.0,"a":.35},{"label":"moderate","f":35.0,"c":48.0,"a":.35},{"label":"high_curvature","f":35.0,"c":180.0,"a":.35}]
	var records: Array=[]
	mat.set_shader_parameter("capture_mode",-1)
	for cfg: Dictionary in cases:
		configure(cfg)
		var previous: Array=[]
		var frames: Array=[]
		for k in range(PHASES.size()):
			var m: float=PHASES[k]
			mat.set_shader_parameter("capture_phase",m)
			var img: Image=await capture(str(cfg["label"])+"_"+str(k))
			if img==null:
				return
			var item: Array=compare_frame(img,cfg,m,previous)
			frames.append(item[0])
			previous=item[1]
		records.append({"case":cfg,"frames":frames})
	configure(cases[2] if KIND=="micro" else cases[1])
	mat.set_shader_parameter("capture_phase",0.0)
	var timings: Array=[]
	for mode: int in [0,1,0,1]:
		timings.append(await timed_mode(mode))
	var result: Dictionary={"kind":KIND,"renderer":RenderingServer.get_current_rendering_method(),"driver":RenderingServer.get_current_rendering_driver_name(),"adapter":RenderingServer.get_video_adapter_name(),"vendor":RenderingServer.get_video_adapter_vendor(),"api":RenderingServer.get_video_adapter_api_version(),"records":records,"timings":timings}
	print("FIXED_GPU_RESULT=",JSON.stringify(result))
	quit(0)
