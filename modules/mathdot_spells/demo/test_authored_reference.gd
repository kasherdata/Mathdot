extends SceneTree
const Spell=preload("spell_fx.gd")
func _initialize():
	call_deferred("run")
func run():
	var count:=0
	for k in [0,3,8,10]:
		for q in range(3):
			var s=Spell.new()
			s.kind=k;s.quality=q;s.authored_four=true;s.allow_reference=true
			root.add_child(s)
			assert(s.prepare())
			assert(s.start_spell(17, .35,.2,.16,.75,true))
			for i in range(1,88):
				assert(s.advance_seconds(1.0/60))
				assert(s.authored.visible)
				count+=1
			assert(s.advance_seconds(.3))
			assert(not s.authored.visible and not s.body.visible and not s.timing.get_spell_light().visible)
			s.free()
	var lifecycle:=0
	# Every old effect remains default, and opt-in is deliberately ignored by
	# the eight out-of-scope kinds. Test all quality levels for both cases.
	for enabled in [false,true]:
		for k in range(12):
			if enabled and k in [0,3,8,10]:continue
			for quality in range(3):
				var s=Spell.new()
				s.kind=k;s.quality=quality;s.allow_reference=true;s.authored_four=enabled
				root.add_child(s)
				assert(s.prepare() and s.authored==null and not s.body.visible)
				assert(s.start_spell(17,.35,.2,.16,.75,true))
				assert(s.body.visible and s.timing.get_spell_light().light_color.is_equal_approx(Spell.TINTS[k]))
				for dt in [.20,.26,.17,.30]:
					assert(s.advance_seconds(dt) and s.active and s.body.visible)
					lifecycle+=1
				s.stop_spell()
				assert(not s.active and not s.body.visible and not s.timing.get_spell_light().visible and s.authored==null)
				s.free()
	print("REFERENCE_AUTHORING_SMOKE_TEST ",count," frame samples; stock reference only")
	print("LEGACY_LIFECYCLE ",lifecycle," phase samples; all12 default and other8 opt-in")
	quit()
