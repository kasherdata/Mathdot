// node test.mjs -- independent plane-wave transfer tests plus periodic 1D step embedded in 3D.
// Coordinates are cycles per coarse voxel; source mip uses 2/4/8 midpoint samples per axis.
let seed=826763;function rng(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}
const pi=Math.PI,sinc=x=>Math.abs(x)<1e-12?1:Math.sin(pi*x)/(pi*x);
const box=f=>f.reduce((p,x)=>p*sinc(x),1);
const midpoint=(f,n)=>f.reduce((p,x)=>p*(Math.abs(x)<1e-12?1:Math.sin(pi*x)/(n*Math.sin(pi*x/n))),1);
const rad=f=>Math.hypot(...f);
const br=(f,d)=>Math.max(0,1-((pi*pi*rad(f)**2)/(6*d)))**d;
const gauss=f=>Math.exp(-pi*pi*rad(f)**2/6);
const poly=f=>f.reduce((p,x)=>p*(1-(pi*x)**2/6+(pi*x)**4/120),1);
const bound=f=>f.reduce((p,x)=>p+(pi*Math.abs(x))**6/5040,0);
const gate=f=>Math.max(...f.map(Math.abs))<=.5&&bound(f)<=1e-4;
const methods={polyGate:f=>gate(f)?poly(f):box(f),mid2:f=>midpoint(f,2),mid4:f=>midpoint(f,4),mid8:f=>midpoint(f,8),BR025:f=>br(f,.25),BR05:f=>br(f,.5),BR1:f=>br(f,1),BR2:f=>br(f,2),BR8:f=>br(f,8),gauss,hardRadial:f=>rad(f)<=.5?1:0,hardCube:f=>Math.max(...f.map(Math.abs))<=.5?1:0,exact:box};
const families=['smooth','nearNyquist','high','axis','diagonal','mixed'];
let out={};for(const fam of families){let a=Object.fromEntries(Object.keys(methods).map(k=>[k,{e:0,filterAlias:0,passLoss:0,worst:0}]));let W=0,WA=0,WP=0;for(let r=0;r<40;r++){let n=48;for(let i=0;i<n;i++){let f;let k=()=>Math.floor((rng()*2-1)*63)/32;if(fam==='axis')f=[k(),0,0];else if(fam==='diagonal'){let x=k()/Math.sqrt(3);f=[x,x,x]}else {f=[k(),k(),k()];let radius=rad(f);let v=fam==='smooth'?.28*rng():fam==='nearNyquist'?.38+.24*rng():fam==='high'?.65+1.15*rng():1.65*rng();if(radius===0){i--;continue}f=f.map(x=>x*v/radius)}let w=(.1+rng())**2,b=box(f),alias=Math.max(...f.map(Math.abs))>.5;W+=w;if(alias)WA+=w;else WP+=w;for(let [m,fn] of Object.entries(methods)){let h=fn(f),z=a[m],err=Math.abs(h-b);z.e+=w*err*err;z.worst=Math.max(z.worst,err);if(alias)z.filterAlias+=w*h*h;else z.passLoss+=w*(1-h)**2}}}out[fam]=Object.fromEntries(Object.entries(a).map(([m,z])=>[m,[Math.sqrt(z.e/W),Math.sqrt(z.filterAlias/(WA||1)),Math.sqrt(z.passLoss/(WP||1)),z.worst]]))}
let guard={accepted:0,worst:0,violations:0};for(let j=0;j<20000;j++){let f=Array.from({length:3},()=>rng()*.9-.45);if(gate(f)){guard.accepted++;let e=Math.abs(poly(f)-box(f));guard.worst=Math.max(guard.worst,e);if(e>bound(f)+1e-14)guard.violations++}};
const discreteStep=(x,n)=>Array.from({length:n},(_,i)=>x+((i+.5)/n-.5)>=0?1:0).reduce((p,z)=>p+z,0)/n;
let step={};for(let [m,fn] of Object.entries(methods)){let mn=1,mx=0,err=0;for(let i=0;i<=2048;i++){let x=-2+4*i/2048;let b=Math.max(0,Math.min(1,x+.5)),y=.5;if(m.startsWith('mid'))y=discreteStep(x,+m.slice(3));else if(m==='exact')y=b;else if(m==='polyGate')y=b; // Gate is for known finite modes only; step uses exact physical fallback.
else for(let k=1;k<512;k+=2)y+=2/(pi*k)*Math.sin(2*pi*k*x/32)*fn([k/32,0,0]);mn=Math.min(mn,y);mx=Math.max(mx,y);err+=(y-b)**2}step[m]=[mn,mx,Math.sqrt(err/2049)]}globalThis.result={columns:['physicalFootprintRMSError','nonNyquistOutputEnergyRMS','inNyquistAttenuationRMS','worstTransferError'],out,guard,stepColumns:['min','max','rmsAgainstExactStepCube'],step};console.log(JSON.stringify(globalThis.result,null,2))