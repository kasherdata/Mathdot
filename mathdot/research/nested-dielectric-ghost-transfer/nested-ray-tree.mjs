
const add=(a,b)=>a.map((x,i)=>x+b[i]),sub=(a,b)=>a.map((x,i)=>x-b[i]),mul=(a,s)=>a.map(x=>x*s),had=(a,b)=>a.map((x,i)=>x*b[i]),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),norm=a=>Math.sqrt(dot(a,a)),unit=a=>mul(a,1/norm(a)),mx=a=>Math.max(...a),sum=a=>a.reduce((s,x)=>s+x,0),zero=()=>[0,0,0],EPS=1e-7;
const mats=[{n:1,s:[0,0,0]},{n:1.51,s:[.045,.018,.012]},{n:1.33,s:[.08,.025,.012]},{n:1.72,s:[.03,.12,.20]},{n:1.13,s:[.015,.01,.035]},{n:2.15,s:[.012,.025,.09]},{n:1.42,s:[.22,.035,.018]}];
const LIM=[4,4,4];
function sphere(c,r,mat,priority){return {c,r,mat,priority}}
function scene(k,f){
 let S=[],O=[];
 if(k==='shell'){S=[sphere([0,0,0],1.15,1,1),sphere([.06,-.03,.02],.91,0,2),sphere([-.12,.09,.08],.54,2,3),sphere([-.16,.12,.09],.30,3,4)];O=[{c:[.5,-.28,1.65],r:.22,color:[.65,.12,.08]}];}
 if(k==='ornament'){S=[sphere([-.42,-.08,.02],.87,1,1),sphere([.42,.07,.08],.86,1,1),sphere([-.38,-.03,.13],.48,0,2),sphere([.38,.09,.12],.46,4,3),sphere([.46,.12,.11],.26,3,4)];O=[{c:[-.35,.38,1.74],r:.19,color:[.08,.5,.65]},{c:[.13,-.41,-.1],r:.12,color:[.9,.72,.18]}];}
 if(k==='overlap'){S=[sphere([-.24,.02,.0],.92,1,1),sphere([.31,-.04,.1],.78,6,2),sphere([-.05,.11,.04],.42,0,4),sphere([.07,.04,.12],.31,2,3)];O=[{c:[.4,.3,1.65],r:.21,color:[.28,.8,.1]}];}
 if(k==='highIOR'){S=[sphere([0,0,0],1.12,5,1),sphere([.25,-.1,-.02],.73,1,2),sphere([.15,.11,.02],.46,0,3),sphere([-.25,.05,.05],.32,3,4)];O=[{c:[-.3,-.26,1.65],r:.32,color:[.75,.13,.1]}];}
 // Move inner objects slightly, camera also moves. Authored priority defines overlaps, not physical mixing.
 for(let i=1;i<S.length;i++){let d=.015*f*Math.sin(i*2.3);S[i]={...S[i],c:add(S[i].c,[d,-d*.5,d*.4])}}
 return {S,O,k,f};
}
function membership(S,o){let ids=[];for(let i=0;i<S.length;i++){let p=S[i];if(dot(sub(o,p.c),sub(o,p.c))<p.r*p.r)ids.push(i);}return ids;}
function activeMat(S,A){let p=-Infinity,m=0;for(let i of A)if(S[i].priority>p){p=S[i].priority;m=S[i].mat;}return m;}
function roots(o,d,p){let q=sub(o,p.c),b=dot(q,d),D=b*b-dot(q,q)+p.r*p.r;if(D<0)return [];let r=Math.sqrt(D);return [-b-r,-b+r].filter(t=>t>EPS*.25);}
function env(d){let h=.5*(d[1]+1),window=(Math.abs(d[0]-.25)<.16&&d[1]>.12&&d[2]>.18)?1:0,band=.5+.5*Math.sin(23*d[0]+9*d[2]);return [Math.min(4,.08+.28*h+.18*band+3.35*window),Math.min(4,.10+.36*h+.1*band+3.25*window),Math.min(4,.16+.5*h+.1*band+2.7*window)];}
function backdrop(p){let checker=(Math.floor((p[0]+.13)*5)+Math.floor((p[1]-.07)*5))&1,bar=Math.abs(p[0]-.47)<.08?1:0,w=Math.abs(p[0]+.6)<.18&&Math.abs(p[1]-.38)<.22?1:0;
 return [Math.min(4,.12+.65*checker+.5*bar+2.7*w),Math.min(4,.14+.36*checker+.08*bar+2.4*w),Math.min(4,.26+.19*checker+.1*bar+2.1*w)];}
