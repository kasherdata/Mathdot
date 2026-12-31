// Affine tangent-frame witness; deterministic synthetic geometry, no engine or GPU.
const add=(a,b)=>a.map((v,i)=>v+b[i]), sub=(a,b)=>a.map((v,i)=>v-b[i]), mul=(a,s)=>a.map(x=>x*s);
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0), len=a=>Math.hypot(...a);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
function unit(x){let n=len(x);if(!(n>0)||!Number.isFinite(n))throw Error("degenerate vector");return mul(x,1/n);}
const mv=(m,v)=>m.map(row=>dot(row,v)), tr=m=>m[0].map((_,i)=>m.map(r=>r[i]));
const mm=(a,b)=>a.map(r=>tr(b).map(c=>dot(r,c)));
function det(m){const [a,b,c]=m;return a[0]*(b[1]*c[2]-b[2]*c[1])-a[1]*(b[0]*c[2]-b[2]*c[0])+a[2]*(b[0]*c[1]-b[1]*c[0]);}
// Candidate: normalize matrix scale, reject near-singular by relative determinant, solve transpose by pivoted Gaussian elimination.
function solved(m,n){let q=tr(m).map((r,i)=>[...r,n[i]]);
 for(let j=0;j<3;j++){let p=j;for(let i=j+1;i<3;i++)if(Math.abs(q[i][j])>Math.abs(q[p][j]))p=i;
  if(!(Math.abs(q[p][j])>0))throw Error("singular pivot");[q[j],q[p]]=[q[p],q[j]];
  for(let i=j+1;i<3;i++){let f=q[i][j]/q[j][j];for(let k=j;k<4;k++)q[i][k]-=f*q[j][k];}}
 let x=[0,0,0];for(let i=2;i>=0;i--){let y=q[i][3];for(let j=i+1;j<3;j++)y-=q[i][j]*x[j];x[i]=y/q[i][i];}return x;}
const threshold=1e-10;
function frame(A,N,T,w){
 const coeff=A.flat();if(!coeff.every(Number.isFinite)||!Number.isFinite(w)||Math.abs(w)!==1)return null;
 let s=Math.max(...coeff.map(Math.abs));if(!(s>0))return null;
 const M=A.map(r=>r.map(v=>v/s));let d=det(M);if(!Number.isFinite(d)||Math.abs(d)<=threshold)return null;
 const n=unit(solved(M,N));let t0=mv(M,T),t=unit(sub(t0,mul(n,dot(t0,n))));
 const w2=w*Math.sign(d),b=mul(cross(n,t),w2);return {n,t,b,w:w2};}
// Independent oracle from transformed geometric surface edges, not matrix inverse.
// Reflection sign is known from construction, not candidate determinant formula.
function oracle(A,N,T,w,sgn){
 const B=mul(cross(N,T),w), S=Math.max(...A.flat().map(Math.abs)), M=A.map(r=>r.map(x=>x/S));
 const u=mv(M,T),v=mv(M,B),t=unit(u);
 const n=mul(unit(cross(u,v)),sgn*w);
 const b=unit(sub(v,mul(t,dot(v,t))));
 return {n,t,b,u:unit(u),v:unit(v)};}
let seed=0x760b145d;function rng(){seed=(Math.imul(1664525,seed)+1013904223)>>>0;return seed/4294967296;}
const r=(a,b)=>a+(b-a)*rng();
function makeNT(){let n=unit([r(-1,1),r(-1,1),r(-1,1)]);let axis=Math.abs(n[0])<0.8?[1,0,0]:[0,1,0];
 let T0=unit(cross(n,axis)),B0=cross(n,T0),theta=r(-Math.PI,Math.PI);
 return [n,unit(add(mul(T0,Math.cos(theta)),mul(B0,Math.sin(theta))))];}
function rot(){const X=r(-3,3),Y=r(-3,3),Z=r(-3,3);const c=Math.cos,s=Math.sin;
 return mm(mm([[c(Z),-s(Z),0],[s(Z),c(Z),0],[0,0,1]],[[c(Y),0,s(Y)],[0,1,0],[-s(Y),0,c(Y)]]),[[1,0,0],[0,c(X),-s(X)],[0,s(X),c(X)]]);}
