extends SceneTree
func _initialize()->void:call_deferred("_run")
func va(v:Vector2)->Array:return [v.x,v.y]
func _run()->void:
	var rows:Array=[]
	var families:Dictionary={"ordinary":[.3333333333333,.6666666666667],"ease":[.15,.8],"left_stationary":[0.,0.],"right_stationary":[1.,1.],"flat_interior":[1.,0.],"nearly_flat_interior":[.99999,.00001],"crossed_monotone":[.90,.10],"nonmonotone":[1.2,-.2]}
	var values:Dictionary={"linear_y":[0.,1./3.,2./3.,1.],"ease_y":[0.,0.,1.,1.],"nonmonotone_y":[.2,1.8,-.8,.6]}
	var times:Array=[0.,1e-12,1e-10,1e-8,1e-7,1e-6,1e-5,.0001,.001,.01,.1,.25,.49,.499,.49999,.499999,.4999999,.5,.5000001,.500001,.50001,.501,.51,.75,.9,.99,.999,.9999,.99999,.999999,.9999999,1.]
	for fam in families:
		var x:Array=families[fam]
		for shape in values:
			var y:Array=values[shape]
			for span in [.1,1.,10.]:
				for start in [0.,1.25]:
					var a:=Animation.new();a.length=start+span;var k:=a.add_track(Animation.TYPE_BEZIER)
					a.bezier_track_insert_key(k,start,y[0],Vector2.ZERO,Vector2(span*x[0],y[1]-y[0]));a.bezier_track_insert_key(k,start+span,y[3],Vector2(span*(x[1]-1.),y[2]-y[3]),Vector2.ZERO)
					if a.track_get_key_count(k)!=2:print("bad key count");quit(1);return
					var keys:Array=[]
					for i in range(2):keys.append([a.track_get_key_time(k,i),a.bezier_track_get_key_value(k,i),va(a.bezier_track_get_key_in_handle(k,i)),va(a.bezier_track_get_key_out_handle(k,i))])
					var result:Array=[]
					for t in times:
						var time:float=start+span*float(t);var z:float=a.bezier_track_interpolate(k,time);result.append({"u_time":t,"time":time,"finite":is_finite(z),"value":z if is_finite(z) else null,"nonfinite":str(z) if not is_finite(z) else ""})
					rows.append({"family":fam,"shape":shape,"span":span,"start":start,"keys":keys,"samples":result})
	var f:=FileAccess.open("res://native.json",FileAccess.WRITE);f.store_string(JSON.stringify(rows));f.close();print("native bezier clips=",rows.size()," samples=",rows.size()*times.size());quit()
