function rng(s){return ()=>((s=Math.imul(s,1664525)+1013904223|0)>>>0)/4294967296}
function norm(v){return Math.hypot(...v)}
function add(a,b){return a.map((x,i)=>x+b[i])}
function sub(a,b){return a.map((x,i)=>x-b[i])}
function mul(a,b){return a.map(x=>x*b)}
function sample(r,f){let n=()=>Math.sqrt(-2*Math.log(Math.max(1e-12,r())))*Math.cos(2*Math.PI*r());let v=(s)=>[s*n(),s*n()], truth=v(3), d=add(truth,v(.09)), back=add(mul(truth,-1),v(.09));let half=mul(truth,.5), u=add(half,v(.075)), w=add(half,v(.075)), depth=.035*Math.abs(n()), visible=true;
if(f===1){let b=v(1.1);d=add(d,b);back=sub(back,b);}
if(f===2){u=add(u,v(.8));}
if(f===3){let b=v(1.2);d=add(d,b);back=sub(back,b);u=add(u,mul(b,.5));w=add(w,mul(b,.5));}
if(f===4){visible=false;depth+=r()<.7?.5:.025;let b=v(1);d=add(d,b);back=sub(back,b);}
if(f===5){d=add(d,v(.9));}
let err=norm(sub(d,truth)), good=visible&&err<=.5;return {f,good,err,fb:norm(add(d,back)),cycle:norm(sub(d,add(u,w))),depth};}
function data(seed,N){let r=rng(seed);return Array.from({length:6*N},(_,i)=>sample(r,i%6))}
function score(rows,threshold,fb=.45,dep=.15){let out=Array.from({length:6},()=>({n:0,good:0,bad:0,accept:0,acceptGood:0,acceptBad:0,errSq:0}));for(let x of rows){let a=out[x.f];a.n++;a.good+=x.good;a.bad+=!x.good;let ok=x.fb<=fb&&x.depth<=dep&&x.cycle<=threshold;if(ok){a.accept++;a.acceptGood+=x.good;a.acceptBad+=!x.good;a.errSq+=x.err*x.err;}}return out}
function total(r){let o={};for(let k of Object.keys(r[0]))o[k]=r.reduce((a,v)=>a+v[k],0);return {...o,coverage:o.accept/o.n,goodRetention:o.acceptGood/o.good,badAcceptance:o.acceptBad/o.bad,rms:Math.sqrt(o.errSq/o.accept)}}
let train=data(771129,1200), held=data(911873,2000);
let candidates=[.35,.45,.55,.65,.75,1,1.5,2,Infinity],base=total(score(train,Infinity));let c=candidates.map(t=>({t,s:total(score(train,t))})).filter(x=>x.s.acceptGood>=.9*base.acceptGood).sort((a,b)=>a.s.acceptBad-b.s.acceptBad||b.s.acceptGood-a.s.acceptGood)[0].t;let b=score(held,Infinity),m=score(held,c);let target=total(score(train,c)).acceptGood;
let grid=[];for(let fb of [.15,.20,.25,.30,.35,.4,.45,.55,.7])for(let dep of [.02,.035,.05,.075,.10,.15,.2,.3]){let s=total(score(train,Infinity,fb,dep));if(s.acceptGood>=target)grid.push({fb,dep,s});}grid.sort((a,b)=>a.s.acceptBad-b.s.acceptBad||b.s.acceptGood-a.s.acceptGood);let standard=grid[0],matched=score(held,Infinity,standard.fb,standard.dep);let report={threshold:c,trainBaseline:base,trainSelected:total(score(train,c)),trainMatched:standard,heldoutBaseline:total(b),heldoutMulti:total(m),heldoutMatched:total(matched),families:b.map((x,i)=>({family:i,baseline:x,multi:m[i],matched:matched[i]}))};console.log(JSON.stringify(report,null,2));
