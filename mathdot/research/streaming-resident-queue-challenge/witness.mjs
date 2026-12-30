import fs from "node:fs";import path from "node:path";import {createHash} from "node:crypto";
// Root's six synthetic texture families (d8581abe) and independent queue model.
function runQueue(){
let seed=39131;function rnd(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}
const clamp=x=>Math.max(0,Math.min(1,x)),N=32,L=5;
function sample(a,x,y){let n=a.length,u=x*(n-1),v=y*(n-1),i=Math.min(n-2,Math.floor(u)),j=Math.min(n-2,Math.floor(v)),s=u-i,t=v-j;return (1-s)*(1-t)*a[j][i]+s*(1-t)*a[j][i+1]+(1-s)*t*a[j+1][i]+s*t*a[j+1][i+1]}
function mip(a){let n=a.length/2;return Array.from({length:n},(_,i)=>Array.from({length:n},(_,j)=>(a[2*i][2*j]+a[2*i][2*j+1]+a[2*i+1][2*j]+a[2*i+1][2*j+1])/4))}
function makeTex(kind,i){let a=Array.from({length:N},(_,y)=>Array.from({length:N},(_,x)=>{let u=x/N,v=y/N,p=(i*.137)%1;switch(kind){case 0:return clamp(.4+.12*Math.sin(2*Math.PI*(u+p))+.08*Math.cos(2*Math.PI*v));case 1:return clamp(.5+.3*Math.sin(10*Math.PI*u+p)*Math.cos(2*Math.PI*v));case 2:return clamp(.5+.25*Math.sin(20*Math.PI*u+p)*Math.sin(16*Math.PI*v));case 3:return clamp(.25+.4*Math.exp(-((u-.3)**2+(v-.55)**2)*30)+.08*Math.cos(v*8*Math.PI));case 4:return clamp(.5+.15*Math.sin(26*Math.PI*u+8*Math.PI*v+p)+.2*Math.cos(12*Math.PI*v));default:return clamp(.3+.3*Math.sin(7*Math.PI*u+3*Math.PI*v+p)+.2*(rnd()-.5));}}));let imgs=[a];for(let l=1;l<=L;l++)imgs.push(mip(imgs.at(-1)));let err=Array.from({length:L+1},()=>Array(L+1).fill(0));for(let r=0;r<L;r++)for(let l=r+1;l<=L;l++){let s=0;for(let y=0;y<N;y++)for(let x=0;x<N;x++){let u=(x+.5)/N,v=(y+.5)/N,vr=sample(imgs[r],u,v),vl=l===L?imgs[L][0][0]:sample(imgs[l],u,v);s+=(vr-vl)**2;}err[r][l]=s/(N*N);}
return err}
let tex=Array.from({length:72},(_,i)=>{let kind=i%6,base=[256,1024,4096,16384][i%4],hero=i<9,max=hero?2:L;let bytes=Array.from({length:L+1},(_,l)=>{let sum=0;for(let k=l;k<=L;k++)sum+=Math.max(1,base/4**k);return sum});return {i,kind,base,hero,max,err:makeTex(kind,i),bytes}});
function demand(frame,scenario){return tex.map(t=>{let phase=frame*.18+t.i*.371,neutral=scenario===2,max=scenario===3&&t.hero?1:t.max,active=(t.hero&&!neutral)||Math.sin(phase+(scenario===1?t.i*.2:0))>-.2,age=active?0:Math.floor(50+500*(1-Math.sin(phase))),r=t.hero&&!neutral?Math.min(1,Math.floor((1+Math.sin(frame*.2+t.i))*1.1)):Math.min(max,Math.max(0,Math.floor(2.2+1.8*Math.sin(phase)+(active?0:2))));r=Math.min(max,r);let pix=active?Math.max(1,(t.hero&&!neutral?5:1)*(1+.8*Math.sin(phase+1))*(neutral?Math.pow(4,1+(t.i%5)):t.base)/4**r*.001):.02;let av=(t.hero&&!neutral?5:1)*Math.exp(-age/350)*Math.max(.1,Math.pow(2,-r));return {...t,max,r,age,pix,av,w:pix*(t.hero&&!neutral?2:1)}})}
const cost=(items,levels)=>levels.reduce((s,l,i)=>s+items[i].bytes[l],0);
function quality(items,levels,wkey="w"){let v=0;for(let i=0;i<levels.length;i++){let t=items[i],l=levels[i];v+=t[wkey]*t.err[t.r][Math.max(t.r,l)]}return v}
const io=(items,a,b)=>a.reduce((s,x,i)=>s+Math.abs(items[i].bytes[x]-items[i].bytes[b[i]]),0);
function native(items,initial,B){let a=initial.slice(),bytes=cost(items,a);while(bytes>B){let j=-1;for(let i=0;i<a.length;i++){let t=items[i];if(a[i]>=t.max)continue;if(j===-1){j=i;continue}let u=items[j],over=a[i]<t.r,ov=a[j]<u.r;if(over!==ov?over:t.age!==u.age?t.age>u.age:t.bytes[a[i]]!==u.bytes[a[j]]?t.bytes[a[i]]>u.bytes[a[j]]:a[i]!==a[j]?a[i]<a[j]:i<j)j=i}if(j<0)break;bytes-=items[j].bytes[a[j]]-items[j].bytes[a[j]+1];a[j]++}return a}
function marginal(items,initial,B,wkey){let a=initial.slice(),bytes=cost(items,a);while(bytes>B){let j=-1,min=Infinity;for(let i=0;i<a.length;i++){let t=items[i],l=a[i];if(l>=t.max)continue;let s=t.bytes[l]-t.bytes[l+1],de=t[wkey]*(t.err[t.r][Math.max(t.r,l+1)]-t.err[t.r][Math.max(t.r,l)]),ratio=de/s;if(ratio<min){min=ratio;j=i}}if(j<0)break;bytes-=items[j].bytes[a[j]]-items[j].bytes[a[j]+1];a[j]++}return a}
function dual(items,initial,old,B,wkey,penalty=0){const E=(t,l,i)=>t[wkey]*t.err[t.r][Math.max(t.r,l)]+penalty*Math.abs(t.bytes[l]-t.bytes[old[i]])/16384;
function choose(lam){return items.map((t,i)=>{let b=initial[i],v=E(t,b,i)+lam*t.bytes[b];for(let l=b+1;l<=t.max;l++){let q=E(t,l,i)+lam*t.bytes[l];if(q<v){v=q;b=l}}return b})}
let lo=0,hi=1;for(let j=0;j<65;j++){let m=(lo+hi)/2,a=choose(m);if(cost(items,a)<=B)hi=m;else lo=m};let a=choose(hi),c=cost(items,a),obj=items.reduce((s,t,i)=>s+E(t,a[i],i),0);return {a,c,price:hi,obj,gap:hi*Math.max(0,B-c)}}


const STEP=1000/60,FR=1200,methods=["native","requestOnly","marginal","dual","resident","guarded"];
// Replace abstract bytes with modeled BC7 full chain per source size, actual cutoff governs allowed mips.
for(let t of tex){let d=[256,512,1024,2048][t.i%4],m=[];for(let l=0;l<=L;l++){let b=0;for(let k=l;k<=Math.log2(d);k++)b+=16*Math.ceil(Math.max(1,d>>k)/4)**2;m.push(b)}t.bytes=m;t.base=m[0]}
function demand2(f,sc){let F=f/15,phase=F*.18,scene=f<480?0:f<840?1:2;
return tex.map(t=>{let j=t.i,hero=t.hero,angle=phase+j*.371+scene*2.21,active=(hero&&sc!==0)||Math.sin(angle)>-.15,
 max=sc===2&&hero?1:3, // native default system max 3, hard hero max1
 raw=hero&&sc!==0?Math.min(1,Math.max(0,Math.floor((1+Math.sin(F*.22+j))*1.1))):Math.max(0,Math.floor(2+1.8*Math.sin(angle))),
 trueR=Math.min(L,raw),pix=active?Math.max(.02,Math.pow(4,(j*13%6))*.02*(1+.8*Math.sin(angle+1))*(hero&&sc!==0?5:1)):.0002;
return {...t,max,active,raw:active?raw:255,trueR,w:pix*(hero&&sc!==0?2:1),author:hero&&sc!==0?5:1};})}
function fullPath(t,a,b){let c=0;for(let l=a;l!==b;){l+=a<b?1:-1;c+=t.bytes[l]}return c}
function estimate(D,cur,a){let bytes=0,ops=0;for(let i=0;i<a.length;i++){ops+=Math.abs(a[i]-cur[i]);bytes+=fullPath(D[i],cur[i],a[i])}return{bytes,ops}}
function qTrue(D,a){let q=0;for(let i=0;i<a.length;i++){let t=D[i];if(t.active)q+=t.w*t.err[t.trueR][Math.max(t.trueR,a[i])]}return q}
function qFit(t,l,kind){let r=t.r;return t.av*(kind==="requestOnly"?Math.max(0,l-r)**2:t.err[r][Math.max(r,l)])}
function greedy(D,init,B,kind){let a=init.slice(),c=cost(D,a);while(c>B){let j=-1,b=Infinity;for(let i=0;i<a.length;i++){let t=D[i],l=a[i];if(l>=t.max)continue;let gain=t.bytes[l]-t.bytes[l+1],e=(qFit(t,l+1,kind)-qFit(t,l,kind))/gain;if(e<b||(e===b&&(j<0||t.age>D[j].age||t.age===D[j].age&&t.bytes[l]>D[j].bytes[a[j]]))){b=e;j=i}}if(j<0)break;c-=D[j].bytes[a[j]]-D[j].bytes[a[j]+1];a[j]++}return a}
function optimize(D,init,cur,B,pen=0){function E(t,l,i){return qFit(t,l,"marginal")+pen*fullPath(t,cur[i],l)/1e6}
function choice(p){return D.map((t,i)=>{let m=init[i],v=E(t,m,i)+p*t.bytes[m];for(let l=m+1;l<=t.max;l++){let z=E(t,l,i)+p*t.bytes[l];if(z<v){v=z;m=l}}return m})}
let lo=0,hi=1;for(let k=0;k<40;k++){let p=(hi+lo)/2;if(cost(D,choice(p))<=B)hi=p;else lo=p}return choice(hi)}
function simulate(sc,frac){let initial=demand2(0,sc),pool=cost(initial,initial.map(t=>Math.min(t.max,t.trueR)))*frac,mins=cost(initial,initial.map(t=>t.max));pool=Math.max(pool,mins/.95*1.03);let hist={},out={};for(let k of methods){let fit=initial.map(t=>t.max),cur=fit.slice(),pending=fit.map(()=>null),queue=[];hist[k]={fit,cur,pending,queue};out[k]={q:0,heroQ:0,fitQ:0,io:0,delta:0,ops:0,visibleOps:0,overFrames:0,peak:0,meanMem:0,staleOps:0,maxPending:0,guardUse:0,guardRefuse:0,fitChanges:0,highBreachFit:0,settle:0}}
let smooth=initial.map(()=>15),lastReq=initial.map(()=>0);
for(let f=0;f<FR;f++){let D=demand2(f,sc),ticks=(f+1)*STEP;
for(let i=0;i<D.length;i++){let t=D[i];smooth[i]=Math.min(t.raw,15,smooth[i]+(f?STEP*.00005:0));if(t.active)lastReq[i]=ticks;t.r=Math.min(t.max,Math.floor(smooth[i]));t.age=lastReq[i]>0?ticks-lastReq[i]:0;t.av=t.author*Math.exp(-t.age/5000)*Math.max(.1,2**(-t.r))}
for(let k of methods){let h=hist[k],S=out[k],{fit,cur,pending,queue}=h,init=D.map((t,i)=>Math.min(t.max,Math.min(t.r,fit[i])+Math.floor(t.age/5000))),a=init,B=pool*.95;
if(cost(D,init)>pool*1.05){if(k==="native")a=native(D,init,B);else if(k==="requestOnly"||k==="marginal")a=greedy(D,init,B,k);else if(k==="dual")a=optimize(D,init,cur,B);else if(k==="resident")a=optimize(D,init,cur,B,.01);else{let b=native(D,init,B),v=greedy(D,init,B,"marginal"),pb=estimate(D,cur,b),pv=estimate(D,cur,v);let eb=D.reduce((s,t,i)=>s+qFit(t,b[i],"marginal"),0),ev=D.reduce((s,t,i)=>s+qFit(t,v[i],"marginal"),0);if(pv.bytes<=pb.bytes&&pv.ops<=pb.ops&&ev<eb){a=v;S.guardUse++}else{a=b;S.guardRefuse++}}}
S.highBreachFit+=cost(D,a)>pool*1.05;
for(let i=0;i<D.length;i++){S.fitChanges+=fit[i]!==a[i];fit[i]=a[i];if(cur[i]!==fit[i]){if(pending[i]===null)queue.push(i);pending[i]=fit[i]}}
let ops=Math.floor((f+1)*500/60)-Math.floor(f*500/60),mem=cost(D,cur);S.peak=Math.max(S.peak,mem);S.maxPending=Math.max(S.maxPending,queue.length);
while(ops>0&&queue.length){let i=queue.shift(),target=pending[i];pending[i]=null;if(target===null||target===cur[i])continue;let now=cur[i],next=now+(target<now?-1:1),t=D[i];ops--;S.staleOps+=target!==fit[i];S.ops++;S.visibleOps+=t.active;S.io+=t.bytes[next];S.delta+=Math.abs(t.bytes[next]-t.bytes[now]);S.peak=Math.max(S.peak,mem+t.bytes[next]);mem+=t.bytes[next]-t.bytes[now];cur[i]=next;
if(cur[i]!==fit[i]&&pending[i]===null){pending[i]=fit[i];queue.push(i)}}
S.overFrames+=mem>pool*1.05;S.meanMem+=mem;S.q+=qTrue(D,cur);S.heroQ+=qTrue(D.slice(0,9),cur.slice(0,9));S.fitQ+=qTrue(D,fit);S.settle+=cur.reduce((s,x,i)=>s+(x!==fit[i]),0);}}
for(let S of Object.values(out)){S.avgQ=S.q/FR;S.avgHeroQ=S.heroQ/FR;S.avgFitQ=S.fitQ/FR;S.avgMem=S.meanMem/FR;S.peakRatio=S.peak/pool;S.avgPending=S.settle/FR;S.chainToDelta=S.io/Math.max(1,S.delta)}
return {sc,frac,pool,mins,out}}
let rows=[];for(let sc of [0,1,2])for(let frac of [.45,.65,.85])rows.push(simulate(sc,frac));return rows;}

