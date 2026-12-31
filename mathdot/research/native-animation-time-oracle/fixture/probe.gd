extends SceneTree
# Original fixed synthetic clip timing fixture. No method, audio, or script event tracks.
var checks:int=0
var failures:int=0
var trace:Array=[]
var max_error:float=0

func _initialize():
	call_deferred("run")

func check(label:String, valid:bool):
	checks+=1
	if not valid:
		failures+=1
		printerr("FAIL ",label)

func record(label:String,player:AnimationPlayer,probe:Node3D,events:Array,time:float,playing:bool,expected:Array):
	var error=maxf(absf(player.current_animation_position-time),probe.position.distance_to(Vector3(time,0,0)))
	max_error=maxf(max_error,error)
	check(label+" time and pose",error<1e-6)
	check(label+" playing",player.is_playing()==playing)
	check(label+" signals",events==expected)
	trace.append({"label":label,"time":player.current_animation_position,"x":probe.position.x,"playing":player.is_playing(),"events":events.duplicate(true)})

func run():
	var group=Node3D.new()
	root.add_child(group)
	var probe=Node3D.new()
	probe.name="Probe"
	group.add_child(probe)
	var player=AnimationPlayer.new()
	player.callback_mode_process=AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	group.add_child(player)
	var library=AnimationLibrary.new()
	for item in [["once",Animation.LOOP_NONE],["repeat",Animation.LOOP_LINEAR],["bounce",Animation.LOOP_PINGPONG]]:
		var clip=Animation.new()
		clip.length=1
		clip.loop_mode=item[1]
		var track=clip.add_track(Animation.TYPE_POSITION_3D)
		clip.track_set_path(track,NodePath("Probe"))
		clip.position_track_insert_key(track,0,Vector3.ZERO)
		clip.position_track_insert_key(track,1,Vector3(1,0,0))
		library.add_animation(item[0],clip)
	player.add_animation_library("",library)
	var events:Array=[]
	player.animation_started.connect(func(n): events.append(["start",str(n)]))
	player.animation_finished.connect(func(n): events.append(["finish",str(n)]))

	# Ordinary completion: exactly one animation_finished, even with additional advance.
	events.clear()
	player.play("once")
	player.advance(0)
	record("once/start",player,probe,events,0,true,[["start","once"]])
	player.advance(.25)
	record("once/quarter",player,probe,events,.25,true,[["start","once"]])
	player.advance(.75)
	record("once/end",player,probe,events,1,false,[["start","once"],["finish","once"]])
	player.advance(.25)
	record("once/after end",player,probe,events,1,false,[["start","once"],["finish","once"]])
	player.stop()

	# Seek update visits endpoint without a completion signal. Resume earlier, advance to finish.
	events.clear()
	player.play("once")
	player.advance(0)
	player.seek(1,true)
	record("once/seek exact end",player,probe,events,1,false,[["start","once"]])
	player.seek(.75,true)
	record("once/seek earlier",player,probe,events,.75,false,[["start","once"]])
	player.advance(.25)
	record("once/advance after seek",player,probe,events,1,false,[["start","once"],["finish","once"]])
	player.stop()

	# Linear loop: exact endpoint wraps; completion never emitted.
	events.clear()
	player.play("repeat")
	player.advance(0)
	record("repeat/start",player,probe,events,0,true,[["start","repeat"]])
	player.advance(.75)
	record("repeat/before boundary",player,probe,events,.75,true,[["start","repeat"]])
	player.advance(.25)
	record("repeat/exact wrap",player,probe,events,0,true,[["start","repeat"]])
	player.advance(.25)
	record("repeat/after wrap",player,probe,events,.25,true,[["start","repeat"]])
	player.advance(.875)
	record("repeat/nonexact wrap",player,probe,events,.125,true,[["start","repeat"]])
	player.seek(1,true)
	record("repeat/seek exact end",player,probe,events,0,true,[["start","repeat"]])
	player.seek(.25,true)
	record("repeat/seek earlier",player,probe,events,.25,true,[["start","repeat"]])
	player.stop()

	# Ping-pong: independent analytic triangular wave for incremental native time.
	events.clear()
	player.play("bounce")
	player.advance(0)
	record("bounce/start",player,probe,events,0,true,[["start","bounce"]])
	var elapsed:float=0
	var index:int=0
	for dt in [.75,.25,.125,.875,.25,.875,.125,.125]:
		elapsed+=dt
		var expected=1.0-absf(fposmod(elapsed,2.0)-1.0)
		player.advance(dt)
		record("bounce/step "+str(index),player,probe,events,expected,true,[["start","bounce"]])
		index+=1
	player.stop()

	# Manual callback prevents accidental frame-time advancement or additional signals.
	events.clear()
	player.play("repeat")
	player.advance(0)
	player.seek(.5,true)
	record("manual/before process",player,probe,events,.5,true,[["start","repeat"]])
	await process_frame
	await process_frame
	record("manual/after process",player,probe,events,.5,true,[["start","repeat"]])
	player.stop()
	group.free()
	print(JSON.stringify({"checks":checks,"failures":failures,"max_error":max_error,"trace":trace}))
	print("NATIVE_ANIMATION_TIME_CHECKS=",checks," FAILED=",failures)
	quit(0 if failures==0 else 1)
