extends SceneTree
## Lets MathdotTreeSway move the trees that tree_reference.py made, and writes down where the branches end.
##   python tree_reference.py path/to/engine   runs this and judges it
func _init() -> void:
	var file := FileAccess.open("res://out/trees.bin", FileAccess.READ)
	var result := FileAccess.open("res://out/moved.bin", FileAccess.WRITE)
	for tree in file.get_32():
		var count := file.get_32()
		var frames := file.get_32()
		var parents := file.get_buffer(count * 4).to_int32_array()
		var starts := vectors(file, count)
		var ends := vectors(file, count)
		var radii := file.get_buffer(count * 4).to_float32_array()
		var leaves := file.get_buffer(count * 4).to_float32_array()
		var winds := vectors(file, frames)
		for modes: int in [3, 4, 6, 12, 20, 256]:
			var sway := MathdotTreeSway.new()
			sway.modes = modes
			sway.frequency = 0.45
			sway.bend = 0.05
			var before := Time.get_ticks_usec()
			assert(sway.build(parents, starts, ends, radii, leaves) == OK)
			var built := Time.get_ticks_usec() - before
			var points := PackedVector3Array()
			for wind in winds:
				sway.advance([wind], 1.0 / 60.0)
				var moved := sway.get_branch_transforms()
				for i in count:
					points.push_back(moved[i] * ends[i])
			result.store_buffer(points.to_byte_array())
			if tree == 0:
				# 200 trees at once, as in a game: with the texture for the shader.
				sway.tree_count = 200
				sway.get_texture()
				before = Time.get_ticks_usec()
				for i in 200:
					sway.advance([winds[i]], 1.0 / 60.0)
				print("%d branches, %d vibrations: built in %.1f ms, %.2f microseconds per tree and frame" % [count, modes, built / 1000.0, (Time.get_ticks_usec() - before) / 40000.0])
	quit()

func vectors(file: FileAccess, count: int) -> PackedVector3Array:
	return file.get_buffer(count * 12).to_vector3_array()
