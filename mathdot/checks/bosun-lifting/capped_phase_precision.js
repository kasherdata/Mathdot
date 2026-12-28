// AI-agent authored CPU numerical witness for the public Mathdot capped-phase shader.
// Reference: https://github.com/kasherdata/Mathdot/blob/9e8ed0bad6ef5ba01c78d9f5e9098bf3491dee9e/mathdot/research/native-phase-capped-fixture/fixture/footprint.gdshader
// The CPU model rounds inputs and each arithmetic operation with Math.fround,
// assumes rounded JS sin/cos (not specific GPU intrinsics/FMA), and compares to
// binary64 model and independent composite Gaussian quadrature. It intentionally
// does NOT emulate coordinate generation, time precision, compiler or rasterizer.
// Run: node capped_phase_precision.js. No dependencies. Seed 0x1415cafe.
function run(){
const R=Math.fround, pi=Math.PI;
function kernel(q){
 const A=(a,b)=>q(a+b),S=(a,b)=>q(a-b),M=(a,b)=>q(a*b),D=(a,b)=>q(a/b),C=x=>q(Math.cos(x)),T=x=>q(Math.sin(x));
 function sd(x){let z=M(x,x);if(Math.abs(x)<q(.1))return [A(1,M(z,A(q(-1/6),M(z,A(q(1/120),M(z,A(q(-1/5040),D(z,362880)))))))),M(x,A(q(-1/3),M(z,A(q(1/30),M(z,A(q(-1/840),D(z,45360))))))),A(q(-1/3),M(z,A(q(1/10),M(z,A(q(-1/168),D(z,6480))))))];let s=D(T(x),x),d=D(S(C(x),s),x);return [s,d,S(-s,D(M(2,d),x))]}
 function sinc(x){let z=M(x,x);return Math.abs(x)<q(.001)?A(1,M(z,A(q(-1/6),D(z,120)))):D(T(x),x)}
 function bound(h,n,c){let[a,b,d]=h,nn=n*n;if(!c)return D(A(D(A(Math.abs(a),Math.abs(d)),24),D(Math.abs(b),16)),nn);return D(A(D(A(M(a,a),M(d,d)),5),D(A(M(4,M(b,b)),M(2,M(a,d))),9)),128*nn*nn)}
 function choose(h){let best=null;for(const n of [1,2,4])for(const c of [false,true]){let cost=n*n*(c?2:1);if((!best||cost<best.cost)&&bound(h,n,c)<=M(q(.02),q(.9999)))best={n,c,cost}}return best||{n:4,c:false,cost:16,refused:true}}
 function est(theta,g,h,n,c){let total=0,[a,b,d]=h;
 for(let j=0;j<n;j++)for(let i=0;i<n;i++){let x=S(D(A(i,.5),n),.5),y=S(D(A(j,.5),n),.5);
 let th=A(A(theta,A(M(g[0],x),M(g[1],y))),M(.5,A(A(M(M(a,x),x),M(M(M(2,b),x),y)),M(M(d,y),y))));
 let gx=D(A(g[0],A(M(a,x),M(b,y))),2*n),gy=D(A(g[1],A(M(b,x),M(d,y))),2*n);
 if(c){let s=sd(gx),t=sd(gy),r=D(-A(A(M(M(a,s[2]),t[0]),M(M(M(2,b),s[1]),t[1])),M(M(d,s[0]),t[2])),8*n*n);total=A(total,S(M(M(C(th),s[0]),t[0]),M(T(th),r)))}
 else total=A(total,M(M(C(th),sinc(gx)),sinc(gy)));
 }return D(total,n*n)}
 return {sd,bound,choose,est};
}
const f=kernel(R),d=kernel(x=>x);
const key=p=>p.refused?"refused":p.n+(p.c?"c":"a");
let grid=0,changes=0,maxDelta=0,rms=0,accepted=0,maxAcceptedDelta=0,sel={};
const cfg=[[0,0,0,0],[.0001,1,.35,99.9],[.2,12,-3.14,12],[.8,180,3.14,99.99],[1,48,.35,90],[4,48,.35,0],[16,100,-1.2,12.3],[35,48,.35,0],[35,48,.35,99.99],[75,120,-2,12.3],[110,180,3.14,99.99],[110,180,-3.14,0]];
for(let [freq,curve,angle,time] of cfg)for(let j=0;j<45;j++)for(let i=0;i<80;i++){
 let x=(i+.5)/80,y=(j+.5)/45,theta=2*pi*(3*x+2*y+time),a=angle+2*x,g=[freq*Math.cos(a),freq*Math.sin(a)],h=[curve*y*(2*x-1),curve*y*Math.cos(2*pi*x),.8*curve*y];
 let p=d.choose(h),v=f.choose(h.map(R)),x0=d.est(theta,g,h,p.n,p.c),x1=f.est(R(theta),g.map(R),h.map(R),v.n,v.c),e=Math.abs(x1-x0);grid++;if(key(p)!==key(v))changes++;maxDelta=Math.max(maxDelta,e);rms+=e*e;sel[key(v)]=(sel[key(v)]||0)+1;
 if(!v.refused){accepted++;maxAcceptedDelta=Math.max(maxAcceptedDelta,e)}
}
// Independent numerical quadrature: four-point Gauss nodes and weights, repeated in each subcell
const nodes=[-.8611363115940526,-.3399810435848563,.3399810435848563,.8611363115940526],w=[.3478548451374538,.6521451548625461,.6521451548625461,.3478548451374538];
function oracle(theta,g,h,n){let sum=0;for(let i=0;i<n;i++)for(let j=0;j<n;j++)for(let k=0;k<4;k++)for(let l=0;l<4;l++){let x=(i+.5+.5*nodes[k])/n-.5,y=(j+.5+.5*nodes[l])/n-.5;sum+=w[k]*w[l]*Math.cos(theta+g[0]*x+g[1]*y+.5*(h[0]*x*x+2*h[1]*x*y+h[2]*y*y));}return sum/(4*n*n)}
// Dynamic curvature crosses ideal guard boundaries. Cases constructed so every pair spans one selection switch.
let seed=0x1415cafe;function rand(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}
let eligibleSwitches=0,eligibleJump=0,eligibleRefChange=0;let switches=0,largest=0,sumJump=0,maxRefChange=0,maxRefDisagreement=0,violations=0,maxError=0,maxCase=null,refusedSwitches=0;
for(let i=0;i<160;i++){
 let shape=[2*rand()-1,2*rand()-1,2*rand()-1],theta=(rand()*2-1)*pi,g=[(rand()*2-1)*40,(rand()*2-1)*40];
 let n=[1,2,4][i%3],c=!!(i%2),root=Math.pow(.02*.9999/d.bound(shape,n,c),c?.5:1);
 if(root>500)continue;
 let ha=shape.map(v=>v*root*(1-1e-6)),hb=shape.map(v=>v*root*(1+1e-6)),pa=d.choose(ha),pb=d.choose(hb);if(key(pa)===key(pb))continue;
 switches++; if(pa.refused||pb.refused)refusedSwitches++;let va=d.est(theta,g,ha,pa.n,pa.c),vb=d.est(theta,g,hb,pb.n,pb.c),r1=oracle(theta,g,ha,24),r2=oracle(theta,g,hb,24),r1b=oracle(theta,g,ha,32),r2b=oracle(theta,g,hb,32);
 let jump=Math.abs(vb-va);if(!pa.refused&&!pb.refused){eligibleSwitches++;eligibleJump=Math.max(eligibleJump,jump);eligibleRefChange=Math.max(eligibleRefChange,Math.abs(r2b-r1b))}sumJump+=jump;maxRefChange=Math.max(maxRefChange,Math.abs(r2b-r1b));maxRefDisagreement=Math.max(maxRefDisagreement,Math.abs(r1-r1b),Math.abs(r2-r2b));
 if(jump>largest){largest=jump;maxCase={theta,g,ha,hb,pa,pb,va,vb,r1b,r2b}}
 for(let [p,v,r] of [[pa,va,r1b],[pb,vb,r2b]])if(!p.refused){let e=Math.abs(v-r);maxError=Math.max(maxError,e);if(e>.02)violations++}
}
let maxDer=[0,0,0];for(let i=0;i<=20000;i++){let x=R(.09+.02*i/20000),a=f.sd(x),b=d.sd(x);for(let j=0;j<3;j++)maxDer[j]=Math.max(maxDer[j],Math.abs(a[j]-b[j]))}
return {eligibleSwitches,eligibleJump,eligibleRefChange,grid,changes,maxDelta,rms:Math.sqrt(rms/grid),accepted,maxAcceptedDelta,sel,maxDer,switches,refusedSwitches,largest,averageJump:sumJump/switches,maxRefChange,maxRefDisagreement,violations,maxError,maxCase};
}
const first=run(), second=run();
if(JSON.stringify(first)!==JSON.stringify(second))throw Error("nonrepeatable result");
console.log(JSON.stringify(first,null,2));
