// Independently authored bounded periodic visual advection, no engine modification.
const tau=2*Math.PI, f=(x)=>Math.sin(x), wrap=x=>x-tau*Math.floor(x/tau+.5);
function v(p,a,ph){return [a[0]*f(p[1]+ph[0]),a[1]*f(p[2]+ph[1]),a[2]*f(p[0]+ph[2])]}
function plus(p,k,h){return p.map((x,i)=>x+h*k[i])}
function rk(p,h,a,b,m){let k=v(p,a,b);if(m===1)return plus(p,k,h);let j=v(plus(p,k,h/2),a,b);if(m===2)return plus(p,j,h);let l=v(plus(p,j,h/2),a,b),q=v(plus(p,l,h),a,b);return p.map((x,i)=>x+h*(k[i]+2*j[i]+2*l[i]+q[i])/6)}
function split(p,h,a,b){let [x,y,z]=p;x+=h*.5*a[0]*f(y+b[0]);y+=h*.5*a[1]*f(z+b[1]);z+=h*a[2]*f(x+b[2]);y+=h*.5*a[1]*f(z+b[1]);x+=h*.5*a[0]*f(y+b[0]);return [x,y,z]}
const w=1/(2-Math.cbrt(2)),q=1-2*w;
function run(p,n,a,b,method,T=1){let h=T/n;if(method===0||method===5){let [x,y,z]=p,cs=method===0?[1]:[w,q,w],prior=0;for(let i=0;i<n;i++)for(let c of cs){x+=h*(prior+c/2)*a[0]*f(y+b[0]);y+=h*c/2*a[1]*f(z+b[1]);z+=h*c*a[2]*f(x+b[2]);y+=h*c/2*a[1]*f(z+b[1]);prior=c/2}x+=h*prior*a[0]*f(y+b[0]);return [x,y,z]}for(let i=0;i<n;i++)p=rk(p,h,a,b,method);return p}
function distance(p,q){return Math.hypot(...p.map((x,i)=>wrap(x-q[i])))}
function determinant(c){return c[0][0]*(c[1][1]*c[2][2]-c[1][2]*c[2][1])-c[1][0]*(c[0][1]*c[2][2]-c[0][2]*c[2][1])+c[2][0]*(c[0][1]*c[1][2]-c[0][2]*c[1][1])}
function det(p,n,a,b,m){let d=1e-5,c=[];for(let i=0;i<3;i++){let x=p.slice(),y=p.slice();x[i]+=d;y[i]-=d;let u=run(x,n,a,b,m),w=run(y,n,a,b,m);c.push(u.map((v,j)=>(v-w[j])/(2*d)))}return determinant(c)}
const cases=[["one shear",[1,0,0]],["mild",[.5,.8,.6]],["balanced",[2,2,2]],["anisotropic",[3,.15,1]],["rapid",[8,7,9]],["opposing",[3,-2,4]]],budgets=[60,120,240],methods=[["split",0,4],["split4",5,12],["euler",1,3],["midpoint",2,6],["rk4",4,12]];
let seed=Number(process.argv[2]??12345)|0;function rnd(){seed=(Math.imul(seed,1664525)+1013904223)|0;return (seed>>>0)/4294967296}
let out=[];for(let [name,a]of cases){let ph=[rnd()*tau,rnd()*tau,rnd()*tau],p=Array.from({length:64},()=>Array.from({length:3},()=>rnd()*tau-tau/2));let reference=p.map(x=>run(x,2048,a,ph,4)),r2=p.map(x=>run(x,4096,a,ph,4));let referenceDiff=Math.max(...reference.map((x,i)=>distance(x,r2[i])));if(referenceDiff>1e-7)throw Error("reference convergence "+referenceDiff);for(let b of budgets)for(let [m,k,c]of methods){let extra=k===0||k===5?1:0,n=Math.floor((b-extra)/c),vals=p.map((x,i)=>distance(run(x,n,a,ph,k),r2[i])),dets=p.slice(0,16).map(x=>Math.abs(det(x,n,a,ph,k)-1));let roundTrip=Math.max(...p.map(x=>distance(run(run(x,n,a,ph,k),n,a,ph,k,-1),x)));out.push({name,b,m,n,calls:n*c+extra,rms:Math.sqrt(vals.reduce((s,x)=>s+x*x,0)/vals.length),worst:Math.max(...vals),detMax:Math.max(...dets),reverseMax:roundTrip,referenceDiff})}}
console.log(JSON.stringify(out,null,2));
