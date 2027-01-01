extends "res://common.gd"
func sparse_change(a:Image,b:Image)->int:
	if a==null or b==null or a.get_size()!=b.get_size():
		return 0
	var count:=0
	for y in range(4,a.get_height(),8):
		for x in range(4,a.get_width(),8):
			var c:=a.get_pixel(x,y)
			var d:=b.get_pixel(x,y)
			if maxf(absf(c.r-d.r),maxf(absf(c.g-d.g),absf(c.b-d.b)))>.003:
				count+=1
	return count
func run():
	var size:=Vector2i(1280,720)
	if not setup_scene(size,20.0):
		finish()
		return
	var standard:=mat_config(preload("res://standard.gdshader"))
	var authored:=mat_config(preload("res://candidate.gdshader"))
	var nodes:Array[MeshInstance3D]=[]
	# Many opaque instances, no shared depth overlap for most pixels, stable camera,
	# native directional lighting, explicit same palette; synthetic not game content.
	var mesh:=QuadMesh.new()
	mesh.size=Vector2(1.62,.88)
	for y in range(20):
		for x in range(20):
			var node:=MeshInstance3D.new()
			node.mesh=mesh
			node.material_override=standard
			node.gi_mode=GeometryInstance3D.GI_MODE_DISABLED
			node.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			node.position=Vector3((x-9.5)*1.72,(y-9.5)*.96,0)
			root.add_child(node)
			nodes.append(node)
	var vp:=root.get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(vp,true)
	var plain:=await capture(size,120)
	for node in nodes:
		node.material_override=authored
	authored.set_shader_parameter("marker",0.0)
	var off:=await capture(size,120)
	authored.set_shader_parameter("marker",1.0)
	var on:=await capture(size,120)
	check(exact(plain,off),"400-instance ordinary vs marker0 raw identity")
	var count:=sparse_change(off,on)
	check(count>1000,"400-instance actual candidate activation sparse pixels",count)
	var groups:Array=[]
	for mode in [0,1,1,0,1,0,0,1]:
		authored.set_shader_parameter("marker",float(mode))
		await frames(75)
		var samples:Array=[]
		for i in range(120):
			await frames(1)
			var ms:=RenderingServer.viewport_get_measured_render_time_gpu(vp)
			if is_finite(ms) and ms>0:
				samples.append(ms)
		var end:=await capture(size,2)
		check(exact(end,on if mode==1 else off),"warm timing frame raw identity marker "+str(mode))
		check(samples.size()>=112,"positive GPU timing sample count",samples.size())
		samples.sort()
		var median_ms:Variant=null
		var p95:Variant=null
		if samples.size()>0:
			var lo:=floori(float(samples.size()-1)*.5)
			var hi:=floori(float(samples.size())*.5)
			median_ms=(samples[lo]+samples[hi])*.5
			p95=samples[mini(samples.size()-1,ceili(samples.size()*.95)-1)]
		groups.append({"marker":mode,"samples_ms":samples,"positive":samples.size(),"median_gpu_ms":median_ms,"p95_gpu_ms":p95})
	records.append({"name":"ABBA BAAB GPU timings","data":groups,"pass":true})
	finish()
