import assert from 'node:assert/strict';
let seed=Number(process.argv[2]||0x076412df)>>>0,initialSeed=seed;
const rand=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;},ri=n=>Math.floor(rand()*n);
const TAU=2*Math.PI,cache=new Map();
function trig(n,m){let key=n+':'+m;if(cache.has(key))return cache.get(key);let C=[],S=[];for(let j=0;j<n;j++){let c=new Float64Array(m),s=new Float64Array(m);for(let k=0;k<m;k++){let p=TAU*j*k/m;c[k]=Math.cos(p);s[k]=Math.sin(p);}C.push(c);S.push(s);}let t={n,m,C,S};cache.set(key,t);return t;}
function inputs(alpha){let n=alpha.length,bytes=alpha.map(a=>Math.round(a*255));assert(bytes.every((b,j)=>Number.isInteger(b)&&b>=0&&b<=255&&Math.abs(b/255-alpha[j])<1e-14));let base=bytes.map(a=>a>=128?1:0),d=base.map(b=>2*b-1),pnum=bytes.map(a=>Math.min(a,255-a)),p=pnum.map(q=>q/255),mut=pnum.map(q=>q>=32),qnum=pnum.map((x,j)=>mut[j]?x:0),q=qnum.map(x=>x/255),muNum=qnum.reduce((s,x)=>s+x,0),mu=muNum/255,budget=Math.floor(muNum/255);return {alpha,n,base,d,p,mut,qnum,q,muNum,mu,budget};}
function residual(input,flips){return input.base.map((v,i)=>v-input.d[i]*flips[i]-input.alpha[i]);}
function vector(error,t){let re=new Float64Array(t.m),im=new Float64Array(t.m);for(let j=0;j<t.n;j++)if(error[j]!==0)for(let k=0;k<t.m;k++){re[k]+=error[j]*t.C[j][k];im[k]+=error[j]*t.S[j][k];}return {re,im};}
function objective(v,n){let max=0,M=v.re.length;for(let k=0;k<M;k++){let w=k===0?2:Math.min(k,M-k)<=M/8?1.5:1;let e=(v.re[k]**2+v.im[k]**2)*w*w;max=Math.max(max,e);}return max;}
function trial(v,t,changes,n){let max=0,M=t.m;for(let k=0;k<M;k++){let rr=v.re[k],ii=v.im[k];for(let [j,d] of changes){rr+=d*t.C[j][k];ii+=d*t.S[j][k];}let w=k===0?2:Math.min(k,M-k)<=M/8?1.5:1;let e=(rr*rr+ii*ii)*w*w;max=Math.max(max,e);}return max;}
function apply(v,t,changes){for(let [j,d] of changes)for(let k=0;k<t.m;k++){v.re[k]+=d*t.C[j][k];v.im[k]+=d*t.S[j][k];}}
function threshold(input){return Array(input.n).fill(0);}
function diffuse(input){let f=threshold(input),err=0,count=0;for(let j=0;j<input.n;j++){let target=input.alpha[j]+err,bit=target>=.5?1:0;if(bit!==input.base[j]&&input.mut[j]&&count<input.budget){f[j]=1;count++;}else bit=input.base[j];err+=input.alpha[j]-bit;}return f;}
function stochastic(input,t){let best=threshold(input),bv=Infinity;for(let r=0;r<8;r++){let f=threshold(input),selected=[];for(let j=0;j<input.n;j++)if(input.mut[j]&&rand()<input.p[j])selected.push([j,rand()]);selected.sort((a,b)=>a[1]-b[1]);for(let [j] of selected.slice(0,input.budget))f[j]=1;let o=objective(vector(residual(input,f),t),input.n);if(o<bv){bv=o;best=f;}}return best;}
function dyadic(input,t){
 const J=8;let a=input.qnum.map(p=>Math.floor(p*2**J/255));let v=vector(residual(input,a.map(x=>x/2**J)),t),evaluations=0,stage=[];
 for(let h=J;h>=1;h--){let active=[];for(let j=0;j<input.n;j++)if(a[j]%2===1)active.push(j);let z=2**(-h),massBefore=a.reduce((s,x)=>s+x,0)/2**h,paired=0;let prefer=[];for(let d of [-1,1]){let group=active.filter(j=>input.d[j]===d);while(group.length>=2){prefer.push([group.shift(),group.shift()]);}if(group.length)prefer.push(group);}
 // Merge at most two leftover singleton sign-groups so paired balance uses all but one.
 let groups=prefer.filter(g=>g.length===2),single=prefer.filter(g=>g.length===1).flat();if(single.length===2){groups.push(single);single=[];}
 for(let [j,k] of groups){let x=[ [j,-input.d[j]*z],[k,input.d[k]*z] ],y=x.map(([q,d])=>[q,-d]);let ox=trial(v,t,x,input.n),oy=trial(v,t,y,input.n);evaluations+=2;let s=ox<=oy?1:-1;a[j]+=s;a[k]-=s;apply(v,t,s===1?x:y);paired++;}
 if(single.length){let j=single[0];a[j]--;apply(v,t,[[j,input.d[j]*z]]);}
 assert(a.every(x=>x%2===0&&x>=0&&x<=2**h));
 a=a.map(x=>x/2);let massAfter=a.reduce((s,x)=>s+x,0)/2**(h-1);assert(massAfter<=massBefore+1e-12);stage.push({h,active:active.length,paired,massBefore,massAfter});
 }
 assert(a.every((x,j)=>(x===0||x===1)&&(!x||input.mut[j])));assert(a.reduce((s,x)=>s+x,0)<=input.budget);
 return {f:a,evaluations,stage};
}
function direct(input,t,initials){let best=initials[0].slice(),bv=Infinity;for(let a of initials){let e=objective(vector(residual(input,a),t),input.n);if(e<bv){bv=e;best=a.slice();}}
 let f=best,v=vector(residual(input,f),t),count=f.reduce((s,x)=>s+x,0),evaluations=0,eligible=input.mut.flatMap((x,i)=>x?[i]:[]),iter=0;
 while(iter++<input.n*2){let choice=-1,cost=bv,dc=0;for(let j of eligible){let newcount=count+(f[j]?-1:1);if(newcount>input.budget)continue;let d=(f[j]?1:-1)*input.d[j],o=trial(v,t,[[j,d]],input.n);evaluations++;if(o+1e-12<cost){cost=o;choice=j;dc=d;}}
 if(choice>=0){count+=f[choice]?-1:1;f[choice]^=1;apply(v,t,[[choice,dc]]);bv=cost;continue;}
 // Strong same-budget swap search (all pairs for n<=32, deterministic 128 subset otherwise).
 let on=eligible.filter(j=>f[j]),off=eligible.filter(j=>!f[j]),swap=null,pairs=[];if(input.n<=32||on.length*off.length<=128){for(let a of on)for(let b of off)pairs.push([a,b]);}else for(let k=0;k<128;k++)pairs.push([on[ri(on.length)],off[ri(off.length)]]);
 for(let [a,b] of pairs){let changes=[[a,input.d[a]],[b,-input.d[b]]],o=trial(v,t,changes,input.n);evaluations++;if(o+1e-12<cost){cost=o;swap=[a,b,changes];}}
 if(swap){f[swap[0]]=0;f[swap[1]]=1;apply(v,t,swap[2]);bv=cost;continue;}break;
 }
 return {f,evaluations};
}
function mip(a){let levels=[];a=a.slice();while(a.length>1){let b=[];for(let j=0;j<a.length/2;j++)b.push((2*a[2*j]+2*a[2*j+1]+2)>>2);levels.push(...b);a=b;}return levels;}
function metrics(input,f,full,dense=false){let err=residual(input,f),x=vector(err,full),N=input.n,M=full.m,peak=0,low=0;for(let k=0;k<M;k++){let z=Math.hypot(x.re[k],x.im[k]);peak=Math.max(peak,z);if(Math.min(k,M-k)<=M/8)low=Math.max(low,z);}
 let dc=Math.abs(x.re[0])/N,bern=peak/(1-Math.PI*(N-1)/M),deriv=TAU*err.reduce((s,x,j)=>s+j*Math.abs(x),0),upper=Math.min(bern,peak+deriv/(2*M)),densePeak=null;
 if(dense){let z=vector(err,trig(N,128*N));densePeak=0;for(let k=0;k<z.re.length;k++)densePeak=Math.max(densePeak,Math.hypot(z.re[k],z.im[k]));assert(densePeak<=upper+1e-9);}
 let footprint=0,num=0;for(let w of [2,4,8,16,32,64].filter(w=>w<=N))for(let j=0;j<N;j++){let s=0;for(let k=0;k<w;k++)s+=err[(j+k)%N];footprint+=(s/w)**2;num++;}
 let bits=f.map((x,j)=>input.base[j]-input.d[j]*x),target=mip(input.alpha.map(x=>Math.round(255*x))),got=mip(bits.map(x=>255*x)),mipSq=target.reduce((s,x,j)=>s+((x-got[j])/255)**2,0);
 let flips=f.reduce((s,x)=>s+x,0);assert(flips<=input.budget&&f.every((x,j)=>!x||input.mut[j]));return {peak:peak/N,low:low/N,dc,upper:upper/N,densePeak:densePeak===null?null:densePeak/N,boxRMSE:Math.sqrt(footprint/num),mipRMSE:Math.sqrt(mipSq/target.length),pixelRMSE:Math.sqrt(err.reduce((s,x)=>s+x*x,0)/N),flips,budget:input.budget,mu:input.mu,immutable:N-input.mut.filter(Boolean).length};
}
function family(name,n){let shift=rand()*n,phase=rand()*TAU,phase2=rand()*TAU;let a=[];for(let j=0;j<n;j++){let v;
 switch(name){case 'exact_binary':v=Number(Math.sin(TAU*(j+shift)/n*3)>0);break;
 case 'near_binary_sparse':{let b=Number(Math.sin(TAU*(j+shift)/n*4)>0);v=b+(b?-1:1)*(rand()<.18?.15+.25*rand():.02*rand());break;}
 case 'feathered_edges':v=Math.max(0,Math.min(1,.5+1.5*Math.sin(TAU*(j+shift)/n*3)));break;
 case 'near_binary_dense':{let b=rand()<.5?0:1;v=b+(b?-1:1)*(.13+.22*rand());break;}
 case 'checker_uncertain':v=(j%2?.8:.2)+.13*Math.sin(j*.91+phase);break;
 case 'mid_gray':v=.5;break;
 case 'wave_alpha':v=.5+.45*Math.sin(TAU*j/n*3+phase)*Math.cos(TAU*j/n*7+phase2);break;
 default:v=rand();}
 a.push(Math.max(0,Math.min(255,Math.round(v*255)))/255);}return a;}
