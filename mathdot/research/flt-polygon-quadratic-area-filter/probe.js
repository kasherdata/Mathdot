function run(seed){
 let rng=()=>((seed=Math.imul(seed,1664525)+1013904223|0)>>>0)/4294967296;let rngint=(a,b)=>Math.floor(a+rng()*(b-a+1));
 const cross=(a,b,c)=>(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);
 function hull(p){p.sort((a,b)=>a[0]-b[0]||a[1]-b[1]);let low=[],hi=[];for(let a of p){while(low.length>1&&cross(low.at(-2),low.at(-1),a)<=0)low.pop();low.push(a)}for(let a of p.slice().reverse()){while(hi.length>1&&cross(hi.at(-2),hi.at(-1),a)<=0)hi.pop();hi.push(a)}return low.slice(0,-1).concat(hi.slice(0,-1))}
 function clip(p){for(let [axis,sign] of [[0,1],[0,-1],[1,1],[1,-1]]){let q=[];for(let j=0;j<p.length;j++){let a=p[j],b=p[(j+1)%p.length],da=0.5-sign*a[axis],db=.5-sign*b[axis];if(da>=0)q.push(a);if((da<0)!=(db<0)){let t=da/(da-db);let z=[a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])];z[axis]=.5*sign;q.push(z)}}p=q}return p}
 let poly=(c,x,y)=>c[0]+c[1]*x+c[2]*y+c[3]*x*x+c[4]*x*y+c[5]*y*y;
 // edge Green moment formula via origin triangle signed integrals; avoids 3-point evaluations.
 function edge(p,c){let v=0,area=0;for(let i=0;i<p.length;i++){let [x,y]=p[i],[u,w]=p[(i+1)%p.length],d=x*w-y*u;area+=d*.5;v+=d*(c[0]*.5+(c[1]*(x+u)+c[2]*(y+w))/6+(c[3]*(x*x+x*u+u*u)+c[5]*(y*y+y*w+w*w))/12+c[4]*(2*x*y+x*w+u*y+2*u*w)/24)}return [area,v]}
 // baseline: fan at actual first vertex, exact degree-two barycentric 3-point triangle quadrature.
 function quad(p,c){let area=0,v=0;if(p.length<3)return [0,0];let a=p[0];for(let i=1;i+1<p.length;i++){let b=p[i],d=p[i+1],ar=cross(a,b,d)*.5;area+=ar;
 const x=(a[0]+b[0]+d[0])/6,y=(a[1]+b[1]+d[1])/6;v+=ar*(poly(c,x+a[0]/2,y+a[1]/2)+poly(c,x+b[0]/2,y+b[1]/2)+poly(c,x+d[0]/2,y+d[1]/2))/3}return [area,v]}
 // Strong baseline with same exact polynomial moment formulas in an anchored triangle fan.
 function fan(p,c){let area=0,v=0;if(p.length<3)return [0,0];let [x,y]=p[0];let cc=[poly(c,x,y),c[1]+2*c[3]*x+c[4]*y,c[2]+c[4]*x+2*c[5]*y,c[3],c[4],c[5]];
 for(let i=1;i+1<p.length;i++){let [u,w]=p[i],[a,b]=p[i+1];u-=x;w-=y;a-=x;b-=y;let d=u*b-w*a;area+=d*.5;v+=d*(cc[0]*.5+(cc[1]*(u+a)+cc[2]*(w+b))/6+(cc[3]*(u*u+u*a+a*a)+cc[5]*(w*w+w*b+b*b))/12+cc[4]*(2*u*w+u*b+a*w+2*a*b)/24)}return [area,v]}
 function inside(p,x,y){if(p.length<3)return false;for(let i=0;i<p.length;i++)if(cross(p[i],p[(i+1)%p.length],[x,y])<0)return false;return true}
 function sample(p,c,N){let a=0,v=0;for(let i=0;i<N;i++)for(let j=0;j<N;j++){let x=(i+.5)/N-.5,y=(j+.5)/N-.5;if(inside(p,x,y)){a++;v+=poly(c,x,y)}}return [a/(N*N),v/(N*N)]}
 let rows=[],stats={};
 for(let fam of ["tri","hull","needle","tiny","fully-covered","outside","high-edge"]){for(let j=0;j<400;j++){
 let p=[];if(fam==="tri"||fam==="hull")for(let i=0;i<(fam==="tri"?3:20);i++)p.push([rngint(-2048,2048)/1024,rngint(-2048,2048)/1024]);
 if(fam==="needle"){let x=rng()-.5,y=rng()-.5,a=rng()*6.28,L=.1+rng()*2,w=2**(-10-j%20),u=[Math.cos(a),Math.sin(a)],v=[-u[1],u[0]];for(let s of [-1,1])for(let t of [-1,1])p.push([x+s*L*u[0]+t*w*v[0],y+s*L*u[1]+t*w*v[1]])}
 if(fam==="tiny"){let x=rng()-.5,y=rng()-.5,d=2**(-8-j%24);p=[[x,y],[x+d,y],[x+d,y+d],[x,y+d]]}
 if(fam==="fully-covered")p=[[-2,-2],[2,-2],[2,2],[-2,2]];
 if(fam==="outside")p=[[1,1],[2,1],[2,2],[1,2]];
 if(fam==="high-edge"){let n=3+j%45,x=rng()-.5,y=rng()-.5,r=.1+.8*rng();for(let i=0;i<n;i++){let t=2*Math.PI*i/n;p.push([x+r*Math.cos(t),y+r*Math.sin(t)])}}
 p=clip(hull(p));let c=[.5,.1*(rng()-.5),.1*(rng()-.5),rng()-.5,rng()-.5,rng()-.5];rows.push({p,c,fam})}}
 let maxAbs=0,maxTiny=0,neg=0;for(let {p,c,fam} of rows){let a=edge(p,c),b=quad(p,c),f=fan(p,c);let s=stats[fam]??={n:0,edgeMax:0,fanMax:0,sample16Max:0,sample16Sum:0,sample64Max:0,sample64Sum:0,edgeRelativeMax:0,minArea:1};s.n++;s.edgeMax=Math.max(s.edgeMax,Math.abs(a[1]-b[1]),Math.abs(a[0]-b[0]));s.fanMax=Math.max(s.fanMax,Math.abs(f[1]-b[1]),Math.abs(f[0]-b[0]));if(b[0]>0){s.edgeRelativeMax=Math.max(s.edgeRelativeMax,Math.abs(a[0]-b[0])/b[0]);s.minArea=Math.min(s.minArea,b[0])}if(a[0]<0)neg++;if(s.n<=60){for(let N of [16,64]){let e=Math.abs(sample(p,c,N)[1]-b[1]);s["sample"+N+"Max"]=Math.max(s["sample"+N+"Max"],e);s["sample"+N+"Sum"]+=e}}}
 let timings={},sink=0;for(let [n,fn] of [["edge",edge],["quad",quad],["fan",fan]]){for(let k=0;k<4;k++)for(let r of rows)sink+=fn(r.p,r.c)[1];let ts=[];for(let k=0;k<5;k++){let t=Date.now();for(let u=0;u<100;u++)for(let r of rows)sink+=fn(r.p,r.c)[1];ts.push(Date.now()-t)}timings[n]=ts}
 return {stats,timings,sink,neg,rows:rows.length}
}
console.log(JSON.stringify([run(18331),run(47731)],null,2))