const PI=Math.PI;
function rng(s){return ()=>((s=Math.imul(s,1664525)+1013904223|0)>>>0)/4294967296}
function sinc(x){return Math.abs(x)<.001?1+x*x*(-1/6+x*x/120):Math.sin(x)/x}
function sd(x){let z=x*x;if(Math.abs(x)<.1)return [1+z*(-1/6+z*(1/120+z*(-1/5040+z/362880))),x*(-1/3+z*(1/30+z*(-1/840+z/45360))),-1/3+z*(1/10+z*(-1/168+z/6480))];let s=Math.sin(x),c=Math.cos(x),S=s/x,D=(c-S)/x;return [S,D,-S-2*D/x]}
function phase(p,u,v){return p[0]+p[1]*u+p[2]*v+(p[3]*u*u+2*p[4]*u*v+p[5]*v*v)/2}
function avg(p,n,method){let s=0,a=p[3],b=p[4],d=p[5];for(let i=0;i<n;i++)for(let j=0;j<n;j++){let u=(i+.5)/n-.5,v=(j+.5)/n-.5,th=phase(p,u,v),x=(p[1]+a*u+b*v)/(2*n),y=(p[2]+b*u+d*v)/(2*n);if(method===0)s+=Math.cos(th)*sinc(x)*sinc(y);else{let [S,D,Q]=sd(x),[T,E,R]=sd(y),res=-(a*Q*T+2*b*D*E+d*S*R)/(8*n*n);s+=Math.cos(th)*S*T-Math.sin(th)*res;}}return s/(n*n)}
function bound(p,n,method){let [,,,a,b,d]=p;return method===0?((Math.abs(a)+Math.abs(d))/24+Math.abs(b)/16)/(n*n):((a*a+d*d)/5+(4*b*b+2*a*d)/9)/(128*n**4)}
const X=[-.9602898564975363,-.7966664774136267,-.525532409916329,-.1834346424956498,.1834346424956498,.525532409916329,.7966664774136267,.9602898564975363];
const W=[.1012285362903763,.2223810344533745,.3137066458778873,.362683783378362,.362683783378362,.3137066458778873,.2223810344533745,.1012285362903763];
function ref(p,n){let s=0;for(let i=0;i<n;i++)for(let j=0;j<n;j++)for(let k=0;k<8;k++)for(let l=0;l<8;l++){let u=(i+(X[k]+1)/2)/n-.5,v=(j+(X[l]+1)/2)/n-.5;s+=W[k]*W[l]*Math.cos(phase(p,u,v))}return s/(4*n*n)}
function make(r,c,f){let x=(2*r()-1)*f,y=(2*r()-1)*f;return [2*PI*r(),x,y,c*(2*r()-1),c*(2*r()-1),c*(2*r()-1)]}
// Dyadic nested corrected route. Smooth transition occurs entirely below
// the outgoing mathematical bound. Fallback is always explicit.
const TOL=.02, BAND=.15;
const routes=[[1,1],[2,1],[4,1],[4,0]];
function smooth(x){x=Math.max(0,Math.min(1,x));return x*x*(3-2*x)}
function route(p,soft){let plans=[];if(!soft){
 for(let n of [1,2,4])for(let k of [0,1])if(bound(p,n,k)<=TOL*.9999)plans.push({n,k,w:1});
 plans.sort((a,b)=>a.n*a.n*(1+a.k)-b.n*b.n*(1+b.k));
 return plans.length?[plans[0]]:[{n:4,k:0,w:1}];
}
 let B=bound(p,1,1),lim=TOL*.9999;
 for(let i=0;i<3;i++){let n=routes[i][0],threshold=lim*n**4;
 if(B<threshold){let t=smooth((B/threshold-(1-BAND))/BAND);
 return [{n,k:1,w:1-t},{n:routes[i+1][0],k:routes[i+1][1],w:t}].filter(x=>x.w>0);
 }}
 return [{n:4,k:0,w:1}];
}
function sample(p,method){let a=method===0?[{n:4,k:0,w:1}]:route(p,method===2),v=0,work=0,centers=0,cert=true,limit=0;
 for(let q of a){v+=q.w*avg(p,q.n,q.k);centers+=q.n*q.n;work+=q.n*q.n*(1+q.k);let B=bound(p,q.n,q.k);cert&&=B<=TOL*.9999;limit+=q.w*B;}
 return {v,work,centers,cert,limit,route:a.map(z=>z.n+":"+z.k).join("+")};
}
function stat(){return {n:0,sq:0,max:0,cert:0,certMax:0,viol:0,boundViol:0,overshoot:0,certOvershoot:0,work:0,maxWork:0,maxCenters:0,tsq:0,tn:0,peakTemporal:0,maxJump:0,maxCertifiedJump:0,switches:0,acceptedSwitches:0};}
function add(s,x,y){s.n++;let e=Math.abs(x.v-y);s.sq+=e*e;s.max=Math.max(s.max,e);s.cert+=x.cert;if(x.cert){s.certMax=Math.max(s.certMax,e);if(e>TOL+1e-8)s.viol++;if(Math.abs(x.v)>1+1e-10)s.certOvershoot++;}
 if(e>x.limit+1e-8)s.boundViol++;if(Math.abs(x.v)>1+1e-10)s.overshoot++;s.work+=x.work;s.maxWork=Math.max(s.maxWork,x.work);s.maxCenters=Math.max(s.maxCenters,x.centers);}
