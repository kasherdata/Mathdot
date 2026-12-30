// Independent CPU model; no native/GPU work.
function schedules(){
const f=Math.fround,fa=(a,b)=>f(f(a)+f(b)),fm=(a,b)=>f(f(a)*f(b)),flog=x=>f(Math.log2(f(x)));
let seed=712301;function rnd(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/2**32}
function sched(t,bias,max,mode,F32=false,rebase=0){let d=F32?f(bias):bias,t0=F32?f(t):t,R=Math.max(.5,F32?fm(t0,d):t0*d),L=F32?flog(fm(2,R)):Math.log2(2*R),logs=1,delta=F32?flog(fa(1,t0)):Math.log2(1+t0),growth=0,usedDelta=false,a=[];
if(mode==="fast"&&R===.5){L=0;logs=0}
while(d<max&&a.length<10000){let direct=F32?flog(fm(2,R)):Math.log2(2*R);if(mode==="direct"){L=direct;logs+=a.length?1:0}a.push([d,R,L,direct]);let oldR=R;d=F32?fa(d,R):d+R;R=Math.max(.5,F32?fm(t0,d):t0*d);if(d>=max)break;
if(mode==="native45")L=F32?fa(L,1):L+1;
else if(mode==="fast"){
 if(oldR===.5){if(R===.5)L=0;else{L=F32?flog(fm(2,R)):Math.log2(2*R);logs++;growth=0}}
 else{if(!usedDelta&&t0!==1&&t0!==f(.98269)){logs++;usedDelta=true}growth++;if(rebase>0&&growth%rebase===0){L=F32?flog(fm(2,R)):Math.log2(2*R);logs++}else L=F32?fa(L,delta):L+delta}
}
}
return{a,logs}}
let stats={fixed:{},general:{},controls:{maxSteps:0,nearZero:0,tests:0}};
for(let t of [.98269,1])for(let bias of [0,.01,.25,.49,.5,.51,1.5,4,8])for(let N of [64,128,256,512]){let max=Math.sqrt(3)*N,A=sched(t,bias,max,"native45",true),B=sched(t,bias,max,"fast",true),C=sched(t,bias,max,"direct",true),key=t+":"+bias,S=stats.fixed[key]??{n:0,steps:0,maxOldErr:0,maxNewErr:0,oldMAE:0,newMAE:0,effectiveOld:0,newLogs:0,oldLogs:0,directLogs:0};stats.fixed[key]=S;S.n++;S.steps+=A.a.length;S.newLogs+=B.logs;S.oldLogs+=A.logs;S.directLogs+=C.logs;for(let i=0;i<A.a.length;i++){let a=A.a[i],b=B.a[i],c=C.a[i],e=Math.abs(a[2]-c[2]),n=Math.abs(b[2]-c[2]);if(a[0]!==b[0]||a[1]!==b[1]||b[0]!==c[0])throw Error("positions");S.maxOldErr=Math.max(S.maxOldErr,e);S.maxNewErr=Math.max(S.maxNewErr,n);S.oldMAE+=e;S.newMAE+=n;S.effectiveOld=Math.max(S.effectiveOld,Math.abs(Math.min(a[2],Math.log2(N))-Math.min(c[2],Math.log2(N))))}}
for(let j=0;j<24000;j++){let R=j%6===0?0:j%6===1?2**(-20+15*rnd()):j%6===2?rnd()*.05:rnd(),t=Math.tan(R*.5*Math.PI*.99),bias=j%4===0?0:rnd()*8,N=[64,128,256,512][j%4],max=Math.sqrt(3)*N,A=sched(t,bias,max,"direct",true),S=stats.general;stats.controls.tests++;stats.controls.maxSteps=Math.max(stats.controls.maxSteps,A.a.length);stats.controls.nearZero+=A.a.every(x=>x[1]===.5);
for(let rebase of [0,4,8,16,32]){let B=sched(t,bias,max,"fast",true,rebase),Q=S[rebase]??{n:0,steps:0,maxErr:0,mae:0,logs:0,directLogs:0,over1e5:0,maxCase:null};S[rebase]=Q;Q.n++;Q.steps+=A.a.length;Q.logs+=B.logs;Q.directLogs+=A.logs;
for(let i=0;i<A.a.length;i++){let e=Math.abs(A.a[i][2]-B.a[i][2]);if(A.a[i][0]!==B.a[i][0]||A.a[i][1]!==B.a[i][1])throw Error("positions");if(e>Q.maxErr){Q.maxErr=e;Q.maxCase=[R,t,bias,N,i,A.a[i][0],A.a[i][2]]}Q.mae+=e;Q.over1e5+=e>1e-5}}
}
return stats;}
function clampComparison(){
const f=Math.fround,fa=(a,b)=>f(f(a)+f(b)),fm=(a,b)=>f(f(a)*f(b)),flog=x=>f(Math.log2(f(x)));
let seed=712301;function rnd(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/2**32}
function sched(t,bias,max,mode,F32=false,rebase=0){let d=F32?f(bias):bias,t0=F32?f(t):t,R=Math.max(.5,F32?fm(t0,d):t0*d),L=F32?flog(fm(2,R)):Math.log2(2*R),logs=1,delta=F32?flog(fa(1,t0)):Math.log2(1+t0),growth=0,usedDelta=false,a=[];
if(mode==="fast"&&R===.5){L=0;logs=0}
while(d<max&&a.length<10000){let direct=F32?flog(fm(2,R)):Math.log2(2*R);if(mode==="direct"){L=direct;logs+=a.length?1:0}a.push([d,R,L,direct]);let oldR=R;d=F32?fa(d,R):d+R;R=Math.max(.5,F32?fm(t0,d):t0*d);if(d>=max)break;
if(mode==="native45")L=F32?fa(L,1):L+1;
else if(mode==="fast"){
 if(oldR===.5){if(R===.5)L=0;else{L=F32?flog(fm(2,R)):Math.log2(2*R);logs++;growth=0}}
 else{if(!usedDelta&&t0!==1&&t0!==f(.98269)){logs++;usedDelta=true}growth++;if(rebase>0&&growth%rebase===0){L=F32?flog(fm(2,R)):Math.log2(2*R);logs++}else L=F32?fa(L,delta):L+delta}
}
}
return{a,logs}}


let S={count:0,all:0,nonClamp:0,fast4:0,fast8:0,nearZero:0,maxClamp:0};
for(let j=0;j<24000;j++){let R=j%6===0?0:j%6===1?2**(-20+15*rnd()):j%6===2?rnd()*.05:rnd(),t=Math.tan(R*.5*Math.PI*.99),bias=j%4===0?0:rnd()*8,N=[64,128,256,512][j%4],max=Math.sqrt(3)*N,A=sched(t,bias,max,"direct",true);S.count++;S.all+=A.a.length;let n=A.a.filter(x=>x[1]>.5).length;S.nonClamp+=n;S.nearZero+=n===0;S.fast4+=sched(t,bias,max,"fast",true,4).logs;S.fast8+=sched(t,bias,max,"fast",true,8).logs;S.maxClamp=Math.max(S.maxClamp,A.a.length-n)}
return S;}
function volume(){
const f=Math.fround,fa=(a,b)=>f(f(a)+f(b)),fm=(a,b)=>f(f(a)*f(b)),flog=x=>f(Math.log2(f(x)));
let seed=712301;function rnd(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/2**32}
function sched(t,bias,max,mode,F32=false,rebase=0){let d=F32?f(bias):bias,t0=F32?f(t):t,R=Math.max(.5,F32?fm(t0,d):t0*d),L=F32?flog(fm(2,R)):Math.log2(2*R),logs=1,delta=F32?flog(fa(1,t0)):Math.log2(1+t0),growth=0,usedDelta=false,a=[];
if(mode==="fast"&&R===.5){L=0;logs=0}
while(d<max&&a.length<10000){let direct=F32?flog(fm(2,R)):Math.log2(2*R);if(mode==="direct"){L=direct;logs+=a.length?1:0}a.push([d,R,L,direct]);let oldR=R;d=F32?fa(d,R):d+R;R=Math.max(.5,F32?fm(t0,d):t0*d);if(d>=max)break;
if(mode==="native45")L=F32?fa(L,1):L+1;
else if(mode==="fast"){
 if(oldR===.5){if(R===.5)L=0;else{L=F32?flog(fm(2,R)):Math.log2(2*R);logs++;growth=0}}
 else{if(!usedDelta&&t0!==1&&t0!==f(.98269)){logs++;usedDelta=true}growth++;if(rebase>0&&growth%rebase===0){L=F32?flog(fm(2,R)):Math.log2(2*R);logs++}else L=F32?fa(L,delta):L+delta}
}
}
return{a,logs}}


const N=64,clamp=(x,a,b)=>Math.max(a,Math.min(b,x)),V=(x=0,y=0,z=0)=>[x,y,z],norm=a=>Math.hypot(...a),unit=a=>{let n=norm(a);return a.map(x=>x/n)},cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],add=(a,b)=>a.map((x,i)=>x+b[i]),mul=(a,b)=>a.map(x=>x*b);
function fill(kind){
let data=new Float32Array(N*N*N*4),occ=new Uint8Array(N*N*N);
for(let z=0;z<N;z++)for(let y=0;y<N;y++)for(let x=0;x<N;x++){let i=(z*N+y)*N+x,p=0,C=[0,0,0];
if(kind==="room"){p=(x===7||x===56||y===7||y===56||z===7||z===56);C=x===7?[1.6,.1,.08]:x===56?[.1,1.3,.2]:y===7?[.2,.2,.25]:z===56?[.2,.4,1.5]:[.35,.3,.2];if(y===56&&x>24&&x<40&&z>24&&z<40)C=[3,2.4,1.8]}
if(kind==="corridor"){p=(x===18||x===46||y===6||y===57||((z%16===4)&&(x>18&&x<21||x>43&&x<46)));C=x<20?[1.1,.15,.1]:x>44?[.15,.65,1.1]:[.4,.35,.25];if(z%16===4&&y>25&&y<36)C=[2.8,1.4,.4]}
if(kind==="slats"){p=(z%9===0&&x>6&&x<58&&y>6&&y<58)||(y===5);C=(z/9|0)&1?[1.4,.2,.2]:[.15,.8,1.6];if(y===5)C=[.2,.2,.2]}
if(kind==="sparse"){p=rnd()<.012;C=[4*rnd(),4*rnd(),4*rnd()]}
if(kind==="dense"){p=(x+y+z)%9!==0;C=[x/N*2,y/N*2,z/N*2]}
if(kind==="empty"){p=0}
if(p){occ[i]=1;data[4*i]=C[0];data[4*i+1]=C[1];data[4*i+2]=C[2];data[4*i+3]=1}}
return {n:N,data,occ}}
function mips(base,prop){let cur=base,A=[];
while(true){let {n,data,occ}=cur,Q=new Uint8Array(data.length);for(let i=0;i<data.length;i+=4){for(let k=0;k<3;k++)Q[i+k]=Math.round(clamp(data[i+k]/2,0,1)*255);Q[i+3]=Math.floor(clamp(data[i+3],0,1)*255+1e-10)}A.push({n,Q});if(n===1)break;let h=n>>1,D=new Float32Array(h*h*h*4),O=new Uint8Array(h*h*h);
for(let z=0;z<h;z++)for(let y=0;y<h;y++)for(let x=0;x<h;x++){let o=(z*h+y)*h+x,s=[0,0,0,0],cnt=0;for(let k=0;k<8;k++){let i=((2*z+(k>>2))*n+2*y+((k>>1)&1))*n+2*x+(k&1);if(!occ[i])continue;cnt++;for(let c=0;c<4;c++)s[c]+=data[i*4+c]}if(cnt){O[o]=1;let div=8*(1-prop)+cnt*prop;for(let c=0;c<3;c++)D[4*o+c]=s[c]/div;D[4*o+3]=s[3]/8}}
cur={n:h,data:D,occ:O}}
return A}
function sample(M,p,l,B=0){let {n,Q}=M[l],q=p.map(x=>x/N*n-.5),i=q.map(Math.floor),a=q.map((v,k)=>v-i[k]);if(B)a=a.map(x=>Math.round(x*2**B)/2**B);let S=[0,0,0,0];for(let k=0;k<8;k++){let x=k&1,y=(k>>1)&1,z=k>>2,j=(clamp(i[2]+z,0,n-1)*n+clamp(i[1]+y,0,n-1))*n+clamp(i[0]+x,0,n-1),w=(x?a[0]:1-a[0])*(y?a[1]:1-a[1])*(z?a[2]:1-a[2]);for(let c=0;c<4;c++)S[c]+=Q[4*j+c]*w/255}return S}
function tri(M,p,l,nearest=false,B=0){l=clamp(l,0,M.length-1);if(nearest)return sample(M,p,Math.round(l),B);let j=Math.floor(l),u=l-j;if(B)u=Math.round(u*2**B)/2**B;let A=sample(M,p,j,B),C=sample(M,p,Math.min(j+1,M.length-1),B);return A.map((x,i)=>x+(C[i]-x)*u)}
function trace(M,pos,dir,bias,t,mode,alpha,nearest=false,B=0){let d=f(bias),T=f(t),r=Math.max(.5,fm(T,d)),L=flog(fm(2,r)),delta=flog(fa(1,T)),C=[0,0,0,0],ops=0,logs=1,max=Math.sqrt(3)*N;while(d<max&&C[3]<alpha&&ops<4096){let p=pos.map((x,i)=>fa(x,fm(d,dir[i])));if(p.some(x=>x< -r||x>N+r))break;if(mode==="direct"){L=flog(fm(2,r));logs+=ops?1:0}
let z=tri(M,p,L,nearest,B),a=1-C[3];for(let c=0;c<4;c++)C[c]+=a*z[c];ops++;let oldR=r;d=fa(d,r);r=Math.max(.5,fm(T,d));if(mode==="legacy")L=fa(L,1);else if(mode==="fast"){if(oldR===.5){if(r>.5){L=flog(fm(2,r));logs++}else L=0}else L=fa(L,delta)}}
return {C,ops,logs}}
function dirs(n){let t=unit(cross(Math.abs(n[2])<.9?[0,0,1]:[0,1,0],n)),b=unit(cross(n,t)),d=Math.SQRT1_2;return [unit(add(mul(n,d),mul(t,d))),unit(add(mul(n,d),mul(b,d))),unit(add(mul(n,d),mul(t,-d))),unit(add(mul(n,d),mul(b,-d)))]}
function samplePos(kind){if(kind==="room")return [8+rnd()*47,8+rnd()*47,8+rnd()*47];if(kind==="corridor")return [19+rnd()*26,7+rnd()*49,rnd()*N];return [rnd()*N,rnd()*N,rnd()*N]}
function avg(results,alpha,ambient){let q=[0,0,0,0];for(let a of results){let z=a.C;if(ambient&&alpha<1){let w=Math.min(1,z[3]/.95);z=z.map((x,i)=>i<3?x*w+ambient[i]*(1-w):x)}for(let i=0;i<4;i++)q[i]+=z[i]*.25}return q}
let rows=[],controls={rays:0,newMax:0,newMax8:0,newOpsDiff:0,newOpsDiff8:0,nearestNewMax:0,nearestNewOps:0};
for(let kind of ["room","corridor","slats","sparse","dense","empty"]){let base=fill(kind);for(let prop of [0,.5,1]){let M=mips(base,prop);for(let t of [.98269,1])for(let bias of [0,.01,.25,.49,.5,.51,1.5,4,8]){let alpha=t===1?1:.95,row={kind,prop,t,bias,n:0,oldSq:0,oldMax:0,newSq:0,newMax:0,oldAlphaSq:0,oldOpsDiff:0,oldOps:0,refOps:0,fastOps:0,oldAmbientSq:0,nearSq:0,phaseOldSq:0,phaseNewSq:0};for(let i=0;i<64;i++){let pos=samplePos(kind),n=unit([rnd()-.5,rnd()-.5,rnd()-.5]),dd=dirs(n),A=[],B=[],C=[],D=[],E=[],F=[],G=[],H=[];for(let dir of dd){let a=trace(M,pos,dir,bias,t,"direct",alpha),b=trace(M,pos,dir,bias,t,"legacy",alpha),c=trace(M,pos,dir,bias,t,"fast",alpha),d0=trace(M,pos,dir,bias,t,"direct",alpha,false,8),e0=trace(M,pos,dir,bias,t,"fast",alpha,false,8),f0=trace(M,pos,dir,bias,t,"legacy",alpha,false,8),g0=trace(M,pos,dir,bias,t,"direct",alpha,true),h0=trace(M,pos,dir,bias,t,"fast",alpha,true);
controls.rays++;let er=Math.max(...a.C.map((x,i)=>Math.abs(x-c.C[i]))),e8=Math.max(...d0.C.map((x,i)=>Math.abs(x-e0.C[i]))),en=Math.max(...g0.C.map((x,i)=>Math.abs(x-h0.C[i])));controls.newMax=Math.max(controls.newMax,er);controls.newMax8=Math.max(controls.newMax8,e8);controls.nearestNewMax=Math.max(controls.nearestNewMax,en);controls.newOpsDiff+=a.ops!==c.ops;controls.newOpsDiff8+=d0.ops!==e0.ops;controls.nearestNewOps+=g0.ops!==h0.ops;row.oldOpsDiff+=a.ops!==b.ops;row.oldOps+=b.ops;row.refOps+=a.ops;row.fastOps+=c.ops;A.push(a);B.push(b);C.push(c);D.push(d0);E.push(e0);F.push(f0);G.push(g0);H.push(h0)}
let a=avg(A,alpha),b=avg(B,alpha),c=avg(C,alpha),d=avg(D,alpha),e=avg(E,alpha),ff=avg(F,alpha),aa=avg(A,alpha,[.12,.16,.2]),bb=avg(B,alpha,[.12,.16,.2]);row.n++;for(let k=0;k<3;k++){row.oldSq+=(a[k]-b[k])**2/3;row.newSq+=(a[k]-c[k])**2/3;row.oldMax=Math.max(row.oldMax,Math.abs(a[k]-b[k]));row.newMax=Math.max(row.newMax,Math.abs(a[k]-c[k]));row.oldAmbientSq+=(aa[k]-bb[k])**2/3;row.phaseOldSq+=(d[k]-ff[k])**2/3;row.phaseNewSq+=(d[k]-e[k])**2/3}row.oldAlphaSq+=(a[3]-b[3])**2}
for(let k of ["oldSq","newSq","oldAlphaSq","oldAmbientSq","phaseOldSq","phaseNewSq"])row[k+"RMS"]=Math.sqrt(row[k]/row.n);rows.push(row)}}}
return{rows,controls};}
function generalVolume(){
const f=Math.fround,fa=(a,b)=>f(f(a)+f(b)),fm=(a,b)=>f(f(a)*f(b)),flog=x=>f(Math.log2(f(x)));
let seed=712301;function rnd(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/2**32}
function sched(t,bias,max,mode,F32=false,rebase=0){let d=F32?f(bias):bias,t0=F32?f(t):t,R=Math.max(.5,F32?fm(t0,d):t0*d),L=F32?flog(fm(2,R)):Math.log2(2*R),logs=1,delta=F32?flog(fa(1,t0)):Math.log2(1+t0),growth=0,usedDelta=false,a=[];
if(mode==="fast"&&R===.5){L=0;logs=0}
while(d<max&&a.length<10000){let direct=F32?flog(fm(2,R)):Math.log2(2*R);if(mode==="direct"){L=direct;logs+=a.length?1:0}a.push([d,R,L,direct]);let oldR=R;d=F32?fa(d,R):d+R;R=Math.max(.5,F32?fm(t0,d):t0*d);if(d>=max)break;
if(mode==="native45")L=F32?fa(L,1):L+1;
else if(mode==="fast"){
 if(oldR===.5){if(R===.5)L=0;else{L=F32?flog(fm(2,R)):Math.log2(2*R);logs++;growth=0}}
 else{if(!usedDelta&&t0!==1&&t0!==f(.98269)){logs++;usedDelta=true}growth++;if(rebase>0&&growth%rebase===0){L=F32?flog(fm(2,R)):Math.log2(2*R);logs++}else L=F32?fa(L,delta):L+delta}
}
}
return{a,logs}}


const N=64,clamp=(x,a,b)=>Math.max(a,Math.min(b,x)),V=(x=0,y=0,z=0)=>[x,y,z],norm=a=>Math.hypot(...a),unit=a=>{let n=norm(a);return a.map(x=>x/n)},cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],add=(a,b)=>a.map((x,i)=>x+b[i]),mul=(a,b)=>a.map(x=>x*b);
function fill(kind){
let data=new Float32Array(N*N*N*4),occ=new Uint8Array(N*N*N);
for(let z=0;z<N;z++)for(let y=0;y<N;y++)for(let x=0;x<N;x++){let i=(z*N+y)*N+x,p=0,C=[0,0,0];
if(kind==="room"){p=(x===7||x===56||y===7||y===56||z===7||z===56);C=x===7?[1.6,.1,.08]:x===56?[.1,1.3,.2]:y===7?[.2,.2,.25]:z===56?[.2,.4,1.5]:[.35,.3,.2];if(y===56&&x>24&&x<40&&z>24&&z<40)C=[3,2.4,1.8]}
if(kind==="corridor"){p=(x===18||x===46||y===6||y===57||((z%16===4)&&(x>18&&x<21||x>43&&x<46)));C=x<20?[1.1,.15,.1]:x>44?[.15,.65,1.1]:[.4,.35,.25];if(z%16===4&&y>25&&y<36)C=[2.8,1.4,.4]}
if(kind==="slats"){p=(z%9===0&&x>6&&x<58&&y>6&&y<58)||(y===5);C=(z/9|0)&1?[1.4,.2,.2]:[.15,.8,1.6];if(y===5)C=[.2,.2,.2]}
if(kind==="sparse"){p=rnd()<.012;C=[4*rnd(),4*rnd(),4*rnd()]}
if(kind==="dense"){p=(x+y+z)%9!==0;C=[x/N*2,y/N*2,z/N*2]}
if(kind==="empty"){p=0}
if(p){occ[i]=1;data[4*i]=C[0];data[4*i+1]=C[1];data[4*i+2]=C[2];data[4*i+3]=1}}
return {n:N,data,occ}}
function mips(base,prop){let cur=base,A=[];
while(true){let {n,data,occ}=cur,Q=new Uint8Array(data.length);for(let i=0;i<data.length;i+=4){for(let k=0;k<3;k++)Q[i+k]=Math.round(clamp(data[i+k]/2,0,1)*255);Q[i+3]=Math.floor(clamp(data[i+3],0,1)*255+1e-10)}A.push({n,Q});if(n===1)break;let h=n>>1,D=new Float32Array(h*h*h*4),O=new Uint8Array(h*h*h);
for(let z=0;z<h;z++)for(let y=0;y<h;y++)for(let x=0;x<h;x++){let o=(z*h+y)*h+x,s=[0,0,0,0],cnt=0;for(let k=0;k<8;k++){let i=((2*z+(k>>2))*n+2*y+((k>>1)&1))*n+2*x+(k&1);if(!occ[i])continue;cnt++;for(let c=0;c<4;c++)s[c]+=data[i*4+c]}if(cnt){O[o]=1;let div=8*(1-prop)+cnt*prop;for(let c=0;c<3;c++)D[4*o+c]=s[c]/div;D[4*o+3]=s[3]/8}}
cur={n:h,data:D,occ:O}}
return A}
function sample(M,p,l,B=0){let {n,Q}=M[l],q=p.map(x=>x/N*n-.5),i=q.map(Math.floor),a=q.map((v,k)=>v-i[k]);if(B)a=a.map(x=>Math.round(x*2**B)/2**B);let S=[0,0,0,0];for(let k=0;k<8;k++){let x=k&1,y=(k>>1)&1,z=k>>2,j=(clamp(i[2]+z,0,n-1)*n+clamp(i[1]+y,0,n-1))*n+clamp(i[0]+x,0,n-1),w=(x?a[0]:1-a[0])*(y?a[1]:1-a[1])*(z?a[2]:1-a[2]);for(let c=0;c<4;c++)S[c]+=Q[4*j+c]*w/255}return S}
function tri(M,p,l,nearest=false,B=0){l=clamp(l,0,M.length-1);if(nearest)return sample(M,p,Math.round(l),B);let j=Math.floor(l),u=l-j;if(B)u=Math.round(u*2**B)/2**B;let A=sample(M,p,j,B),C=sample(M,p,Math.min(j+1,M.length-1),B);return A.map((x,i)=>x+(C[i]-x)*u)}
function trace(M,pos,dir,bias,t,mode,alpha,nearest=false,B=0){let d=f(bias),T=f(t),r=Math.max(.5,fm(T,d)),L=flog(fm(2,r)),delta=flog(fa(1,T)),C=[0,0,0,0],ops=0,logs=1,max=Math.sqrt(3)*N;while(d<max&&C[3]<alpha&&ops<4096){let p=pos.map((x,i)=>fa(x,fm(d,dir[i])));if(p.some(x=>x< -r||x>N+r))break;if(mode==="direct"){L=flog(fm(2,r));logs+=ops?1:0}
let z=tri(M,p,L,nearest,B),a=1-C[3];for(let c=0;c<4;c++)C[c]+=a*z[c];ops++;let oldR=r;d=fa(d,r);r=Math.max(.5,fm(T,d));if(mode==="legacy")L=fa(L,1);else if(mode==="fast"){if(oldR===.5){if(r>.5){L=flog(fm(2,r));logs++}else L=0}else L=fa(L,delta)}}
return {C,ops,logs}}
function dirs(n){let t=unit(cross(Math.abs(n[2])<.9?[0,0,1]:[0,1,0],n)),b=unit(cross(n,t)),d=Math.SQRT1_2;return [unit(add(mul(n,d),mul(t,d))),unit(add(mul(n,d),mul(b,d))),unit(add(mul(n,d),mul(t,-d))),unit(add(mul(n,d),mul(b,-d)))]}
function samplePos(kind){if(kind==="room")return [8+rnd()*47,8+rnd()*47,8+rnd()*47];if(kind==="corridor")return [19+rnd()*26,7+rnd()*49,rnd()*N];return [rnd()*N,rnd()*N,rnd()*N]}
function avg(results,alpha,ambient){let q=[0,0,0,0];for(let a of results){let z=a.C;if(ambient&&alpha<1){let w=Math.min(1,z[3]/.95);z=z.map((x,i)=>i<3?x*w+ambient[i]*(1-w):x)}for(let i=0;i<4;i++)q[i]+=z[i]*.25}return q}


