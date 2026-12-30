// Independent compositing and source scheduling model; JS BigInt exact dyadic caps.
function random(seed){let s=seed>>>0;return()=>{s^=s<<13;s^=s>>>17;s^=s<<5;return(s>>>0)/4294967296;};}
function over(seq,bg){let T=1,c=[0,0,0];for(let p of seq){let a=p.a;for(let k=0;k<3;k++)c[k]+=T*a*p.c[k];T*=1-a;}return c.map((v,k)=>v+T*bg[k]);}
function Rhalf(x){if(!Number.isFinite(x)||x===0)return x;let s=x<0?-1:1,a=Math.abs(x),step=2**Math.max(-24,Math.floor(Math.log2(a))-10),q=a/step,f=Math.floor(q);let z=q-f>.5||q-f===.5&&(f%2)?f+1:f;return s*z*step;}
function framebuffer(seq,bg,quant){let c=bg.map(quant);for(let i=seq.length-1;i>=0;i--){let p=seq[i];c=c.map((x,k)=>quant(p.a*p.c[k]+(1-p.a)*x));}return c;}

function weighted(seq,bg,mode){let T=1,W=0,c=[0,0,0];for(let p of seq){let a=p.a,z=p.z,w=mode==="average"?1:Math.max(.01,Math.min(3e3,((Math.min(1,a*10)+.01)**3)*1e8*(1-z*.9)**3));T*=1-a;W+=a*w;for(let k=0;k<3;k++)c[k]+=a*w*p.c[k];}return c.map((v,k)=>(W? v/W*(1-T):0)+T*bg[k]);}

// Independently re-express the current engine's moment equations in float64,
// synthetic depth distance 2^(8*z), log-depth range [0,8], so signed depth is 2*z-1.
function momentOIT(seq,bg){let A=0,M=[0,0,0,0];for(let p of seq){let h=-Math.log(1-Math.max(0,Math.min(.9999,p.a))),z=2*p.z-1;A+=h;let v=z;for(let k=0;k<4;k++){M[k]+=h*v;v*=z;}}if(A<1e-6)return bg;
 let b=M.map((v,k)=>(1-5e-5)*v/A+5e-5*[0,.375,0,.375][k]),L=b[0],H=b[1],D=Math.max(b[1]-L*L,1e-9),K=(b[2]-b[1]*b[0])/D,G=Math.max(b[3]-H*H-K*(b[2]-b[1]*b[0]),1e-9),W=0,C=[0,0,0];
 for(let p of seq){let z=2*p.z-1,h=-Math.log(1-Math.max(0,Math.min(.9999,p.a))),y=z-L,t=z*z-H-K*y,Y=y/D,Z=t/G;Y-=K*Z;let X=1-L*Y-H*Z,div=Math.abs(Z)<1e-12?1e-12:Z,P=Y/div,Q=X/div,d=Math.sqrt(Math.max(P*P*.25-Q,0)),z1=-P*.5-d,z2=-P*.5+d,f1=z1<z?1:0,f2=z2<z?1:0,u=(f1-.5)/(z1===z?1e-9:z1-z),v=(f2-f1)/Math.max(z2-z1,1e-9),w=(v-u)/(z2===z?1e-9:z2-z),m=.5+u*(b[0]-z)+w*(b[1]-(z+z1)*b[0]+z*z1),T=Math.exp(-Math.max(A*Math.max(0,Math.min(1,m))-.5*h,0)),weight=p.a*T;W+=weight;for(let k=0;k<3;k++)C[k]+=p.c[k]*weight;}
 if(W<1e-6)return bg;let T=Math.exp(-A);return C.map((v,k)=>(1-T)*v/W+T*bg[k]);}

