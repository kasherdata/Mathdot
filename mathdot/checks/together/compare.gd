extends SceneTree
## godot --headless --script compare.gd -- FOLDER
## Compares the Vulkan and Direct3D 12 pictures of the same row, and reads how bright the shaded places are.

func _init() -> void:
	var folder := OS.get_cmdline_user_args()[0]
	var out := { "difference": {}, "walls": {}, "light": {}, "truth": {} }
	for driver: String in ["vulkan", "d3d12"]:
		for f in DirAccess.get_files_at(folder.path_join(driver)):
			if (f.begins_with("light-hall") or f.begins_with("light2-hall") or f.begins_with("light3-hall")) and f.ends_with(".png"):
				# Left wall, far wall, ceiling, wall with the arches, floor.
				var a := Image.load_from_file(folder.path_join(driver).path_join(f))
				out.light[driver + "/" + f.get_basename()] = [mean(a, Rect2(0.02, 0.36, 0.06, 0.34)), mean(a, Rect2(0.125, 0.29, 0.025, 0.26)), mean(a, Rect2(0.24, 0.14, 0.27, 0.09)), mean(a, Rect2(0.78, 0.31, 0.07, 0.34)), mean(a, Rect2(0.10, 0.78, 0.36, 0.19))]
			for place: String in ["face", "hall"]:
				if f.begins_with("light3-" + place) and f.ends_with(".png"):
					var truth := OS.get_cmdline_user_args()[1].path_join(place + ".png")
					out.truth[driver + "/" + f.get_basename()] = difference(Image.load_from_file(folder.path_join(driver).path_join(f)), Image.load_from_file(truth))
	for f in DirAccess.get_files_at(folder.path_join("vulkan")):
		if not f.ends_with(".png"):
			continue
		var a := Image.load_from_file(folder.path_join("vulkan").path_join(f))
		if f.begins_with("walls"):
			# Parts of the right wall and of a pillar's shaded side, as shares of the picture.
			out.walls[f.get_basename()] = [mean(a, Rect2(0.90, 0.34, 0.09, 0.16)), mean(a, Rect2(0.78, 0.40, 0.07, 0.20))]
		var other := folder.path_join("d3d12").path_join(f)
		if FileAccess.file_exists(other):
			out.difference[f.get_basename()] = difference(a, Image.load_from_file(other))
	FileAccess.open(folder.path_join("compare.json"), FileAccess.WRITE).store_string(JSON.stringify(out, "\t"))
	quit()


## Average difference per color, 0 to 255. Small pictures forgive noise in single pixels.
func difference(a: Image, b: Image) -> float:
	for i: Image in [a, b]:
		i.convert(Image.FORMAT_RGB8)
		i.resize(480, 270, Image.INTERPOLATE_BILINEAR)
	var x := a.get_data()
	var y := b.get_data()
	var sum := 0
	for k in x.size():
		sum += absi(x[k] - y[k])
	return snappedf(float(sum) / x.size(), 0.01)


## Average brightness, 0 to 255, as stored in the picture.
func mean(image: Image, part: Rect2) -> float:
	var region := image.get_region(Rect2i(part.position * Vector2(image.get_size()), part.size * Vector2(image.get_size())))
	region.convert(Image.FORMAT_L8)
	var sum := 0
	for v in region.get_data():
		sum += v
	return snappedf(float(sum) / (region.get_width() * region.get_height()), 0.1)
