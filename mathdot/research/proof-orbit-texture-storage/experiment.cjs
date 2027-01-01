function experiment(){
let seed=0x1d9074ae;const rnd=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/2**32),ri=n=>Math.floor(n*rnd()),clip=x=>Math.max(0,Math.min(255,x));
const transforms=[[(x,y)=>[x,y]],[(x,y)=>[x,y],(x,y)=>[7-x,y]],[(x,y)=>[x,y],(x,y)=>[x,7-y]],[(x,y)=>[x,y],(x,y)=>[7-x,7-y]],[(x,y)=>[x,y],(x,y)=>[7-x,y],(x,y)=>[x,7-y],(x,y)=>[7-x,7-y]],[(x,y)=>[x,y],(x,y)=>[7-x,y],(x,y)=>[x,7-y],(x,y)=>[7-x,7-y],(x,y)=>[y,x],(x,y)=>[7-y,x],(x,y)=>[y,7-x],(x,y)=>[7-y,7-x]]];
const names=["raw","mx","my","rot180","d2","d4"],orbits=transforms.map(T=>{let seen=new Set,O=[];for(let i=0;i<64;i++)if(!seen.has(i)){let a=[...new Set(T.map(t=>{let [x,y]=t(i%8,i>>3);return x+8*y}))].sort((x,y)=>x-y);a.forEach(x=>seen.add(x));O.push(a)}return O});
const err=(a,b)=>Math.max(...a.map((v,i)=>Math.abs(v-b[i])));
function encode(P,eps,kind){let best={bytes:193,out:P,mode:"raw",exceptions:0};for(let m=1;m<6;m++){let O=orbits[m],out=Array(64),exceptions=0,ok=true;for(let A of O){let v=A.map(i=>P[i]),use=v;let rep=null;function feasible(S){let lo=[255,255,255],hi=[0,0,0];for(let t of S)for(let c=0;c<3;c++){lo[c]=Math.min(lo[c],t[c]);hi[c]=Math.max(hi[c],t[c])}if(lo.some((x,c)=>hi[c]-x>2*eps))return null;return lo.map((x,c)=>Math.floor((x+hi[c])/2))}
if(kind==="mean")rep=[0,1,2].map(c=>Math.round(v.reduce((s,t)=>s+t[c],0)/v.length));
else rep=feasible(v);
if(rep===null&&kind==="sparse"){let bestN=0;for(let mask=1;mask<(1<<v.length);mask++){let S=v.filter((_,i)=>mask>>i&1);if(S.length<=bestN)continue;let p=feasible(S);if(p!==null){rep=p;bestN=S.length}}}
if(!rep){ok=false;break;}
for(let j=0;j<A.length;j++){let p=P[A[j]];if(err(p,rep)>eps){if(kind==="sparse"){out[A[j]]=p;exceptions++}else{ok=false;break}}else out[A[j]]=rep;}if(!ok)break;}
if(ok){let bytes=1+O.length*3+(kind==="sparse"?1+exceptions*4:0);if(bytes<best.bytes)best={bytes,out,mode:names[m],exceptions}}}
const lo=[0,1,2].map(c=>Math.min(...P.map(p=>p[c]))),hi=[0,1,2].map(c=>Math.max(...P.map(p=>p[c])));if(lo.every((x,c)=>hi[c]-x<=2*eps)){let rep=lo.map((x,c)=>Math.floor((x+hi[c])/2));return{bytes:4,out:P.map(()=>rep),mode:"constant",exceptions:0}}return best}
function palette(P,eps){let reps=[],out=[];for(let p of P){let found=reps.find(q=>err(p,q)<=eps);if(!found){found=p;reps.push(p)}out.push(found)}let bytes=2+3*reps.length+Math.ceil(64*Math.ceil(Math.log2(reps.length))/8);return bytes<193?{bytes,out}:{bytes:193,out:P}}
let result={orbits:orbits.map(o=>o.length),families:{},eps:3};const eps=result.eps;
for(let family of ["mirror","d4","noisy_d4","outlier_mirror","striped","random","asymmetric_gradient"]){let stats={blocks:240,baselineBytes:0,paletteBytes:0,meanBytes:0,minimaxBytes:0,sparseBytes:0,sparseModes:{},checks:0,violations:0,unsafeForcedMean:0,sparseWinsMinimax:0};
for(let q=0;q<stats.blocks;q++){let m=family==="mirror"||family==="outlier_mirror"?1:5,colors=Array.from({length:64},()=>Array.from({length:3},()=>ri(256))),P=Array.from({length:64},(_,i)=>colors[i].slice());
if(["mirror","d4","noisy_d4","outlier_mirror"].includes(family)){for(let O of orbits[m]){let rep=Array.from({length:3},()=>20+ri(216));for(let i of O)P[i]=rep.map(v=>clip(v+(family==="noisy_d4"?ri(7)-3:0)))}
if(family==="outlier_mirror")for(let j=0;j<1+q%9;j++)P[ri(64)]=Array.from({length:3},()=>ri(256))}
else if(family==="striped"){let reps=Array.from({length:4},()=>Array.from({length:3},()=>ri(256)));for(let i=0;i<64;i++)P[i]=reps[(i%8)>>1].slice()}else if(family==="asymmetric_gradient"){for(let i=0;i<64;i++)P[i]=[i%8*30, (i>>3)*30, (i%8+(i>>3))*15]}
let a=encode(P,eps,"mean"),b=encode(P,eps,"minimax"),c=encode(P,eps,"sparse"),d=palette(P,eps);
stats.baselineBytes+=193;stats.paletteBytes+=d.bytes;stats.meanBytes+=a.bytes;stats.minimaxBytes+=b.bytes;stats.sparseBytes+=c.bytes;stats.sparseModes[c.mode]=(stats.sparseModes[c.mode]||0)+1;stats.sparseWinsMinimax+=c.bytes<b.bytes;
let forced=orbits[5].some(O=>{let rep=[0,1,2].map(k=>Math.round(O.reduce((s,i)=>s+P[i][k],0)/O.length));return O.some(i=>err(P[i],rep)>eps)});stats.unsafeForcedMean+=forced;
for(let z of [a,b,c,d]){for(let i=0;i<64;i++){stats.checks++;if(err(P[i],z.out[i])>eps)stats.violations++}for(let j=0;j<32;j++){let i=ri(7)+8*ri(7),w=ri(1025),t=ri(1025),I=[i,i+1,i+8,i+9],W=[(1024-w)*(1024-t),w*(1024-t),(1024-w)*t,w*t];for(let k=0;k<3;k++){let delta=I.reduce((s,zx,l)=>s+(P[zx][k]-z.out[zx][k])*W[l],0);stats.checks++;if(Math.abs(delta)>eps*1048576)stats.violations++}}}}
result.families[family]=stats}return result}
console.log(JSON.stringify(experiment(),null,2));
