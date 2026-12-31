const run=function(){
const P=Math.PI, K=8, EPS=.005;let state=0xa43fe819;
function r(){state^=state<<13;state^=state>>>17;state^=state<<5;return (state>>>0)/4294967296}
function term(kx,ky,a){return {kx,ky,a,phase:2*P*r()}}
let cases={
  weave:[term(80,0,.09),term(0,78,.10),term(80,78,.04),term(80,-78,.025)],
  brushed:[term(4,95,.12),term(8,92,.045),term(9,71,.02),term(2,3,.025)],
  layered:[term(2,3,.08),term(17,-11,.07),term(91,2,.045),term(5,87,.04),term(41,63,.025),term(77,-45,.02),term(80,91,.015),term(8,8,.005),term(89,-74,.001),term(43,22,.001)],
  lowdetail:[term(2,0,.1),term(0,3,.06),term(4,5,.04)],
  dense:Array.from({length:40},(_,i)=>term(i+1,(17*i+11)%101-50,.008)),
  hardedge:Array.from({length:25},(_,i)=>term(2*i+1,0,.23/(2*i+1)))
};
function sinc(x){return Math.abs(x)<1e-10?1:Math.sin(x)/x}
function evalF(ts,x,y,ux,uy,vx,vy){let val=.5;for(let t of ts)val+=t.a*Math.cos(2*P*(t.kx*x+t.ky*y)+t.phase)*sinc(P*(t.kx*ux+t.ky*uy))*sinc(P*(t.kx*vx+t.ky*vy));return val}
function build(ts,N){let a=new Float64Array(N*N);for(let y=0;y<N;y++)for(let x=0;x<N;x++)a[y*N+x]=evalF(ts,(x+.5)/N,(y+.5)/N,0,0,0,0);let levels=[a];while(N>1){let m=N/2,b=new Float64Array(m*m);for(let j=0;j<m;j++)for(let i=0;i<m;i++)b[j*m+i]=(a[(2*j)*N+2*i]+a[(2*j)*N+2*i+1]+a[(2*j+1)*N+2*i]+a[(2*j+1)*N+2*i+1])/4;levels.push(b);a=b;N=m}return levels}
function sample(p,x,y,L){let N=Math.sqrt(p[0].length),max=p.length-1;L=Math.max(0,Math.min(max,L));function s(l){let n=N/2**l, a=p[l], X=x*n-.5,Y=y*n-.5,ix=Math.floor(X),iy=Math.floor(Y),u=X-ix,v=Y-iy;function at(i,j){return a[((j%n+n)%n)*n+((i%n+n)%n)]}return (1-v)*((1-u)*at(ix,iy)+u*at(ix+1,iy))+v*((1-u)*at(ix,iy+1)+u*at(ix+1,iy+1))}let lo=Math.floor(L),t=L-lo;return (1-t)*s(lo)+t*s(Math.min(max,lo+1))}
function anis(p,x,y,ux,uy,vx,vy){let U=Math.hypot(ux,uy),V=Math.hypot(vx,vy);if(V>U){[U,V]=[V,U];[ux,vx]=[vx,ux];[uy,vy]=[vy,uy]}let n=Math.min(8,Math.ceil(U/V)),N=Math.sqrt(p[0].length),l=Math.log2(N*Math.max(V,U/n)),t=0;for(let i=0;i<n;i++){let f=(i+.5)/n-.5;t+=sample(p,x+ux*f,y+uy*f,l)}return t/n}
let out={};for(let [name,terms] of Object.entries(cases)){let sorted=terms.slice().sort((a,b)=>Math.abs(b.a)-Math.abs(a.a)),short=sorted.slice(0,K),tail=sorted.slice(K).reduce((s,t)=>s+Math.abs(t.a),0),quantized=short.map(t=>({...t,a:Math.fround(t.a),phase:Math.fround(t.phase)})),quantization=short.reduce((s,t,i)=>s+Math.abs(t.a-quantized[i].a)+Math.abs(quantized[i].a)*Math.min(2,Math.abs(t.phase-quantized[i].phase)),0),certified=tail+quantization,accepted=certified<=EPS,p64=build(terms,64),p256=build(terms,256);
let stats={terms:terms.length,stored:short.length,tail,quantization,certified,accepted,quantizedMax:0,quantizedViolations:0,oracleCount:0,max:0,mean:0,baseline64:0,baseline256:0,anis256:0,violations:0,ungatedFailures:0,temporalCandidate:0,temporal256:0,oracleMax:0};
for(let i=0;i<1200;i++){let x=r()*2-.5,y=r()*2-.5,theta=r()*2*P,phi=theta+P/2+(r()-.5)*.6,U=2**(-10+8*r()),V=2**(-10+8*r()),ux=Math.cos(theta)*U,uy=Math.sin(theta)*U,vx=Math.cos(phi)*V,vy=Math.sin(phi)*V,truth=evalF(terms,x,y,ux,uy,vx,vy),c=evalF(short,x,y,ux,uy,vx,vy),base64=sample(p64,x,y,Math.log2(64*Math.max(U,V))),base256=sample(p256,x,y,Math.log2(256*Math.max(U,V))),a256=anis(p256,x,y,ux,uy,vx,vy),e=Math.abs(c-truth);
let qe=Math.abs(evalF(quantized,x,y,ux,uy,vx,vy)-truth);stats.quantizedMax=Math.max(stats.quantizedMax,qe);if(qe>certified+1e-12)stats.quantizedViolations++;stats.max=Math.max(stats.max,e);stats.mean+=e;stats.baseline64+=Math.abs(base64-truth);stats.baseline256+=Math.abs(base256-truth);stats.anis256+=Math.abs(a256-truth);if(e>tail+1e-12)stats.violations++;if(e>EPS)stats.ungatedFailures++;
let X=x+.00037,Y=y-.00021,truth2=evalF(terms,X,Y,ux,uy,vx,vy),cand2=evalF(short,X,Y,ux,uy,vx,vy),b2=sample(p256,X,Y,Math.log2(256*Math.max(U,V)));stats.temporalCandidate+=Math.abs((cand2-c)-(truth2-truth));stats.temporal256+=Math.abs((b2-base256)-(truth2-truth));
// Midpoint independent numerical integration only on relatively small widths (max frequency × width≤2) for bounded resolution error.
if(i<60&&Math.max(U,V)<=.015){stats.oracleCount++;let ans=0,n=128;for(let j=0;j<n;j++)for(let k=0;k<n;k++){let s=(k+.5)/n-.5,t=(j+.5)/n-.5;ans+=evalF(terms,x+ux*s+vx*t,y+uy*s+vy*t,0,0,0,0)}stats.oracleMax=Math.max(stats.oracleMax,Math.abs(ans/(n*n)-truth))}
}
for(let k of ['mean','baseline64','baseline256','anis256','temporalCandidate','temporal256'])stats[k]/=1200;out[name]=stats}
return out;
};
console.log(JSON.stringify(run(),null,2));
