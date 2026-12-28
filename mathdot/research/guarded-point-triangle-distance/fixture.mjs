// Standalone original Mathdot research witness. Run: node fixture.mjs > results-new.json
// No dependencies, no file reads or writes, no engine calls. IEEE 754 binary64 assumed.
const D=new DataView(new ArrayBuffer(8));
function next(x,up){if(x===Infinity)return up?Infinity:Number.MAX_VALUE;if(x===-Infinity)return up?-Number.MAX_VALUE:-Infinity;if(Number.isNaN(x))throw Error('NaN interval endpoint');if(x===0)return up?Number.MIN_VALUE:-Number.MIN_VALUE;D.setFloat64(0,x);let z=D.getBigUint64(0);D.setBigUint64(0,z+((x>0)===up?1n:-1n));return D.getFloat64(0);}
const down=x=>next(x,false),up=x=>next(x,true),I=x=>[x,x],Z=I(0),is0=x=>x[0]===0&&x[1]===0;
function add(a,b){if(is0(a))return b;if(is0(b))return a;return [down(a[0]+b[0]),up(a[1]+b[1])];}
function sub(a,b){if(a[0]===a[1]&&b[0]===b[1]&&a[0]===b[0])return Z;return add(a,[-b[1],-b[0]]);}
function mul(a,b){if(is0(a)||is0(b))return Z;let x=[a[0]*b[0],a[0]*b[1],a[1]*b[0],a[1]*b[1]];return [down(Math.min(...x)),up(Math.max(...x))];}
function sq(a){if(is0(a))return Z;let lo=a[0]<=0&&a[1]>=0?0:Math.max(0,down(Math.min(a[0]*a[0],a[1]*a[1])));return [lo,up(Math.max(a[0]*a[0],a[1]*a[1]))];}
function div(a,b){if(b[0]<=0)throw Error("nonpositive divisor");if(is0(a))return Z;let x=[a[0]/b[0],a[0]/b[1],a[1]/b[0],a[1]/b[1]];return [down(Math.min(...x)),up(Math.max(...x))];}
const vsub=(a,b)=>a.map((x,i)=>sub(x,b[i])),dot=(a,b)=>a.map((x,i)=>mul(x,b[i])).reduce(add,Z),norm=a=>a.map(sq).reduce(add,Z),cross=(a,b)=>[sub(mul(a[1],b[2]),mul(a[2],b[1])),sub(mul(a[2],b[0]),mul(a[0],b[2])),sub(mul(a[0],b[1]),mul(a[1],b[0]))],nn=a=>[Math.max(0,a[0]),Math.max(0,a[1])];
const minI=xs=>[Math.min(...xs.map(x=>x[0])),Math.min(...xs.map(x=>x[1]))];
function edge(p,a,b){let e=vsub(b,a),q=vsub(p,a),l=nn(norm(e)),t=dot(q,e);if(l[1]===0||t[1]<=0)return nn(norm(q));if(t[0]>=l[1])return nn(norm(vsub(p,b)));if(l[0]>0){let delta=sub(t,l),over=[Math.max(0,-t[1],delta[0]),Math.max(0,-t[0],delta[1])];return nn(div(add(norm(cross(q,e)),sq(over)),l));}let s=[0,1];return nn(norm(q.map((v,j)=>sub(v,mul(s,e[j])))));}
function enclose(P,V,useTube=true){if(![P,...V].flat().every(Number.isFinite))return {status:"INVALID"};
let x=[P,...V].map(v=>v.map(I)),origin=x[1],local=x.map(v=>vsub(v,origin)),pre=0;if(local.flat(2).some(x=>!Number.isFinite(x))){pre=2;x=x.map(v=>v.map(a=>mul(a,I(.25))));origin=x[1];local=x.map(v=>vsub(v,origin));}if(local.flat(2).some(x=>!Number.isFinite(x)))return {status:"INVALID"};let m=Math.max(...local.flat(2).map(Math.abs)),exp=m?Math.max(-1022,Math.min(1023,Math.floor(Math.log2(m)))):0,scale=2**(-exp);local=local.map(v=>v.map(a=>mul(a,I(scale))));exp+=pre;
let [p,a,b,c]=local;let u=vsub(b,a),v=vsub(c,a),q=vsub(p,a),n=cross(u,v),d=nn(norm(n)),e=minI([edge(p,a,b),edge(p,b,c),edge(p,c,a)]),f="UNCERTAIN",out=e,pl=[0,Infinity];
if(n.every(is0)){f="DEGENERATE";}
else if(d[0]>0){pl=nn(div(sq(dot(q,n)),d));let s=dot(cross(q,v),n),t=dot(cross(u,q),n),r=dot(cross(vsub(b,p),vsub(c,p)),n);if([s,t,r].every(x=>x[0]>0)){f="FACE";out=pl;}else if([s,t,r].some(x=>x[1]<0)){f="BOUNDARY";out=e;}else out=[pl[0],e[1]];}
else out=[0,e[1]];
// Additional lower bound from axis-aligned triangle bounding box, safe for all features.
let bbox=q.map((_,i)=>[Math.min(a[i][0],b[i][0],c[i][0]),Math.max(a[i][1],b[i][1],c[i][1])]);let gap=p.map((s,i)=>{let z=bbox[i];return Math.max(0,down(Math.max(z[0]-s[1],s[0]-z[1])));}),bb=nn(norm(gap.map(I)))[0];
out[0]=Math.max(0,out[0],bb);out[1]=Math.min(out[1],e[1]);
// Triangle is inside tube around any nonzero edge line, with radius = third-point distance to that line.
if(useTube)for(let [x,y,z] of [[a,b,c],[b,c,a],[c,a,b]]){let edge=vsub(y,x),l=nn(norm(edge));if(l[0]>0){let p2=nn(div(norm(cross(vsub(p,x),edge)),l)),r2=nn(div(norm(cross(vsub(z,x),edge)),l));let gap=Math.max(0,down(down(Math.sqrt(p2[0]))-up(Math.sqrt(r2[1]))));out[0]=Math.max(out[0],Math.max(0,down(gap*gap)));}}
if(out[0]>out[1]||!Number.isFinite(out[1]))throw Error("bad enclosure");
let dist=[Math.max(0,down(Math.sqrt(out[0]))),up(Math.sqrt(out[1]))],tight=up(dist[1]-dist[0])<=1e-11+1e-8*dist[1];return {status:tight?"TIGHT":"REFUSE",feature:f,exp,sq:out,dist};}
// Exact binary64 conversion into common integer units; all rational comparisons remain BigInt.
function dyad(x){D.setFloat64(0,x);let a=D.getBigUint64(0),e=Number((a>>52n)&2047n),m=a&((1n<<52n)-1n);if(e)m|=1n<<52n;if(a>>63n)m=-m;return [m,e?e-1075:-1074];}
const S=(a,b)=>a.map((v,i)=>v-b[i]),N=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0n);
function exact(P,V){let rows=[P,...V].map(v=>v.map(dyad)),e=Math.min(...rows.flat().filter(v=>v[0]!==0n).map(v=>v[1]),0);let [p,a,b,c]=rows.map(v=>v.map(([m,n])=>m===0n?0n:m<<BigInt(n-e))),u=S(b,a),v=S(c,a),q=S(p,a),uu=N(u,u),uv=N(u,v),vv=N(v,v),uq=N(u,q),vq=N(v,q),dd=uu*vv-uv*uv,s=uq*vv-vq*uv,t=vq*uu-uq*uv;
let f=dd===0n?"DEGENERATE":s>0n&&t>0n&&s+t<dd?"FACE":"BOUNDARY",best=null,offer=(q,den)=>{let h=q.map((x,i)=>x-den*p[i]),num=N(h,h),d=den*den;if(!best||num*best.d<best.n*d)best={n:num,d};};
if(dd>0n&&s>=0n&&t>=0n&&s+t<=dd)offer(a.map((x,i)=>x*dd+s*u[i]+t*v[i]),dd);
for(let [x,y] of [[a,b],[b,c],[c,a]]){let w=S(y,x),l=N(w,w),r=N(S(p,x),w);if(l===0n||r<=0n)offer(x,1n);else if(r>=l)offer(y,1n);else offer(x.map((z,i)=>z*l+r*w[i]),l);}
return {...best,e:2*e,f};}
function compare(a,b,shift){return shift>=0?(a<<BigInt(shift))>=b:a>=(b<<BigInt(-shift));}
function contains(z,o){let [l,le]=dyad(z.sq[0]),[h,he]=dyad(z.sq[1]);return compare(o.n,l*o.d,o.e-le-2*z.exp)&&compare(h*o.d,o.n,he+2*z.exp-o.e);}
function scalar(P,V,exp){let pre=exp>1023?2:0,s=2**(-Math.max(-1022,Math.min(1023,exp-pre))),A=V[0],local=x=>x.map((v,i)=>(v*2**(-pre)-A[i]*2**(-pre))*s),p=local(P),b=local(V[1]),c=local(V[2]);if(![p,b,c].flat().every(Number.isFinite))return null;let dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0),sub=(a,b)=>a.map((v,i)=>v-b[i]),uu=dot(b,b),vv=dot(c,c),uv=dot(b,c),uq=dot(b,p),vq=dot(c,p),d=uu*vv-uv*uv,t=(uq*vv-vq*uv)/d,r=(vq*uu-uq*uv)/d;
if(d>0&&t>=0&&r>=0&&t+r<=1){let q=p.map((v,i)=>v-t*b[i]-r*c[i]);return {sq:dot(q,q),f:t>0&&r>0&&t+r<1?"FACE":"BOUNDARY"};}
let best=Infinity;for(let [a,z] of [[[0,0,0],b],[b,c],[c,[0,0,0]]]){let e=sub(z,a),q=sub(p,a),l=dot(e,e),t=l?Math.max(0,Math.min(1,dot(q,e)/l)):0;let v=q.map((x,i)=>x-t*e[i]);best=Math.min(best,dot(v,v));}return {sq:best,f:d===0?"DEGENERATE":"BOUNDARY"};}
function normTruth(o,exp){const scale=x=>{let l=x.toString(2).length,k=Math.max(0,l-52);return [Number(x>>BigInt(k)),k]};if(o.n===0n)return 0;let [a,b]=scale(o.n),[c,d]=scale(o.d);return a/c*2**(b-d+o.e-2*exp);} function test(useTube=true){let seed=0xe2d8b51f,r=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/2**32),rnd=()=>Math.floor(r()*2001)-1000,groups={},rows=[],perms=[[0,1,2],[1,2,0],[2,0,1],[2,1,0],[0,2,1],[1,0,2]];
for(let i=0;i<1800;i++){let mode=i%12,L=2**Math.floor(16+38*r()),T,P,pick=()=>[rnd(),rnd(),rnd()];if(mode===0){T=[pick(),pick(),pick()];P=pick();}if(mode===1){T=[[0,0,0],[L,L,0],[L,L+1,0]];P=[L/2,L/2+.5,1];}if(mode===2){T=[[0,0,0],[L,L,0],[L,L+1,0]];P=[L/2,L/2+1,0];}if(mode===3){T=[[0,0,0],[L,2*L,3*L],[L/2,L,1.5*L]];P=[L/2+17,L-8,1.5*L+3];}if(mode===4){let a=pick();T=[a,a.slice(),a.slice()];P=pick();}if(mode===5){T=[[0,0,0],[L,L,0],[L,L+1,1]];P=[L/2,L/2,1];}if(mode===6){T=[[0,0,0],[L,L,0],[L,L+32,0]];P=[L/2,L/2+8,rnd()%4];}if(mode===7){T=[[0,0,0],[L,2*L,L],[L+16,2*L-16,L+16]];P=[L/2+4,L-4,L/2+4];}if(mode===8){T=[[0,0,0],[4*L,4*(L+1),4*(L+2)],[4*(L-1),4*L,4*(L+1)]];P=[2*L+2,2*L-5,2*L+6];}if(mode===9){T=[[0,0,0],[L,0,0],[0,L,0]];P=[L/2,L/2,0];}if(mode===10){T=[[0,0,0],[L,0,0],[0,1,0]];P=[L/2,.1,2];}if(mode===11){T=[[0,0,0],[1,0,0],[0,1,0]];P=[2**40,2**40,1];}
let exp=Math.floor(-1080+2100*r()),o=mode===9?2**54:r()<.3?2**Math.floor(30+25*r()):0;let original=[P,...T].map(v=>v.slice()), sc=2**Math.max(-1074,Math.min(1023,exp));let apply=x=>x.map((v,j)=>(v+o*(j===1?-1:1))*2**Math.max(-1074,Math.min(1023,exp)));P=apply(P);T=T.map(apply);if(![P,...T].flat().every(Number.isFinite))continue;let truth=exact(P,T),g=groups[mode]??={cases:0,perms:0,tight:0,refuse:0,uncertain:0,wrongCert:0,miss:0,gramWrong:0,gramOutside:0,gramInvalid:0,gramError:0,maxGramError:0,maxWidth:0};g.cases++;g.precisionLost=(g.precisionLost||0)+Number([P,...T].some((v,i)=>v.some((x,j)=>x/sc-o*(j===1?-1:1)!==original[i][j])));
for(let pm of perms){let V=pm.map(j=>T[j]),z=enclose(P,V,useTube);g.perms++;if(z.status==="INVALID"){g.refuse++;continue;}g[z.status==="TIGHT"?"tight":"refuse"]++;if(z.feature==="UNCERTAIN")g.uncertain++;else if(z.feature!==truth.f)g.wrongCert++;if(!contains(z,truth)){g.miss++;rows.push({P,V,z,truth:{...truth,n:String(truth.n),d:String(truth.d)}});};g.maxWidth=Math.max(g.maxWidth,z.dist[1]-z.dist[0]);let a=scalar(P,V,z.exp);if(!a||!Number.isFinite(a.sq)){g.gramInvalid++;continue;}if(a.f!==truth.f)g.gramWrong++;if(a.sq<z.sq[0]||a.sq>z.sq[1])g.gramOutside++;let target=Math.sqrt(normTruth(truth,z.exp)),er=Math.abs(Math.sqrt(a.sq)-target);g.maxGramError=Math.max(g.maxGramError,er);if(er>1e-11+1e-8*target)g.gramError++;}}
return {groups,rows:rows.slice(0,3)};}

