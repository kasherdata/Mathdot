// Build fixed input buffers for the independent RD readback fixture.
function build(){
// Original affine skin frame research, emulates source float32 stages.
const f=Math.fround,add=(a,b)=>f(f(a)+f(b)),sub=(a,b)=>f(f(a)-f(b)),mul=(a,b)=>f(f(a)*f(b)),div=(a,b)=>f(f(a)/f(b));
const dotF=(a,b)=>add(add(mul(a[0],b[0]),mul(a[1],b[1])),mul(a[2],b[2]));
const crossF=(a,b)=>[sub(mul(a[1],b[2]),mul(a[2],b[1])),sub(mul(a[2],b[0]),mul(a[0],b[2])),sub(mul(a[0],b[1]),mul(a[1],b[0]))];
const normF=a=>f(Math.sqrt(dotF(a,a))),normalizeF=a=>{let l=normF(a);return a.map(x=>div(x,l));};
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],norm=a=>Math.hypot(...a),normalize=a=>a.map(x=>x/norm(a)),mv=(A,v)=>A.map(a=>dot(a,v)),mvF=(A,v)=>A.map(a=>dotF(a,v)),neg=(a,s)=>a.map(x=>f(x*s));
function source(A,n,t,w){let a=crossF(A[1],A[2]),d=dotF(A[0],a),c=[dotF(a,n),dotF(crossF(A[2],A[0]),n),dotF(crossF(A[0],A[1]),n)];c=neg(c,d<0?-1:1);let l=normF(c),N=l>1e-15?c.map(x=>div(x,l)):normalizeF(mvF(A,n)),T=normalizeF(mvF(A,t));return {N,T,w,d,fallback:!(l>1e-15)};}
function good(v){return v.every(Number.isFinite)&&norm(v)>.5&&norm(v)<1.5;}
function safe(A,n,t,w,base){let M=Math.max(...A.flat().map(Math.abs));if(!Number.isFinite(M)||M<=0||!good(n)||!good(t)||Math.abs(dot(n,t))>.001||Math.abs(w)!==1)return {refuse:"input_frame_or_matrix"};
 let ordinary=M>=2**-10&&M<=2**10,B=A,mode="ordinary";if(!ordinary){let e=Math.floor(Math.log2(M));if(e<-100||e>100)return {refuse:"scale_range"};B=A.map(row=>row.map(x=>f(x*2**(-e))));if(B.some((row,i)=>row.some((x,j)=>A[i][j]!==0&&(Math.abs(x)<2**-40||x*2**e!==A[i][j]))))return {refuse:"scaled_component"};M=Math.max(...B.flat().map(Math.abs));mode="rescaled";}
 let a=crossF(B[1],B[2]),d=dotF(B[0],a),margin=2**-16*M*M*M; // generous absolute sign margin relative to matrix scale
 if(!Number.isFinite(d)||Math.abs(d)<=margin)return {refuse:"condition"};
 if(ordinary){if(!good(base.N)||!good(base.T))return {refuse:"source_frame"};return {N:base.N,T:base.T,w:w*(d<0?-1:1),d,mode:d<0?"sign_only":"no_op"};}
 let C=[dotF(a,n),dotF(crossF(B[2],B[0]),n),dotF(crossF(B[0],B[1]),n)],N=normalizeF(neg(C,d<0?-1:1)),T=normalizeF(mvF(B,t));if(!good(N)||!good(T))return {refuse:"rescaled_frame"};return {N,T,w:w*(d<0?-1:1),d,mode};}
