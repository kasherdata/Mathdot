const F=Math.fround,PI=Math.PI;
const maxmip=(x,n)=>Math.max(0,Math.min(n-1,x));
function calc(r,h,size,mips,mode){r=F(r);h=F(h);let theta=F(F(Math.min(r,.999))*F(PI*.5)),a=0;
if(mode==='base'){const op=F(F(2*F(Math.tan(theta)))*h),a2=F(op*op),fh2=F(F(4*h)*h);a=F(F(op*F(F(Math.sqrt(F(a2+fh2)))-op))/F(4*h))}
else {let si;if(mode==='sin')si=F(Math.sin(theta));else {let z=F(theta*theta);si=F(theta*F(1+F(z*F(F(-1/6)+F(z*F(F(1/120)+F(z*F(-1/5040))))))))}a=F(h*F(si/F(1+si)))}
let lod=maxmip(F(Math.log2(F(F(F(a*size)/16)+1))),mips),fade=F(Math.pow(Math.max(0,Math.min(1,F(1.25-h))),F(.2)));return F(lod*fade)}
function ref(r,h,size,mips){const q=Math.sin(Math.min(r,.999)*PI*.5),a=h*q/(1+q),lod=maxmip(Math.log2(a*size/16+1),mips);return lod*Math.pow(Math.max(0,Math.min(1,1.25-h)),.2)}
function run(){let r={n:0,modes:{}};for(let mode of ['base','sin','poly'])r.modes[mode]={max:0,sq:0,bad:0,codeDifferent:0,codeMax:0,nonfinite:0};let sizes=[256,720,1080,1920,2560,3840,7680],vals=[];for(let i=1;i<89;i++)vals.push(F(F(i/255)/F(127/255)));let seed=0x741c;function rand(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/2**32}for(let k=0;k<50000;k++){let rr=k%2===0?vals[k%vals.length]:.001+rand()*.6989,h=k%4===0?10**(-8+8*rand()):Math.SQRT2*rand(),size=sizes[k%sizes.length],mips=Math.ceil(Math.log2(size)),truth=ref(F(rr),F(h),size,mips);r.n++;for(let mode of ['base','sin','poly']){let t=calc(rr,h,size,mips,mode),e=Math.abs(t-truth),x=r.modes[mode];if(!Number.isFinite(t)){x.nonfinite++;continue}x.max=Math.max(x.max,e);x.sq+=e*e;x.bad+=e>1e-4;let a=Math.round(255*t/14),b=Math.round(255*truth/14);x.codeDifferent+=a!==b;x.codeMax=Math.max(x.codeMax,Math.abs(a-b))}}
for(let m of Object.values(r.modes))m.rmse=Math.sqrt(m.sq/r.n);r.zero=['base','sin','poly'].map(m=>[m,calc(.5,0,1920,10,m)]);r.bound=(.7*PI/2)**9/362880;return r}

console.log(JSON.stringify(run(),null,2));
