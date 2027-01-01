// node witness.mjs; exact fixed-grid cubic range numerator. No dependencies.
const N=1024n;
function floorDiv(a,b){if(b<0n){a=-a;b=-b}return a/b-(a<0n&&a%b!==0n?1n:0n)}
function coeff(p){return [p[3]-3n*p[2]+3n*p[1]-p[0],3n*(p[2]-2n*p[1]+p[0])*N,3n*(p[1]-p[0])*N*N,p[0]*N*N*N]}
function y(q,k){return ((q[0]*k+q[1])*k+q[2])*k+q[3]}
function exact(p){
 const q=coeff(p), A=3n*q[0],B=A+2n*q[1],C=q[0]+q[1]+q[2];
 let calls=0;
 const d=k=>{calls++;return (A*k+B)*k+C};
 const points=new Set([0n,N]);
 const add=k=>{if(k>=0n&&k<=N)points.add(k)};
 const scan=(l,r)=>{
   if(l>r)return;
   add(l);add(r+1n);
   const dl=d(l),dr=d(r);
   if(dl===0n){add(l+1n);}
   if(dr===0n){add(r);}
   if(dl*dr>=0n)return;
   let a=l,b=r;
   while(b-a>1n){const m=(a+b)/2n;if((d(m)>0n)===(dl>0n))a=m;else b=m;}
   add(a);add(a+1n);add(b);add(b+1n);
 };
 if(A===0n)scan(0n,N-1n);
 else {const v=floorDiv(-B,2n*A);scan(0n,v<N-1n?v:N-1n);scan(v+1n>0n?v+1n:0n,N-1n);}
 let lo=null,hi=null;for(const k of points){let z=y(q,k);if(lo===null||z<lo)lo=z;if(hi===null||z>hi)hi=z;}
 return {lo,hi,calls,n:points.size,points:[...points]};
}
function brute(p){let lo=null,hi=null;for(let k=0n;k<=N;k++){const j=N-k;const v=p[0]*j*j*j+3n*p[1]*j*j*k+3n*p[2]*j*k*k+p[3]*k*k*k;if(lo===null||v<lo)lo=v;if(hi===null||v>hi)hi=v;}return{lo,hi};}
function roots(p){const q=coeff(p), a=Number(3n*q[0]),b=Number(3n*q[0]+2n*q[1]),c=Number(q[0]+q[1]+q[2]);let R=[];
 if(a===0){if(b!==0)R.push(-c/b)}else {const h=b*b-4*a*c;if(h>=0){let v=-0.5*(b+(b>=0?1:-1)*Math.sqrt(h));if(v!==0)R.push(v/a,c/v);else R.push(-b/(2*a));}}
 const ks=new Set([0n,N]);for(const r of R)for(let i=Math.floor(r)-1;i<=Math.ceil(r)+2;i++)if(i>=0&&i<=Number(N))ks.add(BigInt(i));
 let lo=null,hi=null;for(const k of ks){const v=y(q,k);if(lo===null||v<lo)lo=v;if(hi===null||v>hi)hi=v;}return{lo,hi,n:ks.size};
}
let state=19376201;function rng(){state=(Math.imul(state,1664525)+1013904223)>>>0;return state;}
function rand(m){return Number(rng()%m)}
const items=[];
for(let i=0;i<4000;i++){let p;switch(i%8){case 0:p=Array.from({length:4},()=>rand(8193)-4096);break;case 1:p=Array.from({length:4},()=>rand(4097)).sort((a,b)=>a-b);break;case 2:p=[0,rand(4096),-rand(4096),0];break;case 3:p=[0,1+rand(63),1+rand(63),0];break;case 4:p=Array.from({length:4},()=>rand(7)-3);break;case 5:p=[rand(8193)-4096,0,0,0];p.fill(p[0],1);break;case 6:p=[0,0,0,rand(4096)];break;default:p=[rand(4096),rand(4096),rand(4096),rand(4096)];}
 items.push(p.map(BigInt));}
const stats={count:items.length,exactMismatch:0,floatRootMismatch:0,diffCalls:0,candidateValues:0,floatValues:0,gridValues:items.length*1025,sparseMiss:0,hullExcess:0,maxSparseMiss:0,maxCalls:0};
for(const p of items){const a=exact(p),b=brute(p),c=roots(p);if(a.lo!==b.lo||a.hi!==b.hi)stats.exactMismatch++;if(c.lo!==b.lo||c.hi!==b.hi)stats.floatRootMismatch++;stats.diffCalls+=a.calls;stats.candidateValues+=a.n;stats.floatValues+=c.n;stats.maxCalls=Math.max(stats.maxCalls,a.calls);
 const q=coeff(p);let l=y(q,0n),h=l;for(let k=64n;k<=N;k+=64n){let v=y(q,k);if(v<l)l=v;if(v>h)h=v;}if(l>b.lo||h<b.hi)stats.sparseMiss++;stats.maxSparseMiss=Math.max(stats.maxSparseMiss,Number(l-b.lo)/Number(N**3n),Number(b.hi-h)/Number(N**3n));
 const v=p.slice().sort((x,z)=>x<z?-1:x>z?1:0);if(v[0]*N**3n<b.lo||v[3]*N**3n>b.hi)stats.hullExcess++;
}
console.log(JSON.stringify(stats,null,2));