// f32 input exact dyadics -> common integer grid for signs and vector directions.
const dv=new DataView(new ArrayBuffer(4));
function exact32(x){dv.setFloat32(0,x);let u=dv.getUint32(0),e=(u>>>23)&255,m=BigInt(u&0x7fffff);if(e)m|=1n<<23n;if(u>>>31)m=-m;return [m,e?e-150:-149];}
function integerGrid(a){let d=a.map(exact32),e=Math.min(...d.filter(q=>q[0]!==0n).map(q=>q[1]),0);return d.map(([m,k])=>m===0n?0n:m<<BigInt(k-e));}
const D=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0n),C=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
function unitBig(v){let abs=v.map(x=>x<0n?-x:x),m=abs.reduce((s,x)=>x>s?x:s,0n);if(!m)return null;let shift=Math.max(0,m.toString(2).length-52),divisor=Number(m>>BigInt(shift));let q=v.map(x=>{let a=x<0n?-x:x;return (x<0n?-1:1)*Number(a>>BigInt(shift))/divisor;});return normalize(q);}
function reference(A,n,t,w){let g=integerGrid(A.flat()),r=[g.slice(0,3),g.slice(3,6),g.slice(6,9)],det=D(r[0],C(r[1],r[2])),s=det>0n?1:det<0n?-1:0;if(!s)return {s};let ni=integerGrid(n),ti=integerGrid(t),N=unitBig([D(C(r[1],r[2]),ni),D(C(r[2],r[0]),ni),D(C(r[0],r[1]),ni)].map(x=>BigInt(s)*x)),T=unitBig(r.map(a=>D(a,ti)));if(!N||!T)return{s};let B=normalize(cross(N,T).map(x=>x*w*s));return {s,N,T,B,w:w*s};}
function octF(a){let l=add(add(Math.abs(a[0]),Math.abs(a[1])),Math.abs(a[2])),v=a.map(x=>div(x,l));let x=v[0],y=v[1];if(v[2]<0){x=mul(sub(1,Math.abs(v[1])),v[0]>=0?1:-1);y=mul(sub(1,Math.abs(v[0])),v[1]>=0?1:-1);}return[add(mul(x,.5),.5),add(mul(y,.5),.5)];}
const code=x=>Math.max(0,Math.min(65535,Math.trunc(mul(x,65535))));
function packFrame(g,bias=false){if(!good(g.N)||!good(g.T))return null;let n=octF(g.N),t=octF(g.T);if(bias)t[1]=Math.max(t[1],f(1/32767));t[1]=add(mul(t[1],.5),.5);if(g.w<0)t[1]=sub(1,t[1]);if(t[0]===0&&t[1]===1)t[0]=1;return [...n,...t].map(code);}
function unpackOct(v){let x=v[0],y=v[1],z=sub(sub(1,Math.abs(x)),Math.abs(y)),t=Math.max(-z,0);x=add(x,mul(t,-Math.sign(x)));y=add(y,mul(t,-Math.sign(y)));return normalizeF([x,y,z]);}
function unpackFrame(p){let a=p.map(x=>sub(mul(div(x,65535),2),1)),N=unpackOct(a.slice(0,2)),T=unpackOct([a[2],sub(mul(Math.abs(a[3]),2),1)]),w=Math.sign(a[3]);if(!good(N)||!good(T)||!w)return null;let B=normalizeF(neg(crossF(N,T),w));return good(B)?{N,T,B,w}:null;}
function angle(a,b){let a1=normalize(a),b1=normalize(b);return Math.atan2(norm(cross(a1,b1)),Math.max(-1,Math.min(1,dot(a1,b1))))*180/Math.PI;}
const maps=[[0,0,1],[0,.7,Math.sqrt(.51)],[.3,-.4,Math.sqrt(.75)],[.6,.6,Math.sqrt(.28)]];
function normalMap(g,v){return normalize([0,1,2].map(i=>g.T[i]*v[0]+g.B[i]*v[1]+g.N[i]*v[2]));}
function measure(g,ref){if(!g)return null;let errors=maps.map(v=>angle(normalMap(g,v),normalMap(ref,v)));return {n:angle(g.N,ref.N),t:angle(g.T,ref.T),b:angle(g.B,ref.B),mapRMS:Math.sqrt(errors.reduce((s,x)=>s+x*x,0)/errors.length),mapMax:Math.max(...errors),orth:Math.abs(dot(g.N,g.T)),hand:g.w!==ref.w};}
function rng(seed){let s=seed>>>0;return ()=>((s=(Math.imul(s,1664525)+1013904223)>>>0)/2**32);}
function randVector(r){let u=r()*2-1,a=r()*2*Math.PI,k=Math.sqrt(1-u*u);return [k*Math.cos(a),k*Math.sin(a),u];}
function rotation(r){let n=randVector(r),t=normalize(cross(n,randVector(r))),b=cross(n,t);return [[t[0],b[0],n[0]],[t[1],b[1],n[1]],[t[2],b[2],n[2]]];}
function mm(A,B){return A.map(row=>[0,1,2].map(j=>dot(row,B.map(x=>x[j]))));}
function diag(a,b,c){return [[a,0,0],[0,b,0],[0,0,c]];}
function make(kind,r,i){let rot=rotation(r),n=randVector(r),t=normalize(cross(n,randVector(r))),w=i%2?1:-1,A=rot,scale=1;
 if(kind==="reflection")A=mm(rot,diag(-1,1,1));
 if(kind==="anisotropic"||kind==="mirrored_anisotropic"||kind==="tiny_aniso"||kind==="huge_aniso"){let m=[[.125+r()*3,r()-.5,r()-.5],[0,.125+r()*3,r()-.5],[0,0,.125+r()*3]];if(kind==="mirrored_anisotropic"||((kind==="tiny_aniso"||kind==="huge_aniso")&&i%2))m[0][0]*=-1;A=mm(rot,m);if(kind==="tiny_aniso")scale=2**(-50+Math.floor(40*r()));if(kind==="huge_aniso")scale=2**(12+Math.floor(60*r()));}
 if(kind==="blended"){let second=mm(rotation(r),diag(i%3===0?-1:1,.5+r(),.5+r())),a=.1+.8*r();A=rot.map((row,j)=>row.map((x,k)=>a*x+(1-a)*second[j][k]));}
 if(kind==="near_singular"){A=mm(rot,diag(1,1,2**(-12-Math.floor(30*r()))*(i%2?-1:1)));}
 if(kind==="rank_deficient"){A=rot.map(row=>[row[0],row[1],row[1]]);}
 if(kind==="nonorth_morph"){A=mm(rot,diag(1,2,.5));t=normalize(t.map((x,j)=>x+.15*n[j]));}
 return {A:A.map(row=>row.map(x=>f(x*scale))),n:n.map(f),t:t.map(f),w};}
