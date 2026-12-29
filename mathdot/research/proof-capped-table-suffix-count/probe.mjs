import assert from 'node:assert/strict';
let seed=Number(process.argv[2]||0x115ad42c)>>>0,initialSeed=seed;const rnd=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296},ri=n=>Math.floor(rnd()*n);
const sum=a=>a.reduce((s,x)=>s+x,0),fact=[1n];for(let i=1;i<=64;i++)fact.push(fact.at(-1)*BigInt(i));const multinomial=h=>fact[sum(h)]/h.reduce((p,x)=>p*fact[x],1n);
function validate(I){let {r,c,U}=I,m=r.length,n=c.length;return m>0&&m<=12&&n>0&&n<=24&&U.length===m&&U.every(row=>row.length===n)&&[...r,...c,...U.flat()].every(x=>Number.isInteger(x)&&x>=0&&x<=24)&&sum(r)===sum(c);}
function layers(I,mode){let m=I.r.length,n=I.c.length,A=[];for(let i=0;i<=m;i++){let groups=[],map=new Map(),where=[];for(let j=0;j<n;j++){let key=mode==="blind"?"all":(mode==="static"?I.U:I.U.slice(i)).map(row=>row[j]).join(",");if(!map.has(key)){map.set(key,groups.length);groups.push({col:[],cap:i<m?I.U[i][j]:0,fut:sum(I.U.slice(i+1).map(row=>row[j])),total:sum(I.U.slice(i).map(row=>row[j])),next:-1});}let g=map.get(key);groups[g].col.push(j);where[j]=g;}A.push({groups,where});}for(let i=0;i<m;i++)for(let g of A[i].groups)g.next=A[i+1].where[g.col[0]];return A;}
function matrixDP(I,mode="dynamic",kind="group",budget=1000000){
 assert(validate(I));let A=layers(I,mode),M=Math.max(...I.c),m=I.r.length,stats={states:0,transitions:0,nodes:0,cacheHits:0},memo=new Map(),omit=kind==="omit";
 function blank(i){return A[i].groups.map(()=>Array(M+1).fill(0));}
 function hist(i,res){let h=blank(i);for(let j=0;j<res.length;j++)h[A[i].where[j]][res[j]]++;return h;}
 function key(i,h){return i+"|"+h.map(x=>x.join(",")).join(";");}
 function classes(i,h){let out=[];for(let gi=0;gi<h.length;gi++){let g=A[i].groups[gi];for(let t=0;t<=M;t++)if(h[gi][t])out.push({gi,t,n:h[gi][t],lo:Math.max(0,t-g.fut),hi:Math.min(t,g.cap),next:g.next});}return out;}
 function valid(i,h){let mass=0;for(let gi=0;gi<h.length;gi++)for(let t=0;t<=M;t++)if(h[gi][t]){if(t>A[i].groups[gi].total)return false;mass+=t*h[gi][t];}return mass===sum(I.r.slice(i));}
 function *groupTransitions(i,h,track=true){
 let C=classes(i,h),L=C.length,child=blank(i+1),choices=[],min=Array(L+1).fill(0),max=Array(L+1).fill(0);for(let k=L-1;k>=0;k--){let q=C[k];if(q.lo>q.hi)return;min[k]=min[k+1]+q.n*q.lo;max[k]=max[k+1]+q.n*q.hi;}
 function* distributions(q,low,high){let h=Array(q.hi-q.lo+1).fill(0);
 function* rec(a,left,allocated){if(track){stats.nodes++;if(stats.nodes>budget*20)throw Error("BUDGET");}if(a===q.hi){let z=allocated+a*left;if(z<low||z>high)return;h[a-q.lo]=left;yield {h:h.slice(),allocated:z,mult:multinomial(h)};return;}
 for(let n=0;n<=left;n++){let z=allocated+a*n;if(z+(a+1)*(left-n)>high||z+q.hi*(left-n)<low)continue;h[a-q.lo]=n;yield* rec(a+1,left-n,z);}}
 yield* rec(q.lo,q.n,0);}
 function* rec(k,left,mult){if(track){stats.nodes++;if(stats.nodes>budget*20)throw Error("BUDGET");}if(left<min[k]||left>max[k])return;if(k===L){if(left===0){if(track){if(++stats.transitions>budget)throw Error("BUDGET");}yield {child:child.map(x=>x.slice()),mult:omit?1n:mult,choices:choices.map(q=>({...q,h:q.h.slice()}))};}return;}
 let q=C[k],lo=Math.max(q.n*q.lo,left-max[k+1]),hi=Math.min(q.n*q.hi,left-min[k+1]);for(let d of distributions(q,lo,hi)){for(let z=0;z<d.h.length;z++)child[q.next][q.t-(q.lo+z)]+=d.h[z];choices.push({...q,h:d.h,mult:d.mult});yield* rec(k+1,left-d.allocated,mult*d.mult);choices.pop();for(let z=0;z<d.h.length;z++)child[q.next][q.t-(q.lo+z)]-=d.h[z];}}
 yield* rec(0,I.r[i],1n);}
 function* labeledTransitions(i,h){let C=classes(i,h).flatMap(q=>Array.from({length:q.n},()=>q)),L=C.length,child=blank(i+1),lo=Array(L+1).fill(0),hi=Array(L+1).fill(0);for(let k=L-1;k>=0;k--){if(C[k].lo>C[k].hi)return;lo[k]=lo[k+1]+C[k].lo;hi[k]=hi[k+1]+C[k].hi;}
 function* rec(k,left){if(++stats.nodes>budget*20)throw Error("BUDGET");if(left<lo[k]||left>hi[k])return;if(k===L){if(left===0){if(++stats.transitions>budget)throw Error("BUDGET");yield {child:child.map(x=>x.slice()),mult:1n};}return;}
 let q=C[k];for(let a=Math.max(q.lo,left-hi[k+1]);a<=Math.min(q.hi,left-lo[k+1]);a++){child[q.next][q.t-a]++;yield* rec(k+1,left-a);child[q.next][q.t-a]--;}}
 yield* rec(0,I.r[i]);}
 function count(i,h){if(!valid(i,h))return 0n;if(i===m||i===m-1)return 1n;let k=key(i,h);if(memo.has(k)){stats.cacheHits++;return memo.get(k);}stats.states++;let total=0n;for(let t of (kind==="labeled"?labeledTransitions(i,h):groupTransitions(i,h)))total+=t.mult*count(i+1,t.child);memo.set(k,total);return total;}
 let total,refused=false;try{total=count(0,hist(0,I.c));}catch(e){if(e.message!=="BUDGET")throw e;refused=true;total=null;}
 function unrank(rank){assert(!refused&&kind==="group"&&mode!=="blind"&&rank>=0n&&rank<total);let res=I.c.slice(),rows=[];
 function unrankSequence(counts,rank,lo){let h=counts.slice(),out=[];while(sum(h)){let ok=false;for(let a=0;a<h.length;a++)if(h[a]){h[a]--;let k=multinomial(h);if(rank<k){out.push(lo+a);ok=true;break;}rank-=k;h[a]++;}assert(ok);}assert(rank===0n);return out;}
 for(let i=0;i<m;i++){if(i===m-1){rows.push(res.slice());break;}let old=hist(i,res),chosen;for(let t of groupTransitions(i,old,false)){let child=count(i+1,t.child),w=t.mult*child;if(rank<w){chosen={...t,childCount:child};break;}rank-=w;}assert(chosen);let rankLabels=rank/chosen.childCount;rank%=chosen.childCount;let row=Array(res.length).fill(-1);
 for(let q of chosen.choices){let ids=A[i].groups[q.gi].col.filter(j=>res[j]===q.t);let seq=unrankSequence(q.h,rankLabels%q.mult,q.lo);rankLabels/=q.mult;assert(ids.length===seq.length);for(let j=0;j<ids.length;j++)row[ids[j]]=seq[j];}assert(rankLabels===0n);assert(sum(row)===I.r[i]);row.forEach((a,j)=>{assert(a>=0&&a<=I.U[i][j]&&a<=res[j]);res[j]-=a;});assert(key(i+1,hist(i+1,res))===key(i+1,chosen.child));rows.push(row);}
 assert(rows.length===m);assert(rank===0n);assert(rows.every((row,i)=>sum(row)===I.r[i]&&row.every((x,j)=>x>=0&&x<=I.U[i][j])));assert(I.c.every((x,j)=>sum(rows.map(row=>row[j]))===x));return rows;}
 return {total,stats:{...stats},refused,unrank};
}
function brute(I,limit=100000){assert(validate(I));let rows=[],out=new Set(),stopped=false;function rec(i,j,res,left,row){if(out.size>=limit){stopped=true;return;}if(i===I.r.length){if(res.every(x=>x===0))out.add(JSON.stringify(rows));return;}if(j===I.c.length){if(left===0){rows.push(row.slice());rec(i+1,0,res,i+1<I.r.length?I.r[i+1]:0,[]);rows.pop();}return;}
 for(let a=0;a<=Math.min(left,res[j],I.U[i][j]);a++){res[j]-=a;row.push(a);rec(i,j+1,res,left-a,row);row.pop();res[j]+=a;if(stopped)return;}}
 rec(0,0,I.c.slice(),I.r[0],[]);return {out,stopped};}
