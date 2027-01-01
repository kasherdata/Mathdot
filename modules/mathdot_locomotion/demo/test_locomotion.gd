extends SceneTree
const F = preload("res://fixture.gd")
const Ref = preload("res://reference.gd")
var checks := 0
var failures := 0
var switches := 0
var observed := 0
var max_pos_speed_error := 0.0
var max_ang_speed_error := 0.0
var max_pos_step := 0.0
var max_ang_step := 0.0
var recorded := {}
var baseline_peak_pos_speed_change := 0.0
var baseline_peak_ang_speed_change := 0.0
var smoothing_peak_ang_speed_change := 0.0
func _initialize() -> void: call_deferred("run")
func check(ok: bool,label: String) -> void:
 checks += 1
 if not ok:
  failures += 1
  if failures <= 25: printerr("FAIL ",label)
func capture(r: Dictionary,slot: int) -> void:
 recorded[slot] = F.snapshot(r)
func wait_cycle() -> void:
 await process_frame
 await process_frame
func run() -> void:
 var ref_mode := "--reference" in OS.get_cmdline_user_args()
 var library := F.clip_library()
 var rng := RandomNumberGenerator.new()
 rng.seed = 121209
 for tree_mode in [false,true]:
  for hz in [30,120]:
   var rig := F.add_rig(root,ref_mode,tree_mode,library)
   if rig.is_empty():
    printerr("Native MathdotLocomotion3D missing; use --reference only for stock oracle.")
    quit(2)
    return
   rig.actor.scale = Vector3(1.2,0.85,1.1)
   rig.mod.modification_processed.connect(capture.bind(rig,0))
   var dt := 1.0/float(hz)
   var last: Array[Dictionary] = []
   var last_velocity: Array[Dictionary] = []
   var raw_last: Array[Dictionary] = []
   var raw_last_velocity: Array[Dictionary] = []
   var current := 0
   var next_switch := 8
   var since_switch := 999
   for frame in 210:
    if frame == next_switch:
     check(rig.mod.call("begin_transition",0.28),"request transition")
     current = (current + rng.randi_range(1,5))%F.CLIPS.size()
     F.start(rig,F.CLIPS[current],rng.randf_range(0.05,0.85))
     next_switch = frame+rng.randi_range(4,29)
     switches += 1
     since_switch = 0
    # Game authoritative transform is independently authored every frame.
    rig.actor.position = Vector3(0.004*frame,0,-0.002*frame)
    var game_transform: Transform3D = rig.actor.transform
    recorded.erase(0)
    if rig.tree_mode: rig.tree.advance(dt)
    else: rig.player.advance(dt)
    var raw := F.snapshot(rig) # the actual incoming ordinary single-clip pose
    rig.sk.advance(dt)
    await wait_cycle()
    check(recorded.has(0),"modifier callback")
    check(rig.actor.transform == game_transform,"game transform unchanged")
    if not recorded.has(0): continue
    var now: Array[Dictionary] = recorded[0]
    var velocity: Array[Dictionary] = []
    var raw_velocity: Array[Dictionary] = []
    if not raw_last.is_empty():
     for b in raw.size():
      var raw_v := Ref.velocity(raw[b],raw_last[b],dt)
      raw_velocity.append(raw_v)
      if since_switch == 0 and not raw_last_velocity.is_empty():
       baseline_peak_pos_speed_change = maxf(baseline_peak_pos_speed_change,raw_v.p.distance_to(raw_last_velocity[b].p))
       baseline_peak_ang_speed_change = maxf(baseline_peak_ang_speed_change,raw_v.w.distance_to(raw_last_velocity[b].w))
    raw_last_velocity = raw_velocity
    raw_last = raw
    if not last.is_empty():
     for b in now.size():
      var v := Ref.velocity({"p":now[b].p,"s":now[b].s,"q":now[b].q},{"p":last[b].p,"s":last[b].s,"q":last[b].q},dt)
      velocity.append(v)
      var pos_step: float = now[b].p.distance_to(last[b].p)
      var ang_step := Ref.qlog(now[b].q*last[b].q.inverse()).length()
      max_pos_step = maxf(max_pos_step,pos_step)
      max_ang_step = maxf(max_ang_step,ang_step)
      check(now[b].p.is_finite() and now[b].q.is_finite(),"finite actual bone")
      if since_switch < 2 and not last_velocity.is_empty():
       var ep: float = v.p.distance_to(last_velocity[b].p)
       var ew: float = v.w.distance_to(last_velocity[b].w)
       max_pos_speed_error = maxf(max_pos_speed_error,ep)
       max_ang_speed_error = maxf(max_ang_speed_error,ew)
       check(ep < 0.006,"switch position speed error")
       check(ew < 0.012,"switch angular speed error")
      if not last_velocity.is_empty(): smoothing_peak_ang_speed_change = maxf(smoothing_peak_ang_speed_change,v.w.distance_to(last_velocity[b].w))
      if since_switch >= 2 and rig.mod.call("is_transitioning"): observed += 1
    last = now
    last_velocity = velocity
    since_switch += 1
   # Force final settle and confirm no persistent correction after duration.
   for frame in 60:
    F.advance(rig,dt)
    await wait_cycle()
   check(not rig.mod.call("is_transitioning"),"returns to target")
   check(rig.mesh.mesh.get_surface_count()==2 and rig.mesh.skin.get_bind_count()==F.NAMES.size(),"ordinary skinned multi-surface fixture")
   check(rig.mesh.mesh.get("_surfaces")[0].has("lods"),"LOD intact")
   check(not rig.mod.call("configure",PackedStringArray(["head","head"])),"duplicate refusal")
   check(rig.mod.call("is_configured"),"atomic invalid configure")
   rig.mesh.mesh = null
   rig.actor.queue_free()
   await wait_cycle()
 # Shared resources and reduced channel selection for crowd LOD.
 var shared := F.add_rig(root,ref_mode,false,library)
 for count in [1,10,50]:
  var actors: Array[Dictionary] = []
  for i in count:
   actors.append(F.add_rig(root,ref_mode,false,library,shared.mesh.mesh,shared.mesh.skin,PackedStringArray(["pelvis","spine","head","thigh_l","thigh_r"]) if count==50 else PackedStringArray(F.NAMES)))
  var used := 0
  for frame in 18:
   var started := Time.get_ticks_usec()
   for a in actors:
    if frame in [3,8,12]:
     check(a.mod.call("begin_transition",0.2),"crowd switch")
     F.start(a,"run" if frame==3 else "attack" if frame==8 else "hit",0.44)
    F.advance(a,1.0/60)
   await wait_cycle()
   used += Time.get_ticks_usec()-started
  print("reference crowd count=", count, " mean wall ms/frame=",used/18.0/1000.0," including deferred frames")
  for a in actors:
   check(a.actor.is_inside_tree() and a.mod.call("get_channel_count")==(5 if count==50 else 13),"crowd independent channel LOD")
   a.mesh.mesh=null
   a.actor.queue_free()
  await wait_cycle()
 shared.mesh.mesh=null
 shared.actor.queue_free()
 await wait_cycle()
 check(switches>30 and observed>400,"nontrivial random switches and decay observed")
 print("SWITCHES ",switches," samples ",observed," max switch position speed error ",max_pos_speed_error," m/s angular ",max_ang_speed_error," rad/s")
 print("ALL FRAME MAX position step ",max_pos_step," m angular ",max_ang_step," rad")
 print("ORDINARY hard switch max position rate change ",baseline_peak_pos_speed_change," m/s angular ",baseline_peak_ang_speed_change," rad/s; smoothed all-frame angular rate change ",smoothing_peak_ang_speed_change," rad/s")
 print("CHECKS ",checks," FAILURES ",failures)
 quit(1 if failures else 0)

