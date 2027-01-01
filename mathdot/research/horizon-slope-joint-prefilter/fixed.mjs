const n=64, tile=8, bands=2, phi=[0,Math.PI/4,Math.PI/2,3*Math.PI/4], qs=Array.from({length:65},(_,i)=>0.02+0.78*(i+.5)/65);
const pi2=2*Math.PI;
const defs=[
 ["wood", (x,y)=>.065*Math.sin(pi2*x)+.012*Math.sin(pi2*(3*x+y)), (x,y)=>[.065*pi2*Math.cos(pi2*x)+.036*pi2*Math.cos(pi2*(3*x+y)),.012*pi2*Math.cos(pi2*(3*x+y))]],
 ["stone", (x,y)=>.056*Math.sin(pi2*x)*Math.sin(pi2*y)+.021*Math.sin(pi2*(2*x+3*y))+.011*Math.cos(pi2*(5*x-y)), (x,y)=>[.056*pi2*Math.cos(pi2*x)*Math.sin(pi2*y)+.042*pi2*Math.cos(pi2*(2*x+3*y))-.055*pi2*Math.sin(pi2*(5*x-y)),.056*pi2*Math.sin(pi2*x)*Math.cos(pi2*y)+.063*pi2*Math.cos(pi2*(2*x+3*y))+.011*pi2*Math.sin(pi2*(5*x-y))]],
 ["rounded_pits",(x,y)=>.045*Math.pow(Math.sin(pi2*x),4)*Math.pow(Math.cos(pi2*y),4),(x,y)=>[.18*pi2*Math.pow(Math.sin(pi2*x),3)*Math.cos(pi2*x)*Math.pow(Math.cos(pi2*y),4),-.18*pi2*Math.pow(Math.cos(pi2*y),3)*Math.sin(pi2*y)*Math.pow(Math.sin(pi2*x),4)]]
];
const calc=(r,t)=>r.reduce((a,b)=>a+(t>=b.H?b.w*Math.max(0,t-b.m):0),0)/r.length;
const res=[];
for(const [name,h,grad] of defs)for(const direction of phi){
 const dx=Math.cos(direction),dy=Math.sin(direction), grid=[];
 for(let y=0;y<n;y++)for(let x=0;x<n;x++){
 const X=(x+.5)/n,Y=(y+.5)/n,z=h(X,Y),[gx,gy]=grad(X,Y),m=gx*dx+gy*dy,w=1/Math.sqrt(1+gx*gx+gy*gy);
 let H=Math.max(0,m);
 for(let j=1;j<=512;j++){let rad=j/256;H=Math.max(H,(h(X+dx*rad,Y+dy*rad)-z)/rad);}
 grid.push({m,w,H});
 }
 const sum={err:[0,0,0,0,0],edge:[0,0,0,0,0],max:[0,0,0,0,0],good:0,failbound:0,guardErr:0,guardBase:0,count:0,maxbound:0,temporal:[0,0,0,0,0],gate02:0,gate05:0};
 for(let sy=0;sy<n;sy+=tile)for(let sx=0;sx<n;sx+=tile){
 const a=[];for(let y=0;y<tile;y++)for(let x=0;x<tile;x++)a.push(grid[(sy+y)*n+sx+x]);
 const sz=a.length, W=a.reduce((s,r)=>s+r.w,0)/sz,M=a.reduce((s,r)=>s+r.w*r.m,0)/sz, avgH=a.reduce((s,r)=>s+r.H,0)/sz;
 const sorted=a.slice().sort((a,b)=>a.H-b.H); const groups=[];
 for(let i=0;i<bands;i++){const g=sorted.slice(i*sz/bands,(i+1)*sz/bands),l=g[0].H,u=g.at(-1).H,w=g.reduce((s,r)=>s+r.w,0)/sz,m=g.reduce((s,r)=>s+r.w*r.m,0)/sz;groups.push({l,u,w,m})}
 const nodes=Array.from({length:8},(_,i)=>i*.8/7), lut=nodes.map(t=>calc(a,t)); 
 let knots=[0,Math.min(.8,sorted[Math.floor(sz/3)].H),Math.min(.8,sorted[Math.floor(2*sz/3)].H),.8];let vals=knots.map(t=>calc(a,t));
 let old=null;
 for(const t of qs){
 const c=1/Math.sqrt(1+t*t),ref=calc(a,t)*c,normal=Math.max(0,t*W-M)*c,horizon=t>=avgH?normal:0;
 const j=Math.min(6,Math.floor(t/.8*7)),f=(t-nodes[j])/(nodes[j+1]-nodes[j]),ordinary=(lut[j]+f*(lut[j+1]-lut[j]))*c;
 let k=0;while(k<2&&t>knots[k+1])k++;const span=knots[k+1]-knots[k],f2=span>1e-12?(t-knots[k])/span:0,adaptive=(vals[k]+f2*(vals[k+1]-vals[k]))*c;
 let lower=0,upper=0,est=0;
 for(const b of groups){if(t>=b.u){const q=t*b.w-b.m;lower+=q;upper+=q;est+=q;}else if(t>=b.l){const q=b.u*b.w-b.m;upper+=q;est+=(b.u>b.l?(t-b.l)/(b.u-b.l):1)*q;}}
 lower*=c;upper*=c;est*=c;
 if(ref<lower-1e-10||ref>upper+1e-10)sum.failbound++;
 const preds=[normal,horizon,ordinary,adaptive,est];
 let e=preds.map(x=>x-ref);for(let j=0;j<e.length;j++){sum.err[j]+=e[j]*e[j];sum.max[j]=Math.max(sum.max[j],Math.abs(e[j]));sum.edge[j]+=Math.abs(e[j])>0.05?1:0;if(old)sum.temporal[j]+=(e[j]-old[j])**2;}
 old=e;
 let width=upper-lower;sum.maxbound=Math.max(sum.maxbound,width);
 if(width<=.04){sum.good++;sum.guardErr+=(est-ref)**2;sum.guardBase+=(ordinary-ref)**2;}
 if(width<=.02)sum.gate02++;if(width<=.05)sum.gate05++;
 sum.count++;
 }
 }
 res.push({name,phi:direction,count:sum.count,rms:sum.err.map(x=>Math.sqrt(x/sum.count)),gt05:sum.edge.map(x=>x/sum.count),max:sum.max,motion:sum.temporal.map(x=>Math.sqrt(x/(sum.count-64))),gate04:sum.good/sum.count,gate02:sum.gate02/sum.count,gate05:sum.gate05/sum.count,guardRms:[Math.sqrt(sum.guardErr/sum.good),Math.sqrt(sum.guardBase/sum.good)],failbound:sum.failbound,maxbound:sum.maxbound});
}
console.log(JSON.stringify(res,null,2));
