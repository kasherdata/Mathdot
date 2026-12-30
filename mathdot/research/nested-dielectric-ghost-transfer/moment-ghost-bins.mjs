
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

function hist(G,ch,delta,K){
 let n=G.edges.length,A=matrix(G,ch),Q0=Array.from({length:n},(_,i)=>Array.from({length:n},(_,j)=>i===j?1:0)),loss=Array(n).fill(0);
 const bins=e=>Math.max(0,Math.round(e.shift/delta));
 for(let i=0;i<n;i++)if(G.reach[i])for(let e of G.edges[i])if(e.next>=0&&G.reach[e.next]&&bins(e)===0)Q0[e.next][i]-=e.w[ch];
 let inv=[];for(let i=0;i<n;i++){let v=Array(n).fill(0);v[i]=1;inv.push(solve(Q0,v).x);}
 let M0=[0,1].map(side=>{let b=G.edges.map(es=>es.reduce((s,e)=>s+(e.terminal===side?e.w[ch]:0),0));return solve(A,b).x;});
 let E=M0.map((m,side)=>{let b=Array(n).fill(0);for(let i=0;i<n;i++)if(G.reach[i])for(let e of G.edges[i])if(e.next>=0&&G.reach[e.next])b[i]+=e.w[ch]*Math.abs(e.shift-bins(e)*delta)*m[e.next];return solve(A,b).x[G.start];});
 let F=Array.from({length:K+1},()=>Array(n).fill(0)),H=[Array(K+1).fill(0),Array(K+1).fill(0)],offset=[0,0],ops=0,zeroSolve=0;
 if(G.reach[G.start])F[0][G.start]=1;
 for(let k=0;k<=K;k++){if(sum(F[k])===0)continue;zeroSolve++;let V=Array(n).fill(0);for(let i=0;i<n;i++)if(F[k][i])for(let j=0;j<n;j++){V[j]+=inv[i][j]*F[k][i];ops++;}
  for(let i=0;i<n;i++)if(V[i]>0)for(let e of G.edges[i]){let w=V[i]*e.w[ch];if(e.terminal>=0){H[e.terminal][k]+=w;offset[e.terminal]=e.shift;}else if(e.next>=0&&G.reach[e.next]){let b=bins(e);if(b>0&&k+b<=K)F[k+b][e.next]+=w;}}
 }
 let W=M0.map(m=>m[G.start]),tail=W.map((w,s)=>Math.max(0,w-sum(H[s]))),massErr=W.map((w,s)=>Math.max(0,sum(H[s])-w));return {H,offset,W,tail,E,ops,zeroSolve,massErr,delta,K};
}
function evalHist(H,mode,x,c){let out=0;for(let s=0;s<2;s++)for(let k=0;k<=H.K;k++)if(H.H[s][k]>0)out+=H.H[s][k]*tex(mode,x+H.offset[s]+k*H.delta,s,c);return out;}
function mergeTerm(G,Es){
 let D=new Map();for(let c=0;c<3;c++)for(let side=0;side<2;side++)for(let p of Es[c].term[side]){let k=side+','+Math.round(p.x*1e9);if(!D.has(k))D.set(k,{side,x:p.x,w:[0,0,0]});D.get(k).w[c]+=p.w;}
 return [...D.values()].sort((a,b)=>Math.max(...b.w)-Math.max(...a.w));
}
function evalTop(E,mode,x,c,N){let out=0;for(let i=0;i<Math.min(N,E.length);i++){let p=E[i];out+=p.w[c]*tex(mode,x+p.x,p.side,c);}return out;}

