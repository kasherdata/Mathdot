extends SceneTree
const Budget = preload("res://budget.gd")
var checked=0
func expect(v:bool,why:String)->void:
	checked+=1
	if not v:push_error(why);quit(1);assert(v,why)
func _initialize()->void:
	var c=Budget.new()
	for i in range(45):
		c.observe(1.0,7.0,true)
	expect(c.level>=2,"sustained headroom promotes")
	c.reset()
	expect(c.level==0 and c.hold==8,"cut resets")
	for i in range(8):c.observe(1.0,5.0,true)
	expect(c.level==0,"no enhancement during cut hold")
	expect(c.observe(0,5,true)==0,"missing GPU measurement safe baseline")
	for i in range(60):c.observe(1.0,7.0,true)
	var old=c.level
	expect(c.observe(5.0,20.0,true)<old,"immediate demotion")
	expect(c.observe(1.0,7.0,false)==0,"disabled mode baseline")
	expect(c.observe(NAN,7.0,true)==0,"nonfinite timing safe baseline")
	print("FOCUS_BUDGET_TESTS=",checked," PASS")
	quit(0)
