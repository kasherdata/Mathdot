// Certified arc-length interval for dyadic 3D cubic Bezier controls.
// Input control-point integer units 2^-10; output interval integer units 2^-32.
const Q=1n<<32n,D=1024n;
function isqrt(a){if(a<2n)return a;let x=1n<<BigInt(Math.ceil(a.toString(2).length/2));for(;;){let y=(x+a/x)>>1n;if(y>=x)return x;x=y;}}
function dist(a,b,d){let s=0n;for(let j=0;j<3;j++){let x=a[j]-b[j];s+=x*x;}const x=s*Q*Q,ds=d*d,l=isqrt(x/ds);return [l,l*l*ds===x?l:l+1n];}
function bound(p,d,depth){const [lo]=dist(p[0],p[3],d);let hi=0n;for(let i=0;i<3;i++)hi+=dist(p[i],p[i+1],d)[1];return {p,d,depth,lo,hi,gap:hi-lo};}
function split(n){const p=n.p,L=Array.from({length:4},()=>[]),R=Array.from({length:4},()=>[]);for(let j=0;j<3;j++){const [a,b,c,d]=p.map(v=>v[j]);const m=a+3n*b+3n*c+d;L[0].push(8n*a);L[1].push(4n*(a+b));L[2].push(2n*(a+2n*b+c));L[3].push(m);R[0].push(m);R[1].push(2n*(b+2n*c+d));R[2].push(4n*(c+d));R[3].push(8n*d);}return [bound(L,n.d*8n,n.depth+1),bound(R,n.d*8n,n.depth+1)];}
function root(p){if(p.length!==4||p.some(v=>v.length!==3||v.some(x=>!Number.isSafeInteger(x)||Math.abs(x)>1e8)))return null;return bound(p.map(v=>v.map(BigInt)),D,0)}
const toNum=x=>Number(x)/Number(Q);
function heapPush(h,n){let k=h.length;h.push(n);while(k>0){let p=(k-1)>>1;if(h[p].gap>=n.gap)break;h[k]=h[p];k=p;}h[k]=n;}
function heapPop(h){let x=h[0],v=h.pop();if(h.length){let k=0;while(k*2+1<h.length){let c=k*2+1;if(c+1<h.length&&h[c+1].gap>h[c].gap)c++;if(h[c].gap<=v.gap)break;h[k]=h[c];k=c;}h[k]=v;}return x;}
function certify(r,tol,method,limit=8192,maxDepth=20){if(!r||tol<1n)return {ok:false,evals:0,reason:'invalid'};let lo=r.lo,hi=r.hi,evals=1,leaves=1;
 if(method==='priority'){let heap=[r];while(hi-lo>tol){if(leaves>=limit||!heap.length)return {ok:false,lo,hi,evals,leaves,reason:'budget'};let n=heapPop(heap);if(n.depth>=maxDepth)return {ok:false,lo,hi,evals,leaves,reason:'depth'};const c=split(n);lo+=c[0].lo+c[1].lo-n.lo;hi+=c[0].hi+c[1].hi-n.hi;evals+=2;leaves++;for(let x of c)heapPush(heap,x);}return {ok:true,lo,hi,evals,leaves};}
 if(method==='uniform'){let level=[r];while(hi-lo>tol){if(leaves*2>limit||level[0].depth>=maxDepth)return {ok:false,lo,hi,evals,leaves,reason:'budget'};let next=[];lo=0n;hi=0n;for(let n of level){for(let x of split(n)){next.push(x);lo+=x.lo;hi+=x.hi;}evals+=2;}level=next;leaves=level.length;}return {ok:true,lo,hi,evals,leaves};}
 // Strong local adaptive comparator: allocate tolerance proportionally to each dyadic parameter span.
 let stack=[r],finishedLo=0n,finishedHi=0n;lo=0n;hi=0n;while(stack.length){let n=stack.pop();if(n.gap*(1n<<BigInt(n.depth))<=tol){finishedLo+=n.lo;finishedHi+=n.hi;continue;}if(leaves>=limit||n.depth>=maxDepth)return {ok:false,evals,leaves,reason:'budget'};stack.push(...split(n));evals+=2;leaves++;}return {ok:true,lo:finishedLo,hi:finishedHi,evals,leaves};}
