
const add=(a,b)=>a.map((x,i)=>x+b[i]),sub=(a,b)=>a.map((x,i)=>x-b[i]),mul=(a,s)=>a.map(x=>x*s),sum=a=>a.reduce((s,x)=>s+x,0),mx=a=>Math.max(...a.map(Math.abs));
function fr(n,m,p){if(p>=n)return null;let c=Math.sqrt(Math.max(0,1-(p/n)**2));if(p>=m)return {R:1,T:0,ci:c,tir:true};let t=Math.sqrt(Math.max(0,1-(p/m)**2)),eta=n/m,rs=(eta*c-t)/(eta*c+t),rp=(c-eta*t)/(c+eta*t),R=.5*(rs*rs+rp*rp);return {R,T:1-R,ci:c,ct:t,tir:false};}
function stack(kind,p){
 let N,D,S,start=0,dir=1;
 if(kind==='window'){N=[1,1.52,1];D=[0,.16,0];S=[[0,0,0],[.08,.03,.02],[0,0,0]];}
 if(kind==='multilayer'){N=[1,1.51,1.08,1.67,1.38,1];D=[0,.12,.19,.10,.22,0];S=[[0,0,0],[.12,.04,.015],[0,0,0],[.02,.16,.22],[.08,.03,.015],[0,0,0]];}
 if(kind==='thick'){N=[1,1.73,1.24,1.89,1];D=[0,.55,.7,.38,0];S=[[0,0,0],[.012,.04,.09],[.01,.02,.01],[.035,.08,.16],[0,0,0]];}
 if(kind==='grazing'){N=[1,1.9,1.06,2.15,1];D=[0,.14,.10,.17,0];S=[[0,0,0],[.002,.01,.035],[0,0,0],[.01,.02,.04],[0,0,0]];}
 if(kind==='internalTIR'){N=[1,1.81,1.14,1.65,1.0];D=[0,.26,.16,.22,0];S=[[0,0,0],[.015,.02,.04],[0,0,0],[.01,.02,.04],[0,0,0]];start=1;dir=1;}
 if(kind==='partialTIR'){N=[1.5,1.75,1.12,1.6,1.5];D=[0,.22,.16,.19,0];S=[[0,0,0],[.008,.015,.03],[0,0,0],[.04,.02,.01],[0,0,0]];start=0;dir=1;}
 let M=N.length-1,id=(i,d)=>2*i+(d<0?1:0),edges=Array.from({length:2*M},()=>[]),tir=0,invalid=0;
 for(let i=0;i<M;i++)for(let d of [1,-1]){
  let from=d>0?i:i+1,to=d>0?i+1:i,f=fr(N[from],N[to],p);if(!f){invalid++;continue;}tir+=f.tir?1:0;
  for(let [w,layer,nd] of [[f.R,from,-d],[f.T,to,d]])if(w>0){
   let terminal=layer===0?0:layer===N.length-1?1:-1,cos=Math.sqrt(Math.max(0,1-(p/N[layer])**2));if(cos<=0)throw Error("invalid propagating");
   // Authored terminal planes a finite distance outside stack, source shifts include both sides.
   let depth=terminal>=0?(terminal===0?.8:1.2):D[layer],shift=depth*(p/N[layer])/cos;
   let atten=S[layer].map(s=>w*Math.exp(-s*depth/cos)),next=terminal>=0?-1:id(nd>0?layer:layer-1,nd);
   edges[id(i,d)].push({next,terminal,shift,w:atten,reflect:nd!==d});
  }
 }
 // Terminal reachability; closed no-exit classes contribute zero reduced radiance in this nonemissive model.
 let reach=edges.map(es=>es.some(e=>e.terminal>=0));for(let k=0;k<edges.length;k++)for(let i=0;i<edges.length;i++)if(edges[i].some(e=>e.next>=0&&reach[e.next]))reach[i]=true;
 return {kind,p,N,D,S,edges,reach,start:id(start,dir),tir,invalid};
}
function solve(A,b){let n=b.length,a=A.map((r,i)=>[...r,b[i]]),minPivot=Infinity;
 for(let i=0;i<n;i++){let j=i;for(let k=i+1;k<n;k++)if(Math.abs(a[k][i])>Math.abs(a[j][i]))j=k;[a[i],a[j]]=[a[j],a[i]];let p=a[i][i];minPivot=Math.min(minPivot,Math.abs(p));if(Math.abs(p)<1e-13)throw Error("ill conditioned");for(let k=i;k<=n;k++)a[i][k]/=p;
  for(let j=0;j<n;j++)if(j!==i){let f=a[j][i];for(let k=i;k<=n;k++)a[j][k]-=f*a[i][k];}}
 let x=a.map(r=>r[n]),res=mx(A.map((r,i)=>r.reduce((s,a,j)=>s+a*x[j],0)-b[i]));return {x,res,minPivot};
}
function matrix(G,c,omega=0,complex=false){
 let n=G.edges.length,A=Array.from({length:complex?2*n:n},(_,i)=>Array.from({length:complex?2*n:n},(_,j)=>i===j?1:0));
 for(let i=0;i<n;i++)if(G.reach[i])for(let e of G.edges[i])if(e.next>=0&&G.reach[e.next]){
  let w=e.w[c],j=e.next;if(!complex)A[i][j]-=w;else{let a=w*Math.cos(omega*e.shift),b=w*Math.sin(omega*e.shift);A[i][j]-=a;A[i][j+n]+=b;A[i+n][j]-=b;A[i+n][j+n]-=a;}
 }return A;
}
function moments(G,c,side){
 let n=G.edges.length,A=matrix(G,c),M=[],res=0,cond=solve(A,Array(n).fill(1)).x.reduce((s,x)=>Math.max(s,x),0),choose=[[1],[1,1],[1,2,1],[1,3,3,1],[1,4,6,4,1]];
 for(let k=0;k<=4;k++){let b=Array(n).fill(0);for(let i=0;i<n;i++)if(G.reach[i])for(let e of G.edges[i]){if(e.terminal===side)b[i]+=e.w[c]*e.shift**k;else if(e.next>=0&&G.reach[e.next])for(let j=0;j<k;j++)b[i]+=e.w[c]*choose[k][j]*e.shift**(k-j)*M[j][e.next];}
  let q=solve(A,b);res=Math.max(res,q.res);M.push(q.x);
 }return {M:M.map(x=>x[G.start]),res,cond};
}
function transfer(G,c,side,omega){
 let n=G.edges.length,A=matrix(G,c,omega,true),b=Array(2*n).fill(0);
 for(let i=0;i<n;i++)if(G.reach[i])for(let e of G.edges[i])if(e.terminal===side){b[i]+=e.w[c]*Math.cos(omega*e.shift);b[i+n]+=e.w[c]*Math.sin(omega*e.shift);}
 let q=solve(A,b);return {H:[q.x[G.start],q.x[G.start+n]],res:q.res};
}
function fit(M){
 let W=M[0];if(W<=1e-15)return {W:0,mu:0,nodes:[0,0],weights:[.5,.5],residual:0,valid:true};
 let a=M.map(x=>x/W),m=a[1],v=a[2]-m*m,c3=a[3]-3*m*a[2]+2*m**3,c4=a[4]-4*m*a[3]+6*m*m*a[2]-3*m**4;
 if(v<1e-13){return {W,mu:m,nodes:[m,m],weights:[.5,.5],residual:Math.max(0,c4),valid:v>=-1e-10&&c4>=-1e-10,single:true,variance:Math.max(0,v)};}
 let b=c3/v,D=Math.sqrt(b*b+4*v),r0=(b-D)/2,r1=(b+D)/2,p=r1/(r1-r0),res=c4-c3*c3/v-v*v;
 return {W,mu:m,nodes:[m+r0,m+r1],weights:[p,1-p],residual:Math.max(0,res),valid:p>=0&&p<=1&&res>=-1e-8*Math.max(1,c4)};
}
const modes={smooth:[.28,[.16,.8,.1],[.11,1.7,.9]],medium:[.28,[.16,4.0,.1],[.11,7.5,.9]],fine:[.28,[.16,13,.1],[.11,22,.9]]};
function tex(mode,x,side,c){let [b,...m]=modes[mode],f=b;for(let [a,w,p] of m)f+=a*Math.cos(w*x+p+side*.7+c*.33);return f;}
function texDeriv(mode,k){return modes[mode].slice(1).reduce((s,[a,w])=>s+Math.abs(a)*w**k,0);}
function truth(G,c,side,mode,x){let [b,...m]=modes[mode],H0=transfer(G,c,side,0).H[0],v=b*H0;
 for(let [a,w,p] of m){let H=transfer(G,c,side,w).H,phase=w*x+p+side*.7+c*.33;v+=a*(Math.cos(phase)*H[0]-Math.sin(phase)*H[1]);}
 return v;}
