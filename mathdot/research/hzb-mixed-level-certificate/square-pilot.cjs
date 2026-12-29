// Node CJS, pure synthetic HZ query research, CPU proxy only.
const rng = (()=>{let s=0x1873cad2;return ()=>((s=(Math.imul(s,1664525)+1013904223)>>>0)/4294967296)})();
const clamp=(x,a,b)=>Math.min(b,Math.max(a,x)), f=Math.fround;
const bounds=(r,w)=>[clamp(Math.trunc(f(f(r[0]*w)-1)),0,w-1),clamp(Math.trunc(f(f(r[1]*w)-1)),0,w-1),clamp(Math.trunc(f(f(r[2]*w)+1)),0,w-1),clamp(Math.trunc(f(f(r[3]*w)+1)),0,w-1)];
function mips(base,n){let a=[base];for(let w=n/2;w>=1;w/=2){let p=a.at(-1),q=new Float32Array(w*w),pw=w*2;for(let y=0;y<w;y++)for(let x=0;x<w;x++)q[y*w+x]=Math.max(p[2*y*pw+2*x],p[2*y*pw+2*x+1],p[(2*y+1)*pw+2*x],p[(2*y+1)*pw+2*x+1]);a.push(q);}return a;}
function startLod(a,n,r){let size=Math.max(f(f(r[2]-r[0])*n),f(f(r[3]-r[1])*n));return clamp(Math.ceil(Math.log2(size)),0,a.length-1);}
function old(a,n,r,d){let reads=0,charged=0;for(let l=startLod(a,n,r);l>=0;l--){let w=n>>l,[x0,y0,x1,y1]=bounds(r,w);charged+=(x1-x0+1)*(y1-y0+1);if(charged>512)return {oc:false,reads,charged,cap:true};let vis=false;outer:for(let y=y0;y<=y1;y++)for(let x=x0;x<=x1;x++){reads++;if(a[l][y*w+x]>d){vis=true;break outer;}}if(!vis)return {oc:true,reads,charged,cap:false};}return {oc:false,reads,charged,cap:false};}
function exact(a,n,r,d,cap=Infinity){let [x0,y0,x1,y1]=bounds(r,n),reads=0;for(let y=y0;y<=y1;y++)for(let x=x0;x<=x1;x++){if(++reads>cap)return {oc:false,reads:cap,cap:true};if(a[0][y*n+x]>d)return{oc:false,reads,cap:false};}return {oc:true,reads,cap:false};}
function mixed(a,n,r,d,probe){let [x0,y0,x1,y1]=bounds(r,n),reads=0,cap=false,l=startLod(a,n,r),steps=0,
    unit=2**l, seen=null;
 if(probe){let x=(x0+x1)>>1,y=(y0+y1)>>1;seen=y*n+x;reads++;if(a[0][seen]>d)return {oc:false,reads,cap,steps};}
 function visit(x,y,k){let u=2**k; if(x*u>x1 || (x+1)*u-1<x0 || y*u>y1 || (y+1)*u-1<y0)return true;steps++;
 if(k===0&&seen===y*n+x)return true;
 if(reads===512){cap=true;return false;} reads++;
 if(a[k][y*(n>>k)+x]<=d)return true;
 if(!k)return false;
 return visit(2*x,2*y,k-1)&&visit(2*x+1,2*y,k-1)&&visit(2*x,2*y+1,k-1)&&visit(2*x+1,2*y+1,k-1);}
 for(let y=Math.floor(y0/unit);y<=Math.floor(y1/unit);y++)for(let x=Math.floor(x0/unit);x<=Math.floor(x1/unit);x++)if(!visit(x,y,l))return{oc:false,reads,cap,steps};
 return{oc:true,reads,cap,steps};}
const all={};function tally(typ,oracle,o,b,m,p){let s=all[typ]??={N:0,trueOccluded:0,legacyOccluded:0,mixedOccluded:0,probeOccluded:0,base512Occluded:0,legacyCap:0,mixedCap:0,probeCap:0,base512Cap:0,legacyReads:0,mixedReads:0,probeReads:0,base512Reads:0,legacyFalseCull:0,mixedFalseCull:0,probeFalseCull:0,legacyPositiveLost:0,mixedSteps:0};s.N++;s.trueOccluded+=oracle.oc;s.legacyOccluded+=o.oc;s.mixedOccluded+=m.oc;s.probeOccluded+=p.oc;s.base512Occluded+=b.oc;s.legacyCap+=o.cap;s.mixedCap+=m.cap;s.probeCap+=p.cap;s.base512Cap+=b.cap;s.legacyReads+=o.reads;s.mixedReads+=m.reads;s.probeReads+=p.reads;s.base512Reads+=b.reads;s.legacyFalseCull+=o.oc&&!oracle.oc;s.mixedFalseCull+=m.oc&&!oracle.oc;s.probeFalseCull+=p.oc&&!oracle.oc;s.legacyPositiveLost+=o.oc&&!m.oc;s.mixedSteps+=m.steps;}
const configs=["solid_occluder","solid_visible","rectangle_wall","wall_with_holes","depth_gradients","dense_noise","small_objects","large_objects","thin_slits"];
for(let typ of configs)for(let n of [64,128,256,512])for(let scene=0;scene<4;scene++){
 let base=new Float32Array(n*n);
 let x0=Math.floor(n*(0.15+0.1*rng())),x1=Math.floor(n*(0.75+0.1*rng())),y0=Math.floor(n*(0.15+0.1*rng())),y1=Math.floor(n*(0.75+0.1*rng()));
 for(let y=0;y<n;y++)for(let x=0;x<n;x++){
  let wall=x>=x0&&x<=x1&&y>=y0&&y<=y1, z=wall?2:100;
  if(typ==="solid_occluder")z=2;if(typ==="solid_visible")z=100;
  if(typ==="wall_with_holes"&&wall&&rng()<0.006)z=100;
  if(typ==="depth_gradients")z=2+18*x/n+3*y/n;
  if(typ==="dense_noise")z=rng()<0.95?2:100;
  if(typ==="thin_slits"&&wall&&x%41===0)z=100;
  base[y*n+x]=z;
 }
 let a=mips(base,n);
 for(let i=0;i<400;i++){
  let W=(typ==="small_objects"?2+8*rng():typ==="large_objects"?n*(0.22+0.35*rng()):1+rng()*n*0.45),H=(typ==="small_objects"?2+8*rng():typ==="large_objects"?n*(0.22+0.35*rng()):1+rng()*n*0.45);
  if(i%4===0){W=Math.min(W,Math.max(1,(x1-x0)/2));H=Math.min(H,Math.max(1,(y1-y0)/2));}
  let X,Y;if(i%4===0){X=x0+1+(x1-x0-W-2)*rng();Y=y0+1+(y1-y0-H-2)*rng();}else{X=(n-W)*rng();Y=(n-H)*rng();}
  let r=[f(clamp(X/n,0,1)),f(clamp(Y/n,0,1)),f(clamp((X+W)/n,0,1)),f(clamp((Y+H)/n,0,1))],d=typ==="depth_gradients"?f(2+20*rng()):10;
  let q=exact(a,n,r,d),o=old(a,n,r,d),b=exact(a,n,r,d,512),m=mixed(a,n,r,d,false),p=mixed(a,n,r,d,true);
  tally(typ,q,o,b,m,p);
 }
}
console.log(JSON.stringify(all,null,2));