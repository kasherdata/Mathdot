
let seed=278391;function rnd(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}
const clamp=x=>Math.max(0,Math.min(1,x)),sig=x=>1/(1+Math.exp(-x)),quant=x=>Math.round(clamp(x)*255)/255;
function make(kind,N=32){let dots=Array.from({length:18},()=>[rnd(),rnd(),.015+.045*rnd()]);return Array.from({length:N},(_,j)=>Array.from({length:N},(_,i)=>{let x=(i+.5)/N,y=(j+.5)/N,v=0;
switch(kind){case "leaf":{let a=Math.sin(3*Math.PI*y)*.06;v=sig((1-((x-.5-a)/.26)**2-((y-.5)/.43)**2)*15);break}
case "hair":{let t=Math.sin(2*Math.PI*(x*7+.17*Math.sin(y*9)+.15*y));v=sig((t-.28)*14);break}
case "flecks": v=Math.max(...dots.map(([u,w,r])=>sig((r-Math.hypot(x-u,y-w))*180)));break;
case "checker":v=sig(Math.sin(x*18*Math.PI)*Math.sin(y*18*Math.PI)*18);break;
case "ramp":v=clamp((x-.06)*1.15+.06*Math.sin(6*Math.PI*y));break;
case "holes":v=1-Math.max(...dots.map(([u,w,r])=>sig((r*1.6-Math.hypot(x-u,y-w))*100)));break;
case "mixed":v=clamp(.4+.35*Math.sin(x*16+y*13)+.22*Math.sin(x*31-y*21)+.12*(2*rnd()-1));break;
case "sparse":v=Math.max(...dots.slice(0,4).map(([u,w,r])=>sig((r*.75-Math.hypot(x-u,y-w))*250)));break;}
return quant(v)}))}
function down(a){let n=a.length/2;return Array.from({length:n},(_,i)=>Array.from({length:n},(_,j)=>quant((a[2*i][2*j]+a[2*i][2*j+1]+a[2*i+1][2*j]+a[2*i+1][2*j+1])/4)))}
function mapData(a,f){return a.map(r=>r.map(x=>quant(f(x))))}
function cover(a,thr,S=8){let n=a.length,counts=Array(thr.length).fill(0),den=(n-1)**2*S*S;for(let y=0;y<n-1;y++)for(let x=0;x<n-1;x++){let A=a[y][x],B=a[y][x+1],C=a[y+1][x],D=a[y+1][x+1];for(let i=0;i<S;i++){let u=(i+.5)/S;for(let j=0;j<S;j++){let v=(j+.5)/S,z=A*(1-u)*(1-v)+B*u*(1-v)+C*(1-u)*v+D*u*v;for(let k=0;k<thr.length;k++)if(z>=thr[k])counts[k]++;}}}return counts.map(c=>c/den)}
let T=[.1,.2,.3,.4,.5,.6,.7,.8,.9],H=[.05,.15,.25,.35,.45,.55,.65,.75,.85,.95];
const err=(v,t)=>v.reduce((s,x,i)=>s+Math.abs(x-t[i]),0)/v.length;
const werr=(v,t)=>err(v,t)+.35*Math.abs(v[4]-t[4]);
function quantileKnots(ref,a,n){let r=ref.flat().sort((a,b)=>a-b),s=a.flat().sort((a,b)=>a-b),y=[0];for(let i=1;i<n-1;i++){let z=i/(n-1),n1=s.filter(v=>v<z).length,n2=s.filter(v=>v<=z).length,p=(n1+n2)/2/s.length;y.push(r[Math.max(0,Math.min(r.length-1,Math.round(p*(r.length-1))))])}y.push(1);return y}
function interp(ys,x){let z=x*(ys.length-1),i=Math.min(ys.length-2,Math.floor(z)),t=z-i;return ys[i]*(1-t)+ys[i+1]*t}
function optimize(a,ref,tar){let bestScale={o:Infinity},bestAffine={o:Infinity},bestFixed={o:Infinity};const evaluate=f=>cover(mapData(a,f),T,4);
for(let i=0;i<=80;i++){let s=i/20,v=evaluate(x=>clamp(s*x)),e=werr(v,tar),f=Math.abs(v[4]-tar[4]);if(e<bestScale.o)bestScale={o:e,s};if(f<bestFixed.o)bestFixed={o:f,s}}
for(let i=0;i<=50;i++)for(let j=-12;j<=12;j++){let s=i/20,b=j/40,v=evaluate(x=>clamp(s*x+b)),e=werr(v,tar);if(e<bestAffine.o)bestAffine={o:e,s,b}}
const n=9,Q=quantileKnots(ref,a,n),id=Array.from({length:n},(_,i)=>i/(n-1)),aff=id.map((x,i)=>i===0?0:i===n-1?1:clamp(bestAffine.s*x+bestAffine.b));
let best={o:Infinity};
for(let start of [Q,id,aff]){let y=start.slice();let o=werr(evaluate(x=>interp(y,x)),tar);for(let step of [.125,.0625,.03125,.015625,.0078125,.00390625]){for(let pass=0;pass<3;pass++){let change=false;for(let k=1;k<n-1;k++){for(let ds of [-step,step]){let z=y.slice();z[k]=Math.max(z[k-1],Math.min(z[k+1],z[k]+ds));let t=werr(evaluate(x=>interp(z,x)),tar);if(t+1e-12<o){o=t;y=z;change=true}}}if(!change)break}}if(o<best.o)best={o,y};}
return {bestScale,bestFixed,bestAffine,Q,best}}
let result=[];for(let kind of ["leaf","hair","flecks","checker","ramp","holes","mixed","sparse"]){let src=make(kind),ref=cover(src,T,16),hold=cover(src,H,16),mean0=src.flat().reduce((a,b)=>a+b,0)/1024,a=src;for(let lev=1;lev<=3;lev++){a=down(a);let opt=optimize(a,src,ref),methods={raw:x=>x,fixed:x=>clamp(x*opt.bestFixed.s),scale:x=>clamp(x*opt.bestScale.s),affine:x=>clamp(x*opt.bestAffine.s+opt.bestAffine.b),quantile:x=>interp(opt.Q,x),piece:x=>interp(opt.best.y,x)},e={};for(let [name,f] of Object.entries(methods)){let b=mapData(a,f),c=cover(b,T,16),h=cover(b,H,16),mean=b.flat().reduce((a,b)=>a+b,0)/(b.length*b.length);e[name]={mae:err(c,ref),worst:Math.max(...c.map((x,i)=>Math.abs(x-ref[i]))),fixed:Math.abs(c[4]-ref[4]),heldout:err(h,hold),meanErr:Math.abs(mean-mean0),weighted:werr(c,ref)}}result.push({kind,lev,n:a.length,e,opt})}}console.log(JSON.stringify(result,null,2));