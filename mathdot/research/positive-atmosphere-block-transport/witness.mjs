const R=6360,T=6460,PI=Math.PI;
const X=[.1834346424956498,.525532409916329,.7966664774136267,.9602898564975363],W=[.362683783378362,.3137066458778873,.2223810344533745,.1012285362903763];
const scenes=[
 {name:'clear-dark-ground',betaR:.0135,betaM:.0044,omegaR:.99,omegaM:.9,A:.1},
 {name:'clear-snow-ground',betaR:.0135,betaM:.0044,omegaR:.99,omegaM:.9,A:.85},
 {name:'hazy-snow-ground',betaR:.025,betaM:.08,omegaR:.995,omegaM:.98,A:.9},
 {name:'thick-conservative',betaR:.1,betaM:.8,omegaR:1,omegaM:1,A:1}
];
function bh(s,r){let h=Math.max(0,r-R),a=s.betaR*Math.exp(-h/8.4),b=s.betaM*Math.exp(-h/1.25),e=a+b;return[e,e===0?0:(a*s.omegaR+b*s.omegaM)/e];}
function geometry(r,mu){let q=r*mu,g=(r-R)*(r+R),td=(T-r)*(T+r),root=Math.sqrt(Math.max(0,q*q+td));let top=q>=0?(td===0?0:td/(root+q)):root-q;
 let ground=q<0&&q*q>=g;let d=ground?g/(-q+Math.sqrt(Math.max(0,q*q-g))):top; if(ground&&g===0)d=0;return{r,q,d,ground};}
function radial(a,t){let dh=(a.r-R)*(a.r+R)+2*a.q*t+t*t,rr=Math.sqrt(Math.max(0,R*R+dh));return R+dh/(rr+R);}
function gauss(l,h,fun){let m=(l+h)/2,d=(h-l)/2;for(let j=0;j<4;j++){fun(m-d*X[j],d*W[j]);fun(m+d*X[j],d*W[j]);}}
function sunT(s,r,mu){let a=geometry(r,mu);if(a.ground)return 0;let sum=0;const n=16;for(let k=0;k<n;k++)gauss(a.d*k/n,a.d*(k+1)/n,(t,w)=>sum+=bh(s,radial(a,t))[0]*w);return Math.exp(-sum);}
function integratePath(s,r,mu,N){let a=geometry(r,mu),seg=[],tr=1,turn=Math.max(0,Math.min(a.d,-a.q));function half(lo,hi,reverse){if(hi<=lo)return;for(let i=0;i<N;i++){let a0=reverse?1-(1-i/N)**2:(i/N)**2,a1=reverse?1-(1-(i+1)/N)**2:((i+1)/N)**2,l=lo+(hi-lo)*a0,h=lo+(hi-lo)*a1,m=(l+h)/2,dt=(h-l)/2,e=dt*(bh(s,radial(a,m-dt/Math.sqrt(3)))[0]+bh(s,radial(a,m+dt/Math.sqrt(3)))[0]),w=tr*(-Math.expm1(-e));if(w>0)seg.push({t:m,r:radial(a,m),w});tr*=Math.exp(-e);}}
 half(0,turn,true);half(turn,a.d,false);return{seg,tr,ground:a.ground,d:a.d,r:radial(a,a.d)};}