function quadrature(F,mode,x,side,c){return F.W*F.nodes.reduce((s,z,i)=>s+F.weights[i]*tex(mode,x+z,side,c),0);}
function firstPass(G,c,side){let i=G.start,W=1,x=0,steps=0,dir=1;
 // Front reflection only on first boundary; back first transmission chain; if TIR cannot exit chain, returns zero.
 if(side===0){let e=G.edges[i].find(t=>t.reflect&&t.terminal===0);return e?{W:e.w[c],x:e.shift}: {W:0,x:0};}
 while(steps++<G.edges.length+2){let e=G.edges[i].find(t=>!t.reflect);if(!e)return {W:0,x:0};W*=e.w[c];x+=e.shift;if(e.terminal>=0)return e.terminal===side?{W,x}:{W:0,x:0};i=e.next;}return {W:0,x:0};
}
function explicit(G,c,budget=100000,tol=1e-7){
 let F=[{i:G.start,w:1,x:0,d:0}],term=[[],[]],rays=0,remain=1,cap=0;
 // priority heap, identical retained energy envelope; non-exit state ignored (proved no terminal).
 function push(q){F.push(q);let i=F.length-1;while(i){let j=(i-1)>>1;if(F[j].w>=F[i].w)break;[F[j],F[i]]=[F[i],F[j]];i=j;}}
 function pop(){let q=F[0],a=F.pop();if(F.length){F[0]=a;let i=0;while(true){let j=i*2+1;if(j>=F.length)break;if(j+1<F.length&&F[j+1].w>F[j].w)j++;if(F[i].w>=F[j].w)break;[F[i],F[j]]=[F[j],F[i]];i=j;}}return q;}
 while(F.length&&rays<budget&&remain>tol){let q=pop();remain-=q.w;if(!G.reach[q.i])continue;rays++;if(q.d>1024){cap+=q.w;continue;}for(let e of G.edges[q.i]){let w=q.w*e.w[c],x=q.x+e.shift;if(e.terminal>=0)term[e.terminal].push({w,x});else if(w>0&&G.reach[e.next]){push({i:e.next,w,x,d:q.d+1});remain+=w;}}}
 return {term,rays,residual:Math.max(0,remain)+cap};
}
function sample(G,c,N,seed){let out=[[],[]],rays=0,cap=0,r=(()=>{let s=seed;return ()=>((s=Math.imul(s,1664525)+1013904223|0)>>>0)/4294967296;})();
 for(let j=0;j<N;j++){let i=G.start,x=0,w=1;for(let d=0;d<256;d++){if(!G.reach[i])break;rays++;let E=G.edges[i],W=sum(E.map(e=>e.w[c]));if(W<=0)break;let u=r()*W,a=0,e=E.at(-1);for(let q of E){a+=q.w[c];if(u<a){e=q;break;}}w*=W;x+=e.shift;if(e.terminal>=0){out[e.terminal].push({w:w/N,x});break;}i=e.next;if(d===255)cap++;}}
 return {term:out,rays,cap};
}
function evalTerm(T,mode,x,c){let out=0;for(let s=0;s<2;s++)for(let p of T[s])out+=p.w*tex(mode,x+p.x,s,c);return out;}
function run(){
 let out=[];
 for(let kind of ['window','multilayer','thick','grazing','internalTIR','partialTIR']){
 let angles=kind==='internalTIR'?[1.25,1.4,1.6]:kind==='partialTIR'?[.3,1.16,1.42]:[.15,.6,.88,.98,.999],res={kind,angles:[],maxExplicitConflict:0,maxSolveResidual:0,maxCond:0,invalidFit:0,trap:0};
 for(let p of angles){let G=stack(kind,p),row={p,tir:G.tir,reach:G.reach[G.start],stats:Object.fromEntries(Object.keys(modes).map(m=>[m,{n:0,quadSq:0,quadMax:0,meanSq:0,meanMax:0,firstSq:0,firstMax:0,allOrderMainSq:0,allOrderMainMax:0,sampleSq:0,sampleMax:0,sampleRays:0,accept:0,viol:0,boundMax:0}])),energy:[],explicit:[]};
  if(!G.reach[G.start])res.trap++;
  for(let c=0;c<3;c++){let F=[0,1].map(s=>{let m=moments(G,c,s);res.maxSolveResidual=Math.max(res.maxSolveResidual,m.res);res.maxCond=Math.max(res.maxCond,m.cond);let f=fit(m.M);if(!f.valid)res.invalidFit++;return f;}),first=[0,1].map(s=>firstPass(G,c,s)),E=explicit(G,c,20000,1e-8),sm=sample(G,c,16,771+c);
   row.energy.push(F.map(f=>f.W));row.explicit.push({rays:E.rays,residual:E.residual,sampleRays:sm.rays,cap:sm.cap});
   // cache spectral transfer per mode/channel/angle/side, as authored light-field transfer.
   let cache={};for(let side=0;side<2;side++)for(let w of [0,...Object.values(modes).flatMap(m=>m.slice(1).map(q=>q[1]))]){let H=transfer(G,c,side,w);res.maxSolveResidual=Math.max(res.maxSolveResidual,H.res);cache[side+','+w]=H.H;}
   function exact(mode,x){let [b,...m]=modes[mode],v=0;for(let s=0;s<2;s++){v+=b*cache[s+',0'][0];for(let [a,w,p] of m){let H=cache[s+','+w],phase=w*x+p+s*.7+c*.33;v+=a*(Math.cos(phase)*H[0]-Math.sin(phase)*H[1]);}}return v;}
   for(let mode of Object.keys(modes))for(let j=0;j<48;j++){let x=-1+j/47*2,ref=exact(mode,x),quad=0,mean=0,fp=0,main=0,B=0;
    for(let s=0;s<2;s++){quad+=quadrature(F[s],mode,x,s,c);mean+=F[s].W*tex(mode,x+F[s].mu,s,c);fp+=first[s].W*tex(mode,x+first[s].x,s,c);main+=F[s].W*tex(mode,x+first[s].x,s,c);B+=F[s].W*(F[s].single?texDeriv(mode,2)*F[s].variance/2:texDeriv(mode,4)*F[s].residual/24);}
    let ex=evalTerm(E.term,mode,x,c),smv=evalTerm(sm.term,mode,x,c);res.maxExplicitConflict=Math.max(res.maxExplicitConflict,Math.max(0,Math.abs(ex-ref)-.56*E.residual));let st=row.stats[mode];st.n++;
    for(let [k,v] of [['quad',quad],['mean',mean],['first',fp],['allOrderMain',main],['sample',smv]]){let e=Math.abs(v-ref);st[k+'Sq']+=e*e;st[k+'Max']=Math.max(st[k+'Max'],e);}
    st.sampleRays+=sm.rays;st.boundMax=Math.max(st.boundMax,B);
    if(F.every(f=>f.valid)&&B<=.005){st.accept++;if(Math.abs(quad-ref)>B+1e-8)st.viol++;}
   }
  }
  for(let st of Object.values(row.stats)){for(let k of ['quad','mean','first','allOrderMain','sample'])st[k+'Rms']=Math.sqrt(st[k+'Sq']/st.n);st.sampleRays/=st.n;}res.angles.push(row);
 }out.push(res);
 }return out;
}
console.log(JSON.stringify(run()));
