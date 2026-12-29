// Broad-phase conservative bounds for linearly moving finite segment (bilinear patch).
const add=(a,b)=>a.map((x,i)=>x+b[i]),sub=(a,b)=>a.map((x,i)=>x-b[i]),mul=(a,s)=>a.map(x=>x*s),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),norm=a=>Math.hypot(...a),unit=a=>mul(a,1/norm(a)),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],lerp=(a,b,t)=>add(mul(a,1-t),mul(b,t));
const sq=x=>x*x;
function seg2(p,a,b){let v=sub(b,a),d=dot(v,v),t=d>0?Math.max(0,Math.min(1,dot(sub(p,a),v)/d)):0;return sq(norm(sub(p,add(a,mul(v,t)))))}
function tri2(p,a,b,c){
 let v=sub(b,a),w=sub(c,a),n=cross(v,w),nn=dot(n,n);
 if(nn>1e-22){let h=dot(sub(p,a),n),q=sub(p,mul(n,h/nn)),r=sub(q,a),vv=dot(v,v),ww=dot(w,w),vw=dot(v,w),rv=dot(r,v),rw=dot(r,w),det=vv*ww-vw*vw;
  if(det>1e-22){let u=(rv*ww-rw*vw)/det,t=(rw*vv-rv*vw)/det;if(u>=0&&t>=0&&u+t<=1)return h*h/nn}
 }
 return Math.min(seg2(p,a,b),seg2(p,b,c),seg2(p,c,a))
}
function hull2(p,C){
 let [a,b,c,d]=C,ab=sub(b,a),ac=sub(c,a),ad=sub(d,a),r=sub(p,a),det=dot(ab,cross(ac,ad));
 if(Math.abs(det)>1e-12){let u=dot(r,cross(ac,ad))/det,v=dot(ab,cross(r,ad))/det,w=dot(ab,cross(ac,r))/det;if(u>=0&&v>=0&&w>=0&&u+v+w<=1)return 0}
 return Math.min(tri2(p,a,b,c),tri2(p,a,b,d),tri2(p,a,c,d),tri2(p,b,c,d))
}
function axisFrame(axis){let z=unit(axis),a=Math.abs(z[0])<.8?[1,0,0]:[0,1,0],x=unit(cross(z,a)),y=cross(z,x);return [x,y,z]}
function box(C,basis){let v=C.map(p=>basis.map(a=>dot(a,p))),lo=[0,1,2].map(i=>Math.min(...v.map(p=>p[i]))),hi=[0,1,2].map(i=>Math.max(...v.map(p=>p[i])));return {basis,lo,hi}}
function box2(p,B){return B.basis.reduce((s,a,i)=>{let v=dot(a,p);return s+sq(Math.max(B.lo[i]-v,0,v-B.hi[i]))},0)}
function patch(C,u,t){return lerp(lerp(C[0],C[1],u),lerp(C[2],C[3],u),t)}
function prepare(C){
 let D=sub(add(C[0],C[3]),add(C[1],C[2])),d=norm(D);
 let long=add(sub(C[1],C[0]),sub(C[3],C[2]));if(norm(long)<1e-9)long=sub(C[1],C[0]);
 let A=box(C,[[1,0,0],[0,1,0],[0,0,1]]),O=box(C,axisFrame(long));
 let frame=d>1e-9?axisFrame(D):null,T=[];
 if(frame){
  let z=frame[2],proj=p=>sub(p,mul(z,dot(z,p))),globalLo=Math.min(...C.map(p=>dot(z,p))),globalHi=Math.max(...C.map(p=>dot(z,p)));
  for(let tri of [[C[0],C[1],C[3]],[C[0],C[2],C[3]]]){
   let P=tri.map(proj),lo=Math.max(globalLo,Math.min(...tri.map(p=>dot(z,p)))-d/4),hi=Math.min(globalHi,Math.max(...tri.map(p=>dot(z,p))));
   T.push({P,lo,hi})
  }
  return {A,O,D:d,T,z,B:box(C,frame)}
 }
 return {A,O,D:d,T,z:null,B:null}
}
function prism2(p,P){
 if(!P.z)return 0;
 let h=dot(P.z,p),v=sub(p,mul(P.z,h));
 return Math.min(...P.T.map(t=>tri2(v,...t.P)+sq(Math.max(t.lo-h,0,h-t.hi))))
}
function linearApprox2(p,C,d){return Math.max(0,Math.sqrt(Math.min(tri2(p,C[0],C[1],C[3]),tri2(p,C[0],C[2],C[3])))-d/4)**2}
function oracle(C,p,r){
 // Independent subdividing rectangle; bilinear image lies in corners' AABB.
 // If a sampled point lies inside query sphere, definite witness.
 // Otherwise all cells must be excluded by AABB; finite budget UNKNOWN.
 let todo=[[0,1,0,1,0]],n=0,unknown=false;
 while(todo.length){let [u,v,s,t,dep]=todo.pop();n++;
  let co=[patch(C,u,s),patch(C,v,s),patch(C,u,t),patch(C,v,t)],B=box(co,[[1,0,0],[0,1,0],[0,0,1]]);
  if(box2(p,B)>r*r+1e-12)continue;
  if(co.some(q=>norm(sub(q,p))<=r)||norm(sub(patch(C,(u+v)/2,(s+t)/2),p))<=r)return {kind:"hit",n};
  if(dep===9||n>20000){unknown=true;continue}
  let m=(u+v)/2,l=(s+t)/2;todo.push([u,m,s,l,dep+1],[m,v,s,l,dep+1],[u,m,l,t,dep+1],[m,v,l,t,dep+1]);
 }
 return {kind:unknown?"unknown":"clear",n}
}
function rng(seed){let x=seed|0;return()=>{x^=x<<13;x^=x>>>17;x^=x<<5;return(x>>>0)/4294967296}}
function make(seed,family){
 let r=rng(seed),a=[0,0,0],b=[2+.5*r(),.1*r(),.1*r()],c,d;
 if(family==="translation"){c=[.2*r(),.8*r(),.4*r()];d=add(b,c)}
 else if(family==="small"){c=[.2*r(),.8*r(),.4*r()];d=add(add(b,c),[(r()-.5)*.1,(r()-.5)*.1,(r()-.5)*.1])}
 else if(family==="twist"){c=[.2*r(),1+r(),.4*r()];d=[2*r(),1+r(),1+2*r()]}
 else {c=[.4*r(),1+r(),.3*r()];d=[1+r(),1+r(),.02*r()]}
 // Rotate entire object non-axis-aligned via random orthonormal frame.
 let F=axisFrame([.2+r(),.2+r(),.2+r()]);
 return [a,b,c,d].map(p=>F.reduce((s,v,i)=>add(s,mul(v,p[i])),[0,0,0]))
}
function splitC(C){let m0=lerp(C[0],C[2],.5),m1=lerp(C[1],C[3],.5);return [[C[0],C[1],m0,m1],[m0,m1,C[2],C[3]]]}
function test(){
 let out=[];
 for(let fam of ["translation","small","twist","flat"]){
  let stat={fam,queries:0,hit:0,clear:0,unknown:0,structures:0,oracleWork:0,falseReject:0,reject:{aabb:0,obb:0,hull:0,iso:0,warpBox:0,prism:0,combined:0},extraPrismVsHull:0,extraPrismVsIso:0,prismEligible:0,splitGate:0,splitHullReject:0,splitAABBReject:0,splitOBBReject:0,splitHullExtraOracleWork:0,splitAABBExtraOracleWork:0,splitOBBExtraOracleWork:0,baseHullNarrowWork:0,baseHullNarrowCount:0,prismExtraAfterOBB:0,obbRemain:0};
  for(let seed=1;seed<=20;seed++){
   let C=make(seed*739,fam),P=prepare(C),r=rng(seed*1999),A=P.A,S=splitC(C),SP=S.map(prepare);stat.structures++;if(P.z)stat.prismEligible++;
   for(let i=0;i<100;i++){
    let radius=.03+.25*r(),p;
    if(i%5===0){let q=patch(C,r(),r()),v=unit([r()-.5,r()-.5,r()-.5]);p=add(q,mul(v,radius*.99*r()))}
    else{p=A.lo.map((v,j)=>v-.3+r()*(A.hi[j]-v+.6))}
    let truth=oracle(C,p,radius);stat[truth.kind]++;stat.queries++;stat.oracleWork+=truth.n;
    let vals={aabb:box2(p,P.A),obb:box2(p,P.O),hull:hull2(p,C),iso:linearApprox2(p,C,P.D),warpBox:P.B?box2(p,P.B):0,prism:prism2(p,P)};
    vals.combined=Math.max(vals.hull,vals.iso,vals.prism);
    let reject={};for(let [k,v] of Object.entries(vals)){let no=v>radius*radius+1e-10;reject[k]=no;stat.reject[k]+=no;if(no&&truth.kind==="hit")stat.falseReject++}
    if(!reject.obb){stat.obbRemain++;stat.prismExtraAfterOBB+=reject.prism}
    if(!reject.hull){stat.baseHullNarrowWork+=truth.n;stat.baseHullNarrowCount++;
     if(P.D/4>radius*.5){stat.splitGate++;
      let sh=S.every(Q=>hull2(p,Q)>radius*radius+1e-10),sa=SP.every(Q=>box2(p,Q.A)>radius*radius+1e-10),so=SP.every(Q=>box2(p,Q.O)>radius*radius+1e-10);
      if((sh||sa||so)&&truth.kind==="hit")stat.falseReject++;
      stat.splitHullReject+=sh;stat.splitAABBReject+=sa;stat.splitOBBReject+=so;
      if(sh)stat.splitHullExtraOracleWork+=truth.n;if(sa)stat.splitAABBExtraOracleWork+=truth.n;if(so)stat.splitOBBExtraOracleWork+=truth.n;
     }
    }
    stat.extraPrismVsHull+=reject.prism&&!reject.hull;stat.extraPrismVsIso+=reject.prism&&!reject.iso;
   }
  }
  out.push(stat)
 }
 return out
}
console.log(JSON.stringify(test(),null,2));
