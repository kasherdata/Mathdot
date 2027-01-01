import fs from 'node:fs';
// Explicit compact symmetric LOD uncertainty integrated over ideal mip-level linear interpolation.
const clamp=(x,a,b)=>Math.min(b,Math.max(a,x));
function massMoment(a,b){let d=b-a,s=a+b,ss=a*a+a*b+b*b;let mass=.75*d*(1-ss/3),mom=.75*d*s*(.5-(a*a+b*b)/4);return [mass,mom]}
function meanWeights(mu,L){let w=Array(L+1).fill(0),x=clamp(mu,0,L),i=Math.floor(x);if(i===L)w[L]=1;else{w[i]=1-(x-i);w[i+1]=x-i}return w}
function expected(mu,h,L){if(h===0)return meanWeights(mu,L);let w=Array(L+1).fill(0);let left=clamp(-mu/h,-1,1),right=clamp((L-mu)/h,-1,1);if(left>-1)w[0]+=massMoment(-1,left)[0];if(right<1)w[L]+=massMoment(right,1)[0];for(let i=0;i<L;i++){let a=clamp((i-mu)/h,-1,1),b=clamp((i+1-mu)/h,-1,1);if(b<=a)continue;let [m,j]=massMoment(a,b),r=(mu-i)*m+h*j;w[i]+=m-r;w[i+1]+=r}if(w.some(x=>x < -1e-13)||Math.abs(w.reduce((a,b)=>a+b,0)-1)>1e-12)throw Error("weights");return w}
function sample(T,x){x=clamp(x,0,T.length-1);let i=Math.floor(x);return i===T.length-1?T[i]:T[i]*(1-(x-i))+T[i+1]*(x-i)}
function pack(w){let r=[];for(let i=0;i<w.length;){if(w[i]<=0){i++;continue}let j=i+1,sum=w[i]+(w[j]>0?w[j]:0);if(sum>0)r.push([sum,i+(w[j]>0?w[j]/sum:0)]);i+=w[j]>0?2:1}return r}
function dot(a,b){return a.reduce((s,x,i)=>s+x*b[i],0)}
function ref(T,mu,h){if(!h)return sample(T,mu);let knots=[-1,1];for(let i=0;i<T.length;i++){let k=(i-mu)/h;if(k>-1&&k<1)knots.push(k)}knots.sort((a,b)=>a-b);let sum=0;let nodes=[-.8611363115940526,-.3399810435848563,.3399810435848563,.8611363115940526],weights=[.34785484513745385,.6521451548625461,.6521451548625461,.34785484513745385];for(let j=0;j<knots.length-1;j++){let m=(knots[j]+knots[j+1])/2,h0=(knots[j+1]-knots[j])/2;for(let i=0;i<4;i++){let u=m+h0*nodes[i];sum+=h0*weights[i]*.75*(1-u*u)*sample(T,mu+h*u)}}return sum}
function q2(T,mu,h){let a=h/Math.sqrt(5);return .5*(sample(T,mu-a)+sample(T,mu+a))}
function q3(T,mu,h){let a=h*Math.sqrt(3/7);return 7/30*(sample(T,mu-a)+sample(T,mu+a))+8/15*sample(T,mu)}
function midpoint(T,mu,h,n){let sum=0,m=0;for(let i=0;i<n;i++){let u=-1+(i+.5)*2/n,w=1-u*u;sum+=w*sample(T,mu+h*u);m+=w}return sum/m}
function bounds(w,v,D=1,R=1){let tv=0,c=0,transport=0;for(let i=0;i<w.length;i++){let d=w[i]-v[i];tv+=Math.abs(d);c+=d;if(i<w.length-1)transport+=Math.abs(c)*(Array.isArray(D)?D[i]:D)}return {tv:R*.5*tv,transport}}
function mips(N,kind,rnd){let a=Array.from({length:N*N},(_,i)=>{let x=i%N,y=Math.floor(i/N);if(kind==="checker")return (x+y)%2;if(kind==="stripes")return x%5===0?1:0;if(kind==="edge")return x+y>N?1:0;if(kind==="speckle")return rnd()<.05?1:0;if(kind==="wave")return .5+.25*Math.sin(2*Math.PI*x/7)+.25*Math.cos(2*Math.PI*y/11);return rnd()});let levels=[];while(N>=1){levels.push({N,a});if(N===1)break;let b=[],n=N/2;for(let y=0;y<n;y++)for(let x=0;x<n;x++)b.push((a[2*y*N+2*x]+a[2*y*N+2*x+1]+a[(2*y+1)*N+2*x]+a[(2*y+1)*N+2*x+1])/4);a=b;N=n}return levels}
function uvSample(level,u,v){let m=level.N,x=u*m-.5,y=v*m-.5,i=Math.floor(x),j=Math.floor(y),fx=x-i,fy=y-j,at=(x,y)=>level.a[((y%m+m)%m)*m+(x%m+m)%m];return (1-fy)*((1-fx)*at(i,j)+fx*at(i+1,j))+fy*((1-fx)*at(i,j+1)+fx*at(i+1,j+1))}
function metadata(levels){let B=[];for(let i=0;i<levels.length-1;i++){let a=levels[i],b=levels[i+1],k=[0,1];for(let m of [a.N,b.N])for(let j=0;j<m;j++)k.push((j+.5)/m);let d=0;for(let x of k)for(let y of k)d=Math.max(d,Math.abs(uvSample(a,x,y)-uvSample(b,x,y)));B.push(d)}return B}