function polar(r,ground){let q=[];if(ground)gauss(0,1,(mu,w)=>q.push([mu,2*mu*w]));else{let tangent=-Math.sqrt(Math.max(0,(r-R)*(r+R)))/r;for(let [lo,hi] of [[-1,tangent],[tangent,0],[0,1]])if(hi>lo)gauss(lo,hi,(mu,w)=>q.push([mu,w/2]));}return q;}
function Grid(nr,ns){this.nr=nr;this.ns=ns;this.n=(nr+1)*ns;this.s=Array.from({length:ns},(_,i)=>Math.sinh(Math.asinh(20)*(2*i/(ns-1)-1))/20);this.r=Array.from({length:nr},(_,i)=>R+100*(i/(nr-1))**2);}
function coords(g,r,mu){let x=Math.max(0,Math.min(g.nr-1,Math.sqrt(Math.max(0,r-R)/100)*(g.nr-1))),y=Math.max(0,Math.min(g.ns-1,(Math.asinh(20*Math.max(-1,Math.min(1,mu)))/Math.asinh(20)+1)/2*(g.ns-1)));let i=Math.min(g.nr-2,Math.floor(x)),j=Math.min(g.ns-2,Math.floor(y));return[i,j,x-i,y-j];}
function scatterAdd(row,g,r,m,w,ground=false){let[i,j,x,y]=coords(g,r,m);if(ground){row[g.nr*g.ns+j]+=w*(1-y);row[g.nr*g.ns+j+1]+=w*y;return;}
let p=i*g.ns+j,q=p+g.ns;row[p]+=w*(1-x)*(1-y);row[p+1]+=w*(1-x)*y;row[q]+=w*x*(1-y);row[q+1]+=w*x*y;}
function operator(s,g,N,phis){let n=g.n,K=new Float64Array(n*n),q=new Float64Array(n),f=new Float64Array(n),paths=0,segments=0;
 for(let i=0;i<=g.nr;i++){let ground=i===g.nr,r=ground?R:g.r[i],local=ground?s.A:bh(s,r)[1],angles=polar(r,ground).map(([mu,w])=>({mu,w,path:integratePath(s,r,mu,N),v:Math.sqrt(Math.max(0,1-mu*mu))}));for(let j=0;j<g.ns;j++){let ms=g.s[j],id=i*g.ns+j,row=K.subarray(id*n,(id+1)*n),msh=Math.sqrt(Math.max(0,1-ms*ms));q[id]=ground?s.A* Math.max(0,ms)*sunT(s,r,ms)/PI:local*sunT(s,r,ms)/(4*PI);
 for(let a of angles){for(let k=0;k<phis;k++){let c=a.mu*ms+a.v*msh*Math.cos(2*PI*(k+.5)/phis),weight=local*a.w/phis;paths++;for(let p of a.path.seg){let ms2=(r*ms+p.t*c)/p.r;scatterAdd(row,g,p.r,ms2,weight*p.w);segments++;}if(a.path.ground)scatterAdd(row,g,R,(r*ms+a.path.d*c)/a.path.r,weight*a.path.tr,true);}}
 for(let k=0;k<n;k++)f[id]+=row[k];}}
 return {K,q,f,n,paths,segments};}
function mul(o,x){let y=new Float64Array(o.n);for(let i=0;i<o.n;i++){let k=i*o.n,s=0;for(let j=0;j<o.n;j++)s+=o.K[k+j]*x[j];y[i]=s;}return y;}
const add=(x,y)=>x.map((v,i)=>v+y[i]),sub=(x,y)=>x.map((v,i)=>v-y[i]),maxAbs=x=>x.reduce((m,v)=>Math.max(m,Math.abs(v)),0);
function solve(o){let x=o.q.slice(),n=0,diff=1;for(;n<10000;n++){let y=add(o.q,mul(o,x));diff=maxAbs(sub(y,x));x=y;if(diff<1e-14)break;}return{x,n,diff};}
function weight(o,N){let one=new Float64Array(o.n).fill(1),w=one.slice();for(let i=0;i<N;i++)w=add(one,mul(o,w));return {w,delta:sub(w,mul(o,w))};}
function cert(o,x,wd){let r=sub(add(o.q,mul(o,x)),x),lo=Infinity,hi=-Infinity,dmin=Infinity;for(let i=0;i<o.n;i++){if(!(wd.delta[i]>0))return {valid:false};let v=r[i]/wd.delta[i];lo=Math.min(lo,v);hi=Math.max(hi,v);dmin=Math.min(dmin,wd.delta[i]);}let a=x.map((v,i)=>Math.max(0,v+lo*wd.w[i])),b=x.map((v,i)=>v+hi*wd.w[i]);return{valid:true,a,b,lo,hi,dmin,maxRadius:maxAbs(sub(b,a))/2,maxResidual:maxAbs(r)};}
function viewOperator(s,g,q,N){let[r,ms,mu,phi]=q,p=integratePath(s,r,mu,N),out=new Float64Array(g.n),c=mu*ms+Math.sqrt(Math.max(0,1-mu*mu))*Math.sqrt(Math.max(0,1-ms*ms))*Math.cos(phi);
for(let v of p.seg)scatterAdd(out,g,v.r,(r*ms+v.t*c)/v.r,v.w);
if(p.ground)scatterAdd(out,g,R,(r*ms+p.d*c)/p.r,p.tr,true);return out;}
function dot(a,b){let v=0;for(let i=0;i<a.length;i++)v+=a[i]*b[i];return v;}
function stats(){return{n:0,mae:0,worst:0,rel:0,relworst:0,under:0,over:0};}
function observe(st,v,t){let e=Math.abs(v-t),r=e/Math.max(1e-5,t);st.n++;st.mae+=e;st.worst=Math.max(st.worst,e);st.rel+=r;st.relworst=Math.max(st.relworst,r);st.under+=v<t;st.over+=v>t;}
function done(s){return{...s,mae:s.mae/s.n,rel:s.rel/s.n};}
function cases(){let a=[];for(let h of [0,2,20,70])for(let sun of [-.18,-.09,-.03,0,.03,.15,.6,1])for(let mu of [-.4,-.01,.005,.05,.3,.9])for(let phi of [0,PI])a.push([R+h,sun,mu,phi]);return a;}

