// Original CPU driver for native-shaped F32 packed LBS; same modeled math for full and selective.
import fs from "node:fs";
import crypto from "node:crypto";
const F=Math.fround,cl=(x,a,b)=>Math.max(a,Math.min(b,x)),mul=(a,b)=>F(a*b),add=(a,b)=>F(a+b),sub=(a,b)=>F(a-b);
const scratch=new ArrayBuffer(4),sf=new Float32Array(scratch),su=new Uint32Array(scratch);function bits(x){sf[0]=x;return su[0];}function fl(x){su[0]=x;return sf[0];}
function dot(a,b){return add(add(mul(a[0],b[0]),mul(a[1],b[1])),mul(a[2],b[2]));}
function cross(a,b){return [sub(mul(a[1],b[2]),mul(a[2],b[1])),sub(mul(a[2],b[0]),mul(a[0],b[2])),sub(mul(a[0],b[1]),mul(a[1],b[0]))];}
function norm(a){let d=F(Math.sqrt(dot(a,a)));return d>0?a.map(x=>F(x/d)):[0,0,0];}
function octDecode(n){let a=F(F((n&65535)/65535)*2-1),b=F(F((n>>>16)/65535)*2-1),z=sub(sub(1,Math.abs(a)),Math.abs(b)),t=Math.max(-z,0);return norm([add(a,mul(t,-Math.sign(a))),add(b,mul(t,-Math.sign(b))),z]);}
function tanDecode(n){let a=F(F((n&65535)/65535)*2-1),b=F(F((n>>>16)/65535)*2-1),w=Math.sign(b);b=F(F(Math.abs(b)*2)-1);let z=sub(sub(1,Math.abs(a)),Math.abs(b)),t=Math.max(-z,0);return [...norm([add(a,mul(t,-Math.sign(a))),add(b,mul(t,-Math.sign(b))),z]),w];}
function oct(v,tangent=false,w=1){let s=add(add(Math.abs(v[0]),Math.abs(v[1])),Math.abs(v[2]));if(!(s>0))return 0;let [x,y,z]=v.map(q=>F(q/s));if(z<0)[x,y]=[mul(sub(1,Math.abs(y)),x>=0?1:-1),mul(sub(1,Math.abs(x)),y>=0?1:-1)];x=add(mul(x,.5),.5);y=add(mul(y,.5),.5);if(tangent){y=add(mul(y,.5),.5);if(w<0)y=sub(1,y);if(x===0&&y===1)x=1;}return (cl(Math.trunc(mul(x,65535)),0,65535)|(cl(Math.trunc(mul(y,65535)),0,65535)<<16))>>>0;}
function pair(a,b){return (a|(b<<16))>>>0;}const unpack=u=>[u&65535,u>>>16];
let seed=19371;function rnd(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;}
const finiteMatrix=a=>Array.from(a).every(Number.isFinite);
function build(N,B,K,scatter=false){let V=new Uint32Array(N*5),S=new Uint32Array(N*K),M=new Float32Array(B*12),G=Math.ceil(N/64),morph=new Uint32Array(N*5);
for(let b=0;b<B;b++){M.set([1,0,0,F((b%7)*.01),0,1,0,F((b%11)*.01),0,0,1,F((b%5)*.015)],b*12);}
for(let i=0;i<N;i++){let a=F((i%37)*.013-.2),b=F((i%61)*.016-.4),c=F((i%17)*.021+.1),n=norm([Math.sin(i*.08),Math.cos(i*.028),1]),t=norm(cross(n,[0,0,1]));V.set([bits(a),bits(b),bits(c)],i*3);V[N*3+i*2]=oct(n);V[N*3+i*2+1]=oct(t,true,i%5===0?-1:1);morph.set([bits(F(a+(i%13===0?.05:0))),bits(b),bits(c)],i*3);morph[N*3+i*2]=V[N*3+i*2];morph[N*3+i*2+1]=V[N*3+i*2+1];
let g=Math.floor(i/64),base=(g*8)%B,ids=Array.from({length:K},(_,j)=>scatter?Math.floor(rnd()*B):(base+Math.floor(rnd()*Math.min(B,8)))%B),ww=Array.from({length:K},(_,j)=>j>0&&(i+j)%7===0?0:.1+rnd());if(K===8&&i%5===0){ww[7]=0;ids[7]=(base+73)%B;}if(K===4&&i%7===0){ww[3]=0;ids[3]=(base+73)%B;}
let z=ww.reduce((a,b)=>a+b,0),w=ww.map(x=>Math.floor(65535*x/z));w[0]+=65535-w.reduce((a,b)=>a+b,0);for(let j=0;j<K/2;j++){S[i*K+j]=pair(ids[2*j],ids[2*j+1]);S[i*K+K/2+j]=pair(w[2*j],w[2*j+1]);}}
return {N,B,K,V,S,M,morph,scatter,G};}
function deps(A,omitZero=false){let groups=Array.from({length:A.G},()=>new Set());for(let i=0;i<A.N;i++){let g=groups[Math.floor(i/64)];for(let j=0;j<A.K/2;j++){let ids=unpack(A.S[i*A.K+j]),w=unpack(A.S[i*A.K+A.K/2+j]);for(let k=0;k<2;k++)if(!omitZero||w[k])g.add(ids[k]);}}return groups;}
function invert(A,D){let I=Array.from({length:A.B},()=>[]);D.forEach((s,g)=>s.forEach(b=>I[b].push(g)));return I;}
function work(A,i,out,mw=0){let N=A.N,K=A.K,pos=[fl(A.V[i*3]),fl(A.V[i*3+1]),fl(A.V[i*3+2])],n=octDecode(A.V[N*3+i*2]),t=tanDecode(A.V[N*3+i*2+1]);if(mw>0.0001){let p=[fl(A.morph[i*3]),fl(A.morph[i*3+1]),fl(A.morph[i*3+2])],nn=octDecode(A.morph[N*3+i*2]),tt=tanDecode(A.morph[N*3+i*2+1]);pos=pos.map((x,j)=>add(mul(sub(1,mw),x),mul(mw,p[j])));n=norm(n.map((x,j)=>add(mul(sub(1,mw),x),mul(mw,nn[j]))));let w=t[3];t=[...norm(t.slice(0,3).map((x,j)=>add(mul(sub(1,mw),x),mul(mw,tt[j])))),w];}
let m=new Float32Array(12),count=0;for(let j=0;j<K/2;j++){let ids=unpack(A.S[i*K+j]),ww=unpack(A.S[i*K+K/2+j]);for(let k=0;k<2;k++){let w=F(ww[k]/65535),o=ids[k]*12;for(let h=0;h<12;h++){let z=mul(A.M[o+h],w);m[h]=count===0?z:add(m[h],z);}count++;}}
let r=[Array.from(m.slice(0,3)),Array.from(m.slice(4,7)),Array.from(m.slice(8,11))];let pp=r.map((x,j)=>add(dot(pos,x),m[4*j+3])),a=cross(r[1],r[2]),b=cross(r[2],r[0]),c=cross(r[0],r[1]),sg=dot(r[0],a)<0?-1:1,nn=norm([mul(dot(a,n),sg),mul(dot(b,n),sg),mul(dot(c,n),sg)]),tt=norm(r.map(x=>dot(x,t)));
out.set(pp.map(bits),i*3);out[N*3+i*2]=oct(nn);out[N*3+i*2+1]=oct(tt,true,t[3]);}
function dispatch(A,out,intervals,mw){for(let [a,b]of intervals)for(let i=a*64;i<Math.min(A.N,b*64);i++)work(A,i,out,mw);}
function coalesce(mask,lambda=4){let I=[];for(let i=0;i<mask.length;i++)if(mask[i]){let x=I.at(-1);if(x&&i-x[1]<=lambda)x[1]=i+1;else I.push([i,i+1]);}return I;}
function hash(a){ // deterministic FNV-1a word hash for CPU sanity, not actual GPU expected hash
let h=2166136261;for(let w of a){h=Math.imul(h^(w&255),16777619)>>>0;h=Math.imul(h^((w>>>8)&255),16777619)>>>0;h=Math.imul(h^((w>>>16)&255),16777619)>>>0;h=Math.imul(h^(w>>>24),16777619)>>>0;}return h.toString(16).padStart(8,"0");}
function compare(a,b){let bad=0,first=-1;for(let i=0;i<a.length;i++)if(a[i]!==b[i]){bad++;if(first<0)first=i;}return {bad,first};}
const events=[{f:1,mv:1,k:"init"},{f:2,mv:1,k:"local",ids:[0,1]},{f:3,mv:1,k:"local",ids:[2]},{f:4,mv:1,k:"repeat"},{f:4,mv:1,k:"local",ids:[8]},{f:6,mv:1,k:"local",ids:[9,10]},{f:10,mv:1,k:"local",ids:[0]},{f:11,mv:0,k:"local",ids:[1]},{f:12,mv:1,k:"local",ids:[2]},{f:13,mv:1,k:"morph",w:.25},{f:14,mv:1,k:"morph",w:.65},{f:15,mv:1,k:"morph",w:0},{f:16,mv:1,k:"source"},{f:17,mv:1,k:"realloc"},{f:18,mv:1,k:"remap"},{f:19,mv:1,k:"local",ids:[73]},{f:20,mv:1,k:"invalid"},{f:21,mv:1,k:"restore"},{f:22,mv:1,k:"all"},{f:23,mv:1,k:"repeat"},{f:24,mv:1,k:"local",ids:[0,1]},{f:25,mv:1,k:"local",ids:[16,17,18,19]},{f:27,mv:1,k:"repeat"},{f:30,mv:1,k:"local",ids:[40]}];
function driver(A,exporter=null){let D=deps(A),Z=deps(A,true),inv=invert(A,D),last=new Uint32Array(A.B),epoch=0,cur=0,prev=0,lastFrame=0,sourceRev=0,skinRev=0,morphRev=0,mw=0,baseline=[null,null],candidate=[null,null],naive=[null,null],stamp=[null,null],naiveStamp=[null,null],saved=null,invalid=false,rec=[],bad=0,naiveBad=0,skip=0,full=0,dispatchGroups=0,launches=0,total=0,zeroOmitGroups=0,fullEvents=0,depVisits=0,invVisits=0,invWrong=0;
function change(ids,e){for(let b of ids){let o=b*12,old=Array.from(A.M.slice(o,o+12)).map(bits),theta=.02*(e%23)+.004*b,c=F(Math.cos(theta)),s=F(Math.sin(theta)),x=b%11===0?-1.02:1+.01*(b%4),y=1-.012*(b%3);A.M.set([mul(c,x),-mul(s,y),.001*(b%3),.002*(b%11)+.015*e,mul(s,x),mul(c,y),0,.005*(b%7)-.004*e,0,.002*(b%5),1+.01*(b%5),.01*(b%9)],o);if(Array.from(A.M.slice(o,o+12)).some((q,j)=>bits(q)!==old[j]))last[b]=e;}}
if(exporter)exporter("initial",{A});
for(let ev of events){epoch++;let reallocated=false;if(ev.k==="invalid"){saved=new Float32Array(A.M);A.M[73*12]=NaN;invalid=true;rec.push({epoch,event:ev,refused:"nonfinite matrices; no actual native dispatch or stamp",sourceRev,skinRev,morphRev});continue;}if(ev.k==="restore"){A.M=saved;invalid=false;last.fill(epoch);stamp=[null,null];naiveStamp=[null,null];}
if(ev.k==="local")change(ev.ids,epoch);if(ev.k==="all")change(Array.from({length:A.B},(_,i)=>i),epoch);if(ev.k==="morph"){mw=F(ev.w);morphRev++;}if(ev.k==="source"){A.V[0]=bits(F(fl(A.V[0])+.031));sourceRev++;}if(ev.k==="remap"){let p=A.K/2-1;A.S[p]=pair(2,73);skinRev++;D=deps(A);Z=deps(A,true);inv=invert(A,D);}
prev=cur;if(ev.mv&&lastFrame&&ev.f-lastFrame<=2)cur^=1;lastFrame=ev.f;
if(!baseline[cur]||ev.k==="realloc"){baseline[cur]=new Uint32Array(A.N*5);candidate[cur]=new Uint32Array(A.N*5);naive[cur]=new Uint32Array(A.N*5);stamp[cur]=null;naiveStamp[cur]=null;reallocated=true;}
if(invalid||!finiteMatrix(A.M))throw Error("invalid dispatch");
let st=stamp[cur],fallback=!st||st.sourceRev!==sourceRev||st.skinRev!==skinRev||st.morphRev!==morphRev||mw>.0001,mask=D.map(d=>fallback||Array.from(d).some(b=>last[b]>st.epoch)),maskZero=Z.map(d=>fallback||Array.from(d).some(b=>last[b]>st.epoch));zeroOmitGroups+=mask.reduce((s,q,i)=>s+ +(q&&!maskZero[i]),0);if(!fallback){let im=Array(A.G).fill(false);for(let b=0;b<A.B;b++){invVisits++;if(last[b]>st.epoch)for(let g of inv[b]){invVisits++;im[g]=true;}}for(let d of D)depVisits+=d.size;invWrong+=im.reduce((s,x,i)=>s+ +(x!==mask[i]),0);if(invWrong)throw Error("inverse dependency mismatch");}let count=mask.filter(Boolean).length,I=coalesce(mask),cost=I.reduce((s,q)=>s+q[1]-q[0]+4,0);if(fallback||cost>=A.G+4){I=[[0,A.G]];fullEvents++;}
let nst=naiveStamp[cur],nf=!nst||nst.sourceRev!==sourceRev||nst.skinRev!==skinRev||nst.morphRev!==morphRev||mw>.0001,nMask=D.map(d=>nf||Array.from(d).some(b=>last[b]>epoch-1)),NI=coalesce(nMask,0);if(nf)NI=[[0,A.G]];
dispatch(A,baseline[cur],[[0,A.G]],mw);dispatch(A,candidate[cur],I,mw);dispatch(A,naive[cur],NI,mw);
let x=compare(baseline[cur],candidate[cur]),y=compare(baseline[cur],naive[cur]);bad+=x.bad;naiveBad+=y.bad;
// Current and actual previous buffers; alias when native chose no flip. All allocated destination outputs compared.
let pairBad=0;for(let d=0;d<2;d++)if(baseline[d])pairBad+=compare(baseline[d],candidate[d]).bad;
if(pairBad)throw Error("correct candidate mismatch "+JSON.stringify(x));
stamp[cur]={epoch,sourceRev,skinRev,morphRev};naiveStamp[cur]={epoch,sourceRev,skinRev,morphRev};
let actual=I.reduce((s,q)=>s+q[1]-q[0],0);total+=A.G;skip+=A.G-count;dispatchGroups+=actual;launches+=I.length;
let row={epoch,event:ev,cur,prev,reallocated,sourceRev,skinRev,morphRev,mw,groups:A.G,dirty:count,intervals:I,actualGroups:actual,dirtyGroups:mask.map((x,i)=>x?i:-1).filter(i=>i>=0),naiveBad:y.bad,hashCurrent:hash(candidate[cur]),hashPrevious:candidate[prev]?hash(candidate[prev]):null,forceFull:fallback,reason:fallback?"invalid/revision/morph":"epoch dependencies"};
rec.push(row);if(exporter)exporter("event",{A,row});
}
return {N:A.N,B:A.B,K:A.K,scatter:A.scatter,groups:A.G,events:rec,rawSkips:skip,baselineGroups:total,dispatchGroups,launches,fullEvents,correctWordMismatch:bad,naiveWordMismatch:naiveBad,zeroWeightOmissionGroups:zeroOmitGroups,dependencyBytes:A.G*Math.ceil(A.B/32)*4,depVisits,invVisits,invWrong,inverseBytes:4*(A.B+1+inv.reduce((s,x)=>s+x.length,0))};
}
function run(){return [driver(build(4097,192,4)),driver(build(4097,192,8)),driver(build(4097,192,4,true))];}
function emit(dir,N=4097,K=4,scatter=false){let A=build(N,192,K,scatter),arr=[];fs.mkdirSync(dir,{recursive:true});function dump(name,a){let p=Buffer.from(a.buffer,a.byteOffset,a.byteLength);fs.writeFileSync(dir+"/"+name,p);return {file:name,bytes:p.length,sha256:crypto.createHash("sha256").update(p).digest("hex")};}
let source,skin,morph,sv=-1,sk=-1;let R=driver(A,(kind,o)=>{if(kind==="initial"){source=dump("source0.bin",A.V);skin=dump("skin0.bin",A.S);morph=dump("morph.bin",A.morph);return;}let q=o.row;if(q.sourceRev!==sv){source=dump("source"+q.sourceRev+".bin",A.V);sv=q.sourceRev;}if(q.skinRev!==sk){skin=dump("skin"+q.skinRev+".bin",A.S);sk=q.skinRev;}let matrix=dump("matrix"+q.epoch+".bin",A.M),weight=dump("weight"+q.epoch+".bin",new Float32Array([q.mw]));arr.push({...q,source,skin,morph,matrix,weight});});fs.writeFileSync(dir+"/manifest.json",JSON.stringify({...R,events:arr},null,2));return {events:arr.length,baselineGroups:R.baselineGroups,dispatchGroups:R.dispatchGroups};}
if(process.argv[2]==="--emit")console.log(JSON.stringify(emit(process.argv[3],Number(process.argv[4]||4097),Number(process.argv[5]||4),process.argv[6]==="scatter")));
else console.log(JSON.stringify(run(),null,2));
