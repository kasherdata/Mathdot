extends SceneTree
# Times an animation tree that blends 1, 2 or 4 clips on a skeleton with 100 bones. Run it on both builds and compare.
const BONES := 100

func make_tree(clips: int) -> AnimationTree:
	var skeleton := Skeleton3D.new()
	skeleton.name = "Skeleton"
	for i in BONES:
		skeleton.add_bone("bone%d" % i)
	var node := Node3D.new()
	node.add_child(skeleton)
	var library := AnimationLibrary.new()
	var blend_tree := AnimationNodeBlendTree.new()
	var names: Array[String] = []
	for c in clips:
		var animation := Animation.new()
		for i in BONES:
			var track := animation.add_track(Animation.TYPE_ROTATION_3D)
			animation.track_set_path(track, "Skeleton:bone%d" % i)
			animation.rotation_track_insert_key(track, 0.0, Quaternion.from_euler(Vector3(randf(), randf(), randf())))
			animation.rotation_track_insert_key(track, 1.0, Quaternion.from_euler(Vector3(randf(), randf(), randf())))
		animation.loop_mode = Animation.LOOP_LINEAR
		library.add_animation("clip%d" % c, animation)
		var clip := AnimationNodeAnimation.new()
		clip.animation = "clip%d" % c
		blend_tree.add_node("clip%d" % c, clip)
		names.append("clip%d" % c)
	var blends := 0
	while names.size() > 1:
		var blend := "blend%d" % blends
		blend_tree.add_node(blend, AnimationNodeBlend2.new())
		blend_tree.connect_node(blend, 0, names.pop_front())
		blend_tree.connect_node(blend, 1, names.pop_front())
		names.append(blend)
		blends += 1
	blend_tree.connect_node("output", 0, names[0])
	var tree := AnimationTree.new()
	node.add_child(tree)
	root.add_child(node)
	tree.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	tree.add_animation_library("", library)
	tree.tree_root = blend_tree
	tree.active = true
	for b in blends:
		tree.set("parameters/blend%d/blend_amount" % b, 0.4)
	return tree

func _initialize() -> void:
	seed(1)
	for clips: int in [1, 2, 4]:
		var tree := make_tree(clips)
		tree.advance(0.01)
		var best := INF
		for repeat in 15:
			var t := Time.get_ticks_usec()
			for i in 200:
				tree.advance(0.01)
			best = minf(best, (Time.get_ticks_usec() - t) / 200.0)
		print("%d clips: %.1f microseconds per update" % [clips, best])
	quit()