// Explicit adversarial endpoints. Test exact finite input, not intended pre-rounding geometry.
function extreme(){
 const M=Number.MAX_VALUE,m=Number.MIN_VALUE,cases=[
 {P:[0,0,0],V:[[M,0,0],[-M,0,0],[0,M,0]]},
 {P:[M,M,M],V:[[-M,-M,-M],[M,-M,-M],[-M,M,-M]]},
 {P:[m,m,m],V:[[0,0,0],[m,0,0],[0,m,0]]},
 {P:[1,1,1],V:[[0,0,0],[m,0,0],[0,m,0]]},
 {P:[1e300,1e-300,0],V:[[0,0,0],[1e300,0,0],[0,1e-300,0]]},
 {P:[0,0,0],V:[[0,0,0],[0,0,0],[0,0,0]]},
 {P:[m,0,0],V:[[M,0,0],[M,0,0],[M,0,0]]},
 {P:[Infinity,0,0],V:[[0,0,0],[1,0,0],[0,1,0]]}];
 return cases.map(({P,V})=>{let z=enclose(P,V);if(z.status==="INVALID")return {z,contained:null,expectedInvalid:!P.every(Number.isFinite)};let o=exact(P,V);return {z,contained:contains(z,o),oracleFeature:o.f,certFeatureCorrect:z.feature==="UNCERTAIN"||z.feature===o.f};});
}
function totalGroups(r){const totals={};for(let g of Object.values(r.groups))for(let [k,v] of Object.entries(g))totals[k]=k.startsWith("max")?Math.max(totals[k]||0,v):(totals[k]||0)+v;return totals;}
function run(){const r=test(),totals=totalGroups(r),control=test(false);return {schema:1,generatedCases:1800,nonfiniteSkipped:1800-totals.cases,totals,groups:r.groups,intervalMissExamples:r.rows,noTubeControl:{totals:totalGroups(control),groups:control.groups,intervalMissExamples:control.rows},extreme:extreme()};}
console.log(JSON.stringify(run()));
