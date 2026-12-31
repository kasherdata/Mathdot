extends SceneTree
func _initialize():
	var a=MathdotCubicArcLength.new()
	var p=PackedFloat64Array([0,0,0,1,1,0,-1,1,0,0,0,0])
	var bad=p.duplicate();bad[2]=NAN
	var inf=p.duplicate();inf[0]=INF
	var invalid=[a.query(PackedFloat64Array([0,0,0]),true,.1),a.query(bad,true,.1),a.query(inf,true,.1),a.query(p,true,-1.),a.query(p,true,.1,1.01),a.query(p,true,.1,0.,25),a.query(p,true,.1,0.,20,0),a.query(p,false,.1)]
	var errors=0
	for r in invalid:
		if r.ok or r.status!="INVALID_INPUT" or r.has("lower"):errors+=1
	var good=a.query(p,true,1e-5)
	if not good.ok:errors+=1
	print("ARC_ABI ",JSON.stringify({"invalid":invalid.size(),"errors":errors,"good":good},"",true,true))
	quit(0 if errors==0 else 1)