function b64(s){let a="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/",v=0,b=0,out=[];for(let c of s){let n=a.indexOf(c);if(n<0)continue;v=(v<<6)|n;b+=6;if(b>=8){b-=8;out.push((v>>>b)&255)}}return Uint8Array.from(out)}
function inflate(z,n){let p=16,o=0,out=new Uint8Array(n);function bits(k){let x=0;for(let i=0;i<k;i++,p++)x|=((z[p>>3]>>(p&7))&1)<<i;return x}
 function huff(L){let C=Array(16).fill(0),N=C.slice(),M=[];for(let k of L)if(k)C[k]++;let c=0;for(let k=1;k<=15;k++){c=(c+C[k-1])<<1;N[k]=c;M[k]=new Map}for(let s=0;s<L.length;s++){let k=L[s];if(k){let x=N[k]++,r=0;for(let i=0;i<k;i++)r=(r<<1)|((x>>i)&1);M[k].set(r,s)}}return function(){let r=0;for(let k=1;k<=15;k++){r|=bits(1)<<(k-1);if(M[k].has(r))return M[k].get(r)}throw Error("huff")}}
 let last=0;while(!last){last=bits(1);let type=bits(2);if(type===0){p=(p+7)&~7;let k=bits(16),l=bits(16);if((k^l)!==65535)throw Error("block");while(k--)out[o++]=bits(8);continue}
 let L,D;if(type===1){L=Array.from({length:288},(_,i)=>i<144?8:i<256?9:i<280?7:8);D=Array(32).fill(5)}
 else if(type===2){let nl=bits(5)+257,nd=bits(5)+1,nc=bits(4)+4,order=[16,17,18,0,8,7,9,6,10,5,11,4,12,3,13,2,14,1,15],C=Array(19).fill(0);for(let i=0;i<nc;i++)C[order[i]]=bits(3);let h=huff(C),len=[];while(len.length<nl+nd){let x=h();if(x<16)len.push(x);else{let c=x===16?len.at(-1):0,k=x===16?bits(2)+3:x===17?bits(3)+3:bits(7)+11;while(k--)len.push(c)}}L=len.slice(0,nl);D=len.slice(nl);}
 else throw Error("type");let h=huff(L),g=huff(D);while(true){let x=h();if(x<256){out[o++]=x;continue}if(x===256)break;let lb=[3,4,5,6,7,8,9,10,11,13,15,17,19,23,27,31,35,43,51,59,67,83,99,115,131,163,195,227,258],le=[0,0,0,0,0,0,0,0,1,1,1,1,2,2,2,2,3,3,3,3,4,4,4,4,5,5,5,5,0];let l=lb[x-257]+bits(le[x-257]),s=g(),db=s<4?s+1:((2+(s&1))<<(s/2-1|0))+1,de=s<4?0:(s>>1)-1,d=db+bits(de);if(o<d)throw Error("distance");while(l--){out[o]=out[o-d];o++}}
 }if(o!==n)throw Error("size "+o+" "+n);let a=1,b=0;for(let x of out){a=(a+x)%65521;b=(b+a)%65521}let check=((b<<16)|a)>>>0,expected=((z.at(-4)<<24)|(z.at(-3)<<16)|(z.at(-2)<<8)|z.at(-1))>>>0;if(check!==expected)throw Error("adler");return out}
