"use strict";
// Independent finite periodic scalar transfer test; no engine or optical calibration.
const n=64,L=6,p=.4,max=a=>Math.max(...a),sum=a=>a.reduce((s,x)=>s+x,0),arr=f=>Array.from({length:n},(_,i)=>f(i)),wrap=x=>(x+n)%n;
function kernel(s){let a=[];for(let k=-Math.ceil(s*4);k<=Math.ceil(s*4);k++)a.push([k,Math.exp(-k*k/(2*s*s))]);let z=sum(a.map(x=>x[1]));a=a.map(([k,v])=>[k,p*v/z+(k===0?1-p:0)]);return a}
function mul(a,b){return a.map((x,i)=>x*b[i])}
function conv(f,k){return arr(x=>sum(k.map(([d,w])=>w*f[wrap(x+d)])))}
function fields(mode){return Array.from({length:L},(_,j)=>arr(i=>{let t=i/n;let tau=.05;if(mode===1)tau+=.004*(1+Math.sin(t*2*Math.PI+j*.6));if(mode===2)tau+=.04*(1+Math.sin(t*2*Math.PI+j*.6));if(mode===3)tau+=.12*(1+Math.sin(t*8*Math.PI+j*.6));if(mode===4)tau+=.7*Number(wrap(i+j*3)<n/2);if(mode===5)tau+=.3*(.5+.5*Math.sin(i*73.22+j*4.2));return Math.exp(-tau/2)}))}
function run(mode,s){let k=kernel(s),H=fields(mode),D=H.reduce(mul,arr(()=>1));
function A(f){for(let h of H)f=mul(conv(mul(f,h),k),h);return f}
function B(f){f=mul(f,D);for(let j=0;j<L;j++)f=conv(f,k);return mul(f,D)}
let cm=H.map(h=>max(arr(x=>sum(k.map(([t,w])=>w*Math.abs(h[wrap(x+t)]-h[x])))))),delta=H.map(h=>max(arr(x=>Math.abs(h[wrap(x+1)]-h[x])))),moment=sum(k.map(([t,w])=>w*Math.abs(t)));
let comm=(L-1)*sum(cm),lip=(L-1)*sum(delta)*moment;let rows=arr(()=>0),pos=arr(()=>0),neg=arr(()=>0);
for(let a=0;a<n;a++){let f=arr(x=>Number(a===x)),u=A(f),v=B(f);for(let x=0;x<n;x++){let d=u[x]-v[x];rows[x]+=Math.abs(d);pos[x]+=Math.max(0,d);neg[x]+=Math.max(0,-d)}}
let exact=max(rows),nonnegative=Math.max(max(pos),max(neg));
let worst=0;for(let j=0;j<16;j++){let f=arr(i=>.5+.5*Math.sin(i*(j+1)*2*Math.PI/n+j*.7)),u=A(f),v=B(f);worst=Math.max(worst,max(u.map((x,i)=>Math.abs(x-v[i]))))}
if(exact>comm+1e-12||comm>lip+1e-12||worst>nonnegative+1e-12)throw Error("bound violated");
return {mode,s,exactOperatorNorm:exact,exactNonnegativeMax:nonnegative,commutatorBound:comm,lipschitzBound:lip,observedWorst:worst,admit1pct:comm<=.01+1e-12}
}
function main(){return Array.from({length:6},(_,i)=>[.5,1.5,3].map(s=>run(i,s))).flat()}
if(typeof process!=="undefined")console.log(JSON.stringify(main(),null,2));
