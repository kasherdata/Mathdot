const result={};
function run(k,f){f({log:s=>result[k]=JSON.parse(s)});}
run('proxy',(console)=>{const TAU=2*Math.PI,fract=x=>x-Math.floor(x),hal=(i,b)=>{let a=0,f=1/b;while(i){a+=(i%b)*f;i=Math.floor(i/b);f/=b;}return a;};
const halton=N=>Array.from({length:N},(_,i)=>[hal(i,2),hal(i,3)]);
const R2=N=>Array.from({length:N},(_,i)=>[fract(.5+(i+1)/1.324717957244746),fract(.5+(i+1)/1.324717957244746**2)]);
function chirp(N,a,b,c,d){return Array.from({length:N},(_,t)=>[fract((a*t*t+b*t+.37)/N),fract((c*t*t+d*t+.61)/N)]);}
let seed=92123;const rnd=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};
function shuffle(a){for(let i=a.length-1;i>0;i--){let j=Math.floor(rnd()*(i+1));[a[i],a[j]]=[a[j],a[i]]}return a;}
const strata=shuffle(Array.from({length:16},(_,i)=>[(i%4+rnd())/4,(Math.floor(i/4)+rnd())/4]));
const Sobol=N=>{let vx=Array.from({length:32},(_,i)=>(1<<(31-i))>>>0),vy=[1<<31];for(let i=1;i<32;i++)vy.push((vy[i-1]^(vy[i-1]>>>1))>>>0);return Array.from({length:N},(_,i)=>{let g=(i^(i>>1))>>>0,x=0,y=0;for(let k=0;k<32;k++)if((g>>>k)&1){x^=vx[k];y^=vy[k]}return [(x>>>0)/2**32,(y>>>0)/2**32];});};
function ks(limit){let K=[];for(let x=-limit;x<=limit;x++)for(let y=-limit;y<=limit;y++)if(x>0||x===0&&y>0)K.push([x,y]);return K;}
function coherence(J,k,w,start=0,L=J.length,ema=false){let re=0,im=0,s=0,N=J.length;for(let t=0;t<L;t++){let p=J[(start+t)%N],a=TAU*(k[0]*p[0]+k[1]*p[1]-w*t),q=ema?(.9375)**(L-1-t):1;re+=q*Math.cos(a);im+=q*Math.sin(a);s+=q;}return Math.hypot(re,im)/s;}
function spectrum(J,K,M=2048){let ar=[],sum=0,staticSum=0,discMin=1,discMax=0,peak=0;for(let k of K){staticSum+=coherence(J,k,0)**2;for(let n=0;n<J.length;n++){let v=coherence(J,k,n/J.length);discMin=Math.min(discMin,v);discMax=Math.max(discMax,v);}for(let i=0;i<M;i++){let v=coherence(J,k,(i+.371)/M);ar.push(v);sum+=v*v;peak=Math.max(peak,v);}}ar.sort((a,b)=>a-b);return {N:J.length,harmonics:K.length,peak,p95:ar[Math.floor(.95*ar.length)],p99:ar[Math.floor(.99*ar.length)],meanPower:sum/ar.length,staticRMS:Math.sqrt(staticSum/K.length),discMin,discMax};}
function shortStats(J,K,L,ema=false){let max=0,sum=0,n=0,maxStatic=0;for(let start=0;start<J.length;start++)for(let k of K){maxStatic=Math.max(maxStatic,coherence(J,k,0,start,L,ema));for(let i=0;i<128;i++){let v=coherence(J,k,(i+.17)/128,start,L,ema);sum+=v*v;max=Math.max(max,v);n++;}}return {max,RMS:Math.sqrt(sum/n),maxStatic};}
const O=[9,12,15,3,7,8,5,14,6,2,0,10,11,4,1,13],S={halton16:halton(16),reorder16:O.map(i=>halton(16)[i]),halton17:halton(17),chirp17:chirp(17,1,0,4,1),sobol16:Sobol(16),strata16:strata,R2_16:R2(16)};
const sinc=x=>Math.abs(x)<1e-10?1:Math.sin(Math.PI*x)/(Math.PI*x),wrap=x=>fract(x+.5)-.5;
function sample(F,x,y){let a=.5;for(let [k,l,amp,p]of F)a+=amp*Math.cos(TAU*(k*x+l*y+p));return a;}
function target(F,x,y){let a=.5;for(let [k,l,amp,p]of F)a+=amp*Math.cos(TAU*(k*x+l*y+p))*sinc(k)*sinc(l);return a;}
function makeTexture(family,index){let F=[];if(family==='integer'||family==='resonant'){let K=ks(3),q=K[Math.floor(rnd()*K.length)];F.push([q[0],q[1],.28,rnd()]);if(family==='integer')for(let j=0;j<2;j++){let r=K[Math.floor(rnd()*K.length)];F.push([r[0],r[1],.07,rnd()]);}}else if(family==='near_alias'){let K=ks(3);for(let j=0;j<3;j++){let q=K[Math.floor(rnd()*K.length)];F.push([q[0]+(rnd()-.5)*.25,q[1]+(rnd()-.5)*.25,j===0?.25:.075,rnd()]);}}else{for(let j=0;j<3;j++){let theta=rnd()*TAU,f=family==='bandlimited'?.1+.65*rnd():.3+2.8*rnd();F.push([f*Math.cos(theta),f*Math.sin(theta),j===0?.25:.075,rnd()]);}}return F;}
function velFor(family,F){if(family==='resonant'){let k=F[0].slice(0,2),best=0,w=0;for(let i=0;i<512;i++){let a=coherence(S.halton16,k,i/512);if(a>best){best=a;w=i/512;}}let norm=k[0]**2+k[1]**2;return [-k[0]*w/norm,-k[1]*w/norm];}return [(rnd()-.5)*2,(rnd()-.5)*2];}
const W=16,H=16,T=96,clamp=(x,a,b)=>Math.max(a,Math.min(b,x)),mix=(a,b,t)=>a+(b-a)*t;
function sm(t){let x=clamp(t,0,1);return x*x*(3-2*x)}
function cat(t){return [-.5*t+t*t-.5*t*t*t,1-2.5*t*t+1.5*t*t*t,.5*t+2*t*t-1.5*t*t*t,-.5*t*t+.5*t*t*t];}
function idx(x,y){return ((y%H+H)%H)*W+(x%W+W)%W;}
function history(P,x,y){let i=Math.floor(x),j=Math.floor(y),a=cat(x-i),b=cat(y-j),r=0;for(let k=0;k<4;k++)for(let l=0;l<4;l++)r+=a[k]*b[l]*P[idx(i+k-1,j+l-1)];return r;}
function sceneTexture(family){let F=makeTexture(family,0);return F.map(([x,y,a,p])=>[Math.round(x*W)/W,Math.round(y*H)/H,a,p]);}
function reinhard(x){x=Math.max(0,x);return x/(1+x);}
let out={};for(let family of ['integer','resonant','near_alias','bandlimited','broadband','static','acceleration','revision']){let O={};let variants=[['halton16',S.halton16,false],['reorder16',S.reorder16,false],['chirp17',S.chirp17,false],['strata16',S.strata16,false],['halton17',S.halton17,false],['haltonStable',S.halton16,true],['reorderStable',S.reorder16,true],['chirpStable',S.chirp17,true]];for(let [k]of variants)O[k]={n:0,sum:0,max:0,motionSum:0,motionN:0,over1:0,revisionMax:0};
for(let tr=0;tr<18;tr++){let F=sceneTexture(family),v=family==='static'?[0,0]:velFor(family,F),acc=family==='acceleration'?[(rnd()-.5)*.006,(rnd()-.5)*.006]:[0,0],x0=rnd(),y0=rnd(),t0=Math.floor(16*rnd()),pos=t=>[x0+v[0]*t+.5*acc[0]*t*t,y0+v[1]*t+.5*acc[1]*t*t];if(family==='resonant')F=[F[0]];let F2=F.map(([a,b,c,d])=>[a,b,c,d+.37]),refs={},states={};for(let [key,J,stable]of variants)states[key]={prev:null,lastErr:new Float64Array(W*H).fill(NaN)};
for(let t=0;t<T;t++){let p=pos(t),old=pos(t-1),dv=[p[0]-old[0],p[1]-old[1]],Fcur=family==='revision'&&t>=48?F2:F,truth=new Float64Array(W*H);for(let y=0;y<H;y++)for(let x=0;x<W;x++)truth[idx(x,y)]=target(Fcur,x+p[0],y+p[1]);for(let [key,J,stable]of variants){let state=states[key],prev=state.prev,Q=new Float64Array(W*H),C=new Float64Array(W*H),j=J[(t+t0)%J.length];for(let y=0;y<H;y++)for(let x=0;x<W;x++)C[idx(x,y)]=sample(Fcur,x+p[0]+j[0]-.5,y+p[1]+j[1]-.5);
for(let y=0;y<H;y++)for(let x=0;x<W;x++){let i=idx(x,y),a=C[i],b=prev?history(prev,x+dv[0],y+dv[1]):a;if(!stable){let m=0,m2=0;for(let l=-1;l<=1;l++)for(let k=-1;k<=1;k++){let q=C[idx(x+k,y+l)];m+=q/9;m2+=q*q/9;}let V=Math.sqrt(Math.abs(m2-m*m))*sm(1-Math.hypot(dv[0]/1920,dv[1]/1080)/.02);b=clamp(b,m-V,m+V);}else if(family==='revision'&&t===48){b=a;}
a=reinhard(a);b=reinhard(b);let diff=1-Math.abs(a-b)/Math.max(a,b,1.001),alpha=(1/J.length)*diff*diff;if(!prev||stable&&family==='revision'&&t===48)alpha=1;let s=mix(b,a,alpha);Q[i]=s/(1-s);
if(t>=24){let r=O[key],e=Q[i]-truth[i];r.n++;r.sum+=e*e;r.max=Math.max(r.max,Math.abs(e));r.over1+=+(Math.abs(e)>.1);let oldE=state.lastErr[i];if(Number.isFinite(oldE)){r.motionSum+=(e-oldE)**2;r.motionN++;}state.lastErr[i]=e;if(family==='revision'&&t>=48&&t<56)r.revisionMax=Math.max(r.revisionMax,Math.abs(e));}}
state.prev=Q;
}
}}
for(let r of Object.values(O)){r.rms=Math.sqrt(r.sum/r.n);r.motionRMS=Math.sqrt(r.motionSum/r.motionN);delete r.sum;delete r.motionSum;}out[family]=O;}console.log(JSON.stringify(out,null,2));
});
console.log(JSON.stringify(result,null,2));