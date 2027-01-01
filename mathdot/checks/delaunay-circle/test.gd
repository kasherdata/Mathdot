extends SceneTree
# Points evenly spaced on a unit circle. Triangle areas should add up to the polygon's area.
func _init() -> void:
	for n: int in [4, 5, 6, 8, 10, 12, 16, 30]:
		var bad := 0
		var worst := 0.0
		for t in 100:
			var p := PackedVector2Array()
			for i in n:
				p.append(Vector2.from_angle(i * TAU / n + t))
			var idx := Geometry2D.triangulate_delaunay(p)
			var area := 0.0
			for i in range(0, idx.size(), 3):
				area += absf((p[idx[i + 1]] - p[idx[i]]).cross(p[idx[i + 2]] - p[idx[i]])) * 0.5
			var expected := 0.5 * n * sin(TAU / n)
			var ratio := area / expected
			if absf(ratio - 1.0) > 0.001:
				bad += 1
			worst = maxf(worst, ratio)
		print(n, " points: wrong in ", bad, "/100 rotations, largest area ", snappedf(worst, 0.01), "x the correct area")
	quit()