function opaque(S,o,d){let t=d[2]>1e-12?(2.6-o[2])/d[2]:Infinity;if(t<=EPS)t=Infinity;let col=Number.isFinite(t)?backdrop(add(o,mul(d,t))):env(d);
 for(let p of S.O){let r=roots(o,d,p)[0];if(r!==undefined&&r<t){t=r;let n=unit(sub(add(o,mul(d,t)),p.c)),l=.25+.75*Math.max(0,dot(n,unit([-.5,.7,-.5])));col=mul(p.color,l);}}return {t,col};}
function geo(S,o,d,which=0){
 let A=new Set(membership(S.S,o)),from=activeMat(S.S,A),es=[],term=opaque(S,o,d);
 for(let i=0;i<S.S.length;i++)for(let t of roots(o,d,S.S[i]))if(t<term.t)es.push([t,i]);es.sort((a,b)=>a[0]-b[0]);
 let skips=0;
 for(let k=0;k<es.length;){let t=es[k][0],group=[];while(k<es.length&&Math.abs(es[k][0]-t)<1e-10){group.push(es[k++]);}
  let after;
  if(which===0){for(let [_,i] of group){if(A.has(i))A.delete(i);else A.add(i);}after=activeMat(S.S,A);}
  else{let gap=k<es.length?es[k][0]-t:Infinity,dt=Math.min(1e-6,gap*.25);after=activeMat(S.S,membership(S.S,add(o,mul(d,t+dt))));}
  if(after===from){skips+=group.length;continue;}
  if(group.length!==1)return {invalid:true,from,skips};
  let p=add(o,mul(d,t)),n=unit(sub(p,S.S[group[0][1]].c));if(dot(n,d)>0)n=mul(n,-1);
  return {t,p,n,from,to:after,skips};
 }
 if(!Number.isFinite(term.t)&&from!==0)return {invalid:true,from,skips};
 return {terminal:true,t:term.t,col:term.col,from,skips};
}
function atten(w,m,t){if(!Number.isFinite(t))return m===0?w:zero();return had(w,mats[m].s.map(s=>Math.exp(-s*t)))}
function split(S,p,which=0){
 let g=geo(S,p.o,p.d,which);if(g.invalid||g.from!==p.m)return {invalid:true,children:[p],skips:g.skips};
 let w=atten(p.w,p.m,g.t),loss=sub(p.w,w);
 if(g.terminal)return {terminal:had(w,g.col),children:[],loss,terminalW:w,skips:g.skips};
 let eta=mats[g.from].n/mats[g.to].n,ci=Math.max(0,Math.min(1,-dot(p.d,g.n))),k=1-eta*eta*(1-ci*ci),R=unit(add(p.d,mul(g.n,2*ci))),children=[],tir=k<=0;
 if(tir)children.push({o:add(g.p,mul(R,EPS)),d:R,w,m:g.from,depth:p.depth+1,p:1});
 else{let ct=Math.sqrt(k),T=unit(add(mul(p.d,eta),mul(g.n,eta*ci-ct))),rs=(eta*ci-ct)/(eta*ci+ct),rp=(ci-eta*ct)/(ci+eta*ct),F=Math.max(0,Math.min(1,.5*(rs*rs+rp*rp)));
  if(F>0)children.push({o:add(g.p,mul(R,EPS)),d:R,w:mul(w,F),m:g.from,depth:p.depth+1,p:F});
  if(F<1)children.push({o:add(g.p,mul(T,EPS)),d:T,w:mul(w,1-F),m:g.to,depth:p.depth+1,p:1-F});
 }
 let err=mx(sub(children.reduce((s,p)=>add(s,p.w),zero()),w).map(Math.abs));
 return {children,loss,tir,err,skips:g.skips};
}
function primary(x,y,f){let o=[.12*f,-.055*f,-3.6],d=unit(sub([x,y,0],o));return {o,d,w:[1,1,1],m:0,depth:0};}
function envelope(F){return F.reduce((s,p)=>add(s,had(p.w,LIM)),zero());}
function bfs(S,p,maxDepth=42,cut=1e-5,maxRays=10000,which=1){
 let F=[p],L=zero(),omitted=[],rays=0,tir=0,invalid=0,skips=0,err=0,loss=zero(),terminalW=zero();
 for(let d=0;d<=maxDepth&&F.length;d++){let next=[];for(let i=0;i<F.length;i++){let q=F[i];if(rays>=maxRays||q.depth>=maxDepth||mx(q.w)<cut){omitted.push(q);continue}let z=split(S,q,which);rays++;skips+=z.skips||0;if(z.invalid){invalid++;omitted.push(q);continue;}loss=add(loss,z.loss||zero());err=Math.max(err,z.err||0);tir+=z.tir?1:0;if(z.terminal){L=add(L,z.terminal);terminalW=add(terminalW,z.terminalW)}else next.push(...z.children);}F=next;}
 omitted.push(...F);let E=envelope(omitted),balance=mx(sub(add(add(loss,terminalW),omitted.reduce((s,p)=>add(s,p.w),zero())),p.w).map(Math.abs));return {L,E,rays,tir,invalid,skips,err,balance};
}