function histMom(G,ch,delta,K){
 let n=G.edges.length,A=matrix(G,ch),Q0=Array.from({length:n},(_,i)=>Array.from({length:n},(_,j)=>i===j?1:0)),bins=e=>Math.max(0,Math.round(e.shift/delta));
 for(let i=0;i<n;i++)if(G.reach[i])for(let e of G.edges[i])if(e.next>=0&&G.reach[e.next]&&bins(e)===0)Q0[e.next][i]-=e.w[ch];
 let inv=[];for(let i=0;i<n;i++){let v=Array(n).fill(0);v[i]=1;inv.push(solve(Q0,v).x);}
 let M=[0,1].map(side=>solve(A,G.edges.map(es=>es.reduce((s,e)=>s+(e.terminal===side?e.w[ch]:0),0))).x[G.start]);
 let F=Array.from({length:K+1},()=>Array.from({length:3},()=>Array(n).fill(0))),H=[0,1].map(()=>Array.from({length:K+1},()=>[0,0,0])),offset=[0,0],ops=0;
 if(G.reach[G.start])F[0][0][G.start]=1;
 function solve0(q){let V=Array(n).fill(0);for(let i=0;i<n;i++)if(q[i])for(let j=0;j<n;j++){V[j]+=inv[i][j]*q[i];ops++;}return V;}
 for(let k=0;k<=K;k++){if(sum(F[k][0])===0)continue;
  let W=solve0(F[k][0]),b1=F[k][1].slice(),b2=F[k][2].slice();
  for(let i=0;i<n;i++)for(let e of G.edges[i])if(e.next>=0&&G.reach[e.next]&&bins(e)===0)b1[e.next]+=e.w[ch]*e.shift*W[i];
  let M1=solve0(b1);
  for(let i=0;i<n;i++)for(let e of G.edges[i])if(e.next>=0&&G.reach[e.next]&&bins(e)===0)b2[e.next]+=e.w[ch]*(2*e.shift*M1[i]+e.shift**2*W[i]);
  let M2=solve0(b2);
  for(let i=0;i<n;i++)if(W[i]>0)for(let e of G.edges[i]){let w=e.w[ch];if(e.terminal>=0){H[e.terminal][k][0]+=w*W[i];H[e.terminal][k][1]+=w*M1[i];H[e.terminal][k][2]+=w*M2[i];offset[e.terminal]=e.shift;}
   else if(e.next>=0&&G.reach[e.next]){let b=bins(e);if(b>0&&k+b<=K){let j=e.next;F[k+b][0][j]+=w*W[i];F[k+b][1][j]+=w*(M1[i]+e.shift*W[i]);F[k+b][2][j]+=w*(M2[i]+2*e.shift*M1[i]+e.shift**2*W[i]);}}}
 }
 let tail=M.map((m,s)=>Math.max(0,m-H[s].reduce((a,b)=>a+b[0],0)));return {H,offset,M,tail,ops};
}
function sharedBins(A,K){
 let B=[],err1=[0,0,0],err2=[0,0,0];
 for(let s=0;s<2;s++)for(let k=0;k<=K;k++){
  let groups=A.map(a=>a.H[s][k]),W=sum(groups.map(p=>p[0]));if(W<=0)continue;
  let m=sum(groups.map(p=>p[1]))/W;let w=groups.map(p=>p[0]);for(let c=0;c<3;c++){let [w,u,v]=groups[c];err1[c]+=Math.abs(u-w*m);err2[c]+=Math.max(0,v-2*m*u+w*m*m);}B.push({s,x:m+A.find(a=>a.H[s][k][0]>0).offset[s],w});
 }
 return {B,err1,err2,tail:A.map(a=>sum(a.tail)),ops:sum(A.map(a=>a.ops))};
}
function evalBins(B,mode,x,c){return B.reduce((s,p)=>s+p.w[c]*tex(mode,x+p.x,p.s,c),0)}
let out=[];
for(let kind of ['window','multilayer','thick','grazing','partialTIR']){
 let angles=kind==='partialTIR'?[.3,1.16,1.42]:[.15,.6,.88,.98,.999],res={kind,angles:[]};
 for(let p of angles){let G=stack(kind,p),E=Array.from({length:3},(_,c)=>explicit(G,c,20000,1e-8)),merged=mergeTerm(G,E),row={p,merged:merged.length,methods:[]};
  let cache={};for(let c=0;c<3;c++)for(let s=0;s<2;s++)for(let w of [0,...Object.values(modes).flatMap(m=>m.slice(1).map(q=>q[1]))])cache[c+','+s+','+w]=transfer(G,c,s,w).H;
  function exact(mode,x,c){let [b,...m]=modes[mode],v=0;for(let s=0;s<2;s++){v+=b*cache[c+','+s+',0'][0];for(let [a,w,p] of m){let H=cache[c+','+s+','+w],phase=w*x+p+s*.7+c*.33;v+=a*(Math.cos(phase)*H[0]-Math.sin(phase)*H[1]);}}return v;}
  for(let K of [15,31,63]){
   let pool=[.01,.025,.05,.10,.2,.4,.8,1.6].map(delta=>({delta,...sharedBins(Array.from({length:3},(_,c)=>histMom(G,c,delta,K)),K)}));
   for(let mode of Object.keys(modes)){
    let best=null;for(let A of pool){let B=A.err1.map((e,c)=>texDeriv(mode,1)*e+.5*texDeriv(mode,2)*A.err2[c]+.56*A.tail[c]),score=Math.max(...B);if(!best||score<best.score)best={...A,Bnd:B,score};}
    let st={K,mode,delta:best.delta,taps:best.B.length,bound:best.score,tail:Math.max(...best.tail),err1:Math.max(...best.err1),err2:Math.max(...best.err2),accepted:best.score<=.005,ops:best.ops,n:0,sq:0,max:0,topSq:0,topMax:0,viol:0};
    for(let c=0;c<3;c++)for(let j=0;j<48;j++){let x=-1+2*j/47,ref=exact(mode,x,c),v=evalBins(best.B,mode,x,c),top=evalTop(merged,mode,x,c,best.B.length),e=Math.abs(v-ref),te=Math.abs(top-ref);st.n++;st.sq+=e*e;st.topSq+=te*te;st.max=Math.max(st.max,e);st.topMax=Math.max(st.topMax,te);if(e>best.Bnd[c]+1e-8)st.viol++;}
    st.rms=Math.sqrt(st.sq/st.n);st.topRms=Math.sqrt(st.topSq/st.n);row.methods.push(st);
   }
  }res.angles.push(row);
 }out.push(res);
}console.log(JSON.stringify(out));