function checked(o){return o.K.every(v=>Number.isFinite(v)&&v>=0)&&o.q.every(v=>Number.isFinite(v)&&v>=0);}
function makeBlocks(o,g,bins){
 let groups=[];for(let j=0;j<g.ns;j+=bins){let ids=[];for(let k=j;k<Math.min(g.ns,j+bins);k++)for(let i=0;i<=g.nr;i++)ids.push(i*g.ns+k);let n=ids.length,lu=new Float64Array(n*n);for(let a=0;a<n;a++)for(let b=0;b<n;b++)lu[a*n+b]=(a===b?1:0)-o.K[ids[a]*o.n+ids[b]];
 for(let k=0;k<n;k++){if(!(lu[k*n+k]>0))throw Error('nonpositive block pivot');for(let i=k+1;i<n;i++){lu[i*n+k]/=lu[k*n+k];for(let j=k+1;j<n;j++)lu[i*n+j]-=lu[i*n+k]*lu[k*n+j];}}
 groups.push({ids,lu,n});}return groups;}
function correction(o,r,mode,groups){if(mode===0)return r;if(mode===1)return r.map((v,i)=>v/(1-o.K[i*o.n+i]));let d=new Float64Array(o.n);for(let g of groups){let {ids,lu,n}=g,b=Float64Array.from(ids,i=>r[i]);for(let i=0;i<n;i++)for(let j=0;j<i;j++)b[i]-=lu[i*n+j]*b[j];for(let i=n-1;i>=0;i--){for(let j=i+1;j<n;j++)b[i]-=lu[i*n+j]*b[j];b[i]/=lu[i*n+i];}for(let i=0;i<n;i++)d[ids[i]]=b[i];}return d;}
function certWithResidual(o,x,wd,r){let lo=Infinity,hi=-Infinity;for(let i=0;i<o.n;i++){if(!(wd.delta[i]>0))return {valid:false};let v=r[i]/wd.delta[i];lo=Math.min(lo,v);hi=Math.max(hi,v);}let a=x.map((v,i)=>Math.max(0,v+lo*wd.w[i])),b=x.map((v,i)=>v+hi*wd.w[i]);return {valid:true,a,b,maxRadius:maxAbs(sub(b,a))/2};}
function accel(o,g,wd,ref){
 if(!checked(o))throw Error('ineligible negative operator');let result=[];for(let mode of [0,1,2,3,4]){let bins=[0,0,1,2,4][mode],groups=bins?makeBlocks(o,g,bins):[],blockWork=mode===0?0:mode===1?o.n:groups.reduce((s,g)=>s+g.n*g.n,0),setup=groups.reduce((s,g)=>s+g.n**3/3,0);for(let eps of [1e-3,1e-4,1e-5]){
 let x=o.q.slice(),midpointError=null,iter=0,viol=0,monotonicBad=0,refBad=0,acc=false,radius=Infinity,cap=128,at16=null,at32=null;
 for(;iter<=cap;iter++){let r=sub(add(o.q,mul(o,x)),x),z=certWithResidual(o,x,wd,r);if(!z.valid)break;radius=z.maxRadius;if(iter===16)at16=radius;if(iter===32)at32=radius;
 for(let i=0;i<o.n;i++)viol+=ref[i]<z.a[i]-1e-11||ref[i]>z.b[i]+1e-11;
 if(radius<=eps){acc=true;midpointError=maxAbs(z.a.map((v,i)=>(v+z.b[i])/2-ref[i]));break;}if(iter===cap)break;let d=correction(o,r,mode,groups);for(let i=0;i<o.n;i++){monotonicBad+=d[i]<-1e-11;refBad+=x[i]+d[i]>ref[i]+1e-11;}x=add(x,d);}
 result.push({mode,bins,eps,iter,acc,radius,midpointError,viol,monotonicBad,refBad,at16,at32,blockWork,setup,proxyWork:(iter+1)*o.n*o.n+iter*blockWork,plainEquivalent:(iter+1)+iter*blockWork/(o.n*o.n)});}
 }return result;}