function png(s){let B=b64(s),u=i=>((B[i]<<24)|(B[i+1]<<16)|(B[i+2]<<8)|B[i+3])>>>0,w=u(16),h=u(20),dep=B[24],ct=B[25],inter=B[28],channels=({0:1,2:3,3:1,4:2,6:4})[ct];if(inter||!channels||dep===16)throw Error("png config");let chunks=[],P,T;for(let i=8;i<B.length;){let n=u(i),name=String.fromCharCode(...B.slice(i+4,i+8)),d=B.slice(i+8,i+8+n);if(name==="PLTE")P=d;if(name==="tRNS")T=d;if(name==="IDAT")for(let x of d)chunks.push(x);i+=12+n}
 let stride=Math.ceil(w*dep*channels/8),bpp=Math.max(1,dep*channels/8),raw=inflate(Uint8Array.from(chunks),h*(stride+1)),scan=new Uint8Array(h*stride),out=new Uint32Array(w*h);function pa(a,b,c){let p=a+b-c,A=Math.abs(p-a),B=Math.abs(p-b),C=Math.abs(p-c);return A<=B&&A<=C?a:B<=C?b:c}
 for(let j=0;j<h;j++){let off=j*stride,f=raw[j*(stride+1)];for(let i=0;i<stride;i++){let a=i>=bpp?scan[off+i-bpp]:0,b=j?scan[off+i-stride]:0,c=j&&i>=bpp?scan[off+i-stride-bpp]:0;scan[off+i]=raw[j*(stride+1)+i+1]+[0,a,b,(a+b)>>1,pa(a,b,c)][f]}
 for(let i=0;i<w;i++){let k=i*channels*dep>>3,z=scan[off+k],r=0,g=0,b=0,a=255;
 if(dep<8)z=(z>>(8-dep-(i*dep&7)))&((1<<dep)-1);
 if(ct===3){r=P[3*z];g=P[3*z+1];b=P[3*z+2];a=T?.[z]??255}
 else if(ct===0){r=g=b=z*255/((1<<dep)-1);if(T&&z===((T[0]<<8)|T[1]))a=0}
 else if(ct===2){r=z;g=scan[off+k+1];b=scan[off+k+2];if(T&&r===T[1]&&g===T[3]&&b===T[5])a=0}
 else if(ct===4){r=g=b=z;a=scan[off+k+1]}
 else{r=z;g=scan[off+k+1];b=scan[off+k+2];a=scan[off+k+3]}
 out[j*w+i]=((r<<24)|(g<<16)|(b<<8)|a)>>>0;}}
 return {w,h,p:out,dep,ct}}