function curve(p,t){let u=1-t;return [0,1,2].map(j=>(u*u*u*p[0][j]+3*u*u*t*p[1][j]+3*u*t*t*p[2][j]+t*t*t*p[3][j])/1024);}
function chord(a,b){return Math.hypot(...a.map((x,j)=>x-b[j]));}
function bake(p,interval=.2){let calls=0,edges=0;function visit(t0,t1,depth){calls++;const x=curve(p,t0),y=curve(p,t1),l=chord(x,y);if(l>interval&&depth<10){const m=(t0+t1)/2;return visit(t0,m,depth+1)+visit(m,t1,depth+1);}edges++;return l;}return {length:visit(0,1,0),calls,edges};}
const X=[.1834346424956498,.525532409916329,.7966664774136267,.9602898564975363],W=[.362683783378362,.3137066458778873,.2223810344533745,.1012285362903763];
function oracle(p){
 // Independent analytic oracle for collinear x-only paths: split at roots of x'(t).
 if(p.every(a=>a[1]===p[0][1]&&a[2]===p[0][2])){let [a,b,c,d]=p.map(v=>v[0]),A=-a+3*b-3*c+d,B=2*(a-2*b+c),C=b-a,roots=[];if(A===0){if(B!==0)roots=[-C/B];}else{const disc=B*B-4*A*C;if(disc>=0){const q=-.5*(B+(B>=0?1:-1)*Math.sqrt(disc));roots=q===0?[-B/(2*A)]:[q/A,C/q];}}const ts=[0,...roots.filter(t=>t>0&&t<1).sort((x,y)=>x-y),1];let length=0;for(let i=1;i<ts.length;i++)length+=Math.abs(curve(p,ts[i])[0]-curve(p,ts[i-1])[0]);return {length,evals:ts.length};}
 let evals=0;function speed(t){evals++;let u=1-t;return 3*Math.hypot(...[0,1,2].map(j=>(u*u*(p[1][j]-p[0][j])+2*u*t*(p[2][j]-p[1][j])+t*t*(p[3][j]-p[2][j]))/1024));}
 function gl(a,b){const m=(a+b)/2,h=(b-a)/2;let y=0;for(let i=0;i<4;i++)y+=W[i]*(speed(m-h*X[i])+speed(m+h*X[i]));return h*y;}
 function walk(a,b,parent,depth){const m=(a+b)/2,l=gl(a,m),r=gl(m,b);if(depth>=24||(depth>=5&&Math.abs(l+r-parent)<1e-10*(b-a)))return l+r;return walk(a,m,l,depth+1)+walk(m,b,r,depth+1);}
 return {length:walk(0,1,gl(0,1),0),evals};}
function rng(seed){return ()=>{seed^=seed<<13;seed^=seed>>>17;seed^=seed<<5;return (seed>>>0)/4294967296;};}
const families=['straight','smooth_arc','close_endpoint_loop','closed_loop','collinear_reversal','cusp_localized','random_3d','translated'];
function make(f,r){let l=128+Math.floor(r()*10240),h=256+Math.floor(r()*8192),z=Math.floor(r()*4096);
 if(f==='straight')return [[0,0,0],[l,0,0],[2*l,0,0],[3*l,0,0]];
 if(f==='smooth_arc')return [[0,0,0],[l,h,0],[2*l,h,0],[3*l,0,0]];
 if(f==='close_endpoint_loop')return [[0,0,0],[l,h,z],[-l,h,-z],[Math.floor(r()*100),0,0]];
 if(f==='closed_loop')return [[0,0,0],[l,h,z],[-l,h,-z],[0,0,0]];
 if(f==='collinear_reversal')return [[0,0,0],[l,0,0],[-h,0,0],[Math.floor(r()*100),0,0]];
 if(f==='cusp_localized')return [[0,0,0],[l,h,0],[l,h,0],[l-Math.floor(r()*300),h+Math.floor(r()*300),z%50]];
 let p=Array.from({length:4},()=>[0,1,2].map(()=>Math.floor((r()*2-1)*8192)));
 if(f==='translated')p=p.map(v=>v.map((x,j)=>x+[80000000,-70000000,60000000][j]));return p;
}
const results=[],example=[];
for(const seed of [0x246813,0xF13579]){
 const r=rng(seed);
 for(const family of families){let s={seed,family,n:0,native_max_abs_error:0,native_over_1mm:0,native_over_1cm:0,native_zero_nonzero:0,native_calls:0,oracle_evals:0,methods:{}};
 for(const method of ['priority','uniform','local'])s.methods[method]={accepted:0,refused:0,reference_outside:0,max_width:0,max_estimate_abs:0,evals:0,leaves:0};
 for(let i=0;i<32;i++){let p=make(family,r),rt=root(p),o=oracle(p),b=bake(p);s.n++;s.oracle_evals+=o.evals;s.native_calls+=b.calls;let e=Math.abs(b.length-o.length);s.native_max_abs_error=Math.max(s.native_max_abs_error,e);if(e>.001)s.native_over_1mm++;if(e>.01)s.native_over_1cm++;if(b.length===0&&o.length>0)s.native_zero_nonzero++;
 for(let method of ['priority','uniform','local']){let st=s.methods[method],x=certify(rt,BigInt(Math.floor(.001*Number(Q))),method);st.evals+=x.evals;st.leaves+=x.leaves??0;if(!x.ok){st.refused++;continue;}st.accepted++;const lo=toNum(x.lo),hi=toNum(x.hi);if(o.length<lo-2e-9||o.length>hi+2e-9)st.reference_outside++;st.max_width=Math.max(st.max_width,hi-lo);st.max_estimate_abs=Math.max(st.max_estimate_abs,Math.abs((hi+lo)/2-o.length));}
 if(i===0&&seed===0xF13579)example.push({family,p,bake:b,oracle:o.length});
 }
 results.push(s);}
}
const negative=[certify(root([[0,0,0],[10000,8000,0],[-10000,8000,0],[0,0,0]]),BigInt(Math.floor(.001*Number(Q))),'priority',1),certify(root([[0,0,0],[10000,8000,0],[-10000,8000,0],[0,0,0]]),0n,'priority'),certify(root([[0,0,0],[Infinity,0,0],[0,0,0],[0,0,0]]),10n,'priority')].map(x=>({ok:x.ok,reason:x.reason,evals:x.evals}));
console.log(JSON.stringify({tolerance:.001,results,example,negative},null,2));