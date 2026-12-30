const F=Math.fround,H=Math.f16round,cl=(x,a,b)=>Math.max(a,Math.min(b,x));
const min0=x=>Math.min(0,x),expF=x=>F(Math.exp(x)),fog=x=>F(1-expF(x));
let state=0x38ba5;const rnd=()=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return (state>>>8)/2**24;};
function dot(a,b){return F(F(F(a[0]*b[0])+F(a[1]*b[1]))+F(a[2]*b[2]));}
function len(a){return F(Math.sqrt(dot(a,a)));}
function worldY(v,row){return F(F(F(F(row[0]*v[0])+F(row[1]*v[1]))+F(row[2]*v[2]))+row[3]);}
function smooth(a,b,x){let t=cl(F(F(x-a)/F(b-a)),0,1);return F(F(t*t)*F(3-F(2*t)));}
function actual(v,row,density,height,hd,depth,force){
 let d=F(-len(v)*density),y=worldY(v,row),yd=F(y-height),h=F(yd*hd);
 let enabled=force?true:Math.abs(hd)>=F(.0001);
 let dep=F(F(Math.pow(smooth(F(2),F(400),len(v)),F(1.7)))*density);
 let base=depth?dep:fog(min0(d));
 if(enabled)base=Math.max(fog(min0(h)),base);
 let newf=depth?dep:0;
 if(depth){if(enabled)newf=Math.max(fog(min0(h)),newf);}
 else newf=fog(enabled?Math.min(min0(d),min0(h)):min0(d));
 return {d:min0(d),h:min0(h),base,newf,enabled};
}
let results={ordinary:{cases:0,active:0,depth:0,highMismatch:0,halfMismatch:0,colorMismatch:0,nearTie:0,max:0},edge:{cases:0,highMismatch:0,halfMismatch:0},adjacent:{cases:0,mismatch:0,halfMismatch:0},adverse:{cases:0,nonmonotone:0,mismatch:0,max:0}};
for(let i=0;i<200000;i++){
 let v=[F((rnd()*2-1)*1000),F((rnd()*2-1)*300),F(-rnd()*1500)];
 let ang=rnd()*6.28,row=[F(Math.sin(ang)),F(Math.cos(ang)),0,F(rnd()*200-100)];
 let den=F((i%21===0?-1:1)*Math.pow(10,-5+5*rnd())),hd=i%7===0?0:F((i%2===0?1:-1)*Math.pow(10,-5+6*rnd())),height=F(rnd()*50-20),isDepth=i%5===0;
 let o=actual(v,row,den,height,hd,isDepth,false);let s=results.ordinary;s.cases++;if(o.enabled&&!isDepth){s.active++;if(Math.abs(o.d-o.h)<2**-19)s.nearTie++;}if(isDepth)s.depth++;
 if(!Object.is(o.base,o.newf))s.highMismatch++;if(!Object.is(H(o.base),H(o.newf)))s.halfMismatch++;s.max=Math.max(s.max,Math.abs(o.base-o.newf));
 let fc=[F(rnd()*10),F(rnd()*10),F(rnd()*10)];for(let x of fc)if(!Object.is(F(x*o.base),F(x*o.newf)))s.colorMismatch++;
}
const E=[0,-0,F(-1e-30),F(-1e-7),F(-.00001),F(-.01),F(-.5),-1,-16,-17,-18,-50,-80,-100,-1e20,1];
for(let a of E)for(let b of E){let x=Math.max(fog(min0(a)),fog(min0(b))),y=fog(Math.min(min0(a),min0(b)));results.edge.cases++;if(!Object.is(x,y))results.edge.highMismatch++;if(!Object.is(H(x),H(y)))results.edge.halfMismatch++;}
let arr=new Uint32Array(1),flt=new Float32Array(arr.buffer);function ub(x){flt[0]=x;return arr[0];}function from(b){arr[0]=b;return flt[0];}
// deliberately nonmonotone approximate exp model, not a hardware claim
function pert(x){let e=expF(x),b=ub(e);if(e===0||e===1)return e;return from((b+(ub(x)%2?1:-1))>>>0);}
for(let i=0;i<100000;i++){let a=F(-10*rnd()),b=from(ub(a)+1);let monoBase=Math.max(fog(a),fog(b)),monoCand=fog(Math.min(a,b));results.adjacent.cases++;if(!Object.is(monoBase,monoCand))results.adjacent.mismatch++;if(!Object.is(H(monoBase),H(monoCand)))results.adjacent.halfMismatch++;let ea=pert(a),eb=pert(b);let x=Math.max(F(1-ea),F(1-eb)),y=F(1-pert(Math.min(a,b)));let s=results.adverse;s.cases++;if(eb>ea)s.nonmonotone++;if(x!==y)s.mismatch++;s.max=Math.max(s.max,Math.abs(x-y));}
let strata=[];for(let regime of ['open_sea','valley','hill','indoor','mixed']){let s={regime,pixels:16384,heightWins:0,distanceWins:0,tie:0,nearTie:0,guardSafe:0};for(let j=0;j<128;j++)for(let i=0;i<128;i++){let u=(i+.5)/128,v=(j+.5)/128;
 let z=regime==='indoor'?1+40*v:10+900*v;
 let world=regime==='open_sea'?2:regime==='valley'?-50+100*u:regime==='hill'?40+150*u:regime==='indoor'?-2+10*u:100*Math.sin(u*6.28);
 let d=F(-z*.01),h=min0(F((world-20)*.08));if(h<d)s.heightWins++;else if(d<h)s.distanceWins++;else s.tie++;if(Math.abs(d-h)<2**-19)s.nearTie++;else s.guardSafe++;}
 strata.push(s);}
console.log(JSON.stringify({results,strata}));
