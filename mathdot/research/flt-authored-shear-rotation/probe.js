function run(initialSeed){
let seed=initialSeed,rr=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296),R=()=>2*rr()-1;
let I=()=>[[1,0,0],[0,1,0],[0,0,1]],T=A=>A[0].map((_,i)=>A.map(r=>r[i])),dot=(x,y)=>x.reduce((s,z,i)=>s+z*y[i],0),norm=x=>Math.hypot(...x),sc=(x,c)=>x.map(z=>z*c),sub=(x,y)=>x.map((z,i)=>z-y[i]),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],MM=(A,B)=>A.map(r=>T(B).map(c=>dot(r,c))),un=x=>sc(x,1/norm(x)),det=A=>dot(A[0],cross(A[1],A[2])),max=A=>Math.max(...A.flat().map(Math.abs)),err=(A,B)=>Math.max(...A.flat().map((x,j)=>Math.abs(x-B.flat()[j]))),frob=A=>Math.hypot(...A.flat()),diff=(A,B)=>A.map((r,i)=>sub(r,B[i]));
function rotation(){let [x,y,z,w]=un([R(),R(),R(),R()]);return [[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]]}
function qr(A){let Q=I(),B=A.map(r=>r.slice());for(let k=0;k<3;k++){let v=B.slice(k).map(r=>r[k]),n=norm(v);if(!n)return null;v[0]+=Math.sign(v[0]||1)*n;v=un(v);let H=I();for(let i=k;i<3;i++)for(let j=k;j<3;j++)H[i][j]-=2*v[i-k]*v[j-k];B=MM(H,B);Q=MM(Q,H)}for(let i=0;i<3;i++)if(B[i][i]<0){for(let j=0;j<3;j++)Q[j][i]*=-1;for(let j=0;j<3;j++)B[i][j]*=-1}return {Q,B}}
function rq(A){let rev=x=>x.slice().reverse(),J=A=>rev(A).map(rev); // A'=J A^T J => Q B, A=J B^T J * J Q^T J
let a=qr(J(T(A)));return a?{Q:J(T(a.Q)),B:J(T(a.B))}:null}
function godot(A){let [x,y,z]=T(A);x=un(x);y=un(sub(y,sc(x,dot(x,y))));z=un(sub(sub(z,sc(x,dot(x,z))),sc(y,dot(y,z))));let Q=T([x,y,z]);return det(Q)<0?Q.map(r=>sc(r,-1)):Q}
function polar(A){let X=A.map(r=>sc(r,1/max(A)));for(let k=0;k<50;k++){let d=det(X);if(!d||!Number.isFinite(d))return null;let invT=[cross(X[1],X[2]),cross(X[2],X[0]),cross(X[0],X[1])].map(r=>sc(r,1/d));let Y=X.map((r,i)=>r.map((x,j)=>(x+invT[i][j])/2));let e=err(X,Y);X=Y;if(e<1e-14)break}return X}
function special(A,tag,F=x=>x){if(tag!=="left"&&tag!=="right")return null;let J=A=>A.slice().reverse().map(r=>r.slice().reverse());let U=tag==="left"?A:J(T(A)),rows=U.map(r=>r.map(F));let N=rows.map(r=>norm(r));if(N.some(n=>!Number.isFinite(n)||n<=1e-30)||Math.min(...N)/Math.max(...N)<1e-5)return null;
 // normalize all rows before cross, then use proper orientation with positive first diagonal
 let p=rows.map((r,i)=>r.map(x=>F(x/N[i]))),s=cross(p[1],p[2]).map(F),l=norm(s);if(l<1e-3)return null;
 let r0=s.map(x=>F(x/l)),r2=p[2],r1=un(cross(r2,r0).map(F)).map(F);
 if(dot(p[0],r0)<1e-3)return null;let Q=[r0,r1,r2],B=MM(rows,T(Q)),tri=Math.max(Math.abs(B[1][0]),Math.abs(B[2][0]),Math.abs(B[2][1]))/Math.max(...N);
 if(tri>1e-5||err(MM(Q,T(Q)),I())>1e-5||B.some((r,i)=>r[i]<=0))return null;
 return tag==="left"?Q:J(T(Q))}