function general(M,pos,dir,bias,t,mode,alpha,nearest=false,B=0){let d=f(bias),T=f(t),r=Math.max(.5,fm(T,d)),L=r===.5?0:flog(fm(2,r)),delta=flog(fa(1,T)),C=[0,0,0,0],ops=0,logs=mode==="fast"&&r>.5?1:0,deltaUsed=false,grow=0,max=Math.sqrt(3)*N,maxLod=0;while(d<max&&C[3]<alpha&&ops<4096){let p=pos.map((x,i)=>fa(x,fm(d,dir[i])));if(p.some(x=>x< -r||x>N+r))break;
let ref=flog(fm(2,r));if(mode==="direct"){L=ref;logs++}else if(mode==="clamp"){L=r===.5?0:ref;logs+=r>.5}else maxLod=Math.max(maxLod,Math.abs(L-ref));
let z=tri(M,p,L,nearest,B),a=1-C[3];for(let c=0;c<4;c++)C[c]+=a*z[c];ops++;let oldR=r;d=fa(d,r);r=Math.max(.5,fm(T,d));if(mode==="fast"&&d<max&&C[3]<alpha){if(oldR===.5){if(r>.5){L=flog(fm(2,r));logs++;grow=0}else L=0}else{if(!deltaUsed){logs++;deltaUsed=true}grow++;if(grow%8===0){L=flog(fm(2,r));logs++}else L=fa(L,delta)}}}
return{C,ops,logs,maxLod}}
let rows=[],ctrl={n:0,maxLod:0,maxRGB:0,maxPhaseRGB:0,maxNearest:0,opsDiff:0,phaseOpsDiff:0,nearestOpsDiff:0};
for(let kind of ["room","corridor","slats","sparse","dense","empty"]){let T=fill(kind);for(let prop of [0,.5,1]){let M=mips(T,prop);for(let range of ["mirror","mild","rough"])for(let bias of [0,1.5,4]){let row={kind,prop,range,bias,n:0,ops:0,directLogs:0,clampLogs:0,fastLogs:0,max:0,rmse:0};for(let i=0;i<96;i++){let R=range==="mirror"?rnd()*.025:range==="mild"?.025+.225*rnd():.25+.75*rnd(),t=Math.tan(R*.5*Math.PI*.99),pos=samplePos(kind),dir=unit([rnd()-.5,rnd()-.5,rnd()-.5]),a=general(M,pos,dir,bias,t,"direct",.95),b=general(M,pos,dir,bias,t,"clamp",.95),c=general(M,pos,dir,bias,t,"fast",.95),d=general(M,pos,dir,bias,t,"direct",.95,false,8),e=general(M,pos,dir,bias,t,"fast",.95,false,8),g=general(M,pos,dir,bias,t,"direct",.95,true),h=general(M,pos,dir,bias,t,"fast",.95,true);let er=Math.max(...a.C.map((x,j)=>Math.abs(x-c.C[j]))),ep=Math.max(...d.C.map((x,j)=>Math.abs(x-e.C[j]))),en=Math.max(...g.C.map((x,j)=>Math.abs(x-h.C[j])));if(Math.max(...a.C.map((x,j)=>Math.abs(x-b.C[j])))!==0)throw Error("clamp mismatch");
row.n++;row.ops+=a.ops;row.directLogs+=a.logs;row.clampLogs+=b.logs;row.fastLogs+=c.logs;row.max=Math.max(row.max,er);row.rmse+=er*er;ctrl.n++;ctrl.maxLod=Math.max(ctrl.maxLod,c.maxLod);ctrl.maxRGB=Math.max(ctrl.maxRGB,er);ctrl.maxPhaseRGB=Math.max(ctrl.maxPhaseRGB,ep);ctrl.maxNearest=Math.max(ctrl.maxNearest,en);ctrl.opsDiff+=a.ops!==c.ops;ctrl.phaseOpsDiff+=d.ops!==e.ops;ctrl.nearestOpsDiff+=g.ops!==h.ops}
row.rmse=Math.sqrt(row.rmse/row.n);rows.push(row)}}}
return {rows,ctrl};}
console.log(JSON.stringify({schedules:schedules(),clamp:clampComparison(),volume:volume(),generalVolume:generalVolume()},null,2));