let seed=12345|0,rnd=()=>((seed=(Math.imul(seed,1664525)+1013904223)|0)>>>0)/4294967296;
const manifest={width:32,height:32,mips:6,textures:[]};
for(let kind of ["checker","stripes","edge","speckle","wave","noise","sampler-control"]){
 let levels=kind==="sampler-control"?Array.from({length:6},(_,i)=>({N:32>>i,a:Array((32>>i)**2).fill(i%2)})):mips(32,kind,rnd);
 for(const l of levels)l.a=l.a.map(Math.fround);
 let pixels=levels.flatMap(l=>l.a.flatMap(x=>[x,0,0,1]));
 const bytes=Buffer.alloc(pixels.length*4);pixels.forEach((x,i)=>bytes.writeFloatLE(x,4*i));
 fs.writeFileSync("tex-"+kind+".bin",bytes);
 let meta=metadata(levels).map(x=>Math.fround(x+2e-6)),q=[],oracle=[];
 for(let i=0;i<1024;i++){
   let u=rnd(),v=rnd(),mu=-.5+6*rnd(),h=rnd();
   if(i%32===0){mu=Math.round(mu);h=0}
   if(i%32===1){mu=Math.round(mu)+.5;h=1}
   if(i%32===2){mu=Math.round(mu);h=1e-8}
   if(i%32===3){u=0;v=1;mu=-.25;h=.8}
   if(i%32===4){u=(i%32+.5)/32;mu=5.25;h=.8}
   if(i%32===5){h=3}
   if(i%32===6){h=-.1}
   if(kind==="sampler-control"&&i===7){u=.2;v=.7;mu=.8;h=.4}
   [u,v,mu,h]=[u,v,mu,h].map(Math.fround);q.push(u,v,mu,h);
   let T=levels.map(l=>uvSample(l,u,v));let valid=h>=0&&h<=1;
   if(!valid){oracle.push({valid:false,q:[u,v,mu,h]});continue}
   let w=expected(mu,h,5),v0=meanWeights(mu,5),p=pack(w),b=bounds(w,v0,meta,1);
   let near=0;if(h===0)near=T[Math.round(clamp(mu,0,5))];else for(let j=0;j<6;j++){let a=j===0?-1:clamp((j-.5-mu)/h,-1,1),bb=j===5?1:clamp((j+.5-mu)/h,-1,1);if(bb>a)near+=massMoment(a,bb)[0]*T[j]}
   oracle.push({valid,q:[u,v,mu,h],T,w,mean:sample(T,mu),reference:ref(T,mu,h),p,b,near});
 }
 let qb=Buffer.alloc(q.length*4);q.forEach((x,i)=>qb.writeFloatLE(x,4*i));fs.writeFileSync("query-"+kind+".bin",qb);
 fs.writeFileSync("oracle-"+kind+".json",JSON.stringify(oracle));
 manifest.textures.push({kind,meta,texture_bytes:bytes.length,count:q.length/4});
}
fs.writeFileSync("manifest.json",JSON.stringify(manifest,null,2));console.log("PREPARE_OK "+JSON.stringify(manifest));