let rows={},data=[],wrongMeta={accepted:0,total:0,bad:0,maxError:0};
for(let family of ["left diagonal","left shear","right shear","near singular","reflection","unknown mixed","uniform rotation"]){for(let i=0;i<1600;i++){let Q=rotation(),D=[.2+3*rr(),.2+3*rr(),.2+3*rr()],U=[[D[0],R()*2,R()*2],[0,D[1],R()*2],[0,0,D[2]]],tag="left",A;
if(family==="left diagonal")U=U.map((r,i)=>r.map((x,j)=>i===j?x:0));
if(family==="uniform rotation")U=I();
if(family==="near singular"){U[1][1]=10**(-2-10*rr());U[1][2]=1; if(i%2===0)U[0][0]=10**(-6-6*rr());}
if(family==="reflection")U[0][0]*=-1;
if(family==="right shear"){A=MM(Q,U);tag="right"}else A=MM(U,Q);
if(family==="unknown mixed"){A=MM(MM(U,Q),[[1,R(),R()],[0,1,R()],[0,0,1]]);tag="unknown"}
data.push({family,Q,A,tag,U});
}}
for(let {family,Q,A,tag,U} of data){let t=rows[family]??={n:0,accepted:0,guardF32Accepted:0,maxCandidate:0,maxCandidateF32:0,maxRQ:0,maxQR:0,sumPolar:0,sumGodot:0,polarFinite:0,godotFinite:0,sumCandidate:0,maxOrth:0,maxKnownFactorSolve:0,acceptedErrorsOver1eMinus3:0};let g=godot(A),p=polar(A),q=qr(A),r=rq(A),h=special(A,tag),h32=special(A,tag,Math.fround);t.n++;if(tag==="left"&&family!=="reflection"){let K=[[],[],[]];for(let j=0;j<3;j++)for(let i=2;i>=0;i--){let w=A[i][j];for(let k=i+1;k<3;k++)w-=U[i][k]*K[k][j];K[i][j]=w/U[i][i]}t.maxKnownFactorSolve=Math.max(t.maxKnownFactorSolve,err(K,Q))}else if(tag==="right"){let K=[[],[],[]];for(let i=0;i<3;i++)for(let j=0;j<3;j++){let w=A[i][j];for(let k=0;k<j;k++)w-=K[i][k]*U[k][j];K[i][j]=w/U[j][j]}t.maxKnownFactorSolve=Math.max(t.maxKnownFactorSolve,err(K,Q))}if(family==="left shear"||family==="right shear"){wrongMeta.total++;let w=special(A,tag==="left"?"right":"left");if(w){wrongMeta.accepted++;let e=err(w,Q);wrongMeta.maxError=Math.max(e,wrongMeta.maxError);wrongMeta.bad+=+(e>1e-3)}}
if(p&&Number.isFinite(frob(p))){t.sumPolar+=frob(diff(p,Q))**2;t.polarFinite++}if(Number.isFinite(frob(g))){t.sumGodot+=frob(diff(g,Q))**2;t.godotFinite++}t.maxRQ=Math.max(t.maxRQ,r?err(r.Q,Q):0);t.maxQR=Math.max(t.maxQR,q?err(q.Q,Q):0);
if(h){t.accepted++;t.maxCandidate=Math.max(t.maxCandidate,err(h,Q));t.sumCandidate+=frob(diff(h,Q))**2;t.maxOrth=Math.max(t.maxOrth,err(MM(h,T(h)),I()))}
if(h32){t.guardF32Accepted++;let z=err(h32,Q);t.maxCandidateF32=Math.max(t.maxCandidateF32,z);t.acceptedErrorsOver1eMinus3+=+(z>1e-3)}
}
for(let t of Object.values(rows)){t.rmsPolar=t.polarFinite?Math.sqrt(t.sumPolar/t.polarFinite):null;t.rmsGodot=t.godotFinite?Math.sqrt(t.sumGodot/t.godotFinite):null;t.rmsCandidate=t.accepted?Math.sqrt(t.sumCandidate/t.accepted):null;delete t.sumPolar;delete t.sumGodot;delete t.sumCandidate}
return {rows,wrongMeta}
}
console.log(JSON.stringify([run(8172389),run(4897231)],null,2));