function agg(){return {n:0,invalid:0,n2:0,t2:0,b2:0,map2:0,mapMax:0,maxN:0,maxT:0,maxB:0,handWrong:0,maxOrth:0};}
function inspect(a,m){if(!m){a.invalid++;return;}a.n++;a.n2+=m.n*m.n;a.t2+=m.t*m.t;a.b2+=m.b*m.b;a.map2+=m.mapRMS*m.mapRMS;a.mapMax=Math.max(a.mapMax,m.mapMax);a.maxN=Math.max(a.maxN,m.n);a.maxT=Math.max(a.maxT,m.t);a.maxB=Math.max(a.maxB,m.b);a.handWrong+=m.hand;a.maxOrth=Math.max(a.maxOrth,m.orth);}
function finish(a){return {...a,nRMS:a.n?Math.sqrt(a.n2/a.n):null,tRMS:a.n?Math.sqrt(a.t2/a.n):null,bRMS:a.n?Math.sqrt(a.b2/a.n):null,mapRMS:a.n?Math.sqrt(a.map2/a.n):null};}
function axisControl(encodedInput=false){const axes=[[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]],H={cases:0,sourceWrong:0,signFixedWrong:0,biasFixedWrong:0,sourceMapMax:0,signMapMax:0,biasMapMax:0,sourceExamples:[],biasWorstTangent:0};for(let n of axes)for(let t of axes)if(dot(n,t)===0)for(let w of [-1,1])for(let A of [diag(1,1,1),diag(-1,1,1),diag(1,-1,1),diag(1,1,-1),diag(2,.5,3),diag(-2,.5,3)]){let input=encodedInput?unpackFrame(packFrame({N:n,T:t,w},true)):{N:n,T:t,w},ref=reference(A,input.N,input.T,input.w),b=source(A,input.N,input.T,input.w),a=safe(A,input.N,input.T,input.w,b);if(a.refuse)throw Error("unexpected axial refusal");let bm=measure(unpackFrame(packFrame(b)),ref),am=measure(unpackFrame(packFrame(a)),ref),cm=measure(unpackFrame(packFrame(a,true)),ref);H.cases++;H.sourceWrong+=bm.hand;H.signFixedWrong+=am.hand;H.biasFixedWrong+=cm.hand;H.sourceMapMax=Math.max(H.sourceMapMax,bm.mapMax);H.signMapMax=Math.max(H.signMapMax,am.mapMax);H.biasMapMax=Math.max(H.biasMapMax,cm.mapMax);H.biasWorstTangent=Math.max(H.biasWorstTangent,cm.t);if(am.hand&&H.sourceExamples.length<3)H.sourceExamples.push({A,n,t,w,wanted:a.w,encoded:packFrame(a),decoded:unpackFrame(packFrame(a)).w,biasEncoded:packFrame(a,true),corrected:unpackFrame(packFrame(a,true)).w});}return H;}
function buildGPU(){let cases=[],r=rng(0x51f4de29);const axes=[[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]];
function addCase(A,n,t,w,label){let packed=packFrame({N:n,T:t,w},true),input=unpackFrame(packed),ref=reference(A,input.N,input.T,input.w),base=source(A,input.N,input.T,input.w),gate=safe(A,input.N,input.T,input.w,base),eligible=!gate.refuse&&gate.mode!=="rescaled";if(!ref.s&&eligible)throw Error("bad eligibility");cases.push({A,n:packed.slice(0,2),t:packed.slice(2),label,eligible,expectedSign:eligible?ref.w:0,flip:eligible&&gate.w!==input.w});}
for(let n of axes)for(let t of axes)if(dot(n,t)===0)for(let w of [-1,1])for(let A of [diag(1,1,1),diag(-1,1,1),diag(1,-1,1),diag(1,1,-1),diag(2,.5,3),diag(-2,.5,3)])addCase(A,n,t,w,"axis");
for(let kind of ["rigid","reflection","anisotropic","mirrored_anisotropic","blended","near_singular","nonorth_morph","tiny_aniso"])for(let i=0;i<40;i++){let x=make(kind,r,i);addCase(x.A,x.n,x.t,x.w,kind);}
const N=cases.length,vertices=new DataView(new ArrayBuffer(N*20)),bones=new DataView(new ArrayBuffer(N*48)),skin4=new DataView(new ArrayBuffer(N*16)),skin8=new DataView(new ArrayBuffer(N*32)),word=(p)=>p[0]+p[1]*65536;
for(let i=0;i<N;i++){let c=cases[i];for(let j=0;j<3;j++)vertices.setFloat32(12*i+4*j,[.125,.25,-.5][j],true);vertices.setUint32(12*N+i*8,word(c.n),true);vertices.setUint32(12*N+i*8+4,word(c.t),true);
 for(let j=0;j<3;j++)for(let k=0;k<4;k++)bones.setFloat32(48*i+16*j+4*k,k<3?c.A[j][k]:0,true);
 skin4.setUint32(16*i,i,true);skin4.setUint32(16*i+8,65535,true); // bone0 of group 0, full weight
 skin8.setUint32(32*i+8,i,true);skin8.setUint32(32*i+24,65535,true); // bone0 of group 1, full weight
}
const hex=v=>Array.from(new Uint8Array(v.buffer),x=>x.toString(16).padStart(2,"0")).join("");
return {schema:1,count:N,vertices:hex(vertices),bones:hex(bones),skin4:hex(skin4),skin8:hex(skin8),rows:cases.map(({label,eligible,expectedSign,flip})=>({label,eligible,expectedSign,flip}))};}
function test(){let r=rng(0xa571f32d),groups={},witness=null;for(let kind of ["rigid","reflection","anisotropic","mirrored_anisotropic","blended","tiny_aniso","huge_aniso","near_singular","rank_deficient","nonorth_morph"]){let g={cases:1000,accepted:0,refused:0,undefinedRef:0,wrongSign:0,noOps:0,noOpBitMismatch:0,modes:{},refusals:{},sourceAll:agg(),sourceAccepted:agg(),candidate:agg(),candidatePaired:agg(),sourceRefused:agg(),candidateWorse:0,candidateBetter:0,candidateEqual:0,sourceInvalidRecovered:0,independentOrientationBad:0};for(let i=0;i<1000;i++){let {A,n,t,w}=make(kind,r,i),ref=reference(A,n,t,w),b=source(A,n,t,w),a=safe(A,n,t,w,b);if(!ref.s||kind==="nonorth_morph")g.undefinedRef++;let bm=ref.s&&kind!=="nonorth_morph"?measure(unpackFrame(packFrame(b)||[0,0,0,0]),ref):null;if(ref.s&&kind!=="nonorth_morph"){if(!packFrame(b))bm=null;inspect(g.sourceAll,bm);}
 if(a.refuse){g.refused++;g.refusals[a.refuse]=(g.refusals[a.refuse]||0)+1;if(ref.s&&kind!=="nonorth_morph")inspect(g.sourceRefused,bm);continue;}
 g.accepted++;let scale64=Math.max(...A.flat().map(Math.abs)),transportedB=mv(A.map(row=>row.map(x=>x/scale64)),cross(n,t).map(x=>x*w));g.independentOrientationBad+=!(dot(transportedB,ref.B)>0);g.modes[a.mode]=(g.modes[a.mode]||0)+1;g.wrongSign+=Math.sign(a.d)!==ref.s;if(a.mode==="no_op"){g.noOps++;g.noOpBitMismatch+=JSON.stringify(packFrame(a))!==JSON.stringify(packFrame(b));}
 if(!ref.s||kind==="nonorth_morph")throw Error("invalid accepted");let pa=packFrame(a),am=pa?measure(unpackFrame(pa),ref):null;inspect(g.sourceAccepted,bm);inspect(g.candidate,am);if(bm)inspect(g.candidatePaired,am);if(!bm&&am)g.sourceInvalidRecovered++;if(am&&bm){let delta=am.mapRMS-bm.mapRMS;if(Math.abs(delta)<1e-10)g.candidateEqual++;else if(delta<0)g.candidateBetter++;else g.candidateWorse++;if(!witness&&ref.s<0&&bm.b>179&&am.b<.1)witness={A,n,t,w,baseline:bm,candidate:am};}}
 for(let k of ["sourceAll","sourceAccepted","candidate","candidatePaired","sourceRefused"])g[k]=finish(g[k]);groups[kind]=g;}return {schema:1,groups,witness,axisControl:axisControl(),encodedAxisControl:axisControl(true)};}
return buildGPU();
}
console.log(JSON.stringify(build()));
