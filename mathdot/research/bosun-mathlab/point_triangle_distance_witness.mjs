// Original AI-agent-authored synthetic point-triangle QA witness, v1.0.
// Reference: David Eberly, https://www.geometrictools.com/Documentation/DistancePoint3Triangle3.pdf
// Run: node point_triangle_distance_witness.mjs (no dependencies).
// Distances and errors reported in local grid units; timers are hosted JS only.
// The candidate is NOT a certified closest-feature predicate. See mode 8.
function run(seed=0x6a91f0e3){
const reps=1600;let rng=seed>>>0;function R(n){rng^=rng<<13;rng^=rng>>>17;rng^=rng<<5;return (rng>>>0)%n}
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],typeof a[0]==="bigint"?0n:0), sub=(a,b)=>a.map((x,i)=>x-b[i]), cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const permutations=[[0,1,2],[0,2,1],[1,0,2],[1,2,0],[2,0,1],[2,1,0]];
function oracle(P,V){ // constrained quadratic, exact integer inputs; rational points and squared distances
 const p=P.map(BigInt),t=V.map(v=>v.map(BigInt)),a=t[0],u=sub(t[1],a),v=sub(t[2],a),w=sub(p,a),uu=dot(u,u),uv=dot(u,v),vv=dot(v,v),uw=dot(u,w),vw=dot(v,w),d=uu*vv-uv*uv;
 let best=null;function offer(q,den){const rr=q.map((x,i)=>x-den*p[i]),num=dot(rr,rr),dd=den*den;if(!best||num*best.dd<best.num*dd)best={num,dd,q,den}}
 if(d>0n){const s=uw*vv-vw*uv,t=vw*uu-uw*uv;if(s>=0n&&t>=0n&&s+t<=d)offer(a.map((x,i)=>x*d+s*u[i]+t*v[i]),d)}
 for(let i=0;i<3;i++){const a=t[i],e=sub(t[(i+1)%3],a),len=dot(e,e),d=dot(sub(p,a),e);if(len===0n||d<=0n)offer(a,1n);else if(d>=len)offer(t[(i+1)%3],1n);else offer(a.map((x,i)=>x*len+d*e[i]),len)}
 return {distance:Math.sqrt(Number(best.num)/Number(best.dd)),point:best.q.map(x=>Number(x)/Number(best.den)),faceExact:d>0n&&uw*vv-vw*uv>0n&&vw*uu-uw*uv>0n&&(uw*vv-vw*uv)+(vw*uu-uw*uv)<d}
}
function trial(p,V,baseline){let T=V.slice();if(!baseline)T.sort((a,b)=>a[0]-b[0]||a[1]-b[1]||a[2]-b[2]);const a=T[0],U=sub(T[1],a),W=sub(T[2],a),Q=sub(p,a);let scale=baseline?1:Math.max(...U.map(Math.abs),...W.map(Math.abs));if(scale===0)return {point:a,local:[0,0,0],origin:a,distance:Math.hypot(...Q),face:false};if(!baseline)scale=2**Math.floor(Math.log2(scale));
 const u=U.map(x=>x/scale),v=W.map(x=>x/scale),q=Q.map(x=>x/scale),n=cross(u,v);let s,t,d=dot(n,n);
 if(baseline){let uu=dot(u,u),uv=dot(u,v),vv=dot(v,v),uw=dot(u,q),vw=dot(v,q);d=uu*vv-uv*uv;s=(uw*vv-vw*uv)/d;t=(vw*uu-uw*uv)/d}
 else{ // normal projection + oriented areas, no Gram determinant subtraction
 const h=dot(q,n)/d,r=q.map((x,i)=>x-h*n[i]);
 s=dot(cross(r,v),n)/d;t=dot(cross(u,r),n)/d
 }
 function result(r,face=false){return {point:r.map((x,i)=>a[i]+x*scale),local:r.map((x,i)=>x*scale),origin:a,distance:Math.hypot(...sub(q,r))*scale,face}}
 if(d>0&&s>=0&&t>=0&&s+t<=1){if(!baseline){let h=dot(q,n)/d;return result(q.map((x,i)=>x-h*n[i]),s>0&&t>0&&s+t<1)}return result(u.map((x,i)=>s*x+t*v[i]),s>0&&t>0&&s+t<1)}
 let best=null;for(let [x,y] of [[[0,0,0],u],[u,v],[v,[0,0,0]]]){const e=sub(y,x),l=dot(e,e),h=l===0?0:Math.max(0,Math.min(1,dot(sub(q,x),e)/l)),r=x.map((z,i)=>z+h*e[i]),z=result(r);if(!best||z.distance<best.distance)best=z}return best;
}
let groups={},worst=[],start=Date.now(),timing=[0,0,0],precisionLost=0;
for(let k=0;k<reps;k++){
 const mode=k%10, s=2**(R(81)-40),offs=R(3)===0?2**(R(13)+40):0;
 let T,P,L=2**(20+R(12));const rand=()=>R(2001)-1000;
 if(mode===0){T=[[0,0,0],[rand(),rand(),rand()],[rand(),rand(),rand()]];P=[rand(),rand(),rand()]}
 if(mode===1){T=[[0,0,0],[L,L,0],[L,L+1,0]];P=[L/2,L/2+1, R(2)]}
 if(mode===2){T=[[0,0,0],[L,L,0],[L,L+1,0]];P=[L-4,L-3,0]}
 if(mode===3){T=[[0,0,0],[L,2*L,3*L],[L/2,L,1.5*L]];P=[L/2+17,L-8,1.5*L+3]}
 if(mode===4){let a=[rand(),rand(),rand()];T=[a,a.slice(),a.slice()];P=[rand(),rand(),rand()]}
 if(mode===5){T=[[0,0,0],[L,L,0],[L,L+1,1]];P=[L/2,L/2,1]}
 if(mode===6){T=[[0,0,0],[L,L,0],[L,L+32,0]];P=[L/2,L/2+8,R(7)-3]}
 if(mode===7){T=[[0,0,0],[L,2*L,L],[L+16,2*L-16,L+16]];P=[L/2+4,L-4,L/2+4]}
 if(mode===8){T=[[0,0,0],[4*L,4*(L+1),4*(L+2)],[4*(L-1),4*L,4*(L+1)]];P=[2*L-1+3,2*L+1-6,2*L+3+3]}
 if(mode===9){T=[[0,0,0],[L,L,0],[L,L+1,0]];P=[L/2,L/2+1,0]}
 // Dyadic scaled translated inputs. Offset is a power of two in local grid units.
 const O=mode===9?[2**54,-(2**54),2**54]:[offs,-offs,offs/2],world=v=>v.map((x,i)=>(x+O[i])*s),back=v=>v.map((x,i)=>x/s-O[i]);let vw=T.map(world),pw=world(P),Ta=vw.map(back),Pa=back(pw);
 if(Ta.some((a,i)=>a.some((x,j)=>x!==T[i][j]))||Pa.some((x,i)=>x!==P[i]))precisionLost++;
 let t0=Date.now(),o=oracle(Pa,Ta);timing[0]+=Date.now()-t0;let g=groups[mode]??={n:0,baseFail:0,newFail:0,basePerm:0,newPerm:0,baseD:0,newD:0,basePoint:0,newPoint:0,baseLocalResidual:0,newLocalResidual:0,baseFaceMismatch:0,newFaceMismatch:0};g.n++;
 let scale=Math.max(1,...Ta.flatMap(v=>sub(v,Ta[0]).map(Math.abs))), ds=[],ps=[];
 for(let opt of [true,false]){let tmp=Date.now(),dmax=0,pmax=0,localmax=0,faceMismatch=false,min=Infinity,max=-Infinity;
 for(let perm of permutations){let z=trial(pw,perm.map(i=>vw[i]),opt),d=z.distance/s,de=Math.abs(d-o.distance),q=back(z.point),pe=Math.hypot(...sub(q,o.point));faceMismatch ||= z.face!==o.faceExact;const lp=z.local.map((x,i)=>x/s+back(z.origin)[i]),le=Math.hypot(...sub(lp,o.point));localmax=Math.max(localmax,le);dmax=Math.max(dmax,de);pmax=Math.max(pmax,pe);min=Math.min(min,d);max=Math.max(max,d)}
 timing[opt?1:2]+=Date.now()-tmp;
 const pref=opt?"base":"new";if(faceMismatch)g[pref+"FaceMismatch"]++;g[pref+"D"]=Math.max(g[pref+"D"],dmax);g[pref+"Point"]=Math.max(g[pref+"Point"],pmax);g[pref+"LocalResidual"]=Math.max(g[pref+"LocalResidual"],localmax);if(dmax>1e-5)g[pref+"Fail"]++;if(max-min>1e-5)g[pref+"Perm"]++;ds.push(dmax);ps.push(pmax)}
 if(ds[0]>1e-5&&ds[1]<1e-5&&worst.length<3)worst.push({mode,L,s,offs,T:Ta,P:Pa,oracle:o,ds,ps})
}
return {seed,reps,groups,precisionLost,timing,ms:Date.now()-start,worst}
}
console.log(JSON.stringify([run(),run(0xd03e51a9)],null,2));
