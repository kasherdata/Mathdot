extends SceneTree

func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size()!=1 or not ClassDB.class_exists("MathdotSurfaceFlow"):
		quit(1)
		return
	var input: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(args[0]))
	var points := PackedVector3Array()
	for p in input.vertices:
		points.append(Vector3(p[0],p[1],p[2]))
	var flow: RefCounted = ClassDB.instantiate("MathdotSurfaceFlow")
	if not flow.call("setup",points,PackedInt32Array(input.faces),PackedFloat64Array(input.spin)):
		printerr("reference setup failed")
		quit(2)
		return
	var e0:float=flow.call("get_energy")
	var z0:float=flow.call("get_enstrophy")
	var dt:float=input.dt
	var drift:=0.0
	var t0:=Time.get_ticks_usec()
	for i in range(1000):
		if not flow.call("step",dt,dt/2):
			printerr("reference step rejected: ",i)
			quit(3)
			return
		drift=maxf(drift,absf(float(flow.call("get_energy"))/e0-1.0))
	var actual:PackedFloat64Array=flow.call("get_spin")
	var error:=0.0
	var mass_spin:=0.0
	for i in range(actual.size()):
		error=maxf(error,absf(actual[i]-float(input.expected[i])))
		mass_spin+=actual[i]*float(input.mass[i])
	var ratio:float=float(flow.call("get_enstrophy"))/z0
	print("642-vertex irregular reference: spin max abs error=",error,", energy drift=",drift,", mass-spin residual=",mass_spin,", enstrophy ratio=",ratio,", elapsed_ms=",(Time.get_ticks_usec()-t0)/1000.0)
	quit(0 if error<1e-8 and drift<0.001 and absf(mass_spin)<1e-9 and absf(ratio-float(input.expected_enstrophy_ratio))<1e-8 else 4)
