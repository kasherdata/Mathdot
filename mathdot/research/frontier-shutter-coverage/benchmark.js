"use strict";
const P=Math.PI,clamp=(x,a,b)=>Math.min(b,Math.max(a,x));let seed=723189;const rnd=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/2**32);
const C=(a,b)=>Math.max(0,Math.min(1,b)-Math.max(0,a));
function edge(x0,x1){let v=x1-x0;if(v===0)return clamp(x0,0,1);let a=Math.min(x0,x1),b=Math.max(x0,x1);let p=clamp(a,0,1),q=clamp(b,0,1);return ((q-p)*(p+q)/2+Math.max(0,b-Math.max(a,1)))/(b-a)}
function quad(y0,y1,y2){let a=2*(y0+y2-2*y1),b=y2-y0-a,c=y0;if(Math.abs(a)<1e-10)return edge(y0,y2);let cuts=[0,1];for(let q of [0,1]){let D=b*b-4*a*(c-q);if(D>=0){let d=Math.sqrt(D);for(let r of [(-b-d)/(2*a),(-b+d)/(2*a)])if(r>0&&r<1)cuts.push(r)}}cuts.sort((a,b)=>a-b);let s=0;for(let j=1;j<cuts.length;j++){let l=cuts[j-1],h=cuts[j],m=(l+h)/2,y=(a*m+b)*m+c;s+=y<=0?0:y>=1?h-l:(h-l)*(a*(l*l+l*h+h*h)/3+b*(l+h)/2+c)}return s}
function line(a,b,c,d){return edge(b,d)-edge(a,c)}
const gx=[.0198550717512319,.101666761293187,.237233795041836,.408282678752175,.591717321247825,.762766204958164,.898333238706813,.980144928248768],gw=[.0506142681451881,.111190517226687,.156853322938944,.181341891689181,.181341891689181,.156853322938944,.111190517226687,.0506142681451881];
function traj(f,s,h,w,v,acc,p,freq,t){const z=s+h*t;let b=w;let a=v*z;if(f===1)a+=acc*z*z/2;if(f===2)a+=acc*Math.sin(freq*z+p);if(f===3){a+=acc*Math.sin(freq*z+p);b*=1+.6*Math.sin(freq*z+p+.7)}return [a,a+b]}
function val(f,s,h,w,v,acc,p,freq,offset,t){let [a,b]=traj(f,s,h,w,v,acc,p,freq,t);return C(a+offset,b+offset)}
function reference(args,n=4096){let g=t=>val(...args,t);let sum=0;for(let i=0;i<n;i++)sum+=g((i+.5)/n);return sum/n}
function variants(args,guard){let [f,s,h,w,v,acc,p,freq,offset]=args;let mid=0,gauss=0;for(let i=0;i<8;i++){mid+=val(...args,(i+.5)/8)/8;gauss+=gw[i]*val(...args,gx[i]);}
let a=traj(f,s,h,w,v,acc,p,freq,0),b=traj(f,s,h,w,v,acc,p,freq,1),l=line(a[0]+offset,a[1]+offset,b[0]+offset,b[1]+offset),curvature=f===0?0:f===1?Math.abs(acc):Math.abs(acc)*freq*freq,bound=h*h*(2*curvature+(f===3?.6*w*freq*freq:0))/8;
if(guard&&f>=2&&(freq*h>5.2||(f===3&&.4*w<=.6*w*freq**3*(h/3)**3/(72*Math.sqrt(3)))))return [mid,gauss,l,mid,2,bound];
if(bound<=.002)return [mid,gauss,l,l,1,bound];
let pts=[a,...Array.from({length:5},(_,i)=>traj(f,s,h,w,v,acc,p,freq,(i+1)/6)),b],q=0;for(let j=0;j<3;j++){let [x,y,z]=pts.slice(2*j,2*j+3);q+=(quad(x[1]+offset,y[1]+offset,z[1]+offset)-quad(x[0]+offset,y[0]+offset,z[0]+offset))/3}return [mid,gauss,l,q,0,bound]}
function bench(stress,guard){seed=723189;let out=[];for(let f=0;f<4;f++){let st={n:0,tn:0,sq:[0,0,0,0],terr:[0,0,0,0],worst:[0,0,0,0],routes:0,fallback:0,violations:0};for(let shot=0;shot<(stress?20:80);shot++){let h=.01+.17*rnd(),w=.02+1.5*rnd(),v=(rnd()-.5)*60,acc=(rnd()-.5)*(f===1?300:2),p=rnd()*2*P,freq=stress?80+200*rnd():.4+28*rnd(),offset=(rnd()-.5)*2,prev=null;for(let i=0;i<30;i++){let args=[f,i*.008,h,w,v,acc,p,freq,offset],ref=reference(args,stress?2048:4096),vrs=variants(args,guard),es=vrs.slice(0,4).map(x=>x-ref);st.routes+=vrs[4]===1;st.fallback+=vrs[4]===2;if(Math.abs(es[2])>vrs[5]+1e-5)st.violations++;for(let j=0;j<4;j++){st.sq[j]+=es[j]**2;st.worst[j]=Math.max(st.worst[j],Math.abs(es[j]));if(prev)st.terr[j]+=(es[j]-prev[j])**2;}if(prev)st.tn++;st.n++;prev=es;}}st.rmse=st.sq.map(x=>Math.sqrt(x/st.n));st.temporal=st.terr.map(x=>Math.sqrt(x/st.tn));out.push(st)}return out}
const normal=bench(false,true),stress_raw=bench(true,false),stress_guard=bench(true,true);
if(normal.some(x=>x.violations)||normal.some(x=>x.rmse[3]>x.rmse[0]))throw Error("unexpected normal-case validation");
console.log(JSON.stringify({names:["midpoint8","gauss8","chord2","hybrid7"],normal,stress_raw,stress_guard},null,2));
