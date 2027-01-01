extends RefCounted
const SCALES=[1.0,1.25,1.5,2.0]
const TARGET=1000.0/60.0
var level=0
var stable=0
var hold=8
var avg=0.0
var residual=0.2

func reset()->void:
	level=0
	stable=0
	hold=8
	avg=0.0
	residual=.2

func observe(p:float,total:float,enabled:bool)->int:
	if not enabled or not is_finite(p) or not is_finite(total) or p<=0.0 or total<=0.0 or p>total:
		reset()
		return level
	if avg==0.0:avg=total
	residual=lerpf(residual,absf(total-avg),.1)
	avg=lerpf(avg,total,.15)
	var old=level
	if total>TARGET:
		stable=0
		level=maxi(0,level-1)
	elif hold>0:
		hold-=1
	elif avg+2.0*residual+1.4>TARGET:
		stable=0
		level=maxi(0,level-1)
	elif level<SCALES.size()-1:
		var ratio=float(SCALES[level+1])/float(SCALES[level])
		var predicted=avg+1.15*p*(ratio*ratio-1.0)
		if predicted+2.0*residual+2.0<TARGET:
			stable+=1
			if stable>=12:
				stable=0
				level+=1
		else:
			stable=0
	if level!=old:hold=4
	return level
