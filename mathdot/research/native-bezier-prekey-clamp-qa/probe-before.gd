extends SceneTree
func _initialize()->void:call_deferred("_run")
func case_run(start:float,span:float,fam:String)->Dictionary:
	var host:=Node3D.new();var target:=Node3D.new();target.name="Target";host.add_child(target);var ap:=AnimationPlayer.new();ap.name="Player";host.add_child(ap);root.add_child(host)
	var a:=Animation.new();a.length=start+span;var k:=a.add_track(Animation.TYPE_BEZIER);a.track_set_path(k,NodePath("Target:position:x"));var x1:float=0. if fam=="left_stationary" else span/3.;var x2:float=-span if fam=="left_stationary" else -span/3.
	a.bezier_track_insert_key(k,start,0.,Vector2.ZERO,Vector2(x1,1./3.));a.bezier_track_insert_key(k,start+span,1.,Vector2(x2,-1./3.),Vector2.ZERO)
	var lib:=AnimationLibrary.new();lib.add_animation(&"Motion",a);ap.add_animation_library(&"",lib);ap.play(&"Motion");ap.advance(0)
	var key_start:float=a.track_get_key_time(k,0);var tol:float=maxf(1e-5,absf(key_start)*1e-5);var trace:Array=[]
	for m in [-2.,-1.2,-1.05,-1.01,-.99,-.95,-.8,-.5,-.1,0.,.1,.5,.99,1.01,2.]:
		var time:float=key_start+tol*float(m);var direct:float=a.bezier_track_interpolate(k,time);ap.seek(time,true);ap.advance(0)
		trace.append({"multiplier":m,"time":time,"direct":direct if is_finite(direct) else null,"playing_value":target.position.x if is_finite(target.position.x) else null,"finite":is_finite(direct) and is_finite(target.position.x)})
	var result={"family":fam,"start":start,"span":span,"key_start":key_start,"nominal_eps":tol,"keys":[[a.track_get_key_time(k,0),a.bezier_track_get_key_value(k,0),[0,0],[a.bezier_track_get_key_out_handle(k,0).x,a.bezier_track_get_key_out_handle(k,0).y]],[a.track_get_key_time(k,1),a.bezier_track_get_key_value(k,1),[a.bezier_track_get_key_in_handle(k,1).x,a.bezier_track_get_key_in_handle(k,1).y],[0,0]]],"trace":trace}
	root.remove_child(host);host.free();return result
func _run()->void:
	var rows:Array=[]
	for span in [.125,1.,10.]:
		for start in [1.25,10.]:
			for fam in ["ordinary","left_stationary"]:rows.append(case_run(start,span,fam))
	var f:=FileAccess.open("res://native-before.json",FileAccess.WRITE);f.store_string(JSON.stringify(rows));f.close();print("native Bezier before tracks=",rows.size()," samples=",rows.size()*15);quit()
