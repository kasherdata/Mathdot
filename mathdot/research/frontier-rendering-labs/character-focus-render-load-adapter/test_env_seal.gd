extends SceneTree
# Public small stand-alone adapter wiring smoke; NOT the private game stress result.
func _initialize()->void:
	call_deferred("run")

func setup_background()->void:
	var cam:=Camera3D.new()
	cam.position=Vector3(3,3,6)
	root.add_child(cam)
	cam.look_at(Vector3.ZERO)
	cam.current=true
	var env:=WorldEnvironment.new()
	env.environment=Environment.new()
	env.environment.background_mode=Environment.BG_COLOR
	env.environment.background_color=Color(.07,.14,.2)
	root.add_child(env)
	var material:=StandardMaterial3D.new()
	material.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	material.albedo_color=Color(.3,.5,.7)
	var mesh:=BoxMesh.new()
	for i in range(9):
		var m:=MeshInstance3D.new()
		m.mesh=mesh
		m.material_override=material
		m.position=Vector3(i%3-1,0,int(i/3.0)-1)
		root.add_child(m)

func synthetic_initial_hook(node:Node)->void:
	if node is WorldEnvironment:
		var e:Environment=(node as WorldEnvironment).environment
		if e!=null:
			e.set_meta("art_look",{"synthetic_smoke_marker":true})
			e.ssr_max_steps=48

func run()->void:
	if DisplayServer.get_name()=="headless" or RenderingServer.get_current_rendering_method()!="forward_plus":
		quit(2)
		return
	Engine.max_fps=30
	root.size=Vector2i(320,240)
	setup_background()
	node_added.connect(synthetic_initial_hook)
	var script:Script=load("res://load_probe_env_seal.gd") as Script
	if script==null or not script.can_instantiate():
		print("FOCUS_REAL_LOAD_PROBE=",JSON.stringify({"status":"FAIL","failures":["adapter script not instantiable"]}))
		quit(1)
		return
	var probe:Variant=script.new()
	if not (probe is Node):
		print("FOCUS_REAL_LOAD_PROBE=",JSON.stringify({"status":"FAIL","failures":["adapter did not create Node"]}))
		quit(1)
		return
	root.add_child(probe)
	var ok:bool=await probe.prepare_probe(root,true)
	if ok:
		for mode in ["real_only","bypass","enhanced","enhanced","bypass","real_only"]:
			await probe.measure_profile(mode)
		await probe.final_acceptance()
		# A real post-seal mutation must not be treated as another startup reconciliation.
		probe.environment_node.environment.set_meta("art_look",{"synthetic_smoke_marker":false})
		probe.check(not probe.set_profile("enhanced"),"post-seal metadata mutation refuses")
	var result:Dictionary=probe.report()
	print("FOCUS_REAL_LOAD_PROBE=",JSON.stringify(result))
	quit(0 if result.status=="PASS" else 1)