let result={seed:initialSeed,contract:'explicit 1D authored R8 row, exact byte immutability min(byte,255-byte)<32, flip budget floor(sum eligible integer defect/255), not silhouette claim',rows:[],exactSmall:[],aggregate:{}};
for(let n of [16,32,64,128]){let t=trig(n,4*n),full=trig(n,20*n);for(let name of ['exact_binary','near_binary_sparse','feathered_edges','near_binary_dense','checker_uncertain','mid_gray','wave_alpha','random_alpha'])for(let k=0;k<4;k++){let input=inputs(family(name,n)),a=threshold(input),b=diffuse(input),c=stochastic(input,t),y=dyadic(input,t);let seedBefore=seed,d=direct(input,t,[a,b,c,y.f]),seedAfter=seed;seed=seedBefore;let directNo=direct(input,t,[a,b,c]);seed=seedAfter;let row={name,n,k,cost:{dyadic:y.evaluations,direct:d.evaluations,directNo:directNo.evaluations,stochastic:8},stage:y.stage,methods:{}};for(let [key,f] of Object.entries({threshold:a,diffusion:b,stochastic8:c,dyadic:y.f,direct:d.f,direct_no_dyadic:directNo.f})){row.methods[key]=metrics(input,f,full,k===0&&n<=64);}
result.rows.push(row);}}
function exact(input,t){let inds=input.mut.flatMap((x,i)=>x?[i]:[]),lim=1<<inds.length,best=Infinity,feasible=0;let f=threshold(input);for(let i=0;i<lim;i++){let count=0;f.fill(0);for(let j=0;j<inds.length;j++)if(i&(1<<j)){f[inds[j]]=1;count++;}if(count>input.budget)continue;feasible++;let e=objective(vector(residual(input,f),t),input.n);best=Math.min(best,e);}return [best,feasible];}
for(let k=0;k<40;k++){let n=12,t=trig(n,4*n),input=inputs(family(['near_binary_sparse','near_binary_dense','mid_gray','wave_alpha'][k%4],n)),y=dyadic(input,t),initials=[threshold(input),diffuse(input),stochastic(input,t)];let sb=seed,d=direct(input,t,[...initials,y.f]),sa=seed;seed=sb;let dn=direct(input,t,initials);seed=sa;let [opt,feasible]=exact(input,t),a=objective(vector(residual(input,y.f),t),n),b=objective(vector(residual(input,d.f),t),n),c=objective(vector(residual(input,dn.f),t),n);assert(a+1e-10>=opt&&b+1e-10>=opt&&c+1e-10>=opt);result.exactSmall.push({k,feasible,opt,dyadic:a,direct:b,directNo:c});}
for(let key of Object.keys(result.rows[0].methods)){let rows=result.rows.map(r=>r.methods[key]);result.aggregate[key]=Object.fromEntries(['peak','low','dc','upper','boxRMSE','mipRMSE','pixelRMSE','flips'].map(k=>[k,rows.reduce((s,r)=>s+r[k],0)/rows.length]));}
console.log(JSON.stringify(result,null,2));