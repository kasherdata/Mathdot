const TAU=2*Math.PI;
function rng(s){return ()=>((s=Math.imul(s,1664525)+1013904223|0)>>>0)/4294967296}
function gauss(r){return Math.sqrt(-2*Math.log(Math.max(1e-12,r())))*Math.cos(TAU*r())}
function sample(r,f,cell){let a=r()<(.36+.17*cell)?0:1,ang=r()*TAU,x=gauss(r)*.045,y=gauss(r)*.045,s=.055+.08*r(),m=.2+.6*r();
if(f===0){x+=a?.22:-.20;m=a?.18+.12*r():.75+.23*r();s=a?.12:.055}
if(f===1){x+=a?.14:-.14;m=.4+.2*r();s=a?.18:.05}
if(f===2){x+=a?.23:-.23;m=a?.8:.25;y+=r()<.5?-.23:.23;s=.045}
if(f===3){x+=.32*Math.cos(ang);y+=.32*Math.sin(ang);m=.3+.5*r();s=.035+.02*r()}
if(f===4){x+=gauss(r)*.10;y+=gauss(r)*.07;m=.6+.1*r();s=.13+.03*r()}
if(f===5){x+=a?.15:-.15;m=.2+.75*r();s=.03+.22*r()}
return {x,y,s,m,a}}
function density(x,y,mu,nu,xx,xy,yy){let d=xx*yy-xy*xy;return Math.exp(-.5*(yy*(x-mu)**2-2*xy*(x-mu)*(y-nu)+xx*(y-nu)**2)/d)/(TAU*Math.sqrt(d))}
function moments(p,weighted,cls=-1){let b=[0,0,0,0,0,0],area=0,meanA=0;for(let q of p){if(cls!==-1&&q.a!==cls)continue;let w=weighted?q.m:1;let v=q.s*q.s;area++;meanA+=q.m;let a=[1,q.x,q.y,q.x*q.x+v,q.x*q.y,q.y*q.y+v];for(let i=0;i<6;i++)b[i]+=w*a[i]/p.length}return {b,area:area/p.length,meanA:meanA/p.length}}
function mix(a,b,t){return a.map((v,i)=>v*(1-t)+b[i]*t)}
function decode(b,x,y){let [w,X,Y,XX,XY,YY]=b;if(w<1e-12)return 0;let u=X/w,v=Y/w;return w*density(x,y,u,v,Math.max(1e-12,XX/w-u*u),XY/w-u*v,Math.max(1e-12,YY/w-v*v))}
function naive(p){let o=[0,0,0,0];for(let q of p){o[0]+=q.x/p.length;o[1]+=q.y/p.length;o[2]+=q.s/p.length;o[3]+=q.m/p.length}return o}
function prepare(p){let U=moments(p,false),J=moments(p,true);return [naive(p),U.b.slice(1).concat([U.meanA]),J.b,...[0,1].map(c=>moments(p,true,c).b)]}
function evaluate(A,B,t,x,y){let a=A.map((v,i)=>mix(v,B[i],t));let [u,v,s,m]=a[0];let [X,Y,XX,XY,YY,M]=a[1];let lean=M*density(x,y,X,Y,XX-X*X,XY-X*Y,YY-Y*Y);return [m*density(x,y,u,v,s*s,0,s*s),lean,decode(a[2],x,y),decode(a[3],x,y)+decode(a[4],x,y)]}
function truth(p,x,y){let v=0;for(let q of p)v+=q.m*density(x,y,q.x,q.y,q.s*q.s,0,q.s*q.s)/p.length;return v}
function run(seed,N){let r=rng(seed),rows=[];for(let f=0;f<6;f++){let sq=[0,0,0,0],ts=[0,0,0,0],peak=[0,0,0,0],energy=0,n=0,tn=0,bad=0;for(let j=0;j<N;j++){let p=[0,1].map(c=>Array.from({length:256},()=>sample(r,f,c))),A=p.map(prepare);let phi=r()*TAU,rad=.04+.5*r(),dx=(r()-.5)*.2,dy=(r()-.5)*.2,pre=null,refPrev=0;for(let k=0;k<20;k++){let t=k/19,x=rad*Math.cos(phi)+dx*t,y=rad*Math.sin(phi)+dy*t,ref=(1-t)*truth(p[0],x,y)+t*truth(p[1],x,y),out=evaluate(A[0],A[1],t,x,y);energy+=ref*ref;n++;if(pre)tn++;for(let i=0;i<4;i++){let e=out[i]-ref;if(!Number.isFinite(out[i])||out[i]<0)bad++;sq[i]+=e*e;peak[i]=Math.max(peak[i],Math.abs(e));if(pre)ts[i]+=(out[i]-pre[i]-(ref-refPrev))**2}pre=out;refPrev=ref}}rows.push({f,n,tn,bad,rms:sq.map(v=>Math.sqrt(v/n)),relative:sq.map(v=>Math.sqrt(v/energy)),temporal:ts.map(v=>Math.sqrt(v/tn)),peak})}return rows}
let out={methods:["naive4","unweighted6_LEANlike","joint6","joint12_authored_class"],train:run(777613,40),holdout:run(1531791,120)};console.log(JSON.stringify(out,null,2));if(out.holdout.some(r=>r.bad))process.exitCode=1;
