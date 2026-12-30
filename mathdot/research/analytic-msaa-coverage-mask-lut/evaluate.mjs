import fs from 'node:fs';
const tables=JSON.parse(fs.readFileSync(new URL('./tables.json',import.meta.url),'utf8'));
const result={};
function receipt(key,fn,...args){fn({log:x=>result[key]=JSON.parse(x)},...args);}
receipt('temporal',(console)=>{// Exact ideal straight-edge coverage envelope from classified 2D samples.
const sq=Math.sqrt(2),clamp=(x,a,b)=>Math.max(a,Math.min(b,x)),mix=(a,b,t)=>a+(b-a)*t;
function F(m,b){let r=Math.abs(m),s=b+.5+.5*r;if(r<1e-12)return clamp(b+.5,0,1);if(s<=0)return 0;if(s>=1+r)return 1;if(s<r)return s*s/(2*r);if(s<=1)return s-r/2;return 1-(1+r-s)**2/(2*r);}
function clip(P,A,B,C){let out=[];if(!P.length)return out;let prev=P.at(-1),q0=A*prev[0]+B*prev[1]-C;for(let cur of P){let q1=A*cur[0]+B*cur[1]-C;if((q0<=1e-13)!=(q1<=1e-13)){let t=clamp(q0/(q0-q1),0,1);out.push([mix(prev[0],cur[0],t),mix(prev[1],cur[1],t)]);}if(q1<=1e-13)out.push(cur);prev=cur;q0=q1;}return out;}
function area(P){let s=0;for(let i=0;i<P.length;i++){let a=P[i],b=P[(i+1)%P.length];s+=a[0]*b[1]-a[1]*b[0];}return Math.abs(s)/2;}
function refArea(m,b){return area(clip([[-.5,-.5],[.5,-.5],[.5,.5],[-.5,.5]],1,m,b));}
function extrema(P){let lo=1,hi=0,evaluations=0;const test=(m,b)=>{let x=F(m,b);lo=Math.min(lo,x);hi=Math.max(hi,x);evaluations++;};
 for(let i=0;i<P.length;i++){let [m0,b0]=P[i],[m1,b1]=P[(i+1)%P.length],dm=m1-m0,db=b1-b0,T=[0,1];if(Math.abs(dm)>1e-15){T.push(-m0/dm);let slope=db/dm,intercept=b0-slope*m0;for(let s of [-1,1])for(let cap of [-1,1]){let c=.5+cap*intercept,d=.5+cap*slope*s;if(Math.abs(d)>1e-15){let m=s*Math.abs(c/d),t=(m-m0)/dm;T.push(t)}}}for(let h of [-.5,.5])for(let s of [-.5,.5])if(Math.abs(db-s*dm)>1e-15)T.push((h+s*m0-b0)/(db-s*dm));for(let t of T)if(t>=0&&t<=1)test(mix(m0,m1,t),mix(b0,b1,t));}
 return {lo,hi,evaluations};
}
function solve(samples,eps=0){let lo=1,hi=0,charts=0,work=0,numVertices=0;for(let axis of [0,1])for(let sign of [-1,1]){let P=[[-1,-1],[1,-1],[1,1],[-1,1]];for(let s of samples){let x=sign*s[axis],y=s[1-axis],v=s[2]?1:-1;work+=P.length;P=clip(P,v*y,-v,-v*x+sq*eps);if(!P.length)break;}if(P.length){charts++;numVertices+=P.length;let r=extrema(P);lo=Math.min(lo,r.lo);hi=Math.max(hi,r.hi);work+=r.evaluations;}}
 return charts?{lo,hi,center:(lo+hi)/2,width:hi-lo,charts,work,numVertices}:null;
}
function radical(n,b){let q=0,w=1/b;while(n){q+=(n%b)*w;n=Math.floor(n/b);w/=b;}return q}
const jitter=Array.from({length:16},(_,i)=>[radical(i+1,2)-.5,radical(i+1,3)-.5]);
let seed=42;function rand(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;}
const MS8=[[.0625,-.1875],[-.0625,.1875],[.3125,.0625],[-.1875,-.3125],[-.3125,.3125],[-.4375,-.0625],[.1875,.4375],[.4375,-.4375]];
const MS16=[[1,1],[-1,-3],[-3,2],[4,-1],[-5,-2],[2,5],[5,3],[3,-5],[-2,6],[0,-7],[-4,-6],[-6,4],[-8,0],[7,-4],[6,7],[-7,-8]].map(p=>p.map(x=>x/16));
let oracleCDF=0;for(let i=0;i<2000;i++){let m=2*rand()-1,b=2*rand()-1;oracleCDF=Math.max(oracleCDF,Math.abs(F(m,b)-refArea(m,b)));}
let stats={};for(let k of ['MS8','MS16','current','two','four','eight','oracleFour','hybridFour','hybridEight','holdFour','holdEight'])stats[k]={sum:0,max:0,n:0,motionSum:0,motionN:0,accepted:0,work:0,meanWidth:0,violations:0};
function accumulate(k,out,truth,prev,work=0,width=0,accepted=false,violate=false){let r=stats[k],e=out-truth;r.max=Math.max(r.max,Math.abs(e));r.sum+=e*e;r.n++;r.work+=work;r.meanWidth+=width;r.accepted+=+accepted;r.violations+=+violate;if(prev){let de=e-prev.err;r.motionSum+=de*de;r.motionN++;}return {err:e};}
function pointCoverage(points,n,b){return points.reduce((s,p)=>s+(n[0]*p[0]+n[1]*p[1]<=b?1:0),0)/points.length}
function orientedF(n,b){let a=Math.abs(n[0])>=Math.abs(n[1])?0:1;return F(n[1-a]/Math.abs(n[a]),b/Math.abs(n[a]));}
function oracleBracket(S,n){let lo=-2,hi=2;for(let p of S){let x=n[0]*p[0]+n[1]*p[1];if(p[2])lo=Math.max(lo,x);else hi=Math.min(hi,x);}return (orientedF(n,lo)+orientedF(n,hi))/2;}
let all=[],missing=0;
for(let trial=0;trial<320;trial++){let angle=rand()*2*Math.PI,n=[Math.cos(angle),Math.sin(angle)],speed=(rand()-.5)*.8,dir=[n[0]*speed,n[1]*speed],start=(rand()-.5)*.7,prev={};
 for(let frame=0;frame<24;frame++){let b=start+speed*frame;if(Math.abs(b)>.5*(Math.abs(n[0])+Math.abs(n[1]))){prev={};continue;}let truth=orientedF(n,b),S=[];
  for(let phase=0;phase<8;phase++){if(phase>frame)break;let jj=jitter[(frame-phase)%16];for(let y=-1;y<=1;y++)for(let x=-1;x<=1;x++){let px=x+jj[0]+phase*dir[0],py=y+jj[1]+phase*dir[1],label=n[0]*px+n[1]*py<=b;S.push([px,py,label]);}}
  let m8=pointCoverage(MS8,n,b),m16=pointCoverage(MS16,n,b);prev.MS8=accumulate('MS8',m8,truth,prev.MS8);prev.MS16=accumulate('MS16',m16,truth,prev.MS16);
  for(let [k,count]of [['current',9],['two',18],['four',36],['eight',72]]){let sub=S.slice(0,count),r=solve(sub);if(!r){missing++;continue;}let violation=(truth<r.lo-1e-10||truth>r.hi+1e-10),accept=r.width<=.15;prev[k]=accumulate(k,r.center,truth,prev[k],r.work,r.width,accept,violation);if(k==='four'){let o=oracleBracket(sub,n);prev.oracleFour=accumulate('oracleFour',o,truth,prev.oracleFour);prev.hybridFour=accumulate('hybridFour',accept?r.center:m8,truth,prev.hybridFour,r.work,r.width,accept,violation);if(accept)prev.holdFour=accumulate('holdFour',r.center,truth,prev.holdFour,r.work,r.width,accept,violation);else prev.holdFour=null;}
 if(k==='eight'){prev.hybridEight=accumulate('hybridEight',accept?r.center:m8,truth,prev.hybridEight,r.work,r.width,accept,violation);if(accept)prev.holdEight=accumulate('holdEight',r.center,truth,prev.holdEight,r.work,r.width,accept,violation);else prev.holdEight=null;}}
 }
}
for(let r of Object.values(stats)){r.rms=Math.sqrt(r.sum/r.n);r.motionRMS=Math.sqrt(r.motionSum/Math.max(1,r.motionN));r.meanWork=r.work/r.n;r.width=r.meanWidth/r.n;delete r.sum;delete r.motionSum;delete r.work;delete r.meanWidth;}
console.log(JSON.stringify({oracleCDF,missing,stats},null,2));});
receipt('all_colors_certified',(console,DATA)=>{// Exact ideal straight-edge coverage envelope from classified 2D samples.
const sq=Math.sqrt(2),clamp=(x,a,b)=>Math.max(a,Math.min(b,x)),mix=(a,b,t)=>a+(b-a)*t;
function F(m,b){let r=Math.abs(m),s=b+.5+.5*r;if(r<1e-12)return clamp(b+.5,0,1);if(s<=0)return 0;if(s>=1+r)return 1;if(s<r)return s*s/(2*r);if(s<=1)return s-r/2;return 1-(1+r-s)**2/(2*r);}
function clip(P,A,B,C){let out=[];if(!P.length)return out;let prev=P.at(-1),q0=A*prev[0]+B*prev[1]-C;for(let cur of P){let q1=A*cur[0]+B*cur[1]-C;if((q0<=1e-13)!=(q1<=1e-13)){let t=clamp(q0/(q0-q1),0,1);out.push([mix(prev[0],cur[0],t),mix(prev[1],cur[1],t)]);}if(q1<=1e-13)out.push(cur);prev=cur;q0=q1;}return out;}
function area(P){let s=0;for(let i=0;i<P.length;i++){let a=P[i],b=P[(i+1)%P.length];s+=a[0]*b[1]-a[1]*b[0];}return Math.abs(s)/2;}
function refArea(m,b){return area(clip([[-.5,-.5],[.5,-.5],[.5,.5],[-.5,.5]],1,m,b));}
function extrema(P){let lo=1,hi=0,evaluations=0;const test=(m,b)=>{let x=F(m,b);lo=Math.min(lo,x);hi=Math.max(hi,x);evaluations++;};
 for(let i=0;i<P.length;i++){let [m0,b0]=P[i],[m1,b1]=P[(i+1)%P.length],dm=m1-m0,db=b1-b0,T=[0,1];if(Math.abs(dm)>1e-15){T.push(-m0/dm);let slope=db/dm,intercept=b0-slope*m0;for(let s of [-1,1])for(let cap of [-1,1]){let c=.5+cap*intercept,d=.5+cap*slope*s;if(Math.abs(d)>1e-15){let m=s*Math.abs(c/d),t=(m-m0)/dm;T.push(t)}}}for(let h of [-.5,.5])for(let s of [-.5,.5])if(Math.abs(db-s*dm)>1e-15)T.push((h+s*m0-b0)/(db-s*dm));for(let t of T)if(t>=0&&t<=1)test(mix(m0,m1,t),mix(b0,b1,t));}
 return {lo,hi,evaluations};
}
function solve(samples,eps=0){let lo=1,hi=0,charts=0,work=0,numVertices=0;for(let axis of [0,1])for(let sign of [-1,1]){let P=[[-1,-1],[1,-1],[1,1],[-1,1]];for(let s of samples){let x=sign*s[axis],y=s[1-axis],v=s[2]?1:-1;work+=P.length;P=clip(P,v*y,-v,-v*x+sq*eps);if(!P.length)break;}if(P.length){charts++;numVertices+=P.length;let r=extrema(P);lo=Math.min(lo,r.lo);hi=Math.max(hi,r.hi);work+=r.evaluations;}}
 return charts?{lo,hi,center:(lo+hi)/2,width:hi-lo,charts,work,numVertices}:null;
}
function radical(n,b){let q=0,w=1/b;while(n){q+=(n%b)*w;n=Math.floor(n/b);w/=b;}return q}
const jitter=Array.from({length:16},(_,i)=>[radical(i+1,2)-.5,radical(i+1,3)-.5]);
let seed=42;function rand(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;}
const MS8=[[.0625,-.1875],[-.0625,.1875],[.3125,.0625],[-.1875,-.3125],[-.3125,.3125],[-.4375,-.0625],[.1875,.4375],[.4375,-.4375]];
const MS16=[[1,1],[-1,-3],[-3,2],[4,-1],[-5,-2],[2,5],[5,3],[3,-5],[-2,6],[0,-7],[-4,-6],[-6,4],[-8,0],[7,-4],[6,7],[-7,-8]].map(p=>p.map(x=>x/16));
let oracleCDF=0;for(let i=0;i<2000;i++){let m=2*rand()-1,b=2*rand()-1;oracleCDF=Math.max(oracleCDF,Math.abs(F(m,b)-refArea(m,b)));}
let stats={};for(let k of ['MS8','MS16','current','two','four','eight','oracleFour','hybridFour','hybridEight','holdFour','holdEight'])stats[k]={sum:0,max:0,n:0,motionSum:0,motionN:0,accepted:0,work:0,meanWidth:0,violations:0};
function accumulate(k,out,truth,prev,work=0,width=0,accepted=false,violate=false){let r=stats[k],e=out-truth;r.max=Math.max(r.max,Math.abs(e));r.sum+=e*e;r.n++;r.work+=work;r.meanWidth+=width;r.accepted+=+accepted;r.violations+=+violate;if(prev){let de=e-prev.err;r.motionSum+=de*de;r.motionN++;}return {err:e};}
function pointCoverage(points,n,b){return points.reduce((s,p)=>s+(n[0]*p[0]+n[1]*p[1]<=b?1:0),0)/points.length}
function orientedF(n,b){let a=Math.abs(n[0])>=Math.abs(n[1])?0:1;return F(n[1-a]/Math.abs(n[a]),b/Math.abs(n[a]));}
function oracleBracket(S,n){let lo=-2,hi=2;for(let p of S){let x=n[0]*p[0]+n[1]*p[1];if(p[2])lo=Math.max(lo,x);else hi=Math.min(hi,x);}return (orientedF(n,lo)+orientedF(n,hi))/2;}
function makeMap(table){return new Map(table.map(([k,l,h])=>[k,[l/65535,h/65535]]))}
function neighborhood(points){let S=[];for(let y=-1;y<=1;y++)for(let x=-1;x<=1;x++)for(let p of points)S.push([x+p[0],y+p[1]]);return S}
function lookup(S,table,fn){let M=0n;for(let i=0;i<S.length;i++)if(fn(S[i]))M|=1n<<BigInt(i);let full=(1n<<BigInt(S.length))-1n,inverse=!!(M&1n);if(inverse)M^=full;let r=table.get(M.toString(16));if(!r)return null;return inverse?[1-r[1],1-r[0]]:r;}
const points4=[[-.125,-.375],[.375,-.125],[-.375,.125],[.125,.375]];
function test(name,points){let table=makeMap(DATA[name].table),S=neighborhood(points),R={n:0,accepted:0,miss:0,violations:0,base:0,ideal16:0,hybrid:0,baseSub:0,newSub:0,max:0,motionBase:0,motionHybrid:0,motionN:0};
for(let trial=0;trial<1400;trial++){let theta=rand()*Math.PI*2,n=[Math.cos(theta),Math.sin(theta)],speed=(rand()-.5)*.4,start=(rand()-.5)*.8,prior=null;for(let t=0;t<16;t++){let b=start+speed*t;if(Math.abs(b)>.5*(Math.abs(n[0])+Math.abs(n[1]))){prior=null;continue;}let fn=p=>n[0]*p[0]+n[1]*p[1]<=b,trueC=orientedF(n,b),r=lookup(S,table,fn),base=pointCoverage(points,n,b),ms16=pointCoverage(MS16,n,b);R.n++;R.base+=(base-trueC)**2;R.ideal16+=(ms16-trueC)**2;if(!r)R.miss++;let accept=r&&r[1]-r[0]<=.15,newC=accept?(r[0]+r[1])/2:base;if(r&&(trueC<r[0]-1e-11||trueC>r[1]+1e-11))R.violations++;if(accept){R.accepted++;R.baseSub+=(base-trueC)**2;R.newSub+=(newC-trueC)**2;R.max=Math.max(R.max,Math.abs(newC-trueC));}R.hybrid+=(newC-trueC)**2;if(prior){R.motionBase+=(base-trueC-prior.a)**2;R.motionHybrid+=(newC-trueC-prior.b)**2;R.motionN++;}prior={a:base-trueC,b:newC-trueC};}}
for(let k of ['base','ideal16','hybrid'])R[k]=Math.sqrt(R[k]/R.n);for(let k of ['baseSub','newSub'])R[k]=Math.sqrt(R[k]/R.accepted);for(let k of ['motionBase','motionHybrid'])R[k]=Math.sqrt(R[k]/R.motionN);
let negative={};for(let kind of ['circle','corner','stripe','occluder']){let hit=0,accepted=0,falseBound=0,worst=0;for(let i=0;i<180;i++){let theta=rand()*Math.PI*2,n=[Math.cos(theta),Math.sin(theta)],b=(rand()-.5)*.9,rad=.25+rand()*2,other=.1+rand()*.4;
let fn=p=>{let a=n[0]*p[0]+n[1]*p[1],c=-n[1]*p[0]+n[0]*p[1];if(kind==='circle')return (a-b+rad)**2+c*c<=rad*rad;if(kind==='corner')return a<=b&&c<=other;if(kind==='stripe')return Math.abs(a-b)<=other/2;return a<=b||((a-.3)**2+(c-.2)**2<.035)};
let r=lookup(S,table,fn);if(!r)continue;hit++;if(r[1]-r[0]>.15)continue;accepted++;let target=0,N=160;for(let y=0;y<N;y++)for(let x=0;x<N;x++)target+=+fn([(x+.5)/N-.5,(y+.5)/N-.5]);target/=N*N;if(target<r[0]-.005||target>r[1]+.005)falseBound++;worst=Math.max(worst,Math.max(r[0]-target,target-r[1],0));}negative[kind]={n:180,hit,accepted,falseBound,worst};}
return {positive:R,negative};}
console.log(JSON.stringify({MS4:test('MS4',points4),MS8:test('MS8',MS8)},null,2));},tables.strict);
receipt('central_two_colors',(console,DATA)=>{// Exact ideal straight-edge coverage envelope from classified 2D samples.
const sq=Math.sqrt(2),clamp=(x,a,b)=>Math.max(a,Math.min(b,x)),mix=(a,b,t)=>a+(b-a)*t;
function F(m,b){let r=Math.abs(m),s=b+.5+.5*r;if(r<1e-12)return clamp(b+.5,0,1);if(s<=0)return 0;if(s>=1+r)return 1;if(s<r)return s*s/(2*r);if(s<=1)return s-r/2;return 1-(1+r-s)**2/(2*r);}
function clip(P,A,B,C){let out=[];if(!P.length)return out;let prev=P.at(-1),q0=A*prev[0]+B*prev[1]-C;for(let cur of P){let q1=A*cur[0]+B*cur[1]-C;if((q0<=1e-13)!=(q1<=1e-13)){let t=clamp(q0/(q0-q1),0,1);out.push([mix(prev[0],cur[0],t),mix(prev[1],cur[1],t)]);}if(q1<=1e-13)out.push(cur);prev=cur;q0=q1;}return out;}
function area(P){let s=0;for(let i=0;i<P.length;i++){let a=P[i],b=P[(i+1)%P.length];s+=a[0]*b[1]-a[1]*b[0];}return Math.abs(s)/2;}
function refArea(m,b){return area(clip([[-.5,-.5],[.5,-.5],[.5,.5],[-.5,.5]],1,m,b));}
function extrema(P){let lo=1,hi=0,evaluations=0;const test=(m,b)=>{let x=F(m,b);lo=Math.min(lo,x);hi=Math.max(hi,x);evaluations++;};
 for(let i=0;i<P.length;i++){let [m0,b0]=P[i],[m1,b1]=P[(i+1)%P.length],dm=m1-m0,db=b1-b0,T=[0,1];if(Math.abs(dm)>1e-15){T.push(-m0/dm);let slope=db/dm,intercept=b0-slope*m0;for(let s of [-1,1])for(let cap of [-1,1]){let c=.5+cap*intercept,d=.5+cap*slope*s;if(Math.abs(d)>1e-15){let m=s*Math.abs(c/d),t=(m-m0)/dm;T.push(t)}}}for(let h of [-.5,.5])for(let s of [-.5,.5])if(Math.abs(db-s*dm)>1e-15)T.push((h+s*m0-b0)/(db-s*dm));for(let t of T)if(t>=0&&t<=1)test(mix(m0,m1,t),mix(b0,b1,t));}
 return {lo,hi,evaluations};
}
function solve(samples,eps=0){let lo=1,hi=0,charts=0,work=0,numVertices=0;for(let axis of [0,1])for(let sign of [-1,1]){let P=[[-1,-1],[1,-1],[1,1],[-1,1]];for(let s of samples){let x=sign*s[axis],y=s[1-axis],v=s[2]?1:-1;work+=P.length;P=clip(P,v*y,-v,-v*x+sq*eps);if(!P.length)break;}if(P.length){charts++;numVertices+=P.length;let r=extrema(P);lo=Math.min(lo,r.lo);hi=Math.max(hi,r.hi);work+=r.evaluations;}}
 return charts?{lo,hi,center:(lo+hi)/2,width:hi-lo,charts,work,numVertices}:null;
}
function radical(n,b){let q=0,w=1/b;while(n){q+=(n%b)*w;n=Math.floor(n/b);w/=b;}return q}
const jitter=Array.from({length:16},(_,i)=>[radical(i+1,2)-.5,radical(i+1,3)-.5]);
let seed=42;function rand(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;}
const MS8=[[.0625,-.1875],[-.0625,.1875],[.3125,.0625],[-.1875,-.3125],[-.3125,.3125],[-.4375,-.0625],[.1875,.4375],[.4375,-.4375]];
const MS16=[[1,1],[-1,-3],[-3,2],[4,-1],[-5,-2],[2,5],[5,3],[3,-5],[-2,6],[0,-7],[-4,-6],[-6,4],[-8,0],[7,-4],[6,7],[-7,-8]].map(p=>p.map(x=>x/16));
let oracleCDF=0;for(let i=0;i<2000;i++){let m=2*rand()-1,b=2*rand()-1;oracleCDF=Math.max(oracleCDF,Math.abs(F(m,b)-refArea(m,b)));}
let stats={};for(let k of ['MS8','MS16','current','two','four','eight','oracleFour','hybridFour','hybridEight','holdFour','holdEight'])stats[k]={sum:0,max:0,n:0,motionSum:0,motionN:0,accepted:0,work:0,meanWidth:0,violations:0};
function accumulate(k,out,truth,prev,work=0,width=0,accepted=false,violate=false){let r=stats[k],e=out-truth;r.max=Math.max(r.max,Math.abs(e));r.sum+=e*e;r.n++;r.work+=work;r.meanWidth+=width;r.accepted+=+accepted;r.violations+=+violate;if(prev){let de=e-prev.err;r.motionSum+=de*de;r.motionN++;}return {err:e};}
function pointCoverage(points,n,b){return points.reduce((s,p)=>s+(n[0]*p[0]+n[1]*p[1]<=b?1:0),0)/points.length}
function orientedF(n,b){let a=Math.abs(n[0])>=Math.abs(n[1])?0:1;return F(n[1-a]/Math.abs(n[a]),b/Math.abs(n[a]));}
function oracleBracket(S,n){let lo=-2,hi=2;for(let p of S){let x=n[0]*p[0]+n[1]*p[1];if(p[2])lo=Math.max(lo,x);else hi=Math.min(hi,x);}return (orientedF(n,lo)+orientedF(n,hi))/2;}
function makeMap(table){return new Map(table.map(([k,l,h])=>[k,[l/65535,h/65535]]))}
function neighborhood(points){let S=[];for(let y=-1;y<=1;y++)for(let x=-1;x<=1;x++)for(let p of points)S.push([x+p[0],y+p[1]]);return S}
function lookup(S,table,fn){let M=0n;for(let i=0;i<S.length;i++)if(fn(S[i]))M|=1n<<BigInt(i);let full=(1n<<BigInt(S.length))-1n,inverse=!!(M&1n);if(inverse)M^=full;let r=table.get(M.toString(16));if(!r)return null;return inverse?[1-r[1],1-r[0]]:r;}
const points4=[[-.125,-.375],[.375,-.125],[-.375,.125],[.125,.375]];
function test(name,points){let table=makeMap(DATA[name].table),S=neighborhood(points),R={n:0,accepted:0,miss:0,violations:0,base:0,ideal16:0,hybrid:0,baseSub:0,newSub:0,max:0,motionBase:0,motionHybrid:0,motionN:0};
for(let trial=0;trial<1400;trial++){let theta=rand()*Math.PI*2,n=[Math.cos(theta),Math.sin(theta)],speed=(rand()-.5)*.4,start=(rand()-.5)*.8,prior=null;for(let t=0;t<16;t++){let b=start+speed*t;if(Math.abs(b)>.5*(Math.abs(n[0])+Math.abs(n[1]))){prior=null;continue;}let fn=p=>n[0]*p[0]+n[1]*p[1]<=b,trueC=orientedF(n,b),r=lookup(S,table,fn),base=pointCoverage(points,n,b),ms16=pointCoverage(MS16,n,b);R.n++;R.base+=(base-trueC)**2;R.ideal16+=(ms16-trueC)**2;if(!r)R.miss++;let accept=r&&r[1]-r[0]<=.15&&base>0&&base<1,newC=accept?(r[0]+r[1])/2:base;if(r&&(trueC<r[0]-1e-11||trueC>r[1]+1e-11))R.violations++;if(accept){R.accepted++;R.baseSub+=(base-trueC)**2;R.newSub+=(newC-trueC)**2;R.max=Math.max(R.max,Math.abs(newC-trueC));}R.hybrid+=(newC-trueC)**2;if(prior){R.motionBase+=(base-trueC-prior.a)**2;R.motionHybrid+=(newC-trueC-prior.b)**2;R.motionN++;}prior={a:base-trueC,b:newC-trueC};}}
for(let k of ['base','ideal16','hybrid'])R[k]=Math.sqrt(R[k]/R.n);for(let k of ['baseSub','newSub'])R[k]=Math.sqrt(R[k]/R.accepted);for(let k of ['motionBase','motionHybrid'])R[k]=Math.sqrt(R[k]/R.motionN);
let negative={};for(let kind of ['circle','corner','stripe','occluder']){let hit=0,accepted=0,falseBound=0,worst=0;for(let i=0;i<180;i++){let theta=rand()*Math.PI*2,n=[Math.cos(theta),Math.sin(theta)],b=(rand()-.5)*.9,rad=.25+rand()*2,other=.1+rand()*.4;
let fn=p=>{let a=n[0]*p[0]+n[1]*p[1],c=-n[1]*p[0]+n[0]*p[1];if(kind==='circle')return (a-b+rad)**2+c*c<=rad*rad;if(kind==='corner')return a<=b&&c<=other;if(kind==='stripe')return Math.abs(a-b)<=other/2;return a<=b||((a-.3)**2+(c-.2)**2<.035)};
let r=lookup(S,table,fn);if(!r)continue;hit++;if(r[1]-r[0]>.15)continue;accepted++;let target=0,N=160;for(let y=0;y<N;y++)for(let x=0;x<N;x++)target+=+fn([(x+.5)/N-.5,(y+.5)/N-.5]);target/=N*N;if(target<r[0]-.005||target>r[1]+.005)falseBound++;worst=Math.max(worst,Math.max(r[0]-target,target-r[1],0));}negative[kind]={n:180,hit,accepted,falseBound,worst};}
return {positive:R,negative};}
console.log(JSON.stringify({MS4:test('MS4',points4),MS8:test('MS8',MS8)},null,2));},tables.strict);
receipt('cross_central',(console,DATA)=>{// Exact ideal straight-edge coverage envelope from classified 2D samples.
const sq=Math.sqrt(2),clamp=(x,a,b)=>Math.max(a,Math.min(b,x)),mix=(a,b,t)=>a+(b-a)*t;
function F(m,b){let r=Math.abs(m),s=b+.5+.5*r;if(r<1e-12)return clamp(b+.5,0,1);if(s<=0)return 0;if(s>=1+r)return 1;if(s<r)return s*s/(2*r);if(s<=1)return s-r/2;return 1-(1+r-s)**2/(2*r);}
function clip(P,A,B,C){let out=[];if(!P.length)return out;let prev=P.at(-1),q0=A*prev[0]+B*prev[1]-C;for(let cur of P){let q1=A*cur[0]+B*cur[1]-C;if((q0<=1e-13)!=(q1<=1e-13)){let t=clamp(q0/(q0-q1),0,1);out.push([mix(prev[0],cur[0],t),mix(prev[1],cur[1],t)]);}if(q1<=1e-13)out.push(cur);prev=cur;q0=q1;}return out;}
function area(P){let s=0;for(let i=0;i<P.length;i++){let a=P[i],b=P[(i+1)%P.length];s+=a[0]*b[1]-a[1]*b[0];}return Math.abs(s)/2;}
function refArea(m,b){return area(clip([[-.5,-.5],[.5,-.5],[.5,.5],[-.5,.5]],1,m,b));}
function extrema(P){let lo=1,hi=0,evaluations=0;const test=(m,b)=>{let x=F(m,b);lo=Math.min(lo,x);hi=Math.max(hi,x);evaluations++;};
 for(let i=0;i<P.length;i++){let [m0,b0]=P[i],[m1,b1]=P[(i+1)%P.length],dm=m1-m0,db=b1-b0,T=[0,1];if(Math.abs(dm)>1e-15){T.push(-m0/dm);let slope=db/dm,intercept=b0-slope*m0;for(let s of [-1,1])for(let cap of [-1,1]){let c=.5+cap*intercept,d=.5+cap*slope*s;if(Math.abs(d)>1e-15){let m=s*Math.abs(c/d),t=(m-m0)/dm;T.push(t)}}}for(let h of [-.5,.5])for(let s of [-.5,.5])if(Math.abs(db-s*dm)>1e-15)T.push((h+s*m0-b0)/(db-s*dm));for(let t of T)if(t>=0&&t<=1)test(mix(m0,m1,t),mix(b0,b1,t));}
 return {lo,hi,evaluations};
}
function solve(samples,eps=0){let lo=1,hi=0,charts=0,work=0,numVertices=0;for(let axis of [0,1])for(let sign of [-1,1]){let P=[[-1,-1],[1,-1],[1,1],[-1,1]];for(let s of samples){let x=sign*s[axis],y=s[1-axis],v=s[2]?1:-1;work+=P.length;P=clip(P,v*y,-v,-v*x+sq*eps);if(!P.length)break;}if(P.length){charts++;numVertices+=P.length;let r=extrema(P);lo=Math.min(lo,r.lo);hi=Math.max(hi,r.hi);work+=r.evaluations;}}
 return charts?{lo,hi,center:(lo+hi)/2,width:hi-lo,charts,work,numVertices}:null;
}
function radical(n,b){let q=0,w=1/b;while(n){q+=(n%b)*w;n=Math.floor(n/b);w/=b;}return q}
const jitter=Array.from({length:16},(_,i)=>[radical(i+1,2)-.5,radical(i+1,3)-.5]);
let seed=42;function rand(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;}
const MS8=[[.0625,-.1875],[-.0625,.1875],[.3125,.0625],[-.1875,-.3125],[-.3125,.3125],[-.4375,-.0625],[.1875,.4375],[.4375,-.4375]];
const MS16=[[1,1],[-1,-3],[-3,2],[4,-1],[-5,-2],[2,5],[5,3],[3,-5],[-2,6],[0,-7],[-4,-6],[-6,4],[-8,0],[7,-4],[6,7],[-7,-8]].map(p=>p.map(x=>x/16));
let oracleCDF=0;for(let i=0;i<2000;i++){let m=2*rand()-1,b=2*rand()-1;oracleCDF=Math.max(oracleCDF,Math.abs(F(m,b)-refArea(m,b)));}
let stats={};for(let k of ['MS8','MS16','current','two','four','eight','oracleFour','hybridFour','hybridEight','holdFour','holdEight'])stats[k]={sum:0,max:0,n:0,motionSum:0,motionN:0,accepted:0,work:0,meanWidth:0,violations:0};
function accumulate(k,out,truth,prev,work=0,width=0,accepted=false,violate=false){let r=stats[k],e=out-truth;r.max=Math.max(r.max,Math.abs(e));r.sum+=e*e;r.n++;r.work+=work;r.meanWidth+=width;r.accepted+=+accepted;r.violations+=+violate;if(prev){let de=e-prev.err;r.motionSum+=de*de;r.motionN++;}return {err:e};}
function pointCoverage(points,n,b){return points.reduce((s,p)=>s+(n[0]*p[0]+n[1]*p[1]<=b?1:0),0)/points.length}
function orientedF(n,b){let a=Math.abs(n[0])>=Math.abs(n[1])?0:1;return F(n[1-a]/Math.abs(n[a]),b/Math.abs(n[a]));}
function oracleBracket(S,n){let lo=-2,hi=2;for(let p of S){let x=n[0]*p[0]+n[1]*p[1];if(p[2])lo=Math.max(lo,x);else hi=Math.min(hi,x);}return (orientedF(n,lo)+orientedF(n,hi))/2;}
function makeMap(table){return new Map(table.map(([k,l,h])=>[k,[l/65535,h/65535]]))}
function neighborhood(points){let S=[];for(let y=-1;y<=1;y++)for(let x=-1;x<=1;x++)if(Math.abs(x)+Math.abs(y)<=1)for(let p of points)S.push([x+p[0],y+p[1]]);return S}
function lookup(S,table,fn){let M=0n;for(let i=0;i<S.length;i++)if(fn(S[i]))M|=1n<<BigInt(i);let full=(1n<<BigInt(S.length))-1n,inverse=!!(M&1n);if(inverse)M^=full;let r=table.get(M.toString(16));if(!r)return null;return inverse?[1-r[1],1-r[0]]:r;}
const points4=[[-.125,-.375],[.375,-.125],[-.375,.125],[.125,.375]];
function test(name,points){let table=makeMap(DATA[name].table),S=neighborhood(points),R={n:0,accepted:0,miss:0,violations:0,base:0,ideal16:0,hybrid:0,baseSub:0,newSub:0,max:0,motionBase:0,motionHybrid:0,motionN:0};
for(let trial=0;trial<1400;trial++){let theta=rand()*Math.PI*2,n=[Math.cos(theta),Math.sin(theta)],speed=(rand()-.5)*.4,start=(rand()-.5)*.8,prior=null;for(let t=0;t<16;t++){let b=start+speed*t;if(Math.abs(b)>.5*(Math.abs(n[0])+Math.abs(n[1]))){prior=null;continue;}let fn=p=>n[0]*p[0]+n[1]*p[1]<=b,trueC=orientedF(n,b),r=lookup(S,table,fn),base=pointCoverage(points,n,b),ms16=pointCoverage(MS16,n,b);R.n++;R.base+=(base-trueC)**2;R.ideal16+=(ms16-trueC)**2;if(!r)R.miss++;let accept=r&&r[1]-r[0]<=.15&&base>0&&base<1,newC=accept?(r[0]+r[1])/2:base;if(r&&(trueC<r[0]-1e-11||trueC>r[1]+1e-11))R.violations++;if(accept){R.accepted++;R.baseSub+=(base-trueC)**2;R.newSub+=(newC-trueC)**2;R.max=Math.max(R.max,Math.abs(newC-trueC));}R.hybrid+=(newC-trueC)**2;if(prior){R.motionBase+=(base-trueC-prior.a)**2;R.motionHybrid+=(newC-trueC-prior.b)**2;R.motionN++;}prior={a:base-trueC,b:newC-trueC};}}
for(let k of ['base','ideal16','hybrid'])R[k]=Math.sqrt(R[k]/R.n);for(let k of ['baseSub','newSub'])R[k]=Math.sqrt(R[k]/R.accepted);for(let k of ['motionBase','motionHybrid'])R[k]=Math.sqrt(R[k]/R.motionN);
let negative={};for(let kind of ['circle','corner','stripe','occluder']){let hit=0,accepted=0,falseBound=0,worst=0;for(let i=0;i<180;i++){let theta=rand()*Math.PI*2,n=[Math.cos(theta),Math.sin(theta)],b=(rand()-.5)*.9,rad=.25+rand()*2,other=.1+rand()*.4;
let fn=p=>{let a=n[0]*p[0]+n[1]*p[1],c=-n[1]*p[0]+n[0]*p[1];if(kind==='circle')return (a-b+rad)**2+c*c<=rad*rad;if(kind==='corner')return a<=b&&c<=other;if(kind==='stripe')return Math.abs(a-b)<=other/2;return a<=b||((a-.3)**2+(c-.2)**2<.035)};
let r=lookup(S,table,fn);if(!r)continue;hit++;if(r[1]-r[0]>.15)continue;accepted++;let target=0,N=160;for(let y=0;y<N;y++)for(let x=0;x<N;x++)target+=+fn([(x+.5)/N-.5,(y+.5)/N-.5]);target/=N*N;if(target<r[0]-.005||target>r[1]+.005)falseBound++;worst=Math.max(worst,Math.max(r[0]-target,target-r[1],0));}negative[kind]={n:180,hit,accepted,falseBound,worst};}
return {positive:R,negative};}
console.log(JSON.stringify({MS4:test('MS4',points4),MS8:test('MS8',MS8)},null,2));},tables.cross);
receipt('hierarchy',(console,FULL,CROSS)=>{// Exact ideal straight-edge coverage envelope from classified 2D samples.
const sq=Math.sqrt(2),clamp=(x,a,b)=>Math.max(a,Math.min(b,x)),mix=(a,b,t)=>a+(b-a)*t;
function F(m,b){let r=Math.abs(m),s=b+.5+.5*r;if(r<1e-12)return clamp(b+.5,0,1);if(s<=0)return 0;if(s>=1+r)return 1;if(s<r)return s*s/(2*r);if(s<=1)return s-r/2;return 1-(1+r-s)**2/(2*r);}
function clip(P,A,B,C){let out=[];if(!P.length)return out;let prev=P.at(-1),q0=A*prev[0]+B*prev[1]-C;for(let cur of P){let q1=A*cur[0]+B*cur[1]-C;if((q0<=1e-13)!=(q1<=1e-13)){let t=clamp(q0/(q0-q1),0,1);out.push([mix(prev[0],cur[0],t),mix(prev[1],cur[1],t)]);}if(q1<=1e-13)out.push(cur);prev=cur;q0=q1;}return out;}
function area(P){let s=0;for(let i=0;i<P.length;i++){let a=P[i],b=P[(i+1)%P.length];s+=a[0]*b[1]-a[1]*b[0];}return Math.abs(s)/2;}
function refArea(m,b){return area(clip([[-.5,-.5],[.5,-.5],[.5,.5],[-.5,.5]],1,m,b));}
function extrema(P){let lo=1,hi=0,evaluations=0;const test=(m,b)=>{let x=F(m,b);lo=Math.min(lo,x);hi=Math.max(hi,x);evaluations++;};
 for(let i=0;i<P.length;i++){let [m0,b0]=P[i],[m1,b1]=P[(i+1)%P.length],dm=m1-m0,db=b1-b0,T=[0,1];if(Math.abs(dm)>1e-15){T.push(-m0/dm);let slope=db/dm,intercept=b0-slope*m0;for(let s of [-1,1])for(let cap of [-1,1]){let c=.5+cap*intercept,d=.5+cap*slope*s;if(Math.abs(d)>1e-15){let m=s*Math.abs(c/d),t=(m-m0)/dm;T.push(t)}}}for(let h of [-.5,.5])for(let s of [-.5,.5])if(Math.abs(db-s*dm)>1e-15)T.push((h+s*m0-b0)/(db-s*dm));for(let t of T)if(t>=0&&t<=1)test(mix(m0,m1,t),mix(b0,b1,t));}
 return {lo,hi,evaluations};
}
function solve(samples,eps=0){let lo=1,hi=0,charts=0,work=0,numVertices=0;for(let axis of [0,1])for(let sign of [-1,1]){let P=[[-1,-1],[1,-1],[1,1],[-1,1]];for(let s of samples){let x=sign*s[axis],y=s[1-axis],v=s[2]?1:-1;work+=P.length;P=clip(P,v*y,-v,-v*x+sq*eps);if(!P.length)break;}if(P.length){charts++;numVertices+=P.length;let r=extrema(P);lo=Math.min(lo,r.lo);hi=Math.max(hi,r.hi);work+=r.evaluations;}}
 return charts?{lo,hi,center:(lo+hi)/2,width:hi-lo,charts,work,numVertices}:null;
}
function radical(n,b){let q=0,w=1/b;while(n){q+=(n%b)*w;n=Math.floor(n/b);w/=b;}return q}
const jitter=Array.from({length:16},(_,i)=>[radical(i+1,2)-.5,radical(i+1,3)-.5]);
let seed=42;function rand(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;}
const MS8=[[.0625,-.1875],[-.0625,.1875],[.3125,.0625],[-.1875,-.3125],[-.3125,.3125],[-.4375,-.0625],[.1875,.4375],[.4375,-.4375]];
const MS16=[[1,1],[-1,-3],[-3,2],[4,-1],[-5,-2],[2,5],[5,3],[3,-5],[-2,6],[0,-7],[-4,-6],[-6,4],[-8,0],[7,-4],[6,7],[-7,-8]].map(p=>p.map(x=>x/16));
let oracleCDF=0;for(let i=0;i<2000;i++){let m=2*rand()-1,b=2*rand()-1;oracleCDF=Math.max(oracleCDF,Math.abs(F(m,b)-refArea(m,b)));}
let stats={};for(let k of ['MS8','MS16','current','two','four','eight','oracleFour','hybridFour','hybridEight','holdFour','holdEight'])stats[k]={sum:0,max:0,n:0,motionSum:0,motionN:0,accepted:0,work:0,meanWidth:0,violations:0};
function accumulate(k,out,truth,prev,work=0,width=0,accepted=false,violate=false){let r=stats[k],e=out-truth;r.max=Math.max(r.max,Math.abs(e));r.sum+=e*e;r.n++;r.work+=work;r.meanWidth+=width;r.accepted+=+accepted;r.violations+=+violate;if(prev){let de=e-prev.err;r.motionSum+=de*de;r.motionN++;}return {err:e};}
function pointCoverage(points,n,b){return points.reduce((s,p)=>s+(n[0]*p[0]+n[1]*p[1]<=b?1:0),0)/points.length}
function orientedF(n,b){let a=Math.abs(n[0])>=Math.abs(n[1])?0:1;return F(n[1-a]/Math.abs(n[a]),b/Math.abs(n[a]));}
function oracleBracket(S,n){let lo=-2,hi=2;for(let p of S){let x=n[0]*p[0]+n[1]*p[1];if(p[2])lo=Math.max(lo,x);else hi=Math.min(hi,x);}return (orientedF(n,lo)+orientedF(n,hi))/2;}
function map(v){return new Map(v.table.map(([k,l,h])=>[k,[l/65535,h/65535]]))}
function look(S,T,fn){let M=0n;for(let i=0;i<S.length;i++)if(fn(S[i]))M|=1n<<BigInt(i);let inverse=!!(M&1n);if(inverse)M^=(1n<<BigInt(S.length))-1n;let a=T.get(M.toString(16));return a?(inverse?[1-a[1],1-a[0]]:a):null}
let results={};for(let [name,P]of [['MS4',[[-.125,-.375],[.375,-.125],[-.375,.125],[.125,.375]]],['MS8',MS8]]){let F=map(FULL[name]),C=map(CROSS[name]),S=[],X=[];for(let y=-1;y<=1;y++)for(let x=-1;x<=1;x++)for(let p of P){let q=[x+p[0],y+p[1]];S.push(q);if(Math.abs(x)+Math.abs(y)<=1)X.push(q)}let R={n:0,eligible:0,crossAccept:0,fullAccept:0,base:0,ref16:0,hier:0,full:0,fetch:0,fullFetch:0,violations:0};for(let i=0;i<16000;i++){let theta=rand()*2*Math.PI,n=[Math.cos(theta),Math.sin(theta)],b=(2*rand()-1)*.5*(Math.abs(n[0])+Math.abs(n[1])),truth=orientedF(n,b),fn=p=>n[0]*p[0]+n[1]*p[1]<=b,base=pointCoverage(P,n,b),h=base,f=base;R.n++;R.base+=(base-truth)**2;R.ref16+=(pointCoverage(MS16,n,b)-truth)**2;if(base>0&&base<1){R.eligible++;R.fullFetch+=8;let A=look(S,F,fn),B=look(X,C,fn);if(A&&A[1]-A[0]<=.15){f=(A[0]+A[1])/2;R.fullAccept++}R.fetch+=4;if(B&&B[1]-B[0]<=.10){h=(B[0]+B[1])/2;R.crossAccept++;if(truth<B[0]-1e-10||truth>B[1]+1e-10)R.violations++;}else{R.fetch+=4;h=f;}}R.hier+=(h-truth)**2;R.full+=(f-truth)**2;}for(let k of ['base','ref16','hier','full'])R[k]=Math.sqrt(R[k]/R.n);R.fetchSaving=1-R.fetch/R.fullFetch;results[name]=R;}console.log(JSON.stringify(results,null,2));},tables.strict,tables.cross);
receipt('near_line_curves',(console,STRICT,TOL)=>{// Exact ideal straight-edge coverage envelope from classified 2D samples.
const sq=Math.sqrt(2),clamp=(x,a,b)=>Math.max(a,Math.min(b,x)),mix=(a,b,t)=>a+(b-a)*t;
function F(m,b){let r=Math.abs(m),s=b+.5+.5*r;if(r<1e-12)return clamp(b+.5,0,1);if(s<=0)return 0;if(s>=1+r)return 1;if(s<r)return s*s/(2*r);if(s<=1)return s-r/2;return 1-(1+r-s)**2/(2*r);}
function clip(P,A,B,C){let out=[];if(!P.length)return out;let prev=P.at(-1),q0=A*prev[0]+B*prev[1]-C;for(let cur of P){let q1=A*cur[0]+B*cur[1]-C;if((q0<=1e-13)!=(q1<=1e-13)){let t=clamp(q0/(q0-q1),0,1);out.push([mix(prev[0],cur[0],t),mix(prev[1],cur[1],t)]);}if(q1<=1e-13)out.push(cur);prev=cur;q0=q1;}return out;}
function area(P){let s=0;for(let i=0;i<P.length;i++){let a=P[i],b=P[(i+1)%P.length];s+=a[0]*b[1]-a[1]*b[0];}return Math.abs(s)/2;}
function refArea(m,b){return area(clip([[-.5,-.5],[.5,-.5],[.5,.5],[-.5,.5]],1,m,b));}
function extrema(P){let lo=1,hi=0,evaluations=0;const test=(m,b)=>{let x=F(m,b);lo=Math.min(lo,x);hi=Math.max(hi,x);evaluations++;};
 for(let i=0;i<P.length;i++){let [m0,b0]=P[i],[m1,b1]=P[(i+1)%P.length],dm=m1-m0,db=b1-b0,T=[0,1];if(Math.abs(dm)>1e-15){T.push(-m0/dm);let slope=db/dm,intercept=b0-slope*m0;for(let s of [-1,1])for(let cap of [-1,1]){let c=.5+cap*intercept,d=.5+cap*slope*s;if(Math.abs(d)>1e-15){let m=s*Math.abs(c/d),t=(m-m0)/dm;T.push(t)}}}for(let h of [-.5,.5])for(let s of [-.5,.5])if(Math.abs(db-s*dm)>1e-15)T.push((h+s*m0-b0)/(db-s*dm));for(let t of T)if(t>=0&&t<=1)test(mix(m0,m1,t),mix(b0,b1,t));}
 return {lo,hi,evaluations};
}
function solve(samples,eps=0){let lo=1,hi=0,charts=0,work=0,numVertices=0;for(let axis of [0,1])for(let sign of [-1,1]){let P=[[-1,-1],[1,-1],[1,1],[-1,1]];for(let s of samples){let x=sign*s[axis],y=s[1-axis],v=s[2]?1:-1;work+=P.length;P=clip(P,v*y,-v,-v*x+sq*eps);if(!P.length)break;}if(P.length){charts++;numVertices+=P.length;let r=extrema(P);lo=Math.min(lo,r.lo);hi=Math.max(hi,r.hi);work+=r.evaluations;}}
 return charts?{lo,hi,center:(lo+hi)/2,width:hi-lo,charts,work,numVertices}:null;
}
function radical(n,b){let q=0,w=1/b;while(n){q+=(n%b)*w;n=Math.floor(n/b);w/=b;}return q}
const jitter=Array.from({length:16},(_,i)=>[radical(i+1,2)-.5,radical(i+1,3)-.5]);
let seed=42;function rand(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;}
const MS8=[[.0625,-.1875],[-.0625,.1875],[.3125,.0625],[-.1875,-.3125],[-.3125,.3125],[-.4375,-.0625],[.1875,.4375],[.4375,-.4375]];
const MS16=[];for(let i=0;i<4;i++)for(let j=0;j<4;j++)MS16.push([(i+.5)/4-.5,(j+.5)/4-.5]);
let oracleCDF=0;for(let i=0;i<2000;i++){let m=2*rand()-1,b=2*rand()-1;oracleCDF=Math.max(oracleCDF,Math.abs(F(m,b)-refArea(m,b)));}
let stats={};for(let k of ['MS8','MS16','current','two','four','eight','oracleFour','hybridFour','hybridEight','holdFour','holdEight'])stats[k]={sum:0,max:0,n:0,motionSum:0,motionN:0,accepted:0,work:0,meanWidth:0,violations:0};
function accumulate(k,out,truth,prev,work=0,width=0,accepted=false,violate=false){let r=stats[k],e=out-truth;r.max=Math.max(r.max,Math.abs(e));r.sum+=e*e;r.n++;r.work+=work;r.meanWidth+=width;r.accepted+=+accepted;r.violations+=+violate;if(prev){let de=e-prev.err;r.motionSum+=de*de;r.motionN++;}return {err:e};}
function pointCoverage(points,n,b){return points.reduce((s,p)=>s+(n[0]*p[0]+n[1]*p[1]<=b?1:0),0)/points.length}
function orientedF(n,b){let a=Math.abs(n[0])>=Math.abs(n[1])?0:1;return F(n[1-a]/Math.abs(n[a]),b/Math.abs(n[a]));}
function oracleBracket(S,n){let lo=-2,hi=2;for(let p of S){let x=n[0]*p[0]+n[1]*p[1];if(p[2])lo=Math.max(lo,x);else hi=Math.min(hi,x);}return (orientedF(n,lo)+orientedF(n,hi))/2;}
function map(v){return new Map(v.table.map(([k,l,h])=>[k,[l/65535,h/65535]]))}
function look(S,T,fn){let M=0n;for(let i=0;i<S.length;i++)if(fn(S[i]))M|=1n<<BigInt(i);let inverse=!!(M&1n);if(inverse)M^=(1n<<BigInt(S.length))-1n;let a=T.get(M.toString(16));return a?(inverse?[1-a[1],1-a[0]]:a):null}
function integral(cx,cy,r){function f(x){let q=r*r-(x-cx)**2;if(q<=0)return 0;let s=Math.sqrt(q);return Math.max(0,Math.min(.5,cy+s)-Math.max(-.5,cy-s));}function rec(a,b,fa,fm,fb,I,eps,depth){let m=(a+b)/2,l=(a+m)/2,h=(m+b)/2,fl=f(l),fh=f(h),A=(m-a)*(fa+4*fl+fm)/6,B=(b-m)*(fm+4*fh+fb)/6;if(depth<=0||Math.abs(A+B-I)<15*eps)return A+B+(A+B-I)/15;return rec(a,m,fa,fl,fm,A,eps/2,depth-1)+rec(m,b,fm,fh,fb,B,eps/2,depth-1)}let xs=[-.5,.5];for(let y of [-.5,.5]){let q=r*r-(y-cy)**2;if(q>=0){let s=Math.sqrt(q);xs.push(cx-s,cx+s)}}xs.push(cx-r,cx+r);xs=xs.filter(x=>x>=-.5&&x<=.5).sort((a,b)=>a-b);let out=0;for(let i=1;i<xs.length;i++){let a=xs[i-1],b=xs[i],m=(a+b)/2,fa=f(a),fb=f(b),fm=f(m),I=(b-a)*(fa+4*fm+fb)/6;out+=rec(a,b,fa,fm,fb,I,1e-12,20)}return out;}
const P4=[[-.125,-.375],[.375,-.125],[-.375,.125],[.125,.375]],output={};for(let [name,P]of [['MS4',P4],['MS8',MS8]]){let A=map(STRICT[name]),B=map(TOL[name]),S=[];for(let y=-1;y<=1;y++)for(let x=-1;x<=1;x++)for(let p of P)S.push([x+p[0],y+p[1]]);let total={n:0,strictAccepted:0,tolAccepted:0,strictViol:0,tolViol:0,tolMiss:0,base:0,hybrid:0,worstMargin:0};for(let i=0;i<2400;i++){let theta=rand()*2*Math.PI,n=[Math.cos(theta),Math.sin(theta)],b=(2*rand()-1)*.5*(Math.abs(n[0])+Math.abs(n[1])),r=128+384*rand(),cx=(b-r)*n[0],cy=(b-r)*n[1],fn=p=>(p[0]-cx)**2+(p[1]-cy)**2<=r*r,truth=integral(cx,cy,r),margin= (r-Math.sqrt(r*r-4.5))/Math.max(Math.abs(n[0]),Math.abs(n[1]));if(margin>1/32)throw Error('curvature guard');total.worstMargin=Math.max(total.worstMargin,margin);let a=look(S,A,fn),c=look(S,B,fn),base=P.reduce((s,p)=>s+ +fn(p),0)/P.length;total.n++;let okA=a&&a[1]-a[0]<=.15,okB=c&&c[1]-c[0]<=.15&&base>0&&base<1;total.strictAccepted+=+!!okA;total.tolAccepted+=+!!okB;if(okA&&(truth<a[0]-1e-8||truth>a[1]+1e-8))total.strictViol++;if(c&&(truth<c[0]-1e-8||truth>c[1]+1e-8))total.tolViol++;if(!c)total.tolMiss++;total.base+=(base-truth)**2;total.hybrid+=((okB?(c[0]+c[1])/2:base)-truth)**2;}total.base=Math.sqrt(total.base/total.n);total.hybrid=Math.sqrt(total.hybrid/total.n);output[name]=total;}console.log(JSON.stringify(output,null,2));},tables.strict,tables.tolerant);
function words(key){let m=BigInt("0x"+key);return [Number(m&0xffffffffn)>>>0,Number((m>>32n)&0xffffffffn)>>>0,Number((m>>64n)&0xffffffffn)>>>0]}
function hash(a){let x=(Math.imul(a[0],0x9e3779b1)^Math.imul(a[1],0x85ebca6b)^Math.imul(a[2],0xc2b2ae35))>>>0;x^=x>>>16;x=Math.imul(x,0x7feb352d)>>>0;x^=x>>>15;x=Math.imul(x,0x846ca68b)>>>0;x^=x>>>16;return x>>>0}
function hashStats(data){let out={};for(let [k,v]of Object.entries(data)){let n=1;while(n<v.table.length*2)n*=2;let table=Array(n).fill(null),max=0,total=0;for(let r of v.table){let w=words(r[0]),i=hash(w)&(n-1),p=1;while(table[i]){i=(i+1)&(n-1);p++;}table[i]=[...w,(r[1]|(r[2]<<16))>>>0];max=Math.max(max,p);total+=p;}let maxMiss=0;for(let i=0;i<n;i++){let p=1;while(table[(i+p-1)&(n-1)])p++;maxMiss=Math.max(maxMiss,p)}out[k]={slots:n,used:v.table.length,bytes:n*(k==="MS4"?12:16),maxSuccessfulProbe:max,meanSuccessfulProbe:total/v.table.length,maxMissProbe:maxMiss};}return out;}
result.hash=hashStats(tables.strict);console.log(JSON.stringify(result,null,2));