function make(m,n,style){
 let U=Array.from({length:m},(_,i)=>Array.from({length:n},(_,j)=>style==="uniform"?3:style==="merge"?(i===0?1+j%3:i===1?1+j%2:3):style==="groups"?1+((j%3+i)%3):ri(4)));
 let tab=U.map(row=>row.map(cap=>ri(Math.min(cap,2)+1)));
 return {r:tab.map(sum),c:Array.from({length:n},(_,j)=>sum(tab.map(row=>row[j]))),U};
}
function small(m,n){let U=Array.from({length:m},()=>Array.from({length:n},()=>ri(4))),tab=U.map(row=>row.map(cap=>ri(cap+1)));return {r:tab.map(sum),c:Array.from({length:n},(_,j)=>sum(tab.map(row=>row[j]))),U};}
let out={seed:initialSeed,small:[],large:[],negatives:{},disposition:"offline explicitly authored labeled integer tables only; exact counts capped"};
for(let q=0;q<90;q++){let I=small(2+ri(3),2+ri(4));if(q%7===0){I.U[0]=I.U[0].map(()=>0);}let B=brute(I,50000);assert(!B.stopped);let A=matrixDP(I,"dynamic","group"),L=matrixDP(I,"dynamic","labeled"),S=matrixDP(I,"static","group");assert(!A.refused&&!L.refused&&!S.refused);assert(A.total===BigInt(B.out.size)&&A.total===L.total&&A.total===S.total);let keys=new Set();for(let rank=0n;rank<A.total;rank++){let t=JSON.stringify(A.unrank(rank));assert(B.out.has(t)&&!keys.has(t));keys.add(t);}assert(keys.size===B.out.size);out.small.push({q,count:A.total.toString(),states:A.stats.states,labels:keys.size,zero:A.total===0n});}
let jobs=[];for(let style of ["uniform","merge","groups","distinct"])for(let n of [6,8,10,12]){let m=4+ri(2),I=make(m,n,style);jobs.push({style,n,m,I});}
for(let n of [8,12,16,20]){let m=4,U=Array.from({length:m},(_,i)=>Array.from({length:n},(_,j)=>i===0?1+j%2:2));let r=Array.from({length:m},()=>Math.floor(n/2)),c=Array(n).fill(2);jobs.push({style:"balanced_merge",n,m,I:{r,c,U}});}
for(let {style,n,m,I} of jobs){let cap=style==="balanced_merge"?100000:50000;let A=matrixDP(I,"dynamic","group",cap),S=matrixDP(I,"static","group",cap),L=matrixDP(I,"dynamic","labeled",cap);if(!A.refused&&!S.refused)assert(A.total===S.total);if(!A.refused&&!L.refused)assert(A.total===L.total);let ranks=0;if(!A.refused&&A.total>0n){let k=8n;for(let j=0n;j<k;j++){let rank=A.total===1n?0n:(A.total-1n)*j/(k-1n);A.unrank(rank);ranks++;}}
 out.large.push({style,n,m,I,cap,total:A.total?.toString()??null,group:A.stats,static:S.stats,labeled:L.stats,refused:[A.refused,S.refused,L.refused],ranks});}
let neg={r:[1,1],c:[1,1],U:[[1,0],[0,1]]};let correct=matrixDP(neg),bad=matrixDP(neg,"blind");assert(correct.total===1n&&bad.total!==correct.total);out.negatives.capBlind={correct:correct.total.toString(),wrong:bad.total?.toString()};
let mul={r:[1,1],c:[1,1],U:[[1,1],[1,1]]};let right=matrixDP(mul),wrong=matrixDP(mul,"dynamic","omit");assert(right.total===2n&&wrong.total===1n);out.negatives.omitMultiplicity={correct:right.total.toString(),wrong:wrong.total.toString()};
let invalid={r:[1],c:[2],U:[[2]]};assert(!validate(invalid));out.negatives.invalidTotalRefused=true;
let capped=matrixDP({r:[4,4,4,4],c:Array(8).fill(2),U:Array.from({length:4},()=>Array(8).fill(2))},"dynamic","labeled",1);assert(capped.refused&&capped.total===null);out.negatives.budgetRefusal=true;
console.log(JSON.stringify(out,null,2));