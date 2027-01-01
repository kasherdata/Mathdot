extends Node3D
# Deliberately selected stock-engine oracle, not an automatic gameplay fallback.
const K:=5
const DT:=1.0/30
const RING:=32
const MOB:=[1.35,.72,1.90,1.25,1.00]
const DRY:=[.000024,.000001,.000036,.000021,.000018]
const PIGMENT:=[Vector3(.35,.035,.10),Vector3(.52,.32,.06),Vector3(.24,.53,.63),Vector3(.17,.65,.35),Vector3(.48,.06,.12)]
var automatic:=false
var evaporation_scale:=1.0
var centers:PackedVector3Array
var areas:PackedFloat32Array
var boundary:PackedFloat32Array
var cv:PackedInt32Array
var endpoints:PackedInt32Array
var widths:PackedFloat32Array
var lengths:PackedFloat32Array
var kinds:PackedInt32Array
var vertex_count:int
var n:int
var degree:=PackedInt32Array()
var perimeter:=PackedFloat64Array()
var vol:=PackedFloat64Array()
var delta:=PackedFloat64Array()
var outgoing:=PackedFloat64Array()
var exposed:=PackedFloat64Array()
var raw:=PackedFloat64Array()
var flight:Array[PackedFloat64Array]=[]
var delay:=PackedInt32Array()
var soles:=PackedFloat64Array()
var poured:=PackedFloat64Array()
var dry:=PackedFloat64Array()
var ticks:=0
var active_kinds:Array[int]=[]
signal snapshot_changed
signal oil_effect_requested(cell:int,represented_litres:float)
func configure(c:PackedVector3Array,a:PackedFloat32Array,b:PackedFloat32Array,v:PackedInt32Array,nv:int,ep:PackedInt32Array,w:PackedFloat32Array,l:PackedFloat32Array,kind:PackedInt32Array)->bool:
	if c.is_empty() or c.size()>8192 or a.size()!=c.size() or b.size()!=c.size() or v.size()!=c.size()*3 or nv<=0 or ep.size()!=w.size()*2 or l.size()!=w.size() or w.size()!=kind.size():return false
	centers=c;areas=a;boundary=b;cv=v;vertex_count=nv;endpoints=ep;widths=w;lengths=l;kinds=kind;n=c.size()
	degree=PackedInt32Array();degree.resize(n)
	perimeter=PackedFloat64Array();perimeter.resize(n)
	for i in n:perimeter[i]=b[i]
	vol=PackedFloat64Array();vol.resize(n*K)
	delta=vol.duplicate();outgoing=vol.duplicate();exposed=vol.duplicate()
	raw=PackedFloat64Array();raw.resize(w.size()*K)
	flight.clear();delay=PackedInt32Array();delay.resize(w.size())
	for e in w.size():
		var i:=ep[e*2];var j:=ep[e*2+1]
		if i<0 or j<0 or i>=n or j>=n or i==j:return false
		degree[i]+=1;degree[j]+=1;perimeter[i]+=w[e];perimeter[j]+=w[e]
		var f:=PackedFloat64Array()
		if kind[e]==2:
			var drop:=c[i].y-c[j].y
			if drop<.01:return false
			delay[e]=clampi(ceili(sqrt(2*drop/9.81)/DT),1,RING-1);f.resize(RING*K)
		flight.append(f)
	soles=PackedFloat64Array();soles.resize(100*K)
	poured=PackedFloat64Array();poured.resize(K);dry=poured.duplicate()
	active_kinds.clear();ticks=0
	snapshot_changed.emit();return true
func pour(cell:int,kind:int,litres:float)->bool:
	if cell<0 or cell>=n or kind<0 or kind>=K or not is_finite(litres) or litres<=0 or litres>1000:return false
	var m:=litres*.001
	vol[cell*K+kind]+=m;poured[kind]+=m
	if not kind in active_kinds:active_kinds.append(kind)
	return true
func foot_contact(id:int,cell:int,pickup:=.25,deposit:=.5)->bool:
	if id<0 or id>=100 or cell<0 or cell>=n or pickup<0 or pickup>1 or deposit<0 or deposit>1:return false
	for k in active_kinds:
		var s:=id*K+k;var i:=cell*K+k
		var put:=soles[s]*deposit;soles[s]-=put;vol[i]+=put
		var take:=minf(vol[i]*pickup,minf(.000025,maxf(0,.00005-soles[s])))
		vol[i]-=take;soles[s]+=take
	return true
func request_oil_effect(cell:int)->bool:
	if cell<0 or cell>=n or vol[cell*K+1]<=1e-9:return false
	oil_effect_requested.emit(cell,vol[cell*K+1]*1000.);return true
