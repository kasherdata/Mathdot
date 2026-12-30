
// Exact ordered floating equality model of source shader: no GPU claim.
const F=Math.fround;
function nativeFreq(x){return x.map(a=>x.reduce((s,b)=>s+Number(a===b),0));}
function ringFreq(x){let n=x.length, c=x.map(a=>Number(a===a));for(let d=1;d<n/2;d++){let e=x.map((a,i)=>Number(a===x[(i+d)%n]));for(let i=0;i<n;i++)c[i]+=e[i]+e[(i+n-d)%n];}
for(let i=0;i<n/2;i++){let a=Number(x[i]===x[i+n/2]);c[i]+=a;c[i+n/2]+=a;}return c;}
function shaderVectorFreq(x){
 const n=x.length, a=x.slice(0,4),b=x.slice(4), eq=(a,b)=>a.map((z,i)=>Number(z===b[i])), add=(...rows)=>rows[0].map((_,i)=>rows.reduce((v,r)=>v+r[i],0));
 if(n===4){let e1=eq(a,[a[1],a[2],a[3],a[0]]),e2=eq(a.slice(0,2),a.slice(2));return add(eq(a,a),e1,[e1[3],e1[0],e1[1],e1[2]],[...e2,...e2]);}
 let a1=eq(a,[...a.slice(1),b[0]]),b1=eq(b,[...b.slice(1),a[0]]);
 let a2=eq(a,[...a.slice(2),...b.slice(0,2)]),b2=eq(b,[...b.slice(2),...a.slice(0,2)]);
 let a3=eq(a,[a[3],...b.slice(0,3)]),b3=eq(b,[b[3],...a.slice(0,3)]);
 let d4=eq(a,b);
 let ca=add(eq(a,a),a1,[b1[3],...a1.slice(0,3)],a2,[...b2.slice(2),...a2.slice(0,2)],a3,[...b3.slice(1),a3[0]],d4);
 let cb=add(eq(b,b),b1,[a1[3],...b1.slice(0,3)],b2,[...a2.slice(2),...b2.slice(0,2)],b3,[...a3.slice(1),b3[0]],d4);
 return [...ca,...cb];
}
function minIndex(c,start,end){let idx=start;for(let i=start+1;i<end;i++)if(c[i]<c[idx])idx=i;return idx;}
function select(c){let n=c.length;if(n===4)return minIndex(c,0,4);let a=minIndex(c,0,4),b=minIndex(c,4,8);return c[a]<c[b]?b:a;}
function globalMin(c){return minIndex(c,0,c.length);}
function* partitions(n){let a=Array(n).fill(0);function* rec(i,m){if(i===n){yield a.slice();return;}for(let j=0;j<=m+1;j++){a[i]=j;yield*rec(i+1,Math.max(m,j));}}yield*rec(1,0);}
function check(x,s){let a=nativeFreq(x),b=ringFreq(x);s.cases++;let vec=shaderVectorFreq(x);if(b.some((v,i)=>v!==vec[i]))s.vectorMismatch++;if(a.some((v,i)=>v!==b[i]))s.freqMismatch++;let k=select(a),z=select(b);if(k!==z)s.selectionMismatch++;
if(x.every(v=>v===x[0])){s.uniform++;if(z!==0)s.uniformMismatch++;}
if(x.length===8){let g=globalMin(a);if(k!==g)s.globalMinIndexDiff++;if(a[k]!==a[g]){s.globalMinFreqDiff++;s.worstFreqExcess=Math.max(s.worstFreqExcess,a[k]-a[g]);}}
}
function stat(){return {cases:0,freqMismatch:0,vectorMismatch:0,selectionMismatch:0,uniform:0,uniformMismatch:0,globalMinIndexDiff:0,globalMinFreqDiff:0,worstFreqExcess:0};}
const out={finitePartitions4:stat(),finitePartitions8:stat(),nonfiniteMasks4:stat(),nonfiniteMasks8:stat(),random4:stat(),random8:stat(),examples:[]};
for(let n of [4,8]){for(let p of partitions(n)){
  let x=p.map(i=>F((i+1)/10));check(x,out["finitePartitions"+n]);
  for(let mask=1;mask<(1<<n);mask++){let a=x.map((v,i)=>mask&(1<<i)?NaN:v);check(a,out["nonfiniteMasks"+n]);}
}}
let state=0x1701;const rand=()=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return state;};
const special=[0,-0,1,-1,NaN,Infinity,-Infinity,F(1/16777215),F(1-1/16777215)];
for(let n of [4,8])for(let j=0;j<100000;j++){
 let x=Array.from({length:n},(_,i)=>{let r=rand();return (r>>>29)<3?special[(r>>>14)%special.length]:F((r>>>8)/16777215);});
 if(j%10===0)x.fill(x[0]);
 if(j%10===1)for(let i=1;i<n;i+=2)x[i]=x[i-1];
 check(x,out["random"+n]);
}
for(let x of [[0.2,0.2,0.2,0.2,0.2,0.2,0.2,0.8],[0.8,0.2,0.2,0.2,0.2,0.2,0.2,0.2],[0.1,0.2,0.3,0.4,0.8,0.8,0.8,0.8],[0.2,0.2,0.2,0.2,0.8,0.8,0.8,0.8]]){let f=nativeFreq(x);out.examples.push({x,f,native:select(f),globalMin:globalMin(f)});}
console.log(JSON.stringify(out));
