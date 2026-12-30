
const sum=a=>a.reduce((s,x)=>s+x,0),max=a=>Math.max(...a),add=(a,b)=>a.map((x,i)=>x+b[i]),sub=(a,b)=>a.map((x,i)=>x-b[i]),mul=(a,k)=>a.map(x=>x*k),Z=()=>[0,0,0],rng=s=>()=>((s=Math.imul(s,1664525)+1013904223|0)>>>0)/4294967296,unit=a=>mul(a,1/Math.sqrt(sum(a.map(x=>x*x))));
function erfc(x){if(x<0)return 2-erfc(-x);let t=1/(1+.5*x);return t*Math.exp(-x*x-1.26551223+t*(1.00002368+t*(.37409196+t*(.09678418+t*(-.18628806+t*(.27886807+t*(-1.13520398+t*(1.48851587+t*(-.82215223+t*.17087277)))))))));}
const tail=z=>.5*erfc(z/Math.SQRT2);
function mass(a,b){if(b<=a)return 0;if(a>=0)return Math.max(0,tail(a)-tail(b));if(b<=0)return Math.max(0,tail(-b)-tail(-a));return Math.max(0,1-tail(-a)-tail(b))}
function m(p,a,b){return p.amp*mass((a-p.mu)/p.sd,(b-p.mu)/p.sd)}

function gauss(p,x,y){return p.t*Math.exp(-.5*((x-p.x)**2/p.sx**2+(y-p.y)**2/p.sy**2));}
function integ(p,x0=0,x1=1,y0=0,y1=1){return p.t*2*Math.PI*p.sx*p.sy*mass((x0-p.x)/p.sx,(x1-p.x)/p.sx)*mass((y0-p.y)/p.sy,(y1-p.y)/p.sy);}
function prod(a,b){let sx=1/Math.sqrt(1/a.sx**2+1/b.sx**2),sy=1/Math.sqrt(1/a.sy**2+1/b.sy**2),x=(a.x/a.sx**2+b.x/b.sx**2)*sx*sx,y=(a.y/a.sy**2+b.y/b.sy**2)*sy*sy,t=a.t*b.t*Math.exp(-.5*((a.x-b.x)**2/(a.sx**2+b.sx**2)+(a.y-b.y)**2/(a.sy**2+b.sy**2)));return {x,y,sx,sy,t};}
function single(p,K){let v=0,fac=1,term=0;for(let k=1;k<=K+1;k++){fac*=k;let q=integ({...p,t:p.t**k/fac,sx:p.sx/Math.sqrt(k),sy:p.sy/Math.sqrt(k)});if(k<=K)v+=(k%2?1:-1)*q;else term=q;}return {v,bound:term};}
function pair(P){let A=sum(P.map(p=>integ(p))),B=0;for(let a of P)for(let b of P)B+=integ(prod(a,b));let C=A-B/2,tau=sum(P.map(p=>p.t));return {v:C,lo:Math.max(0,C),hi:Math.min(A,C+tau*B/6),bound:tau*B/6};}
function sample(P,N){let v=0;for(let y=0;y<N;y++)for(let x=0;x<N;x++){let t=sum(P.map(p=>gauss(p,(x+.5)/N,(y+.5)/N)));v+=-Math.expm1(-t);}return v/(N*N);}
let P=[{sx:.024843714499846098,sy:.10705651416163892,t:.9372882843948901,x:.02984256055206061,y:.5055485644610599}],S=41.55739006958902;console.log(JSON.stringify({v:sample(P,4096)*S,analytic:single(P[0],6)}));