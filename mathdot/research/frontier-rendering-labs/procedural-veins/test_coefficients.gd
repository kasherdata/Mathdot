extends SceneTree
const Math = preload("res://sidebands.gd")
func _initialize()->void:
	var terms=Math.build()
	var rng=RandomNumberGenerator.new();rng.seed=4811
	var errors=0.0;var max_ref=0.0;var count=0
	for width in [0.02,0.07,0.15,0.35]:
		var u=Vector2(width,0);var v=Vector2(0,width*.8)
		var full=Math.filtered(terms,u,v,terms.size())
		var fixed=Math.filtered(terms,u,v)
		for i in range(30):
			var p=Vector2(rng.randf()*4,rng.randf()*4)
			var q=Math.evaluate(full,p);var direct=Math.midpoint(p,u,v,96);var x=Math.evaluate(fixed,p)
			max_ref=max(max_ref,abs(q-direct));errors+=(x-q)**2;count+=1
	var result={"cases":count,"independent_grid_max_difference":max_ref,"fixed64_rmse":sqrt(errors/count),"term_count":terms.size()}
	print("COEFFICIENTS_TEST=",JSON.stringify(result))
	quit(0 if max_ref<0.002 and sqrt(errors/count)<0.03 else 1)
