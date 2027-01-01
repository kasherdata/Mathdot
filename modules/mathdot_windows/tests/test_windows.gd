extends SceneTree
const Fixture=preload("res://demo/window_fixture.gd")
var checks=0
var failed=0
func check(ok: bool,label: String) -> void:
	checks+=1
	if not ok:
		failed+=1
		if failed<20: printerr(label)
func _initialize() -> void:
	call_deferred("run")
func run() -> void:
	var native_mode=ClassDB.class_exists("MathdotWindow3D")
	if not native_mode and not "--reference" in OS.get_cmdline_user_args():
		printerr("MathdotWindow3D unavailable; explicit --reference needed")
		quit(2)
		return
	var world=Node3D.new()
	root.add_child(world)
	var tick=Time.get_ticks_usec()
	var fixture=Fixture.build(world,native_mode)
	var elapsed=Time.get_ticks_usec()-tick
	check(fixture.windows.size()==60,"count")
	check(fixture.aperture.get_surface_count()==2,"surfaces")
	check(fixture.aperture.surface_get_array_index_len(0)==12,"base indices")
	var seen={}
	var first_material=fixture.windows[0].material_override
	var dark=0
	var lit=0
	for i in 60:
		var w:MeshInstance3D=fixture.windows[i]
		var layout:Vector4=w.get_meta("layout")
		var style_value:Vector4=w.get_meta("style")
		var ctrl:Vector4=w.get_meta("control")
		check(w.mesh==fixture.aperture,"shared mesh")
		check(w.material_override==first_material,"shared material")
		check(not seen.has(style_value),"unique")
		seen[style_value]=true
		check(layout.w==(1.0 if i%2==0 else -1.0),"orientation metadata")
		if native_mode:
			check(w.get("room_seed")==997+47*i,"native seed")
			check(is_equal_approx(w.get("room_depth"),layout.z),"native depth")
			check(w.get("reverse_face")==bool(i%2),"native facing")
		var on=smoothstep(0.10+0.65*style_value.x,0.22+0.65*style_value.x,ctrl.x)
		if on<0.5: dark+=1
		else: lit+=1
		# Fixed room feature in local normalized positions; use actual affine transform.
		# Project a world-space feature to the same window from 8 moving cameras.
		var transform_value=w.global_transform
		var inverse_value=transform_value.affine_inverse()
		var local_feature=Vector3(0.08,0.17,-layout.w*layout.z*0.45)
		var global_feature=transform_value*local_feature
		var local_recovered=inverse_value*global_feature
		check(local_recovered.distance_to(local_feature)<0.00002,"affine roundtrip")
		for k in 8:
			var local_camera=Vector3(-0.48+0.14*k,0.12+0.06*k,layout.w*(3.0+float(k)))
			var global_camera=transform_value*local_camera
			var camera_again=inverse_value*global_camera
			var ray=local_recovered-camera_again
			var t=-camera_again.z/ray.z
			var pane=camera_again+ray*t
			var found=pane+ray*((local_feature.z-pane.z)/ray.z)
			check(abs(pane.z)<0.00002,"pane")
			check(found.distance_to(local_feature)<0.00002,"fixed feature")
		check(w.cast_shadow==GeometryInstance3D.SHADOW_CASTING_SETTING_OFF,"no fake window shadow")
	check(lit>0 and dark>0,"dusk variety")
	# Time 60 explicit dusk parameter updates as a separate command, not render cost.
	var t0=Time.get_ticks_usec()
	for step in 60:
		for w in fixture.windows:
			if native_mode:
				w.set("dusk",float(step)/59.0)
			else:
				var ctrl:Vector4=w.get_meta("control")
				ctrl.x=float(step)/59.0
				w.set_instance_shader_parameter("room_control",ctrl)
	var update_ms=float(Time.get_ticks_usec()-t0)/60000.0
	print("60 window dusk control updates mean ms=",update_ms)
	print("Mode: ", "NATIVE" if native_mode else "STOCK REFERENCE", " checks=",checks," failures=",failed," lit=",lit," dark=",dark," build_491_mesh_records_ms=",elapsed/1000.0)
	quit(1 if failed else 0)
