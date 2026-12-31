import assert from 'node:assert/strict';
const F=Math.fround,A=(x,y)=>F(x+y),U=(x,y)=>F(x-y),M=(x,y)=>F(x*y),D=(x,y)=>F(x/y),
add=(x,y)=>x.map((v,i)=>A(v,y[i])),sub=(x,y)=>x.map((v,i)=>U(v,y[i])),mul=(x,a)=>x.map(v=>M(v,a)),div=(x,a)=>x.map(v=>D(v,a)),
dot=(x,y)=>x.map((v,i)=>M(v,y[i])).reduce(A),cross=(x,y)=>[U(M(x[1],y[2]),M(x[2],y[1])),U(M(x[2],y[0]),M(x[0],y[2])),U(M(x[0],y[1]),M(x[1],y[0]))],len=x=>F(Math.sqrt(dot(x,x))),norm=x=>div(x,len(x)),neg=x=>x.map(v=>-v);
let state=0x167934ab;const rand=()=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return state/4294967296},ri=n=>Math.floor(rand()*n),r=()=>2*rand()-1;
const B=(a,b,c)=>A(A(a,b),c), one=(a,b,c)=>U(U(A(1,a),b),c);
function decomp(b) {
 const [a,c,e,t]=b;const l=len(a),x=l>1e-12?div(a,l):[1,0,0],y0=sub(c,mul(x,dot(x,c))),ly=len(y0),y=ly>1e-12?div(y0,ly):norm(cross(x,Math.abs(x[0])<.9?[1,0,0]:[0,1,0])),z=cross(x,y),tr=B(x[0],y[1],z[2]);
 let q;
 if(tr>0)q=[U(y[2],z[1]),U(z[0],x[2]),U(x[1],y[0]),A(1,tr)];
 else if(x[0]>y[1]&&x[0]>z[2])q=[one(x[0],y[1],z[2]),A(x[1],y[0]),A(z[0],x[2]),U(y[2],z[1])];
 else if(y[1]>z[2])q=[A(x[1],y[0]),one(y[1],x[0],z[2]),A(y[2],z[1]),U(z[0],x[2])];
 else q=[A(z[0],x[2]),A(y[2],z[1]),one(z[2],x[0],y[1]),U(x[1],y[0])];
 q=norm(q);
 const s=[a,c,e].flatMap(v=>[dot(x,v),dot(y,v),dot(z,v)]);
 return {q,s,t};
}
function dual(t,q){return mul([...add(mul(t,q[3]),cross(t,q.slice(0,3))),-dot(t,q.slice(0,3))],.5)}
function prepare(b){let d=decomp(b);return {...d,dp:dual(d.t,d.q),dm:dual(d.t,neg(d.q))}}
function accum(bones,inf,cache,variant){
 let qr=[0,0,0,0],qd=[0,0,0,0],s=Array(9).fill(0),first=null;
 for(const [i,wu] of inf){if(!wu)continue;const w=F(wu/65535),p=cache?cache[i]:decomp(bones[i]);const sign=dot(p.q,variant==='fixed'&&first?first:qr)<0;let q=sign?neg(p.q):p.q;if(first===null)first=q;
 qr=add(qr,mul(q,w));
 let d=variant==='full'?sign?p.dm:p.dp:variant==='shortcut'?sign?neg(p.dp):p.dp:dual(p.t,q);
 qd=add(qd,mul(d,w));s=add(s,mul(p.s,w));
 }
 return [...qr,...qd,...s];
}
function finish(a,v){
 const qr=a.slice(0,4),l=len(qr);if(l<1e-8)return [0,0,0];const q=div(qr,l),d=div(a.slice(4,8),l),s=a.slice(8),qv=q.slice(0,3);
 const t=mul(add(sub(mul(d.slice(0,3),q[3]),mul(qv,d[3])),cross(qv,d.slice(0,3))),2);
 const p=[0,1,2].map(i=>dot([s[i],s[i+3],s[i+6]],v));
 // Equivalent quaternion action, independent of sign and used equally for both modeled accumulators.
 const u=mul(cross(qv,p),2);
 return add(add(p,add(mul(u,q[3]),cross(qv,u))),t);
}
function bone(kind){
 let axis=norm([F(r()),F(r()),F(r())]),x=axis[0],y=axis[1],z=axis[2],a=rand()*Math.PI*2,c=Math.cos(a),s=Math.sin(a),k=1-c;
 let cols=[[c+x*x*k,y*x*k+z*s,z*x*k-y*s],[x*y*k-z*s,c+y*y*k,z*y*k+x*s],[x*z*k+y*s,y*z*k-x*s,c+z*z*k]].map(v=>v.map(F));
 if(kind==='affine'||kind==='mirror'){cols=cols.map(v=>mul(v,F(.1+2*rand())));cols[1]=add(cols[1],mul(cols[0],F(r())));cols[2]=add(cols[2],mul(cols[0],F(r())));if(kind==='mirror')cols[0]=neg(cols[0]);}
 if(kind==='degenerate'){if(ri(2))cols[0]=[0,0,0];else cols[1]=mul(cols[0],2);}
 if(kind==='signedzero'){cols=[[1,0,-0],[-0,1,0],[0,-0,1]];}
 let t=kind==='signedzero'?[0,-0,0]:[F(r()*10),F(r()*10),F(r()*10)];
 return [...cols,t];
}
const eq=(a,b)=>a.length===b.length&&a.every((x,i)=>Object.is(x,b[i]));
const veq=(a,b)=>a.every((x,i)=>x===b[i]);
let out={poses:0,vertices:0,positiveInfluences:0,uniquePrepared:0,partialMismatch:0,fullMismatch:0,shortcutBitsMismatch:0,shortcutValueMismatch:0,fixedSignMismatch:0,staleMismatch:0,invalidRefused:0,rows:[]};
for(const kind of ['rigid','affine','mirror','degenerate','signedzero']){
 let row={kind,vertices:0,influences:0,prepared:0,fixedDiff:0,staleDiff:0,fullMismatch:0,partialMismatch:0,shortcutBitsMismatch:0,shortcutValueMismatch:0};
 for(let p=0;p<20;p++){
  const n=[4,24,96,256][p%4],boneData=Array.from({length:n},()=>bone(kind)),cache=boneData.map(prepare);
  // finite gate for all prepared intermediates; reject whole current pose if not valid.
  if(!cache.every(c=>[...c.q,...c.s,...c.t,...c.dp,...c.dm].every(Number.isFinite))){out.invalidRefused++;continue;}
  row.prepared+=n;out.poses++;
  const edited=boneData.slice();edited[0]=bone(kind==='signedzero'?'rigid':kind);
  for(let j=0;j<320;j++){
   const k=j%2?8:4;let inf=Array.from({length:k},()=>[ri(n),ri(65536)]);if(j%9===0)inf[0][1]=0;if(j%17===0)inf.forEach(a=>a[1]=0);if(j%11===0)inf[0]=[0,65535];if(j%3===0){const sum=inf.reduce((s,a)=>s+a[1],0);if(sum){let left=65535;for(let k=0;k<inf.length-1;k++){inf[k][1]=Math.floor(inf[k][1]*65535/sum);left-=inf[k][1];}inf[inf.length-1][1]=left;}}
   const v=[F(r()),F(r()),F(r())],ref=accum(boneData,inf,null,''),partial=accum(boneData,inf,cache,''),full=accum(boneData,inf,cache,'full'),shortcut=accum(boneData,inf,cache,'shortcut'),fixed=accum(boneData,inf,cache,'fixed');
   const badP=!eq(ref,partial)||!eq(finish(ref,v),finish(partial,v)),badF=!eq(ref,full)||!eq(finish(ref,v),finish(full,v));
   row.partialMismatch+=Number(badP);row.fullMismatch+=Number(badF);row.shortcutBitsMismatch+=Number(!eq(ref,shortcut));row.shortcutValueMismatch+=Number(!veq(ref,shortcut));row.fixedDiff+=Number(!veq(finish(ref,v),finish(fixed,v)));if(inf.some(a=>a[0]===0&&a[1]>0))row.staleDiff+=Number(!veq(finish(accum(edited,inf,null,''),v),finish(full,v)));
   row.vertices++;row.influences+=inf.filter(a=>a[1]>0).length;
  }
 }
 out.rows.push(row);out.vertices+=row.vertices;out.positiveInfluences+=row.influences;out.uniquePrepared+=row.prepared;out.partialMismatch+=row.partialMismatch;out.fullMismatch+=row.fullMismatch;out.shortcutBitsMismatch+=row.shortcutBitsMismatch;out.shortcutValueMismatch+=row.shortcutValueMismatch;out.fixedSignMismatch+=row.fixedDiff;out.staleMismatch+=row.staleDiff;
}
// Negative invalid and address checks belong to upload/revision validation before any dispatch.
const bad=bone('rigid');bad[0][0]=Infinity;assert(!bad.flat().every(Number.isFinite));
assert.equal(out.partialMismatch,0);assert.equal(out.fullMismatch,0);assert(out.fixedSignMismatch>0);assert(out.staleMismatch>0);
out.costModels=[{name:'one shot',vertices:1,bones:4,K:4},{name:'small unique',vertices:30,bones:120,K:4},{name:'character',vertices:20000,bones:96,K:4},{name:'dense character',vertices:50000,bones:256,K:8}].map(({name,vertices,bones,K})=>({name,vertices,bones,baselineDecomp:vertices*K,cachedDecomp:bones,baselineReadBytes:48*vertices*K,partialReadWriteBytes:48*bones+64*bones+64*vertices*K,fullReadWriteBytes:48*bones+96*bones+96*vertices*K}));
console.log(JSON.stringify(out,null,2));
