extends SceneTree
func _initialize():
	var rs=["viewport_set_measure_render_time","viewport_get_measured_render_time_cpu","viewport_get_measured_render_time_gpu","viewport_get_render_info","get_video_adapter_name","get_current_rendering_driver_name","get_current_rendering_method"]
	for n in rs:
		if not RenderingServer.has_method(n):
			push_error("Missing RenderingServer method "+n)
			quit(2)
			return
	var props=["mesh_lod_threshold","use_taa","msaa_3d","screen_space_aa","size"]
	var have={}
	for p in root.get_property_list():have[p.name]=true
	for n in props:
		if not have.has(n):
			push_error("Missing root viewport property "+n)
			quit(3)
			return
	print("API PROBE PASS ",rs.size()," RenderingServer methods; ",props.size()," viewport properties; no timing called")
	quit()
