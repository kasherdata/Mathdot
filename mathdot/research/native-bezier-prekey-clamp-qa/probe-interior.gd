extends SceneTree
func _initialize()->void:call_deferred("_run")
func case_run(middle:float,span:float,fam:String)->Dictionary:
	var host:=Node3D.new();var target:=Node3D.new();target.name="Target";host.add_child(target);var ap:=AnimationPlayer.new();host.add_child(ap);root.add_child(host)
	var a:=Animation.new();a.length=middle+span;var k:=a.add_track(Animation.TYPE_BEZIER);a.track_set_path(k,NodePath("Target:position:x"));var x1:float=0. if fam=="left_stationary" else span/3.;var x2:float=-span if fam=="left_stationary" else -span/3.
	a.bezier_track_insert_key(k,0.,0.,Vector2.ZERO,Vector2(middle/3.,0.));a.bezier_track_insert_key(k,middle,0.,Vector2(-middle/3.,0.),Vector2(x1,1./3.));a.bezier_track_insert_key(k,middle+span,1.,Vector2(x2,-1./3.),Vector2.ZERO)
	var lib:=AnimationLibrary.new();lib.add_animation(&"Motion",a);ap.add_animation_library(&"",lib);ap.play(&"Motion");ap.advance(0)
	var key:float=a.track_get_key_time(k,1);var tol:float=maxf(1e-5,absf(key)*1e-5);var trace:Array=[]
	for m in [-2.,-1.01,-.99,-.5,-.1,0.,.1,.5,.99,1.01,2.]:
		var time:float=key+tol*float(m);var direct:float=a.bezier_track_interpolate(k,time);ap.seek(time,true);ap.advance(0)
		trace.append({"multiplier":m,"time":time,"direct":direct if is_finite(direct) else null,"playing_value":target.position.x if is_finite(target.position.x) else null,"finite":is_finite(direct) and is_finite(target.position.x)})
	var result={"family":fam,"middle":middle,"span":span,"key_middle":key,"nominal_eps":tol,"keys":a.track_get_key_count(k),"trace":trace};root.remove_child(host);host.free();return result
func domain_run(first:float,span:float,fam:String)->Dictionary:
	var a:=Animation.new();a.length=maxf(.01,first+span);var k:=a.add_track(Animation.TYPE_BEZIER);var x1:float=0. if fam=="left_stationary" else span/3.;var x2:float=-span if fam=="left_stationary" else -span/3.
	a.bezier_track_insert_key(k,first,0.,Vector2.ZERO,Vector2(x1,1./3.));a.bezier_track_insert_key(k,first+span,1.,Vector2(x2,-1./3.),Vector2.ZERO);var tol:float=maxf(1e-5,absf(first)*1e-5);var trace:Array=[]
	for m in [-2.,-1.01,-.99,-.5,-.1,0.,.1,.5,.99,1.01,2.]:
		var time:float=first+tol*float(m);var direct:float=a.bezier_track_interpolate(k,time);trace.append({"multiplier":m,"time":time,"direct":direct if is_finite(direct) else null,"finite":is_finite(direct),"in_clip":time>=0})
	return {"family":fam,"first":first,"span":span,"keys":a.track_get_key_count(k),"trace":trace}
func _run()->void:
	var rows:Array=[];var dom:Array=[]
	for middle in [1.25,10.]:
		for span in [.125,1.]:
			for fam in ["ordinary","left_stationary"]:rows.append(case_run(middle,span,fam))
	for first in [-.05,0.,1.25]:
		for fam in ["ordinary","left_stationary"]:dom.append(domain_run(first,.125,fam))
	var f:=FileAccess.open("res://native-interior.json",FileAccess.WRITE);f.store_string(JSON.stringify({"interior":rows,"domain":dom}));f.close();print("native interior tracks=",rows.size()," direct-only domain controls=",dom.size()," samples=",(rows.size()+dom.size())*11);quit()