function period({w,h,p}){let px=w,py=h;
 for(let d=1;d<w;d*=2){let ok=w%d===0;for(let j=0;j<h&&ok;j++)for(let i=d;i<w;i++)if(p[j*w+i]!==p[j*w+i%d]){ok=false;break}if(ok){px=d;break}}
 for(let d=1;d<h;d*=2){let ok=h%d===0;for(let j=d;j<h&&ok;j++)for(let i=0;i<w;i++)if(p[j*w+i]!==p[(j%d)*w+i]){ok=false;break}if(ok){py=d;break}}
 return [px,py]}

function down(r){let w=Math.max(1,r.w>>1),h=Math.max(1,r.h>>1),p=new Uint32Array(w*h);for(let j=0;j<h;j++)for(let i=0;i<w;i++){let a=r.p[(2*j%r.h)*r.w+2*i%r.w],b=r.p[(2*j%r.h)*r.w+(2*i+1)%r.w],c=r.p[((2*j+1)%r.h)*r.w+2*i%r.w],d=r.p[((2*j+1)%r.h)*r.w+(2*i+1)%r.w],z=0;for(let k=0;k<4;k++){let s=24-8*k;z|=Math.round((((a>>>s)&255)+((b>>>s)&255)+((c>>>s)&255)+((d>>>s)&255))/4)<<s}p[j*w+i]=z>>>0}return{w,h,p}}
function samp(r,u,v){let x=u*r.w-.5,y=v*r.h-.5,i=Math.floor(x),j=Math.floor(y),s=x-i,t=y-j;let wrap=(x,n)=>(x%n+n)%n,a=r.p[wrap(j,r.h)*r.w+wrap(i,r.w)],b=r.p[wrap(j,r.h)*r.w+wrap(i+1,r.w)],c=r.p[wrap(j+1,r.h)*r.w+wrap(i,r.w)],d=r.p[wrap(j+1,r.h)*r.w+wrap(i+1,r.w)];let out=[];for(let k=0;k<3;k++){let p=24-8*k;out.push((((1-s)*((a>>>p)&255)+s*((b>>>p)&255))*(1-t)+((1-s)*((c>>>p)&255)+s*((d>>>p)&255))*t)/255)}return out}
function errors(r){let m=r,out=[];for(let lev=1;lev<=Math.min(5,Math.floor(Math.log2(Math.max(r.w,r.h))));lev++){m=down(m);let e=[],ec=[];for(let j=0;j<8;j++)for(let i=0;i<8;i++){let q=0,c=0;for(let y=0;y<16;y++)for(let x=0;x<16;x++){let u=(i+(x+.371)/16)/8,v=(j+(y+.217)/16)/8,a=samp(r,u,v),b=samp(m,u,v);for(let k=0;k<3;k++){q+=(a[k]-b[k])**2;c=Math.max(c,Math.abs(a[k]-b[k]))}}e.push(q/(16**2*3));ec.push(c)}out.push({lev,rms:Math.sqrt(e.reduce((a,b)=>a+b,0)/64),minWindowRms:Math.sqrt(Math.min(...e)),maxWindowRms:Math.sqrt(Math.max(...e)),ratio:Math.sqrt(Math.max(...e)/(e.reduce((a,b)=>a+b,0)/64)),maxSample:Math.max(...ec),e})}return out}