func _step():
	var slot:=ticks%RING
	delta.fill(0.);outgoing.fill(0.);raw.fill(0.)
	for e in widths.size():
		if kinds[e]==2:
			for k in active_kinds:
				var i:=endpoints[e*2+1]*K+k
				var q:=slot*K+k
				vol[i]+=flight[e][q];flight[e][q]=0.
	for i in n:
		for k in active_kinds:exposed[i*K+k]=boundary[i]
	for e in widths.size():
		var i:=endpoints[e*2];var j:=endpoints[e*2+1]
		for k in active_kinds:
			var ik:=i*K+k;var jk:=j*K+k
			var da:=vol[ik]/areas[i];var db:=vol[jk]/areas[j]
			if db<1e-5:exposed[ik]+=widths[e]
			if da<1e-5:exposed[jk]+=widths[e]
			var dh:float=centers[i].y-centers[j].y+da-db
			if (kinds[e]==2 and dh<=0) or absf(dh)<1e-12:continue
			var src:=i if dh>0 else j;var dst:=j if dh>0 else i
			var donor:=vol[src*K+k]/areas[src]
			if donor<=0:continue
			var head:=absf(dh)
			var rate:float=MOB[k]*(2.4 if kinds[e]==1 else 1.)*widths[e]*donor*sqrt(2*9.81*head)/maxf(.25,lengths[e]/.18)
			var eq:=head/(1./areas[src]+1./areas[dst])
			var q:=minf(rate*DT,minf(eq/maxi(degree[src],1),vol[src*K+k]*.65))
			raw[e*K+k]=q if dh>0 else -q;outgoing[src*K+k]+=q
	for e in widths.size():
		var i:=endpoints[e*2];var j:=endpoints[e*2+1]
		for k in active_kinds:
			var q:=raw[e*K+k]
			if q==0:continue
			var src:=i if q>0 else j;var dst:=j if q>0 else i
			var amount:=absf(q)*minf(1.,vol[src*K+k]/outgoing[src*K+k])
			delta[src*K+k]-=amount
			if kinds[e]==2:flight[e][((slot+delay[e])%RING)*K+k]+=amount
			else:delta[dst*K+k]+=amount
	for i in n:
		for k in active_kinds:
			var key:=i*K+k
			var x:=maxf(0.,vol[key]+delta[key])
			var edge:=clampf(exposed[key]/maxf(perimeter[i],1e-9),0.,1.)
			var loss:=minf(x,evaporation_scale*DRY[k]*areas[i]*DT*edge)
			vol[key]=x-loss;dry[k]+=loss
	ticks+=1
func advance(steps:int)->int:
	for i in steps:_step()
	snapshot_changed.emit();return steps
func get_ticks()->int:return ticks
func get_volumes()->PackedFloat64Array:return vol
func get_ledger()->PackedFloat64Array:
	var out:=PackedFloat64Array()
	for k in K:
		var surface:=0.;var feet:=0.;var air:=0.
		for i in n:surface+=vol[i*K+k]
		for i in 100:feet+=soles[i*K+k]
		for f in flight:
			if f.is_empty():continue
			for j in RING:air+=f[j*K+k]
		out.append_array([poured[k],surface,air,feet,dry[k]])
	return out
func get_vertex_rgba8()->PackedByteArray:
	var s:=PackedFloat64Array();s.resize(vertex_count*(K+1))
	for i in n:
		for j in 3:
			var id:=cv[i*3+j];s[id*(K+1)]+=areas[i]
			for k in active_kinds:s[id*(K+1)+1+k]+=vol[i*K+k]
	var out:=PackedByteArray();out.resize(ceili(vertex_count/256.0)*256*4)
	for i in vertex_count:
		var total:=0.;var color:=Vector3.ZERO
		for k in active_kinds:
			var q:=s[i*(K+1)+1+k];total+=q;color+=PIGMENT[k]*q
		if total<=0:continue
		color/=total
		for j in 3:out[i*4+j]=clampi(roundi(color[j]*255),0,255)
		out[i*4+3]=clampi(roundi(sqrt(clampf((total/s[i*(K+1)])/.008,0,1))*255),0,255)
	return out
func get_drips()->PackedFloat32Array:
	var records:Array=[]
	for e in widths.size():
		if kinds[e]!=2:continue
		for j in RING:
			var total:=0.;var rgb:=Vector3.ZERO
			for k in active_kinds:
				var q:=flight[e][j*K+k];total+=q;rgb+=PIGMENT[k]*q
			if total<1e-9:continue
			rgb/=total
			var rem:=posmod(j-ticks%RING,RING)
			var t:=clampf(1.-float(rem)/delay[e],0,1)
			var a:=centers[endpoints[e*2]];var b:=centers[endpoints[e*2+1]]
			var p:=a.lerp(b,t);p.y=lerpf(a.y,b.y,t*t)
			records.append({"amount":total,"data":[p.x,p.y,p.z,clampf(pow(total*.24,1./3),.008,.065),rgb.x,rgb.y,rgb.z]})
	records.sort_custom(func(a,b):return a.amount>b.amount)
	var out:=PackedFloat32Array()
	for i in mini(512,records.size()):out.append_array(records[i].data)
	return out