function greedy(S,p,budget,tol=0,which=0){
 let F=[p],L=zero(),rays=0,tir=0,invalid=0,dead=[],maxQueue=1,loss=zero(),terminalW=zero(),err=0,skips=0,res=p.w.slice(),deadW=zero();
 const score=q=>mx(q.w);
 function push(q){F.push(q);let i=F.length-1;while(i){let j=(i-1)>>1;if(score(F[j])>=score(F[i]))break;[F[j],F[i]]=[F[i],F[j]];i=j;}}
 function pop(){let q=F[0],a=F.pop();if(F.length){F[0]=a;let i=0;while(true){let j=i*2+1;if(j>=F.length)break;if(j+1<F.length&&score(F[j+1])>score(F[j]))j++;if(score(F[i])>=score(F[j]))break;[F[i],F[j]]=[F[j],F[i]];i=j;}}return q;}
 while(F.length&&rays<budget){if(tol&&mx(had(add(res,deadW),LIM))<=tol)break;let q=pop(),z=split(S,q,which);res=sub(res,q.w);rays++;skips+=z.skips||0;
 if(z.invalid||q.depth>=128){invalid++;dead.push(q);deadW=add(deadW,q.w);continue;}loss=add(loss,z.loss||zero());err=Math.max(err,z.err||0);tir+=z.tir?1:0;if(z.terminal){L=add(L,z.terminal);terminalW=add(terminalW,z.terminalW);}else for(let a of z.children){push(a);res=add(res,a.w);}maxQueue=Math.max(maxQueue,F.length);}
 return {L,E:envelope([...F,...dead]),F,dead,rays,tir,invalid,maxQueue,err,skips,balance:mx(sub(add(add(loss,terminalW),[...F,...dead].reduce((s,p)=>add(s,p.w),zero())),p.w).map(Math.abs))};
}
function rng(s){return ()=>((s=Math.imul(s,1664525)+1013904223|0)>>>0)/4294967296}
const radical=(i,b)=>{let v=0,f=1;while(i){f/=b;v+=(i%b)*f;i=Math.floor(i/b)}return v};
function stochasticPath(S,q,sample,seed,maxDepth=48){
 let r=rng(seed),p={...q,w:q.w.slice()},rays=0,tir=0;while(p.depth<maxDepth){let z=split(S,p);rays++;if(z.invalid)return {L:zero(),rays,invalid:1};if(z.terminal)return {L:z.terminal,rays,tir};tir+=z.tir?1:0;let u=(radical(sample+1,2)+r())%1,a=0,next=z.children.at(-1);for(let c of z.children){a+=c.p;if(u<a){next=c;break;}}p={...next,w:mul(next.w,1/next.p)};}
 return {L:zero(),rays,truncated:1,tir};
}
function sampler(S,p,N,seed){let L=zero(),rays=0,truncated=0,invalid=0;for(let i=0;i<N;i++){let z=stochasticPath(S,p,i,seed);L=add(L,mul(z.L,1/N));rays+=z.rays;truncated+=z.truncated||0;invalid+=z.invalid||0;}return {L,rays,truncated,invalid};}
function hybrid(S,p,K,N,seed){let z=greedy(S,p,K),L=z.L,rays=z.rays,truncated=0,invalid=z.invalid;if(!z.F.length)return {L,rays,truncated,invalid};
 let ws=z.F.map(q=>mx(had(q.w,LIM))),W=sum(ws),cdf=[];let s=0;for(let w of ws){s+=w/W;cdf.push(s)}let r=rng(seed+3819),shift=r();for(let i=0;i<N;i++){let u=(i+shift)/N,j=cdf.findIndex(v=>v>u);if(j<0)j=cdf.length-1;let q=z.F[j],p0={...q,w:mul(q.w,W/ws[j])},a=stochasticPath(S,p0,i,seed+717);L=add(L,mul(a.L,1/N));rays+=a.rays;truncated+=a.truncated||0;invalid+=a.invalid||0;}return {L,rays,truncated,invalid};}
