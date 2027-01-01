function run(){
let seed=0x4acbbd,rand=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296),cl=x=>Math.max(0,Math.min(1,x)),quant=x=>Math.round(cl(x)*65535)/65535;
const families=[
["order",true,(p)=>{let [l,m,h]=[...p].sort((x,y)=>x-y);return p.map((x,i)=>.56*x+(.21+i*.03)*h+(.18-i*.02)*l+(.05-i*.01)*m)}],
["orderKnot",true,p=>{let [l,m,h]=[...p].sort((x,y)=>x-y);return p.map((x,i)=>.45*x+.2*h+.1*l+.1*m+.1*Math.max(0,h-.5)+.05*Math.max(0,x-.375))}],
["affine",true,p=>[.8*p[0]+.1*p[1],.85*p[1]+.1*p[2],.9*p[2]+.1*p[0]]],
["cross",false,p=>p.map((x,i)=>.7*x+.3*p[(i+1)%3]*p[(i+2)%3])],
["smooth",false,p=>p.map((x,i)=>.7*x**2.2+.3*p[(i+1)%3]**.7)],
["shifted",false,p=>p.map((x,i)=>.7*x+.15*Math.max(x,p[(i+1)%3]+.073)+.15*Math.max(0,x-.413))]
];
function table(N,f,q){let z=new Float64Array(N*N*N*3);let i=0;for(let r=0;r<N;r++)for(let g=0;g<N;g++)for(let b=0;b<N;b++){let y=f([r/(N-1),g/(N-1),b/(N-1)]);for(let c of y)z[i++]=q?quant(c):c}return z}
function lookup(T,N,p,mode){let x=p.map(v=>v*(N-1)),i=x.map(v=>Math.min(N-2,Math.floor(v))),a=x.map((v,j)=>v-i[j]),tie=i[0]===i[1]||i[1]===i[2]||i[0]===i[2];let y=[0,0,0];function add(o,w){let ix=(((i[0]+o[0])*N+i[1]+o[1])*N+i[2]+o[2])*3;for(let c=0;c<3;c++)y[c]+=T[ix+c]*w}
if(mode==="tetra"||(mode==="guard"&&tie)){let order=[0,1,2].sort((j,k)=>a[k]-a[j]),o=[0,0,0],t=order.map(j=>a[j]);add(o,1-t[0]);o[order[0]]=1;add(o,t[0]-t[1]);o[order[1]]=1;add(o,t[1]-t[2]);o[order[2]]=1;add(o,t[2]);return {y,tetra:true}}
for(let u=0;u<2;u++)for(let v=0;v<2;v++)for(let w=0;w<2;w++)add([u,v,w],(u?a[0]:1-a[0])*(v?a[1]:1-a[1])*(w?a[2]:1-a[2]));return {y,tetra:false}}
function error(a,b){return Math.max(...a.map((v,j)=>Math.abs(v-b[j])))}
let result=[];for(let [name,eligible,f] of families){let N=9,L=33,T=table(N,f,false),Qt=table(N,f,true),B=table(L,f,true),U=table(L,f,false);let z={name,eligible,cases:0,selectedTetra:0,selectedTriSmall:0,fallback:0,guardExactViol:0,guardQuantViol:0,maxGuard:0,maxTri9:0,maxTri33:0,maxForcedTetra9:0,maxForcedTetra33:0,forcedTetra33Regression:0,rmseGuard:0,rmseTri9:0,rmseTri33:0,rmseForcedTetra9:0,sampleInstructionsGuard:0,sampleInstructionsTri:0};
for(let j=0;j<6000;j++){let p=[rand(),rand(),rand()];if(j%3===0){let x=rand();p=[cl(x+(rand()-.5)/16),cl(x+(rand()-.5)/16),cl(x+(rand()-.5)/5)]}if(j%17===0)p[j%3]=(j%2);let y=f(p),a=lookup(T,N,p,"guard"),g=eligible?lookup(Qt,N,p,"guard"):lookup(B,L,p,"tri"),b=lookup(Qt,N,p,"tri"),c=lookup(B,L,p,"tri"),d=lookup(Qt,N,p,"tetra"),e=lookup(B,L,p,"tetra");let eg=error(y,g.y),eb=error(y,b.y),ec=error(y,c.y),ed=error(y,d.y),ee=error(y,e.y);z.cases++;if(!eligible)z.fallback++;else if(g.tetra)z.selectedTetra++;else z.selectedTriSmall++;z.guardExactViol+=eligible&&error(a.y,y)>1e-12;z.guardQuantViol+=eligible&&eg>.5/65535+1e-12;z.maxGuard=Math.max(z.maxGuard,eg);z.maxTri9=Math.max(z.maxTri9,eb);z.maxTri33=Math.max(z.maxTri33,ec);z.maxForcedTetra9=Math.max(z.maxForcedTetra9,ed);z.maxForcedTetra33=Math.max(z.maxForcedTetra33,ee);z.forcedTetra33Regression+=ee>ec+1e-10;z.rmseGuard+=eg*eg;z.rmseTri9+=eb*eb;z.rmseTri33+=ec*ec;z.rmseForcedTetra9+=ed*ed;z.sampleInstructionsGuard+=g.tetra?4:1;z.sampleInstructionsTri++}
for(let k of ["rmseGuard","rmseTri9","rmseTri33","rmseForcedTetra9"])z[k]=Math.sqrt(z[k]/z.cases);result.push(z)}
return {nSmall:9,nBaseline:33,modeledBytesSmall:9**3*3*2,modeledBytesBaseline:33**3*3*2,seed:"0x4acbbd",result}
}
console.log(JSON.stringify(run(),null,2));