let out={seed:"0x760b145d",threshold,groups:{},rejected_controls:0,accepted_controls:0};
function test(g,A,N,T,w,sgn){
 const p=frame(A,N,T,w);if(!p)throw Error("unexpected reject "+g);
 const q=oracle(A,N,T,w,sgn),distance=(a,b)=>len(sub(a,b));
 let stats=out.groups[g]??={n:0,reflect:0,max_oracle_n:0,max_oracle_t:0,max_oracle_b:0,max_orth:0,max_geom_dot:0,max_unit_error:0,naive_nonorth:0,naive_max_geom_dot:0,wrong_w_flip:0,wrong_w_controls:0};
 let ort=Math.max(Math.abs(dot(p.n,p.t)),Math.abs(dot(p.n,p.b)),Math.abs(dot(p.t,p.b)));
 let geom=Math.max(Math.abs(dot(p.n,q.u)),Math.abs(dot(p.n,q.v)));
 const nn=unit(mv(A,N)),naive=Math.max(Math.abs(dot(nn,q.u)),Math.abs(dot(nn,q.v)));
 let un=Math.max(...[p.n,p.t,p.b].map(v=>Math.abs(len(v)-1)));
 let errN=distance(p.n,q.n),errT=distance(p.t,q.t),errB=distance(p.b,q.b);
 if(![ort,geom,un,errN,errT,errB,naive].every(Number.isFinite)||p.w!==w*sgn||Math.max(errN,errT,errB,ort,geom,un)>1e-7)throw Error("frame mismatch "+g+" "+JSON.stringify({errN,errT,errB,ort,geom,un}));
 stats.n++;stats.reflect+=sgn<0?1:0;
 for(const [key,v] of [['max_oracle_n',errN],['max_oracle_t',errT],['max_oracle_b',errB],['max_orth',ort],['max_geom_dot',geom],['max_unit_error',un],['naive_max_geom_dot',naive]])stats[key]=Math.max(stats[key],v);
 if(naive>1e-6)stats.naive_nonorth++;
 if(sgn<0){stats.wrong_w_controls++;if(dot(mul(cross(p.n,p.t),w),q.b)<-0.999999)stats.wrong_w_flip++;}
}
for(let i=0;i<2048;i++){const [N,T]=makeNT(),sgn=i%2?-1:1,w=i%4<2?-1:1;
 const L=[[sgn*r(.3,3),r(-2,2),r(-2,2)],[0,r(.2,2.5),r(-2,2)],[0,0,r(.2,4)]];
 test("affine_shear",mm(mm(rot(),L),rot()),N,T,w,sgn);}
for(let i=0;i<512;i++){const [N,T]=makeNT(),sgn=i%2?-1:1,w=i%4<2?-1:1;
 const L=[[sgn*r(.8,1.2),r(-.3,.3),r(-.3,.3)],[0,r(.8,1.2),r(-.3,.3)],[0,0,r(1e-6,1e-5)]];
 test("near_singular_admitted",mm(mm(rot(),L),rot()),N,T,w,sgn);}
const N=unit([1,2,3]),T=unit(cross(N,[1,0,0]));
for(const s of [1e-100,1,1e100]){for(const sg of [-1,1]){
 test("uniform_scale_control",[[s*sg,0,0],[0,s,0],[0,0,s]],N,T,-1,sg);out.accepted_controls++;}}
for(const A of [[[0,0,0],[0,0,0],[0,0,0]],[[1,0,0],[0,0,0],[0,0,1]],[[1,2,3],[1,2,3],[0,1,0]],[[1,0,0],[0,1,0],[0,0,1e-14]],[[1e100,0,0],[0,1e100,0],[0,0,1e86]],[[NaN,0,0],[0,1,0],[0,0,1]],[[Infinity,0,0],[0,1,0],[0,0,1]]]){
 if(frame(A,N,T,1)!==null)throw Error("invalid accepted");out.rejected_controls++;}
for(const g of Object.values(out.groups)){if(g.wrong_w_flip!==g.wrong_w_controls)throw Error("negative control not detected");}
if(out.groups.affine_shear.naive_nonorth!==2048||out.groups.uniform_scale_control.naive_nonorth!==0)throw Error("naive control");
console.log(JSON.stringify(out));