function diameterF(seq,k){let a=[...seq].sort((x,y)=>x.c[k]-y.c[k]),n=a.length,lo=[1],hi=Array(n+1).fill(1);for(let i=0;i<n;i++)lo.push(lo[i]*(1-a[i].a));for(let i=n-1;i>=0;i--)hi[i]=hi[i+1]*(1-a[i].a);let sum=0;for(let i=1;i<n;i++)sum+=(a[i].c[k]-a[i-1].c[k])*(1-lo[i])*(1-hi[i]);return sum;}
const MAX=(a,b)=>a>b?a:b;
function exactBound(group,classes){let n=group.reduce((s,n)=>s+n,0),bits=BigInt(8*(n+1)),one=x=>1n<<BigInt(8*x),trans=group.map((count,k)=>BigInt(256-classes[k].cap)**BigInt(count)),bound=[0n,0n,0n];for(let d=0;d<3;d++){
 let ids=classes.map((c,k)=>k).filter(k=>group[k]).sort((a,b)=>classes[a].c[d]-classes[b].c[d]);let low=1n,klo=0;
 for(let i=0;i+1<ids.length;i++){let k=ids[i];klo+=group[k];low*=trans[k];let kh=n-klo,high=1n;for(let j=i+1;j<ids.length;j++)high*=trans[ids[j]];
 let dc=BigInt(classes[ids[i+1]].c[d]-classes[k].c[d]);bound[d]+=dc*(one(klo)-low)*(one(kh)-high);}}
 return {n,bits,m:bound.reduce(MAX,0n),channels:bound};}
