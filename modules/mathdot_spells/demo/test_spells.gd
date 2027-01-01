extends SceneTree
const Spell=preload("spell_fx.gd")
var checks:=0
var failures:=0
func check(v:bool,msg:String):
	checks+=1
	if not v:failures+=1;push_error(msg)
func _initialize():call_deferred("run")
func run():
	var ref="--reference" in OS.get_cmdline_user_args()
	for kind in 12:
		for quality in 3:
			var s=Spell.new()
			s.allow_reference=ref;s.kind=kind;s.quality=quality
			root.add_child(s)
			check(s.prepare(),"prepare "+str(kind)+" "+s.last_error)
			if s.timing==null:quit(1);return
			check(s.body.mesh.get_surface_count()==1,"mesh")
			check(s.body.mesh.surface_get_array_index_len(0)>0,"triangles")
			check(not s.body.visible and not s.is_processing(),"idle opt-in")
			check(s.start_spell(7,.35,.2,.16,.75,true),"start")
			var l:OmniLight3D=s.timing.get_spell_light()
			check(l!=null and l.light_color.is_equal_approx(Spell.TINTS[kind]),"actual color")
			check(is_equal_approx(l.omni_range,s.light_radius),"actual range")
			check(s.set_impact_direction(Vector3.RIGHT),"impact direction")
			s.advance_seconds(.2)
			check(l.light_energy>0 and s.timing.get_phase()==0,"gather")
			s.advance_seconds(.2)
			check(l.light_energy>0 and s.timing.get_phase()==1,"release")
			s.advance_seconds(.2)
			check(l.light_energy>0 and s.timing.get_phase()==2,"hit")
			s.advance_seconds(.2)
			check(l.light_energy>0 and s.timing.get_phase()==3,"afterglow")
			s.advance_seconds(1)
			check(not s.active and not l.visible and is_zero_approx(l.light_energy) and not s.body.visible and not s.is_processing(),"finished")
			check(not s.start_spell(7,-1,.2,.16,.75,true),"invalid duration")
			s.body.mesh=null;if s.overlay:s.overlay.mesh=null
			s.free()
	# Identical meshes, independent materials/light state; mirrored beam and nonuniform parent.
	var holder:=Node3D.new();root.add_child(holder);holder.scale=Vector3(2,.75,1.5)
	var a:=Spell.new();var b:=Spell.new()
	for s in [a,b]:
		s.kind=2;s.quality=1;s.allow_reference=ref;holder.add_child(s)
	b.target_along_positive_z=true
	check(a.prepare() and b.prepare(),"scaled parent")
	check(a.body.mesh==b.body.mesh and a.body_material!=b.body_material,"shared mesh independent material")
	check(a.start_spell(1,.35,.2,.16,.75,true) and b.start_spell(2,.35,.2,.16,.75,true),"opposite beam")
	a.advance_seconds(.2);b.advance_seconds(.5)
	check(a.timing.get_phase()!=b.timing.get_phase(),"independent phase")
	check(a.body.global_basis.z.normalized().dot(b.body.global_basis.z.normalized())<-.999,"opposite Z")
	check(a.timing.get_spell_light()!=b.timing.get_spell_light(),"independent light")
	a.stop_spell();check(b.active and b.timing.get_spell_light().visible,"independent stop")
	for s in [a,b]:
		s.stop_spell();s.body.mesh=null;s.free()
	holder.free()
	var crowd=[]
	for i in 50:
		var s=Spell.new();s.allow_reference=ref;s.kind=i%12;s.quality=0
		root.add_child(s);check(s.prepare(),"crowd prepare")
		check(s.start_spell(i,.35,.2,.16,.75,true),"crowd start")
		crowd.append(s)
	var total:float=0;var peak:float=0
	for f in 80:
		var start:=Time.get_ticks_usec()
		for i in 50:
			var s=crowd[i]
			if s.active:s.advance_seconds(1.0/60)
		var spent:float=(Time.get_ticks_usec()-start)/1000.0
		total+=spent;peak=maxf(peak,spent)
		for s in crowd:
			if s.active:check(s.timing.get_spell_light().visible,"crowd light")
	for s in crowd:
		s.stop_spell();s.body.mesh=null;if s.overlay:s.overlay.mesh=null
		s.free()
	print("SPELL_TEST checks=",checks," failures=",failures," 50-reference-update mean ms=",total/80," peak=",peak)
	quit(1 if failures else 0)

