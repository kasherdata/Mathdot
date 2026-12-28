extends SceneTree
const S = 1.0/1048576.0
func _initialize() -> void:
	var a: Array = JSON.parse_string(FileAccess.get_file_as_string("res://cases.json"))
	var counts = {}
	var holes = 0
	var start = Time.get_ticks_usec()
	var prev = false
	for i in range(a.size()):
		var item: Dictionary = a[i]
		var vector: Array[Vector3] = []
		for xyz in item.v:
			vector.append(Vector3(xyz[0],xyz[1],xyz[2])*S)
		var hit = Geometry3D.ray_intersects_triangle(vector[0],vector[1],vector[2],vector[3],vector[4]) != null
		if not counts.has(item.grp):
			counts[item.grp] = {"count":0,"hit_truth":0,"miss":0,"false_hit":0}
		var c: Dictionary = counts[item.grp]
		c.count += 1
		c.hit_truth += int(item.truth)
		c.miss += int(item.truth and not hit)
		c.false_hit += int(not item.truth and hit)
		if i%5 == 0:
			prev = hit
		elif i%5 == 1 and not hit and not prev:
			holes += 1
	print("NATIVE_CORPUS=",JSON.stringify({"counts":counts,"holes":holes,"elapsed_us":Time.get_ticks_usec()-start}))
	quit(0)
