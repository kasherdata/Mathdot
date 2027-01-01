// Authored integer coefficient vectors, exact weighted matroid basis over Q.
// Finite frame t integers, cost affine integer; canonical tie by index.
const abs=x=>x<0n?-x:x;
function gcd(a,b){a=abs(a);b=abs(b);while(b){let c=a%b;a=b;b=c}return a}
function primitive(r,c){let g=0n;for(let x of r)g=gcd(g,x);if(c)for(let x of c)g=gcd(g,x);if(g>1n){r=r.map(x=>x/g);if(c)c=c.map(x=>x/g)}return[r,c]}
function stats(){return{sort:0,eliminate:0,coeffEliminate:0,threshold:0,cold:0,relations:0,certs:0,intervals:0}}
function reduce(v,e,c,s){let r=v.map(BigInt);for(let p of e){let t=r[p.i];if(t===0n)continue;let q=p.v[p.i];r=r.map((x,i)=>q*x-t*p.v[i]);s.eliminate+=r.length;if(c){c=c.map((x,i)=>q*x-t*(p.c[i]??0n));s.coeffEliminate+=c.length} [r,c]=primitive(r,c)}
return [r,c]}
function add(v,e,c,s){let [r,z]=reduce(v,e,c,s),i=r.findIndex(x=>x!==0n);if(i<0)return false;[r,z]=primitive(r,z);e.push({i,v:r,c:z});return true}
function cold(V,a,b,t,d,s){s.cold++;let order=V.map((_,i)=>i).sort((i,j)=>{s.sort++;return a[i]+b[i]*t-a[j]-b[j]*t||i-j}),e=[],B=[];for(let i of order)if(add(V[i],e,null,s)){B.push(i);if(B.length===d)break}if(B.length!==d)throw Error("rank");return B}
function basisE(V,B,s){let e=[];for(let j=0;j<B.length;j++){let c=Array(B.length).fill(0n);c[j]=1n;if(!add(V[B[j]],e,c,s))throw Error("basis")}return e}
function support(V,i,e,B,s){s.relations++;let c=Array(B.length+1).fill(0n);c[B.length]=1n;let [r,z]=reduce(V[i],e,c,s);if(r.some(x=>x!==0n)||z[B.length]===0n)throw Error("relation");for(let k=0;k<V[i].length;k++){let v=BigInt(V[i][k])*z[B.length];for(let j=0;j<B.length;j++)v+=BigInt(V[B[j]][k])*z[j];if(v!==0n)throw Error("independent relation check")}return B.filter((b,j)=>z[j]!==0n)}
function limit(i,j,a,b,t,end,s){s.threshold++;let A=a[i]-a[j],B=b[i]-b[j],k=i<j?1:0;if(A+B*t<k)throw Error("not current optimum");if(B<0)return Math.min(end,Math.floor((A-k)/(-B)));return end}
function cert(V,a,b,t,T,B,s,mode){let end=T,set=new Set(B),e=null;s.certs++;for(let i=0;i<V.length;i++){if(set.has(i))continue;let quick=end;let safe=true;for(let j of B){s.threshold++;let d=a[i]-a[j]+(b[i]-b[j])*end,k=i<j?1:0;if(d<k){safe=false;break}}
if(safe)continue;
if(mode==="all"){ // only legitimate comparisons if current pair order meets; otherwise interval shrinks to t.
 for(let j of B){let A=a[i]-a[j],q=b[i]-b[j],k=i<j?1:0;s.threshold++;if(A+q*t<k){quick=t;break}if(q<0)quick=Math.min(quick,Math.floor((A-k)/(-q)))}end=Math.min(end,quick);
}else{
 if(e===null)e=basisE(V,B,s);for(let j of support(V,i,e,B,s))end=limit(i,j,a,b,t,end,s)
}
if(end<=t)return t;}return end}
function cached(V,a,b,T,d,mode,s){let frames=[],intervals=[];for(let t=0;t<=T;){let B=cold(V,a,b,t,d,s),end=cert(V,a,b,t,T,B,s,mode);if(end<t)throw Error("interval");intervals.push([t,end]);s.intervals++;for(let k=t;k<=end;k++)frames.push(B.slice().sort((i,j)=>i-j).join(","));t=end+1}return {frames,intervals}}
function rankFromOrder(V,order,d,s){s.cold++;let e=[],B=[];for(let i of order)if(add(V[i],e,null,s)){B.push(i);if(B.length===d)break}return B}
function orderCache(V,a,b,T,d,s){let frames=[];for(let t=0;t<=T;){let order=V.map((_,i)=>i).sort((i,j)=>{s.sort++;return a[i]+b[i]*t-a[j]-b[j]*t||i-j}),B=rankFromOrder(V,order,d,s),end=T;for(let j=1;j<order.length;j++)end=limit(order[j],order[j-1],a,b,t,end,s);for(let k=t;k<=end;k++)frames.push(B.slice().sort((i,j)=>i-j).join(','));s.intervals++;t=end+1}return frames}
function run(seed){let state=seed|0,rnd=()=>((state=(Math.imul(state,1664525)+1013904223)|0)>>>0)/4294967296,int=(lo,hi)=>lo+Math.floor(rnd()*(hi-lo+1));let out=[],T=127;
for(let d of [4,8])for(let m of [24,64])for(let family of ["static","coherent","mixed","crossing","degenerate"])for(let rep=0;rep<4;rep++){
 let V=Array.from({length:d},(_,i)=>Array.from({length:d},(_,j)=>i===j?1:0));for(let i=d;i<m;i++){let row;if(family==="degenerate"||i%5===0){let scale=int(1,3);row=V[int(0,V.length-1)].map(x=>x*scale)}else row=Array.from({length:d},()=>int(-3,3));if(row.every(x=>x===0))row[0]=1;V.push(row)}
 let a=[],b=[];for(let i=0;i<m;i++){let A=int(0,1000),B=int(-10,10);if(family==="static")B=0;if(family==="coherent"){A=i*100+int(0,20);B=int(-1,1)}if(family==="mixed"){A=int(0,1500);B=int(-5,5)}if(family==="crossing"){A=int(0,1270);B=int(-20,20)}if(family==="degenerate"){A=int(0,10)*100;B=int(-2,2)}a.push(A);b.push(B)}
 let C=stats(),R=stats(),A=stats(),O=stats();let truth=[];for(let t=0;t<=T;t++)truth.push(cold(V,a,b,t,d,C).sort((i,j)=>i-j).join(","));
 let exact=cached(V,a,b,T,d,"support",R),all=cached(V,a,b,T,d,"all",A),ord=orderCache(V,a,b,T,d,O);if(truth.some((x,i)=>x!==exact.frames[i]||x!==all.frames[i]||x!==ord[i]))throw Error("canonical parity "+family);for(let [l,r] of exact.intervals)if(r<T&&truth[r]===truth[r+1])throw Error('nonmaximal exact interval');
 out.push({d,m,family,rep,frames:T+1,C,R,A,O,minExact:Math.min(...exact.intervals.map(([a,b])=>b-a+1)),maxExact:Math.max(...exact.intervals.map(([a,b])=>b-a+1))})}
return {seed,out}}
let V=[[1,0],[0,1],[1,0]],a=[0,0,5],b=[0,0,0],S=stats(),B=cold(V,a,b,0,2,S).sort(),staleEnd=cert(V,a,b,0,10,B,S,"support"),actualA=[10,0,0],changed=cold(V,actualA,b,9,2,stats()).sort();if(staleEnd!==10||String(B)===String(changed))throw Error("stale control");let mutated=[[1,0],[0,1],[0,1]],a2=[0,0,-1],v2=[[1,0],[0,1],[1,0]],before=cold(v2,a2,b,0,2,stats()).sort(),after=cold(mutated,a2,b,0,2,stats()).sort();if(String(before)===String(after))throw Error("coefficient control");let Vcost=[[1,0],[0,1],[1,1],[1,-1]],ca=[2,2,1,1],cb=[0,0,0,0],costBasis=cold(Vcost,ca,cb,0,2,stats()).sort();if(String(costBasis)!=="2,3")throw Error("cost model control");let H=Array.from({length:128},()=>[1,0,0,0]).concat([[0,1,0,0],[0,0,1,0],[0,0,0,1]]),ha=Array.from({length:128},(_,i)=>i*i).concat([-1000000,-1000000,-1000000]),hb=Array.from({length:128},(_,i)=>-2*i).concat([0,0,0]),hs=stats(),hc=stats(),hh=cached(H,ha,hb,127,4,"support",hs);for(let t=0;t<=127;t++){let real=cold(H,ha,hb,t,4,hc).sort((a,b)=>a-b).join(',');if(real!==hh.frames[t])throw Error("churn parity")}if(hs.intervals!==128)throw Error("churn control");console.log(JSON.stringify({runs:[run(12345),run(987654)],churn:{frames:128,hs,hc},negative:{staleEnd,B,changed,before,after,costBasis,warning:"Cheapest representative basis e1±e2 requires extra reconstruction operations for e1,e2; additive basis cost objective ignores reconstruction."}},null,2));

