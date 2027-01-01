extends Node3D
## Stock-reference fixture; production uses the native class.
var quality:=1
var tint:=Color.WHITE
var light_energy:=3.0
var light_radius:=4.0
var shadows:=false
var manual:=true
var elapsed:=0.0
var seed:=0
var lengths:=Vector4(.35,.2,.16,.75)
var started:=false
var phase:=4
var progress:=1.0
var alpha:=0.0
var envelope:=0.0
var scale_factor:=0.0
var omni:OmniLight3D
func prepare_light()->bool:
	if not is_inside_tree():return false
	if omni==null:
		omni=OmniLight3D.new();omni.name="SpellLight";add_child(omni);omni.light_energy=0;omni.hide()
	return true
func start(gather:=.35,release:=.2,hit:=.16,fade:=.75,p_seed:=0)->bool:
	if not is_inside_tree() or minf(minf(gather,release),minf(hit,fade))<.01 or gather+release+hit+fade>30 or not Vector4(gather,release,hit,fade).is_finite(): return false
	if not prepare_light():return false
	lengths=Vector4(gather,release,hit,fade);seed=p_seed & 0xffffffff;elapsed=0;started=true
	_update()
	return true
func stop():
	started=false;phase=4;progress=1;alpha=0;envelope=0;scale_factor=0
	if omni:
		omni.light_energy=0;omni.hide()
func _update():
	var total=lengths.x+lengths.y+lengths.z+lengths.w
	if elapsed>=total: stop();return
	var q=elapsed
	var a:Vector3
	var b:Vector3
	if q<lengths.x:
		phase=0;progress=q/lengths.x;a=Vector3(0,0,.12);b=Vector3(.5,.35,.65)
	elif q-lengths.x<lengths.y:
		phase=1;progress=(q-lengths.x)/lengths.y;a=Vector3(.5,.35,.65);b=Vector3(1,1.1,1)
	elif q-lengths.x-lengths.y<lengths.z:
		phase=2;progress=(q-lengths.x-lengths.y)/lengths.z;a=Vector3(1,1.1,1);b=Vector3(.82,.7,1.2)
	else:
		phase=3;progress=(q-lengths.x-lengths.y-lengths.z)/lengths.w;a=Vector3(.82,.7,1.2);b=Vector3(0,0,1.5)
	var sample=a.lerp(b,progress*progress*(3-2*progress))
	alpha=sample.x;envelope=sample.y;scale_factor=sample.z
	var ph=float(posmod(seed,65521))*.1979
	envelope*=1+.07*sin(elapsed*33.3+ph)+.03*sin(elapsed*57.1+ph*.73)
	omni.light_color=tint;omni.light_energy=envelope*light_energy;omni.omni_range=light_radius
	omni.shadow_enabled=shadows and quality==2;omni.show()
func advance_seconds(dt:float)->bool:
	if not started or dt<0 or not is_finite(dt): return false
	elapsed=minf(lengths.x+lengths.y+lengths.z+lengths.w,elapsed+dt);_update();return true
func is_active()->bool:return started
func get_phase()->int:return phase
func get_progress()->float:return progress
func get_alpha()->float:return alpha
func get_scale_factor()->float:return scale_factor
func get_current_energy()->float:return envelope*light_energy if started else 0.0
func get_elapsed()->float:return elapsed
func get_spell_light()->OmniLight3D:return omni

