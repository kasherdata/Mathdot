// CPU-only original aggregation research, kernel data from pinned Mathdot MIT shader.
const KERNELS={"11":[[0.560479,0.669086,0.784728,0],[0.0771802,0.113491,0.0793803,0.08],[0.0821904,0.0358608,0.0209261,0.32],[0.03639,0.0130999,0.00643685,0.72],[0.0192831,0.00282018,0.00084214,1.28],[0.00471691,0.000184771,0.0000507565,2]],"17":[[0.536343,0.624624,0.748867,0],[0.0324462,0.0656718,0.0532821,0.03125],[0.0582416,0.0659959,0.0411329,0.125],[0.0571056,0.0287432,0.0172844,0.28125],[0.0347317,0.0151085,0.00871983,0.5],[0.0216301,0.00794618,0.00376991,0.78125],[0.0144609,0.00317269,0.00106399,1.125],[0.0100386,0.000914679,0.000275702,1.53125],[0.00317394,0.000134823,0.0000377269,2]],"25":[[0.530605,0.613514,0.739601,0],[0.0211412,0.0459286,0.0378196,0.0208333],[0.0402784,0.0657244,0.04631,0.0833333],[0.0493588,0.0367726,0.0219485,0.1875],[0.0410172,0.0199899,0.0118481,0.333333],[0.0263642,0.0119715,0.00684598,0.520833],[0.017924,0.00711691,0.00347194,0.75],[0.0128496,0.00356329,0.00132016,1.02083],[0.0094389,0.00139119,0.000416598,1.33333],[0.00700976,0.00049366,0.000151938,1.6875],[0.00500364,0.00020094,0.0000528848,2.08333],[0.00333804,0.0000785443,0.000012945,2.52083],[0.000973794,0.0000111862,9.43437e-7,3]]};
function support(){
let seed=916337;function rnd(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/2**32}
const K=KERNELS,eps=.001,delta=1/512,clamp=(x,a,b)=>Math.max(a,Math.min(b,x)),f=Math.fround,fa=(a,b)=>f(f(a)+f(b)),fm=(a,b)=>f(f(a)*f(b)),fd=(a,b)=>f(f(a)/f(b)),N=512;
function half(x){if(x===0)return x;let s=Math.sign(x),a=Math.abs(x);if(a>65519)return s*Infinity;let e=Math.floor(Math.log2(a)),q=2**Math.max(-24,e-10),k=a/q,l=Math.floor(k),v=k-l>.5||k-l===.5&&(l&1)?l+1:l;return s*v*q}
function at(T,x){return T[clamp(x,0,T.length-1)]}
function samp(T,p,B=0){let j=Math.floor(p),t=p-j;if(B)t=Math.round(t*2**B)/2**B;let a=at(T,j),b=at(T,j+1);return a.map((x,i)=>x+(b[i]-x)*t)}
function wt(k,skin){return skin?k.slice(0,3):[k[0],k[0],k[0]]}
function native(T,x,r,k,B=0,F32=false){let C=T[x],skin=C[3]<0,W=wt(k[0],skin),D=W.slice(),S=W.map((w,c)=>F32?fm(w,C[c]):w*C[c]),ops=0,prefix=[];for(let sign of [1,-1]){let p=0;for(let i=1;i<k.length;i++){let z=samp(T,x+sign*r*k[i][3],B);if(F32)z=z.map(f);ops++;if(Math.abs(z[3])<eps)break;let w=wt(k[i],skin);p++;for(let c=0;c<3;c++){S[c]=F32?fa(S[c],fm(z[c],w[c])):S[c]+z[c]*w[c];D[c]=F32?fa(D[c],w[c]):D[c]+w[c]}}
prefix.push(p)}
return {C:S.map((s,c)=>F32?fd(s,D[c]):s/D[c]),prefix,ops,D}}
function moments(k,skin,p){let W=[0,0,0],M=[0,0,0];for(let i=1;i<=p;i++)for(let c=0;c<3;c++){let w=skin?k[i][c]:k[i][0];W[c]+=w;M[c]+=w*k[i][3]}return{W,M}}
// Support <=1, all color via two neighbors and retained prefix moments. General K uses lazy texel point fetch + weight aggregation.
function candidate(T,x,r,k,limit=1,guard=true,B=0,budget=.005){let C=T[x],skin=C[3]<0,centerW=wt(k[0],skin),weights=new Map([[x,centerW.slice()]]),cache=new Map([[x,C]]),ops=0,prefix=[],bounds=[0,0,0],D=centerW.slice(),attempt=r*k.at(-1)[3]<=limit+1e-12;
if(!attempt)return {attempt:false,ok:false,ops:0};let amb=false,signSafe=0,maxDiff=0;
function get(i){i=clamp(i,0,T.length-1);if(!cache.has(i)){cache.set(i,T[i]);ops++}return [i,cache.get(i)]}
function addWeight(i,c,w){if(!weights.has(i))weights.set(i,[0,0,0]);weights.get(i)[c]+=w}
for(let sign of [1,-1]){let p=0;if(limit===1){let [j,Y]=get(x+sign),Da=Y[3]-C[3],same=(C[3]>=eps+1e-6&&Y[3]>=eps+1e-6)||(C[3]<=-eps-1e-6&&Y[3]<=-eps-1e-6);if(same){p=k.length-1;signSafe++}else for(let i=1;i<k.length;i++){let t=r*k[i][3],A=C[3]+Da*t;if(guard&&Math.abs(Math.abs(A)-eps)<=delta*Math.abs(Da)+1e-6)amb=true;if(Math.abs(A)<eps)break;p++;}
let {W,M}=moments(k,skin,p);for(let c=0;c<3;c++){let b=r*M[c];addWeight(j,c,b);addWeight(x,c,W[c]-b);D[c]+=W[c];bounds[c]+=delta*Math.abs(Y[c]-C[c])*W[c];maxDiff=Math.max(maxDiff,Math.abs(Y[c]-C[c]))}
}else{
for(let i=1;i<k.length;i++){let z=r*k[i][3],b=Math.floor(z),t=z-b,[j,Y]=get(x+sign*b),[l,Z]=get(x+sign*(b+1)),A=Y[3]+(Z[3]-Y[3])*t;
if(guard&&Math.abs(Math.abs(A)-eps)<=delta*Math.abs(Z[3]-Y[3])+1e-6)amb=true;if(Math.abs(A)<eps)break;p++;let W=wt(k[i],skin);for(let c=0;c<3;c++){addWeight(j,c,W[c]*(1-t));addWeight(l,c,W[c]*t);D[c]+=W[c];bounds[c]+=delta*Math.abs(Y[c]-Z[c])*W[c];maxDiff=Math.max(maxDiff,Math.abs(Y[c]-Z[c]))}}}
prefix.push(p)}
let Bc=bounds.map((b,c)=>b/D[c]),Bmax=Math.max(...Bc),ok=!guard||(!amb&&Bmax<=budget),S=[0,0,0],S32=[0,0,0],D32=[0,0,0];
for(let [j,W] of weights){let Y=cache.get(j)??T[j];for(let c=0;c<3;c++){S[c]+=Y[c]*W[c];S32[c]=fa(S32[c],fm(Y[c],W[c]));D32[c]=fa(D32[c],W[c])}}
return {attempt,ok,amb,ops,prefix,C:S.map((s,c)=>s/D[c]),C32:S32.map((s,c)=>fd(s,D32[c])),Bmax,signSafe,maxDiff}}
function gen(kind){return Array.from({length:N},(_,i)=>{let x=i/(N-1),a=0,rgb=[.5+.4*Math.sin(x*14),.3+.2*Math.cos(x*21),.2+.1*Math.sin(x*31)];if(kind==="lowSmooth")a=-(.004+.04*(.5+.5*Math.sin(x*17)));else if(kind==="heroSkin"){a=x<.07||x>.91?0:-(.2+.65*(.5+.5*Math.sin(x*12)));rgb=rgb.map((v,j)=>v*(1+.4*Math.sin(x*20+j)))}else if(kind==="edges"){a=i%46<8?0:i%46<25?-(.006+.13*rnd()):.015+.08*rnd();rgb=rgb.map((v,j)=>i%46<23?v:4*v+.5*rnd())}else if(kind==="random"){a=rnd()<.25?0:(rnd()<.5?-1:1)*(.002+.6*rnd());rgb=rgb.map(()=>20*(rnd()-.15))}else if(kind==="nearGate"){a=(rnd()<.5?-1:1)*(.00085+.0003*rnd());rgb=rgb.map(v=>v*2)}else a=-(.03+.15*(.5+.5*Math.sin(x*9)));
return [...rgb,a].map(half)})}
let rows=[],ctrl={idealQueries:0,idealPrefixFail:0,maxIdealError:0,phaseCertified:0,phasePrefixFail:0,phaseBoundViolations:0,maxPhaseError:0,halfMismatch:0,maxHalfDiff:0};
for(let kind of ["lowSmooth","heroSkin","edges","random","nearGate","midSmooth"])for(let dim of [1080,1920,2160,3840])for(let quality of [11,17,25]){let k=K[quality],row={kind,dim,quality,n:0,opsNative:0,fast1:{attempt:0,accept:0,amb:0,ops:0,net:0,ideal:0,phase:0,signSafe:0,wave:0,waveNative:0,waveMixed:0},fast4:{attempt:0,accept:0,amb:0,ops:0,net:0,ideal:0,phase:0,signSafe:0,wave:0,waveNative:0,waveMixed:0}};
for(let f0=0;f0<4;f0++){let T=gen(kind),waves={fast1:[],fast4:[]};for(let x=0;x<N;x++){let a=Math.abs(T[x][3]);if(a===0){for(let v of Object.values(waves))v.push({native:0,fast:0,fallback:0});continue;}
let z=.4+12*(.5+.5*Math.sin(x/N*11+f0)),unit=.8+.1*f0,r=(.99*.05+.01*unit/z)*a*dim/3,n=native(T,x,r,k,0),q=native(T,x,r,k,8,true);row.n++;row.opsNative+=q.ops;
for(let limit of [1,4]){let S=row["fast"+limit],A=candidate(T,x,r,k,limit,true,8,.005);if(!A.attempt){S.net+=q.ops;waves["fast"+limit].push({native:q.ops,fast:0,fallback:q.ops});continue}S.attempt++;S.ops+=A.ops;S.signSafe+=A.signSafe;S.amb+=A.amb;ctrl.idealQueries++;ctrl.idealPrefixFail+=A.prefix.some((v,i)=>v!==n.prefix[i]);let e=Math.max(...A.C.map((v,i)=>Math.abs(v-n.C[i])));ctrl.maxIdealError=Math.max(ctrl.maxIdealError,e);if(A.ok){S.accept++;S.net+=A.ops;ctrl.phaseCertified++;ctrl.phasePrefixFail+=A.prefix.some((v,i)=>v!==q.prefix[i]);let er=Math.max(...A.C.map((v,i)=>Math.abs(v-q.C[i])));ctrl.maxPhaseError=Math.max(ctrl.maxPhaseError,er);ctrl.phaseBoundViolations+=er>A.Bmax+1e-5;let hd=Math.max(...A.C32.map((v,i)=>Math.abs(half(v)-half(q.C[i]))));ctrl.halfMismatch+=hd>0;ctrl.maxHalfDiff=Math.max(ctrl.maxHalfDiff,hd);waves["fast"+limit].push({native:q.ops,fast:A.ops,fallback:0})}else{S.net+=A.ops+q.ops;waves["fast"+limit].push({native:q.ops,fast:A.ops,fallback:q.ops})}
}}
for(let limit of [1,4]){let S=row["fast"+limit],v=waves["fast"+limit];for(let j=0;j<v.length;j+=32){let a=v.slice(j,j+32),n=Math.max(...a.map(x=>x.native)),p=Math.max(...a.map(x=>x.fast)),q=Math.max(...a.map(x=>x.fallback));S.waveNative+=n;S.wave+=p+q;S.waveMixed+=(p>0&&q>0)}}}
rows.push(row)}
return{rows,ctrl};}
function groups(){
let seed=916337;function rnd(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/2**32}
const K=KERNELS,eps=.001,delta=1/512,clamp=(x,a,b)=>Math.max(a,Math.min(b,x)),f=Math.fround,fa=(a,b)=>f(f(a)+f(b)),fm=(a,b)=>f(f(a)*f(b)),fd=(a,b)=>f(f(a)/f(b)),N=512;
function half(x){if(x===0)return x;let s=Math.sign(x),a=Math.abs(x);if(a>65519)return s*Infinity;let e=Math.floor(Math.log2(a)),q=2**Math.max(-24,e-10),k=a/q,l=Math.floor(k),v=k-l>.5||k-l===.5&&(l&1)?l+1:l;return s*v*q}
function at(T,x){return T[clamp(x,0,T.length-1)]}
function samp(T,p,B=0){let j=Math.floor(p),t=p-j;if(B)t=Math.round(t*2**B)/2**B;let a=at(T,j),b=at(T,j+1);return a.map((x,i)=>x+(b[i]-x)*t)}
function wt(k,skin){return skin?k.slice(0,3):[k[0],k[0],k[0]]}
function native(T,x,r,k,B=0,F32=false){let C=T[x],skin=C[3]<0,W=wt(k[0],skin),D=W.slice(),S=W.map((w,c)=>F32?fm(w,C[c]):w*C[c]),ops=0,prefix=[];for(let sign of [1,-1]){let p=0;for(let i=1;i<k.length;i++){let z=samp(T,x+sign*r*k[i][3],B);if(F32)z=z.map(f);ops++;if(Math.abs(z[3])<eps)break;let w=wt(k[i],skin);p++;for(let c=0;c<3;c++){S[c]=F32?fa(S[c],fm(z[c],w[c])):S[c]+z[c]*w[c];D[c]=F32?fa(D[c],w[c]):D[c]+w[c]}}
prefix.push(p)}
return {C:S.map((s,c)=>F32?fd(s,D[c]):s/D[c]),prefix,ops,D}}
function moments(k,skin,p){let W=[0,0,0],M=[0,0,0];for(let i=1;i<=p;i++)for(let c=0;c<3;c++){let w=skin?k[i][c]:k[i][0];W[c]+=w;M[c]+=w*k[i][3]}return{W,M}}
// Support <=1, all color via two neighbors and retained prefix moments. General K uses lazy texel point fetch + weight aggregation.
function candidate(T,x,r,k,limit=1,guard=true,B=0,budget=.005){let C=T[x],skin=C[3]<0,centerW=wt(k[0],skin),weights=new Map([[x,centerW.slice()]]),cache=new Map([[x,C]]),ops=0,prefix=[],bounds=[0,0,0],D=centerW.slice(),attempt=r*k.at(-1)[3]<=limit+1e-12;
if(!attempt)return {attempt:false,ok:false,ops:0};let amb=false,signSafe=0,maxDiff=0;
function get(i){i=clamp(i,0,T.length-1);if(!cache.has(i)){cache.set(i,T[i]);ops++}return [i,cache.get(i)]}
function addWeight(i,c,w){if(!weights.has(i))weights.set(i,[0,0,0]);weights.get(i)[c]+=w}
for(let sign of [1,-1]){let p=0;if(limit===1){let [j,Y]=get(x+sign),Da=Y[3]-C[3],same=(C[3]>=eps+1e-6&&Y[3]>=eps+1e-6)||(C[3]<=-eps-1e-6&&Y[3]<=-eps-1e-6);if(same){p=k.length-1;signSafe++}else for(let i=1;i<k.length;i++){let t=r*k[i][3],A=C[3]+Da*t;if(guard&&Math.abs(Math.abs(A)-eps)<=delta*Math.abs(Da)+1e-6)amb=true;if(Math.abs(A)<eps)break;p++;}
let {W,M}=moments(k,skin,p);for(let c=0;c<3;c++){let b=r*M[c];addWeight(j,c,b);addWeight(x,c,W[c]-b);D[c]+=W[c];bounds[c]+=delta*Math.abs(Y[c]-C[c])*W[c];maxDiff=Math.max(maxDiff,Math.abs(Y[c]-C[c]))}
}else{
for(let i=1;i<k.length;i++){let z=r*k[i][3],b=Math.floor(z),t=z-b,[j,Y]=get(x+sign*b),[l,Z]=get(x+sign*(b+1)),A=Y[3]+(Z[3]-Y[3])*t;
if(guard&&Math.abs(Math.abs(A)-eps)<=delta*Math.abs(Z[3]-Y[3])+1e-6)amb=true;if(Math.abs(A)<eps)break;p++;let W=wt(k[i],skin);for(let c=0;c<3;c++){addWeight(j,c,W[c]*(1-t));addWeight(l,c,W[c]*t);D[c]+=W[c];bounds[c]+=delta*Math.abs(Y[c]-Z[c])*W[c];maxDiff=Math.max(maxDiff,Math.abs(Y[c]-Z[c]))}}}
prefix.push(p)}
let Bc=bounds.map((b,c)=>b/D[c]),Bmax=Math.max(...Bc),ok=!guard||(!amb&&Bmax<=budget),S=[0,0,0],S32=[0,0,0],D32=[0,0,0];
for(let [j,W] of weights){let Y=cache.get(j)??T[j];for(let c=0;c<3;c++){S[c]+=Y[c]*W[c];S32[c]=fa(S32[c],fm(Y[c],W[c]));D32[c]=fa(D32[c],W[c])}}
return {attempt,ok,amb,ops,prefix,C:S.map((s,c)=>s/D[c]),C32:S32.map((s,c)=>fd(s,D32[c])),Bmax,signSafe,maxDiff}}
function gen(kind){return Array.from({length:N},(_,i)=>{let x=i/(N-1),a=0,rgb=[.5+.4*Math.sin(x*14),.3+.2*Math.cos(x*21),.2+.1*Math.sin(x*31)];if(kind==="lowSmooth")a=-(.004+.04*(.5+.5*Math.sin(x*17)));else if(kind==="heroSkin"){a=x<.07||x>.91?0:-(.2+.65*(.5+.5*Math.sin(x*12)));rgb=rgb.map((v,j)=>v*(1+.4*Math.sin(x*20+j)))}else if(kind==="edges"){a=i%46<8?0:i%46<25?-(.006+.13*rnd()):.015+.08*rnd();rgb=rgb.map((v,j)=>i%46<23?v:4*v+.5*rnd())}else if(kind==="random"){a=rnd()<.25?0:(rnd()<.5?-1:1)*(.002+.6*rnd());rgb=rgb.map(()=>20*(rnd()-.15))}else if(kind==="nearGate"){a=(rnd()<.5?-1:1)*(.00085+.0003*rnd());rgb=rgb.map(v=>v*2)}else a=-(.03+.15*(.5+.5*Math.sin(x*9)));
return [...rgb,a].map(half)})}


function grouped(T,x,r,k,B=8,guard=true,budget=.005){let C=T[x],skin=C[3]<0,W=wt(k[0],skin),D=W.slice(),S=W.map((w,c)=>w*C[c]),cache=new Map([[x,C]]),ops=0,prefix=[],bound=[0,0,0],groupN=0,groupFail=0,seq=[];
function get(i){i=clamp(i,0,T.length-1);if(!cache.has(i)){cache.set(i,T[i]);ops++;return[cache.get(i),1]}return[cache.get(i),0]}
function add(z,w){for(let c=0;c<3;c++){S[c]+=z[c]*w[c];D[c]+=w[c]}}
for(let sign of [1,-1]){let i=1,p=0;while(i<k.length){let off=r*k[i][3],cell=Math.floor(off),j=i+1;while(j<k.length&&Math.floor(r*k[j][3])===cell)j++;
if(j-i>=3||cell===0&&j-i>=2){let [Y,g0]=get(x+sign*cell),[Z,g1]=get(x+sign*(cell+1)),gops=g0+g1,Da=Z[3]-Y[3],maxDiff=Math.max(...Y.slice(0,3).map((v,c)=>Math.abs(v-Z[c]))),valid=!guard||delta*maxDiff<=budget,v=[],stop=false,amb=false;
for(let n=i;n<j;n++){let t=r*k[n][3]-cell,A=Y[3]+Da*t;if(guard&&Math.abs(Math.abs(A)-eps)<=delta*Math.abs(Da)+1e-6)amb=true;if(Math.abs(A)<eps){stop=true;break}v.push({t,w:wt(k[n],skin)})}
if(valid&&!amb){groupN++;let sums=[0,0,0],mom=[0,0,0];for(let z of v)for(let c=0;c<3;c++){sums[c]+=z.w[c];mom[c]+=z.w[c]*z.t}for(let c=0;c<3;c++){S[c]+=Y[c]*(sums[c]-mom[c])+Z[c]*mom[c];D[c]+=sums[c];bound[c]+=delta*Math.abs(Y[c]-Z[c])*sums[c]}seq.push({point:gops,native:0});p+=v.length;if(stop)break;i=j;continue}
else{groupFail++;seq.push({point:gops,native:0})}}
// original sample one
let Z=samp(T,x+sign*off,B);ops++;seq.push({point:0,native:1});if(Math.abs(Z[3])<eps)break;add(Z,wt(k[i],skin));p++;i++;
}prefix.push(p)}
return{C:S.map((s,c)=>s/D[c]),prefix,ops,bound:Math.max(...bound.map((v,c)=>v/D[c])),groupN,groupFail,seq}}
let rows=[],ctrl={n:0,idealPrefixFail:0,idealMax:0,phasePrefixFail:0,phaseBoundFail:0,maxPhaseError:0};
for(let kind of ["lowSmooth","heroSkin","edges","random","nearGate","midSmooth"])for(let dim of [1080,1920,2160,3840])for(let quality of [11,17,25]){let k=K[quality],row={kind,dim,quality,n:0,group:0,fail:0,ops:0,native:0,active:0,wave:0,waveNative:0};
for(let f0=0;f0<4;f0++){let T=gen(kind),seq=[];for(let x=0;x<N;x++){let a=Math.abs(T[x][3]);if(a===0){seq.push({native:0,A:[]});continue}let z=.4+12*(.5+.5*Math.sin(x/N*11+f0)),unit=.8+.1*f0,r=(.99*.05+.01*unit/z)*a*dim/3,n=native(T,x,r,k,0),q=native(T,x,r,k,8),A=grouped(T,x,r,k,8,true),B=grouped(T,x,r,k,0,false);row.n++;ctrl.n++;row.group+=A.groupN;row.fail+=A.groupFail;row.active+=A.groupN>0;row.ops+=A.ops;row.native+=q.ops;ctrl.idealPrefixFail+=B.prefix.some((v,i)=>v!==n.prefix[i]);ctrl.idealMax=Math.max(ctrl.idealMax,...B.C.map((v,i)=>Math.abs(v-n.C[i])));ctrl.phasePrefixFail+=A.prefix.some((v,i)=>v!==q.prefix[i]);let e=Math.max(...A.C.map((v,i)=>Math.abs(v-q.C[i])));ctrl.maxPhaseError=Math.max(ctrl.maxPhaseError,e);ctrl.phaseBoundFail+=e>A.bound+1e-12;seq.push({native:q.ops,A:A.seq})}
for(let j=0;j<seq.length;j+=32){let a=seq.slice(j,j+32),n=Math.max(...a.map(v=>v.native)),l=Math.max(...a.map(v=>v.A.length));row.waveNative+=n;for(let i=0;i<l;i++){let p=Math.max(...a.map(v=>v.A[i]?.point??0)),q=Math.max(...a.map(v=>v.A[i]?.native??0));row.wave+=p+q;}}}
rows.push(row)}
return{rows,ctrl};}
console.log(JSON.stringify({support:support(),groups:groups()},null,2));