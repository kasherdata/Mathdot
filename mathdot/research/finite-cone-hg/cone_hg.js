// node cone_hg.js : compare normalized 4*pi*HG angular average over a uniform solid-angle cap.
const phase=(x,g)=>(1-g*g)/Math.pow(1+g*g-2*g*x,1.5);
function leg(x,n){let p=[1,x];for(let j=1;j<n;j++)p.push(((2*j+1)*x*p[j]-j*p[j-1])/(j+1));return p}
function specialist(x,c,g,eps=.001,maxL=24){
 const r=Math.abs(g); if(!Number.isFinite(x+c+g)||Math.abs(x)>1||c<0||c>1||r>=1)return null;
 if(r===0||c===1)return {v:phase(x,g),L:0,b:0,kind:'point'};
 // Exact extreme-axis cap mean, rationalized difference of inverse roots.
 if(Math.abs(x)===1){let h=g*x,a=Math.sqrt((1-h)*(1-h)),b=Math.sqrt((1-h)*(1-h)+2*h*(1-c));return {v:((1-g*g)*2)/(a*b*(a+b)),L:0,b:0,kind:'axis'};}
 // No small-cap Legendre cancellation; refuse outside explicit domain.
 if(1-c<1e-6)return null;
 const min=(1-r)/((1+r)*(1+r));
 let L=0,b=Infinity;
 // Gate does not require pow per iteration: update power by multiplication.
 let pow=r;
 for(;L<=maxL;L++,pow*=r){b=pow*((2*L+3)-(2*L+1)*r)/((1-r)*(1-r));if(b<=eps*min)break}
 if(L>maxL)return null;
 const X=leg(x,L+1),C=leg(c,L+1);let v=1,z=g;
 for(let l=1;l<=L;l++,z*=g)v+=z*X[l]*(C[l-1]-C[l+1])/(1-c);
 return {v,L,b,kind:'series'};
}
// Independent Gauss-Legendre elevation quadrature + uniform trapezoidal azimuth.
function gauss(n){let out=[];for(let i=0;i<n;i++){let t=Math.cos(Math.PI*(i+.75)/(n+.5));for(let k=0;k<15;k++){let p=leg(t,n),d=n*(t*p[n]-p[n-1])/(t*t-1),q=t-p[n]/d;if(Math.abs(q-t)<1e-15){t=q;break}t=q}let p=leg(t,n),d=n*(t*p[n]-p[n-1])/(t*t-1);out.push([t,1/((1-t*t)*d*d)])}return out}
function quad(x,c,g,n,m){let v=0;for(let [t,w] of gauss(n)){let u=c+(1-c)*(t+1)/2,h=Math.sqrt(Math.max(0,(1-u*u)*(1-x*x)));for(let j=0;j<m;j++)v+=w/m*phase(x*u+h*Math.cos(2*Math.PI*(j+.5)/m),g)}return v}
let seed=872341;function rand(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}
let stats={cases:0,accepted:0,rejected:0,axis:0,series:0,point:0,meanTerms:0,maxRelative:0,maxBoundViolation:0,pointMaxRelative:0,pointMeanRelative:0,seriesRelativeSum:0,maxQuadratureDelta:0,lowQuadMaxRelative:0,positive:0,negative:0,failures:0};
function trial(x,c,g){let s=specialist(x,c,g),ref=quad(x,c,g,48,128),check=quad(x,c,g,80,256),low=quad(x,c,g,12,24);stats.cases++;
 stats.maxQuadratureDelta=Math.max(stats.maxQuadratureDelta,Math.abs(ref-check)/Math.abs(check));ref=check;stats.lowQuadMaxRelative=Math.max(stats.lowQuadMaxRelative,Math.abs(low-ref)/ref);
 if(!s){stats.rejected++;return}
 stats.accepted++;stats[s.kind]++;stats[g<0?'negative':'positive']++;
 stats.meanTerms+=s.L;
 const err=Math.abs(s.v-ref),rel=err/ref,point=Math.abs(phase(x,g)-ref)/ref;
 stats.maxRelative=Math.max(stats.maxRelative,rel);stats.maxBoundViolation=Math.max(stats.maxBoundViolation,err-s.b);stats.pointMaxRelative=Math.max(stats.pointMaxRelative,point);stats.pointMeanRelative+=point;stats.seriesRelativeSum+=rel;if(rel>.001000001||err>s.b+1e-9)stats.failures++;
}
for(let i=0;i<320;i++){const x=2*rand()-1,c=Math.cos(.02+.98*rand()),g=(rand()<.5?-1:1)*(.03+.84*rand());trial(x,c,g)}
for(let g of [-.9,-.6,-.25,0,.25,.6,.9])for(let x of [-1,-.99,0,.99,1])for(let c of [.4,.85,.999999])trial(x,c,g);
stats.meanTerms/=stats.accepted;stats.pointMeanRelative/=stats.accepted;stats.seriesRelativeSum/=stats.accepted;
let counterexamples=[{x:1,c:.85,g:.9},{x:.99,c:.85,g:.9},{x:.1,c:.5,g:.55}].map(q=>({...q,specialist:specialist(q.x,q.c,q.g),point:phase(q.x,q.g),reference:quad(q.x,q.c,q.g,100,512)}));
console.log(JSON.stringify({stats,counterexamples},null,2));