function single(S,p){let L=zero(),rays=0,q=p;for(let d=0;d<48;d++){let z=split(S,q);rays++;if(z.invalid)break;if(z.terminal){L=add(L,z.terminal);break;}q=z.children.reduce((a,b)=>mx(a.w)>mx(b.w)?a:b);}return {L,rays};}
function straight(S,p){
 // Straight transparent shadow-style Beer + Fresnel layers; ignore ray bending and all but first reflected lobe.
 let o=p.o,d=p.d,W=p.w.slice(),L=zero(),rays=0,m=0,first=true;
 for(let k=0;k<32;k++){let g=geo(S,o,d);rays++;if(g.invalid||g.from!==m)break;W=atten(W,m,g.t);if(g.terminal){L=add(L,had(W,g.col));break}
 let eta=mats[g.from].n/mats[g.to].n,ci=Math.max(0,-dot(d,g.n)),t=1-eta*eta*(1-ci*ci),F=1;if(t>0){let ct=Math.sqrt(t),rs=(eta*ci-ct)/(eta*ci+ct),rp=(ci-eta*ct)/(ci+eta*ct);F=.5*(rs*rs+rp*rp);}
 if(first){let rd=unit(add(d,mul(g.n,2*ci))),term=opaque(S,add(g.p,mul(rd,EPS)),rd);L=add(L,had(mul(W,F),term.col));first=false;}
 W=mul(W,1-F);if(mx(W)<1e-12)break;o=add(g.p,mul(d,EPS));m=g.to;
 }return {L,rays};
}
function oneLayer(S,p){
 let g=geo(S,p.o,p.d);if(g.terminal)return {L:g.col,rays:1};let z=split(S,p),L=zero();if(z.invalid)return {L,rays:1};
 // Each outgoing first-interface ray sees opaque scene but ignores all additional dielectric boundaries.
 for(let q of z.children){let term=opaque(S,q.o,q.d);L=add(L,had(atten(q.w,q.m,Math.min(term.t,1.5)),term.col));}return {L,rays:1+z.children.length};
}
function run(){
 let out=[];
 for(let kind of ['shell','ornament','overlap','highIOR']){
  let keys=['g8','g16','g32','g64','g128','adaptive','s1','s2','s4','s8','h8_2','h16_2','h16_4','h32_2','single','straight','oneLayer'],stats=Object.fromEntries(keys.map(k=>[k,{n:0,sq:0,max:0,tsq:0,tmax:0,rays:0,trunc:0,invalid:0,boundMax:0,boundMean:0,viol:0,qualified:0,refQualified:0,qualSq:0}])),ref={pixels:0,rays:0,maxE:0,meanE:0,bad:0,invalid:0,tir:0,skips:0,err:0,balance:0,independentChecks:0,independentViol:0,independentMax:0},prev=null,images=[];
  for(let f=0;f<2;f++){let S=scene(kind,f),frame=[];
   for(let y=0;y<12;y++)for(let x=0;x<16;x++){let p=primary((x+.5-8)/8*1.45,(y+.5-6)/6*1.15,f),R=greedy(S,p,4096,.0002,1),seed=7139+x*197+y*7919;
    ref.pixels++;ref.rays+=R.rays;ref.maxE=Math.max(ref.maxE,mx(R.E));ref.meanE+=mx(R.E);ref.bad+=mx(R.E)>.01;ref.invalid+=R.invalid;ref.tir+=R.tir;ref.skips+=R.skips;ref.err=Math.max(ref.err,R.err);ref.balance=Math.max(ref.balance,R.balance);
    if(x%5===0&&y%4===0){let Q=bfs(S,p,40,1e-5,4096,0);ref.independentChecks++;let conflict=mx(R.L.map((a,i)=>Math.max(a-Q.L[i]-Q.E[i],Q.L[i]-a-R.E[i],0)));ref.independentMax=Math.max(ref.independentMax,conflict);if(conflict>1e-5)ref.independentViol++;}
    let a={g8:greedy(S,p,8),g16:greedy(S,p,16),g32:greedy(S,p,32),g64:greedy(S,p,64),g128:greedy(S,p,128),adaptive:greedy(S,p,128,.01),s1:sampler(S,p,1,seed),s2:sampler(S,p,2,seed),s4:sampler(S,p,4,seed),s8:sampler(S,p,8,seed),h8_2:hybrid(S,p,8,2,seed),h16_2:hybrid(S,p,16,2,seed),h16_4:hybrid(S,p,16,4,seed),h32_2:hybrid(S,p,32,2,seed),single:single(S,p),straight:straight(S,p),oneLayer:oneLayer(S,p)};
    let mid=add(R.L,mul(R.E,.5));frame.push({ref:R.L,mid,a});
    for(let [k,z] of Object.entries(a)){let s=stats[k],e=mx(sub(z.L,R.L).map(Math.abs));s.n++;s.sq+=e*e;if(mx(R.E)<=.01){s.refQualified++;s.qualSq+=e*e;}s.max=Math.max(s.max,e);s.rays+=z.rays;s.trunc+=z.truncated||0;s.invalid+=z.invalid||0;
     if(z.E){s.boundMean+=mx(z.E);s.boundMax=Math.max(s.boundMax,mx(z.E));if(mx(z.E)<=.01)s.qualified++;let err=mx(R.L.map((v,i)=>Math.max(v-z.L[i]-z.E[i],z.L[i]-v-R.E[i],0)));if(err>1e-5)s.viol++;}
     if(prev){let last=prev[frame.length-1],et=mx(sub(sub(z.L,last.a[k].L),sub(R.L,last.ref)).map(Math.abs));s.tsq+=et*et;s.tmax=Math.max(s.tmax,et);}
    }
   }
   prev=frame;images.push({f,pixels:frame.map(q=>({ref:q.ref,g32:q.a.g32.L,g64:q.a.g64.L,s4:q.a.s4.L,h16_2:q.a.h16_2.L,straight:q.a.straight.L,oneLayer:q.a.oneLayer.L}))});
  }
  for(let s of Object.values(stats)){s.rms=Math.sqrt(s.sq/s.n);s.qualRms=Math.sqrt(s.qualSq/Math.max(1,s.refQualified));s.temporalRms=Math.sqrt(s.tsq/(s.n/2));s.avgRays=s.rays/s.n;s.boundMean/=s.n;}ref.meanE/=ref.pixels;
  out.push({kind,stats,ref,images});
 }return out;
}
console.log(JSON.stringify(run()));
