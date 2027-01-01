"use strict";
// Synthetic two-bone authored tubes only; not generic skinning replacement.
const PI=Math.PI,add=(a,b)=>a.map((x,i)=>x+b[i]),sub=(a,b)=>a.map((x,i)=>x-b[i]),mul=(a,s)=>a.map(x=>x*s),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),norm=a=>Math.sqrt(dot(a,a)),unit=a=>mul(a,1/norm(a)),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const rot=(v,u,a)=>add(add(mul(v,Math.cos(a)),mul(cross(u,v),Math.sin(a))),mul(u,dot(u,v)*(1-Math.cos(a))));
const qmul=(a,b)=>[a[0]*b[0]-dot(a.slice(1),b.slice(1)),...add(add(mul(b.slice(1),a[0]),mul(a.slice(1),b[0])),cross(a.slice(1),b.slice(1)))],conj=q=>[q[0],...mul(q.slice(1),-1)],qrot=(q,v)=>qmul(qmul(q,[0,...v]),conj(q)).slice(1);
const ex=[1,0,0],origin=[0,0,0],smooth=t=>t*t*(3-2*t),w=(t,shape)=>shape===0?t:shape===1?smooth(t):t*t*t*(10-15*t+6*t*t);
function simpson(u,a,L,t,shape,N=256){let s=origin;for(let k=0;k<=N;k++)s=add(s,mul(rot(ex,u,a*w(t*k/N,shape)),k===0||k===N?1:k%2?4:2));return mul(s,L*t/(3*N))}
const GX=[.0694318442029737,.330009478207572,.669990521792428,.930568155797026],GW=[.173927422568727,.326072577431273,.326072577431273,.173927422568727];
function gauss(u,a,L,t,sh){let s=origin;for(let k=0;k<4;k++)s=add(s,mul(rot(ex,u,a*w(t*GX[k],sh)),GW[k]));return mul(s,L*t)}
function arcCenter(u,a,L,t){let x=a*t,si=Math.abs(x)<1e-4?1-x*x/6+x**4/120:Math.sin(x)/x,co=Math.abs(x)<1e-4?x/2-x**3/24+x**5/720:2*Math.sin(x/2)**2/x,pa=mul(u,dot(u,ex));return mul(add(add(pa,mul(sub(ex,pa),si)),mul(cross(u,ex),co)),L*t)}
function hermite(t,L,end,d){let t2=t*t,t3=t2*t;return add(add(mul(ex,L*(t3-2*t2+t)),mul(end,-2*t3+3*t2)),mul(d,L*(t3-t2)))}
function dq(p,u,a,trans,W){let q=[Math.cos(a/2),...mul(u,Math.sin(a/2))],d=mul(qmul([0,...trans],q),.5),r=add([1-W,0,0,0],mul(q,W)),l=norm(r);r=mul(r,1/l);let dual=mul(d,W/l);return add(qrot(r,p),mul(qmul(dual,conj(r)).slice(1),2))}
let seed=217249,rnd=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/2**32);
const methods=["LBS","DQS","centerline_CoR","Hermite","Gauss4","threshold_hybrid","static_specialists"];
let timingRings=[],stats={},precision=0,routes={lbs:0,twist:0,arc:0,gauss:0};function tally(f,e){let z=stats[f]??={n:0,sq:methods.map(()=>0),worst:methods.map(()=>0),motion:methods.map(()=>0),tn:0};z.n++;for(let i=0;i<methods.length;i++){z.sq[i]+=dot(e[i],e[i]);z.worst[i]=Math.max(z.worst[i],norm(e[i]))}return z}
for(let family of ["bend","twist","combined","linear_authored"]){for(let n=0;n<18;n++){let u=unit(family==="bend"?[0,rnd()-.5,rnd()-.5]:family==="twist"?[1,0,0]:[.35+rnd(),rnd()-.5,rnd()-.5]),L=.25+1.5*rnd(),R=.035+.2*rnd(),shape=n%3,amp=.2+2.7*rnd(),prev=[];
for(let frame=0;frame<13;frame++){let a=amp*Math.sin(frame*PI/12),end=simpson(u,a,L,1,shape),trans=sub(end,rot([L,0,0],u,a)),d=rot(ex,u,a);precision=Math.max(precision,norm(sub(end,simpson(u,a,L,1,shape,512))));
for(let j=0;j<9;j++){let t=j/8;timingRings.push({family,u,a,L,t,shape,end,corr:sub(end,gauss(u,a,L,1,shape))});routes[family==="linear_authored"?"lbs":family==="twist"?"twist":shape===0?"arc":"gauss"]++;let W=w(t,shape),refC=simpson(u,a,L,t,shape),hc=hermite(t,L,end,d),gc=add(gauss(u,a,L,t,shape),mul(sub(end,gauss(u,a,L,1,shape)),t));if(j===3)precision=Math.max(precision,norm(sub(refC,simpson(u,a,L,t,shape,512))));let c=[t*L,0,0],lc=add(mul(c,1-W),mul(add(rot(c,u,a),trans),W));
for(let k=0;k<8;k++){let ph=k*PI/4,off=[0,R*Math.cos(ph),R*Math.sin(ph)],p=add(c,off),offs=rot(off,u,a*W),lbs=add(mul(p,1-W),mul(add(rot(p,u,a),trans),W)),ref=family==="linear_authored"?lbs:add(refC,offs),h=add(hc,offs),g=add(gc,offs),r=[lbs,dq(p,u,a,trans,W),add(lc,offs),h,g,family==="linear_authored"?lbs:Math.abs(a)>.8?g:h,family==="linear_authored"?lbs:family==="twist"?add(c,offs):shape===0?add(arcCenter(u,a,L,t),offs):g],e=r.map(x=>sub(x,ref)),z=tally(family,e),idx=j*8+k;
if(frame){z.tn++;for(let i=0;i<methods.length;i++)z.motion[i]+=dot(sub(e[i],prev[idx][i]),sub(e[i],prev[idx][i]))}prev[idx]=e;
}}}}}
for(let z of Object.values(stats)){z.rmse=z.sq.map(x=>Math.sqrt(x/z.n));z.temporal=z.motion.map(x=>Math.sqrt(x/z.tn));}
// Compare per-ring center computation with pose-level common correction already prepared.
// No mesh shader, weights or vertex rotation included. Common LBS authored cases removed.
let rr=timingRings.filter(z=>z.family!=="linear_authored"),sink=0,timings={gauss:[],specialists:[]};
function center(z,route){if(route){if(z.family==="twist")return [z.L*z.t,0,0];if(z.shape===0)return arcCenter(z.u,z.a,z.L,z.t);}return add(gauss(z.u,z.a,z.L,z.t,z.shape),mul(z.corr,z.t))}
for(let rep=0;rep<6;rep++)for(let route of (rep%2?[true,false]:[false,true])){let start=performance.now();for(let round=0;round<30;round++)for(let z of rr)sink+=center(z,route)[0];timings[route?"specialists":"gauss"].push(performance.now()-start)}
let median={};for(let [k,v] of Object.entries(timings)){let x=v.slice(1).sort((a,b)=>a-b);median[k]=x[2]}
console.log(JSON.stringify({methods,stats,precision,routes,timing:{ringQueriesPerBatch:rr.length*30,timings,median,sink}},null,2));