const files=[{"path":"3d/sprites/textures/checker.png","sha":"46b3bf286cfde8a3f522bc9046834c6d96514a95"},{"path":"3d/kinematic_character/models/white_wood.png","sha":"a570227e8361583fb6d700053fc4e572332b9f26"},{"path":"3d/ik/addons/sade/editor_gizmo_texture.png","sha":"8f3f5ef31960a52c9032c626a831e949a74f63c1"},{"path":"3d/ik/fps/gun_textures.png","sha":"30657cd1c9c5f1513146791436b3dbabf3040f76"},{"path":"3d/voxel/world/textures/texture_sheet.png","sha":"72e5969f567437f22d85a74208abecb362bce55b"},{"path":"3d/truck_town/vehicles/truck_trailer.png","sha":"b0b70426517ecafdd6136a5186b883a6293b58af"}];
let publicRows=[];if(process.argv[2])for(let f of files){let raw=fs.readFileSync(path.join(process.argv[2],f.path)),sha=createHash("sha1").update("blob "+raw.length+"\0").update(raw).digest("hex");if(sha!==f.sha)throw Error("blob mismatch");let src=png(raw.toString("base64"));publicRows.push({...f,shape:[src.w,src.h],levels:errors(src)})}
function ranks(out){let rows=[];for(let lev=1;lev<=3;lev++){let count=0,wrong=0,wrongMax=0,reg=0,mr=0,maxRatio=0,examples=[];for(let i=0;i<out.length;i++)for(let j=i+1;j<out.length;j++){let a=out[i],b=out[j],A=a.levels[lev-1],B=b.levels[lev-1];if(!A||!B)continue;let sh1=a.shape,sh2=b.shape;const bytes=(sh,l)=>{let [w,h]=sh,z=0;for(;l<=Math.ceil(Math.log2(Math.max(w,h)));l++)z+=16*Math.ceil(Math.max(1,w>>l)/4)*Math.ceil(Math.max(1,h>>l)/4);return z};let c1=bytes(sh1,0)-bytes(sh1,lev),c2=bytes(sh2,0)-bytes(sh2,lev);let globalA=A.rms**2/c1,globalB=B.rms**2/c2,global=globalA<globalB?0:1,max=A.maxWindowRms**2/c1<B.maxWindowRms**2/c2?0:1;
for(let k=0;k<64;k++)for(let t=0;t<64;t++){let x=A.e[k]/c1,y=B.e[t]/c2,oracle=x<y?0:1;if(x===y)continue;count++;wrong+=oracle!==global;wrongMax+=oracle!==max;reg+=Math.abs(x-y)*(oracle!==global);mr+=Math.abs(x-y)*(oracle!==max);if(oracle!==global&&Math.abs(x-y)>maxRatio){maxRatio=Math.abs(x-y);examples=[a.path,b.path,k,t,x,y,global,oracle]}}}rows.push({lev,count,wrong,wrongMax,reg,mr,examples})}return rows}
console.log(JSON.stringify({queue:runQueue(),publicRows,rank:publicRows.length?ranks(publicRows):[]},null,2));