function controls(){
 for(let [name,K,q] of [['closed',[1],[1]],['negative',[-.1],[1]],['weighted-only',[0,1.1,.2,0],[1,1]],['supercritical',[1.02],[1]]]){let o={K:Float64Array.from(K),q:Float64Array.from(q),n:q.length};console.log(JSON.stringify({control:name,positive:checked(o),row:checked(o)?weight(o,0).delta:null,weighted:checked(o)?weight(o,8).delta:null,certAccept:checked(o)&&weight(o,8).delta.every(x=>x>0)}));}
}
function run(s,grid,N,phis,doFine=false){let o=operator(s,grid,N,phis),bas=solve(o),ref=bas.x,fmax=Math.max(...o.f),fmin=Math.min(...o.f),kq=mul(o,o.q),q2=add(o.q,kq),q3=add(o.q,mul(o,q2)),loc=o.q.map((v,i)=>v+kq[i]/Math.max(1e-12,1-o.f[i])),loc2=o.q.map((v,i)=>v/Math.max(1e-12,1-o.f[i])),wd0=weight(o,0),wd=weight(o,8),wd32=weight(o,32);
 let xs=[o.q,q2,q3,loc,loc2],l=loc,plain=o.q;for(let i=0;i<4;i++){l=add(o.q,mul(o,l));plain=add(o.q,mul(o,plain));}xs.push(l,plain);
 let certs=xs.map(x=>[cert(o,x,wd0),cert(o,x,wd),cert(o,x,wd32)]),bad=0;for(let z of certs)for(let c of z)if(c.valid)for(let i=0;i<o.n;i++)bad+=ref[i]<c.a[i]-1e-11||ref[i]>c.b[i]+1e-11;
 let target=[1e-3,1e-4,1e-5],conv={};for(let eps of target){for(let [name,start,cost] of [['plain',o.q,0],['local',loc,1]]){let x=start,n=0,z=cert(o,x,wd),valid=z.valid,cap=128;for(;n<cap&&valid&&z.maxRadius>eps;n++){x=add(o.q,mul(o,x));z=cert(o,x,wd);valid=z.valid;}conv[eps+' '+name]={iterations:n,cost:cost+n+1,accepted:valid&&z.maxRadius<=eps,radius:z.maxRadius};}}
 let qs=cases(),view=qs.map(q=>viewOperator(s,grid,q,N*2)),vals=view.map(v=>dot(v,ref)),st=xs.map(()=>stats()),twil=xs.map(()=>stats()),horiz=xs.map(()=>stats()),viewBad=0,viewBounds=[];
 for(let j=0;j<xs.length;j++){let c=certs[j][1],width=0;if(c.valid)for(let k=0;k<view.length;k++){let v=view[k],t=vals[k],a=dot(v,c.a),b=dot(v,c.b);viewBad+=t<a-1e-12||t>b+1e-12;width=Math.max(width,(b-a)/2);}viewBounds.push(c.valid?width:null);}
 for(let k=0;k<view.length;k++)for(let j=0;j<xs.length;j++){let t=vals[k],v=dot(view[k],xs[j]);observe(st[j],v,t);if(qs[k][1]<.05)observe(twil[j],v,t);if(Math.abs(qs[k][2])<=.05)observe(horiz[j],v,t);}
 let acceleration=accel(o,grid,wd,ref);let refCertificate=cert(o,ref,wd);let report={acceleration,referenceRadius:refCertificate.maxRadius,name:s.name,n:o.n,nr:grid.nr,ns:grid.ns,paths:o.paths,segments:o.segments,fmin,fmax,solveIterations:bas.n,solveDiff:bas.diff,refMax:Math.max(...ref),certBad:bad,viewBad,certRadii:certs.map(z=>z.map(c=>c.valid?c.maxRadius:null)),viewBounds,conv,view:st.map(done),twilight:twil.map(done),horizon:horiz.map(done),darkSky:vals.filter((v,i)=>qs[i][1]<0&&qs[i][2]>=0).reduce((a,v)=>a+v,0),directDarkSky:view.filter((v,i)=>qs[i][1]<0&&qs[i][2]>=0).reduce((a,v)=>a+dot(v,o.q),0)};
 if(doFine){let g2=new Grid(15,37),o2=operator(s,g2,N+6,phis+4),b2=solve(o2),st=stats();for(let i=0;i<qs.length;i++)observe(st,vals[i],dot(viewOperator(s,g2,qs[i],(N+6)*2),b2.x));report.gridRefinement=done(st);report.fineN=g2.n;report.fineAccel=accel(o2,g2,weight(o2,8),b2.x);report.fineReferenceRadius=cert(o2,b2.x,weight(o2,8)).maxRadius;}
 return report;}
for(let s of scenes)console.log(JSON.stringify(run(s,new Grid(10,25),16,8,s.name==='clear-snow-ground'||s.name==='thick-conservative')));
controls();