function value(q){let shift=q.bits>52n?q.bits-52n:0n;return Number(q.m>>shift)*2**(-Number(q.bits-shift));}
function count(ps,classes){let a=Array(classes.length).fill(0);for(let p of ps)a[p.id]++;return a;}
function comparisons(n){if(n<2)return 0;let p=2**Math.ceil(Math.log2(n)),l=Math.log2(p);return p*l*(l+1)/4;}
function nativeDispatch(n){let k=Math.max(0,Math.ceil(Math.log2(n))-9);return {sortDispatch:1+k+k*(k+1)/2,globalMergePass:k*(k+1)/2,sharedInner:k,fillSort:1,compareSlots:(Math.max(512,2**Math.ceil(Math.log2(n))))*(45+9*k+k*(k+1)/2)/2};}
function plan(ps,cs,B,den){
 let all=exactBound(count(ps,cs),cs),full=1n<<all.bits,raw=ps.length;
 if(all.m*BigInt(den)<=full)return {groups:[ps],accepted:[true],errorBound:value(all),count:ps.length,mode:"index",sortComparisons:0,histRecordBytes:0};
 let bins=Array.from({length:B},()=>[]);for(let p of ps)bins[Math.min(B-1,Math.max(0,Math.floor(p.z*B)))].push(p);
 let bounds=bins.map(b=>exactBound(count(b,cs),cs)),budget=0n,accepted=Array(B).fill(false);
 let order=bounds.map((q,i)=>({i,m:q.m<<(all.bits-q.bits),benefit:comparisons(bins[i].length)}));order.sort((a,b)=>a.m===0n&&b.m!==0n?-1:b.m===0n&&a.m!==0n?1:(BigInt(a.benefit)*b.m>BigInt(b.benefit)*a.m?-1:BigInt(a.benefit)*b.m<BigInt(b.benefit)*a.m?1:a.i-b.i));
 for(let p of order){if((budget+p.m)*BigInt(den)<=full){accepted[p.i]=true;budget+=p.m;}}
 let skipped=bins.reduce((n,b,i)=>n+(accepted[i]?b.length:0),0);
 if(!skipped)return{groups:[ps],accepted:[false],errorBound:0,count:0,mode:"exact",sortComparisons:comparisons(raw),histRecordBytes:0};
 return{groups:bins,accepted,errorBound:value({m:budget,bits:all.bits}),count:skipped,mode:"bins",sortComparisons:bins.reduce((s,b,i)=>s+(accepted[i]?0:comparisons(b.length)),0),histRecordBytes:raw*32};
}
function perms(a){if(a.length<=1)return[a];let out=[];for(let i=0;i<a.length;i++)for(let p of perms([...a.slice(0,i),...a.slice(i+1)]))out.push([a[i],...p]);return out;}
let r=random(0xf01d),permCases=0,permOrders=0,diamErr=0,capViolation=0,pairRatio=[];
for(let t=0;t<96;t++){
 let n=2+t%5,seq=Array.from({length:n},(_,id)=>({id,c:[0,1,2].map(()=>Math.floor(r()*257)/256),a:Math.floor(r()*257)/256})),cs=seq.map(p=>({c:p.c.map(x=>x*256),cap:p.a*256})),q=exactBound(seq.map(()=>1),cs),orders=perms(seq),mn=[Infinity,Infinity,Infinity],mx=[-Infinity,-Infinity,-Infinity];permCases++;permOrders+=orders.length;
 for(let a of orders){let c=over(a,[.1,.3,.6]);for(let k=0;k<3;k++){mn[k]=Math.min(mn[k],c[k]);mx[k]=Math.max(mx[k],c[k]);}}
 for(let k=0;k<3;k++){let d=diameterF(seq,k),exact=value({m:q.channels[k],bits:q.bits});diamErr=Math.max(diamErr,Math.abs(mx[k]-mn[k]-d),Math.abs(d-exact));}
 // Check arbitrary lower actual opacities and omission; all permutations valid envelope.
 for(let i=0;i<20;i++){let a=seq.map(p=>({...p,a:p.a*r()})),b=[...a].sort(()=>r()-.5),x=over(a,[.8,.2,.3]),y=over(b,[.8,.2,.3]);if(Math.max(...x.map((v,k)=>Math.abs(v-y[k])))>value(q)+1e-12)capViolation++;}
 let pair=Math.max(...[0,1,2].map(k=>seq.reduce((sum,p,i)=>sum+seq.slice(i+1).reduce((s,q)=>s+p.a*q.a*Math.abs(p.c[k]-q.c[k]),0),0)));if(pair>0)pairRatio.push(value(q)/pair);
}
let cohorts=[
 ["mono",[{c:[80,100,120],cap:51}]],
 ["near_hue",[{c:[80,100,120],cap:51},{c:[81,100,120],cap:64},{c:[80,99,121],cap:38}]],
 ["mid_hue",[{c:[80,100,120],cap:40},{c:[82,100,119],cap:40},{c:[80,98,122],cap:40}]],
 ["low_alpha_color",[{c:[32,180,180],cap:1},{c:[192,32,100],cap:1},{c:[180,190,32],cap:1}]],
 ["layered",[{c:[32,180,180],cap:90},{c:[192,32,100],cap:70},{c:[180,190,32],cap:110},{c:[180,150,200],cap:90}]],
 ["mixed_hair",[{c:[32,22,20],cap:80},{c:[96,65,42],cap:120},{c:[210,180,100],cap:60}]],
 ["saturated",[{c:[256,0,0],cap:180},{c:[0,256,0],cap:210},{c:[0,0,256],cap:100}]]
];
let rows=[],NPIX=24,violations=0,wrongLighting=0,naiveViol=0,halfExceededMath=0,halfExceededBudget=0,full32ExceededMath=0;
for(let [label,cs]of cohorts)for(let N of [512,2048])for(let seed=0;seed<6;seed++){
 let rand=random(1000+seed+N+label.length*701),ps=Array.from({length:N},(_,i)=>{let z=(i+rand())/N,id=label==="layered"?Math.min(cs.length-1,Math.floor(z*cs.length)):Math.floor(rand()*cs.length);return{id,z,i,x:rand()*NPIX,y:rand()*NPIX,r:1+rand()*3,c:cs[id].c.map(x=>x/256),cap:cs[id].cap/256};});
 // shuffle source index order (depth keys unique)
 for(let i=N-1;i>0;i--){let j=Math.floor(rand()*(i+1));[ps[i],ps[j]]=[ps[j],ps[i]];}
 let sorted=[...ps].sort((a,b)=>a.z-b.z),P=plan(ps,cs,32,255),order=P.groups.flatMap((b,i)=>P.accepted[i]?b:[...b].sort((a,b)=>a.z-b.z)),bg=[.1,.35,.55],err={index:0,hybrid:0,wb:0,average:0,moment:0},sum={index:0,hybrid:0,wb:0,average:0,moment:0},maxOverlap=0,halfMax=0,full32Max=0;
 for(let y=0;y<NPIX;y++)for(let x=0;x<NPIX;x++){
  let map=new Map();for(let p of ps){let d=((x+.5-p.x)**2+(y+.5-p.y)**2)/p.r**2;if(d<1)map.set(p.i,{...p,a:p.cap*(1-d)**2});}
  maxOverlap=Math.max(maxOverlap,map.size);let fragment=a=>a.filter(p=>map.has(p.i)).map(p=>map.get(p.i)),S=fragment(sorted),I=fragment(ps),C=fragment(order),ref=over(S,bg),h=over(C,bg),i=over(I,bg),w=weighted(I,bg,"weighted"),av=weighted(I,bg,"average"),m=momentOIT(I,bg);
  for(let [k,v]of Object.entries({index:i,hybrid:h,wb:w,average:av,moment:m})){let e=Math.max(...v.map((q,d)=>Math.abs(q-ref[d])));err[k]=Math.max(err[k],e);sum[k]+=e;}
  let he=framebuffer(C,bg,Rhalf),hr=framebuffer(S,bg,Rhalf),hf=Math.max(...he.map((v,k)=>Math.abs(v-hr[k]))),fe=framebuffer(C,bg,Math.fround),fr=framebuffer(S,bg,Math.fround),ff=Math.max(...fe.map((v,k)=>Math.abs(v-fr[k])));halfMax=Math.max(halfMax,hf);full32Max=Math.max(full32Max,ff);if(hf>P.errorBound+1e-11)halfExceededMath++;if(hf>1/255)halfExceededBudget++;if(ff>P.errorBound+1e-11)full32ExceededMath++;
  if(Math.max(...h.map((q,d)=>Math.abs(q-ref[d])))>P.errorBound+1e-11)violations++;
  if(Math.max(...i.map((q,d)=>Math.abs(q-ref[d])))>1/255)naiveViol++;
  if(label==="mono"&&seed===0){let lit=a=>a.map(p=>({...p,c:[p.z,1-p.z,.5]})),u=over(lit(I),bg),v=over(lit(S),bg);if(Math.max(...u.map((q,d)=>Math.abs(q-v[d])))>1/255)wrongLighting++;}
 }
 rows.push({label,N,seed,mode:P.mode,skip:P.count/N,bound:P.errorBound,rawComparisons:comparisons(N),candidateComparisons:P.sortComparisons,exactBinnedComparisons:Array.from({length:32},(_,k)=>comparisons(ps.filter(p=>Math.min(31,Math.floor(p.z*32))===k).length)).reduce((a,b)=>a+b,0),histRecordBytes:P.histRecordBytes,radixRecordBytes:64*N,source:nativeDispatch(N),maxOverlap,halfMax,full32Max,err,mean:Object.fromEntries(Object.entries(sum).map(([k,v])=>[k,v/NPIX**2]))});
}
let roundingAttack=[];for(let a of [.00025,.00030,.00035,.00040,.00045]){let small=Array.from({length:512},()=>({a,c:[0,0,0]})),big={a:.3,c:[0,0,0]},A=[big,...small],B=[...small,big],bg=[1,1,1],ha=framebuffer(A,bg,Rhalf)[0],hb=framebuffer(B,bg,Rhalf)[0],fa=framebuffer(A,bg,Math.fround)[0],fb=framebuffer(B,bg,Math.fround)[0],ideal=(1-big.a)*(1-a)**small.length;roundingAttack.push({a,ideal,ha,hb,halfError:Math.abs(ha-hb),fa,fb,float32Error:Math.abs(fa-fb)});}
let summary={roundingAttack,permCases,permOrders,diamErr,capViolation,meanExactOverPair:pairRatio.reduce((a,b)=>a+b,0)/pairRatio.length,images:rows.length,pixels:rows.length*NPIX**2,violations,naiveViol,wrongLighting,halfExceededMath,halfExceededBudget,full32ExceededMath,groups:{},rows};for(let [label]of cohorts)for(let N of [512,2048]){let a=rows.filter(r=>r.label===label&&r.N===N),avg=k=>a.reduce((s,r)=>s+r[k],0)/a.length;summary.groups[label+" "+N]={modes:a.map(r=>r.mode),skip:avg("skip"),bound:Math.max(...a.map(r=>r.bound)),comparisonReduction:1-avg("candidateComparisons")/avg("rawComparisons"),binnedComparatorReduction:1-avg("candidateComparisons")/avg("exactBinnedComparisons"),histBytes:avg("histRecordBytes"),maxOverlap:Math.max(...a.map(r=>r.maxOverlap)),halfMax:Math.max(...a.map(r=>r.halfMax)),full32Max:Math.max(...a.map(r=>r.full32Max)),worst:Object.fromEntries(["index","hybrid","wb","average","moment"].map(k=>[k,Math.max(...a.map(r=>r.err[k]))])),mean:Object.fromEntries(["index","hybrid","wb","average","moment"].map(k=>[k,a.reduce((s,r)=>s+r.mean[k],0)/a.length]))};}
if(typeof module!=="undefined"){console.log(JSON.stringify(summary,null,2));}else{store("oitResults",summary);text({...summary,rows:undefined});}