function motion(s,x,p,y,prev){let j=Math.abs(x.v-p.v),d=(x.v-p.v)-(y-prev);s.tn++;s.tsq+=d*d;s.peakTemporal=Math.max(s.peakTemporal,Math.abs(d));s.maxJump=Math.max(s.maxJump,j);if(x.route!==p.route){s.switches++;if(x.cert&&p.cert){s.acceptedSwitches++;s.maxCertifiedJump=Math.max(s.maxCertifiedJump,j);}}}
function done(s){return {...s,rms:Math.sqrt(s.sq/s.n),temporal:Math.sqrt(s.tsq/s.tn),meanWork:s.work/s.n};}
function run(seed){let r=rng(seed),near=[stat(),stat(),stat()],paths=[stat(),stat(),stat()],maxRef=0,maxTrueJump=0;for(let i=0;i<180;i++){let shape=[2*r()-1,2*r()-1,2*r()-1],p=[2*PI*r(),(2*r()-1)*40,(2*r()-1)*40,...shape],n=[1,2,4][i%3],k=Math.floor(i/3)%2,root=(TOL*.9999/bound(p,n,k))**(k?.5:1);if(root>500)continue;let p1=p.slice(),p2=p.slice();for(let j=3;j<6;j++){p1[j]*=root*(1-1e-6);p2[j]*=root*(1+1e-6);}let y1=ref(p1,24),y2=ref(p2,24);maxTrueJump=Math.max(maxTrueJump,Math.abs(y1-y2));maxRef=Math.max(maxRef,Math.abs(y1-ref(p1,16)),Math.abs(y2-ref(p2,16)));
 for(let m=0;m<3;m++){let a=sample(p1,m),b=sample(p2,m);add(near[m],a,y1);add(near[m],b,y2);motion(near[m],b,a,y2,y1);}
}
for(let i=0;i<72;i++){let p=make(r,1,i%2?3:110),end=[4,16,48,180][i%4],previous=null,prev=0;
 for(let t=0;t<48;t++){let u=t/47,q=p.slice(),c=.1+end*u;q[0]+=.055*t;q[1]+=3*u;q[2]-=1.5*u;for(let j=3;j<6;j++)q[j]*=c;let y=ref(q,16);if(t===0||t===47)maxRef=Math.max(maxRef,Math.abs(y-ref(q,24)));let v=[0,1,2].map(m=>sample(q,m));for(let m=0;m<3;m++){add(paths[m],v[m],y);if(previous)motion(paths[m],v[m],previous[m],y,prev);}previous=v;prev=y;}
}
return {seed,maxRef,maxTrueJump,near:near.map(done),paths:paths.map(done)};}
function timings(){let r=rng(773331),queries=Array.from({length:12000},(_,i)=>make(r,[0,.8,4,16,48,180][i%6],110));return [0,1,2].map(m=>{let ms=[],sum=0;for(let j=0;j<9;j++){let t=performance.now(),z=0;for(let p of queries)z+=sample(p,m).v;if(j>=2)ms.push(performance.now()-t);sum=z}ms.sort((a,b)=>a-b);return {method:m,medianMs:ms[3],sum}})}
const out={timings:timings(),methods:["fixed16-affine","hard-min-cost","continuous-corrected-dyadic"],band:BAND,train:run(884019),heldout:run(1204973)};console.log(JSON.stringify(out,null,2));
if([out.train,out.heldout].some(x=>[...x.near,...x.paths].some(s=>s.viol||s.boundViol)))process.exitCode=1;
