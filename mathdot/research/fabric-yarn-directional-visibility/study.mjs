const N=36,TAU=2*Math.PI,dirs=16;
const profiles=[{name:"shallow-smooth",a:.025,p:3,ratio:.8},{name:"medium-plain",a:.095,p:5,ratio:1},{name:"raised-rib",a:.22,p:8,ratio:.65}];
const hfun=(p,x,y)=>{let u=TAU*x,v=TAU*y;let w=(.5+.5*Math.cos(2*u))**p.p, f=(.5+.5*Math.cos(2*v))**p.p;let a=p.a*w*(.65+.35*Math.cos(u)*Math.cos(v)), b=p.a*p.ratio*f*(.65-.35*Math.cos(u)*Math.cos(v));return .5*(a+b+Math.sqrt((a-b)**2+(.015*p.a)**2));};
function data(p,phi){let rows=[],cx=Math.cos(phi),sy=Math.sin(phi),eps=1e-5;
for(let j=0;j<N;j++)for(let i=0;i<N;i++){let x=(i+.5)/N,y=(j+.5)/N,z=hfun(p,x,y),gx=(hfun(p,x+eps,y)-hfun(p,x-eps,y))/(2*eps),gy=(hfun(p,x,y+eps)-hfun(p,x,y-eps))/(2*eps),g=gx*cx+gy*sy,nz=1/Math.sqrt(1+gx*gx+gy*gy),nh=-g*nz, H=Math.max(0,g);for(let k=1;k<=N*3;k++){let t=k/(N*2);H=Math.max(H,(hfun(p,x+t*cx,y+t*sy)-z)/t)}rows.push({H,nz,nh})}
rows.sort((a,b)=>a.H-b.H);let pre=[{nh:0,nz:0}];for(let r of rows)pre.push({nh:pre.at(-1).nh+r.nh/N/N,nz:pre.at(-1).nz+r.nz/N/N});return {rows,pre};}
function prefix(d,s){let lo=0,hi=d.rows.length;while(lo<hi){let m=(lo+hi)>>1;if(d.rows[m].H<=s)lo=m+1;else hi=m;}return d.pre[lo];}
function evalExact(d,theta){let s=Math.tan(theta),p=prefix(d,s);return p.nh*Math.cos(theta)+p.nz*Math.sin(theta)}
function evalDirect(d,theta,shadow=true){let s=Math.tan(theta),c=Math.cos(theta),si=Math.sin(theta),q=0;for(let r of d.rows)if(!shadow||r.H<=s)q+=Math.max(0,r.nh*c+r.nz*si);return q/d.rows.length;}
function momentKnots(d,m){let a=[0];for(let k=1;k<m-1;k++){const h=d.rows[Math.floor(k/(m-1)*(d.rows.length-1))].H;if(h>a.at(-1)+1e-12)a.push(h);}if(d.rows.at(-1).H>a.at(-1)+1e-12)a.push(d.rows.at(-1).H);return a.map(h=>({x:h,...prefix(d,h)}));}
function lin(knots,x,key){if(x<=knots[0].x)return knots[0][key];if(x>=knots.at(-1).x)return knots.at(-1)[key];let lo=0,hi=knots.length-1;while(hi-lo>1){let m=(hi+lo)>>1;if(knots[m].x<=x)lo=m;else hi=m;}let a=knots[lo],b=knots[hi],t=(x-a.x)/(b.x-a.x);return (1-t)*a[key]+t*b[key];}
function momentEval(knots,t){let s=Math.tan(t);return lin(knots,s,"nh")*Math.cos(t)+lin(knots,s,"nz")*Math.sin(t);}
function uniform(d,n){return Array.from({length:n},(_,k)=>{let x=k/(n-1)*Math.PI/2;return {x,y:evalExact(d,x)}})}
function adaptive(d,n){let cand=uniform(d,361),a=[cand[0],cand.at(-1)];while(a.length<n){let best=null,err=-1;for(let p of cand){let e=Math.abs(p.y-lin(a,p.x,"y"));if(e>err&&!a.some(q=>q.x===p.x)){best=p;err=e;}}if(!best)break;a.push(best);a.sort((x,y)=>x.x-y.x);}return a;}
function interp(a,b,t){return .5*a(t)+.5*b(t)}
let all=[];
for(let p of profiles){let datasets=Array.from({length:dirs},(_,k)=>data(p,k*TAU/dirs));let approx=datasets.map(d=>({m:momentKnots(d,8),u:uniform(d,24),a:adaptive(d,12)}));let xy=0,xx=0,identity=0;
for(let k=0;k<dirs;k+=2)for(let deg=5;deg<=90;deg+=5){let t=deg*Math.PI/180,d=datasets[k],x=evalDirect(d,t,false),y=evalDirect(d,t,true);xy+=x*y;xx+=x*x;identity=Math.max(identity,Math.abs(y-evalExact(d,t)));}
let AO=xy/xx;let stats={};let saved={};let qn=0;for(let k=0;k<dirs;k++){let d=datasets[k],prev=null;for(let deg=3.173;deg<89.9;deg+=.417){let t=deg*Math.PI/180,r=evalDirect(d,t,true),un=evalDirect(d,t,false);identity=Math.max(identity,Math.abs(r-evalExact(d,t)));
let f=(idx,key)=>key==="m"?momentEval(approx[idx].m,t):lin(approx[idx][key],t,"y");
let pred={raw:un,ao:un*AO,m:k%2?0.5*(f((k+dirs-1)%dirs,"m")+f((k+1)%dirs,"m")):f(k,"m"),u:k%2?0.5*(f((k+dirs-1)%dirs,"u")+f((k+1)%dirs,"u")):f(k,"u"),a:k%2?0.5*(f((k+dirs-1)%dirs,"a")+f((k+1)%dirs,"a")):f(k,"a")};
for(let [key,v]of Object.entries(pred)){let group=(k%2?"between_":"fixed_")+key,e=v-r,st=stats[group]??(stats[group]={ss:0,max:0,n:0,delta:0,nd:0});st.ss+=e*e;st.max=Math.max(st.max,Math.abs(e));st.n++;if(prev){let diff=(v-prev.pred[key])-(r-prev.r);st.delta+=diff*diff;st.nd++;}}
if(Math.abs(deg-8)<.25||Math.abs(deg-25)<.25||Math.abs(deg-45)<.25){saved[k+"/"+deg.toFixed(2)]={r,un,m:pred.m,u:pred.u,a:pred.a}}
prev={pred,r};qn++;
}}
for(let st of Object.values(stats)){st.rms=Math.sqrt(st.ss/st.n);st.delta_rms=Math.sqrt(st.delta/st.nd);delete st.ss;delete st.delta;}
all.push({material:p.name,AO,identity,queries:qn,stats,examples:Object.entries(saved).filter(([k])=>k.startsWith("0/")).map(([k,v])=>({key:k,...v}))});}
console.log(JSON.stringify(all,null,2));
