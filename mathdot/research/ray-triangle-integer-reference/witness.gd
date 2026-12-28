extends SceneTree
const S = 1.0 / 1048576.0
func _initialize() -> void:
	var cases = [
		[Vector3(3722237,1012869,8105797),Vector3(1139660,-2172680,-1572096),Vector3(207315,114697,248047),Vector3(6001557,-3332491,4961605),Vector3(-2841353,2299279,-5490183),Vector3(2952889,-1147909,-776625),3],
		[Vector3(-3032723,-6773378,7689550),Vector3(-1412489,1792005,-2362906),Vector3(8497,674654,32396),Vector3(1384193,-4486862,3625712),Vector3(-5857701,-3189368,2963738),Vector3(-4482005,-8350884,6557054),4]
	]
	var hits = 0
	var exact = 0
	for c in cases:
		var o: Vector3 = c[0]*S
		var d: Vector3 = c[1]*S
		var a: Vector3 = c[2]*S
		var b: Vector3 = c[3]*S
		var v: Vector3 = c[4]*S
		var e: Vector3 = c[5]*S
		var hit: Vector3 = c[c[6]] * S
		if o + 2.0*d == hit:
			exact += 1
		var left = Geometry3D.ray_intersects_triangle(o,d,a,b,v)
		var right = Geometry3D.ray_intersects_triangle(o,d,e,v,b)
		if left != null: hits += 1
		if right != null: hits += 1
		print("exact t=2 vertex=",hit," left=",left," right=",right)
	print("NATIVE_INCIDENCE_CASES=",exact," returned=",hits,"/4")
	quit(0 if exact == cases.size() else 1)
