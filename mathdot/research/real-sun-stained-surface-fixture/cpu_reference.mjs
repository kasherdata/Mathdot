// Original independent CPU checks; native pixels are NOT read by this program.
// Run Node >=18. World position metres, y up.
import assert from "node:assert/strict";
const palette=[[.78,.09,.04],[.04,.16,.72],[.11,.60,.12],[.67,.47,.06]];
const Z=[0,0,0],W=[1,1,1], dot=(a,b)=>a.reduce((r,v,i)=>r+v*b[i],0), scale=(a,k)=>a.map(v=>v*k), norm=a=>scale(a,1/Math.sqrt(dot(a,a))), cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
function transmission(p,d) {
 if(d[1]<=.001) return W;
 const t=(2-p[1])/d[1];if(t<=0)return W;
 let x=(p[0]+t*d[0])/3+.5,y=(p[2]+t*d[2])/3+.5;
 if(x<0||x>=1||y<0||y>=1)return W;
 let X=4*x,Y=4*y,i=Math.floor(X),j=Math.floor(Y);
 if(X-i<.045||X-i>.955||Y-j<.045||Y-j>.955)return Z;
 return palette[(i+3*j)%4];
}
function blocked(p,d) {
 let tmin=0,tmax=Infinity;
 let lo=[.075,.96,-.56],hi=[.625,1.04,.16];
 for(let i=0;i<3;i++){
  if(Math.abs(d[i])<1e-15){if(p[i]<lo[i]||p[i]>hi[i])return false;continue}
  let a=(lo[i]-p[i])/d[i],b=(hi[i]-p[i])/d[i];
  tmin=Math.max(tmin,Math.min(a,b));tmax=Math.min(tmax,Math.max(a,b));
 }
 return tmax>=tmin && tmax>0;
}
function impulses(s,r,N,reference) {
 const u=norm(cross(s,Math.abs(s[1])<.95?[0,1,0]:[1,0,0])),v=cross(s,u);
 let arr=[];
 if(!r || (!reference && N===1))return [{d:s,w:1}];
 let add=(rad,ang)=>{
  let q=s.map((x,k)=>x+r*rad*(Math.cos(ang)*u[k]+Math.sin(ang)*v[k]));
  const inv=1/Math.sqrt(dot(q,q)),d=scale(q,inv);
  arr.push({d,w:inv**3*Math.max(d[1],0)});
 };
 if(reference){for(let i=0;i<N;i++)for(let j=0;j<N;j++)add(Math.sqrt((i+.5)/N),2*Math.PI*(j+.5)/N)}
 else for(let i=0;i<N;i++)add(Math.sqrt((i+.5)/N),i*2.399963229728653);
 const sum=arr.reduce((a,x)=>a+x.w,0);for(let x of arr)x.w/=sum;return arr;
}
function integrate(p,arr,b=false,enable=true){
 let c=[0,0,0];for(let {d,w} of arr){if(b&&blocked(p,d))continue;let t=enable?transmission(p,d):W;for(let k=0;k<3;k++)c[k]+=w*t[k]}
 return c;
}
const s=norm([.35,1,.18]),s2=norm([-.44,1,.27]);
let ps=[];for(let i=0;i<12;i++)for(let j=0;j<12;j++)ps.push([-2.2+4.4*(i+.5)/12,0,-2.0+4.0*(j+.5)/12]);
for(let i=0;i<5;i++)for(let j=0;j<8;j++)for(let a of [-.055,-.015,0,.015,.055])ps.push([-1.5+.75*i-2*s[0]/s[1]+a,0,-1.5+3*(j+.5)/8-2*s[2]/s[1]]);
let rows=[];
for(let a of [.25,3]){
 const r=Math.tan(a*Math.PI/180),refs=impulses(s,r,256,true),check=impulses(s,r,384,true);
 let arrays=[1,16,64].map(n=>impulses(s,r,n,false));
 let acc=[0,0,0],mx=[0,0,0],conv=0;
 for(let p of ps){let x=integrate(p,refs),y=integrate(p,check);for(let k=0;k<3;k++)conv=Math.max(conv,Math.abs(x[k]-y[k]));arrays.forEach((arr,i)=>{let z=integrate(p,arr);for(let k=0;k<3;k++){acc[i]+=(z[k]-y[k])**2;mx[i]=Math.max(mx[i],Math.abs(z[k]-y[k]))}})}
 rows.push({radius_deg:a,probes:ps.length,reference_rays:384**2,reference_convergence_max:conv,rms:acc.map(x=>Math.sqrt(x/(ps.length*3))),max:mx});
}
// The actual native scalar shadow only gives center visibility, not joint disk visibility.
let blocker={blocked:0,clear:0,shifted:0};
for(let p of ps){let b=blocked(p,s);blocker[b?"blocked":"clear"]++;if(blocked(p,s2)!==b)blocker.shifted++;assert(integrate(p,[{d:s,w:1}],true).every((x,i)=>x===(b?0:transmission(p,s)[i])))}
let moving=ps.filter(p=>transmission(p,s).some((x,k)=>x!==transmission(p,s2)[k])).length;
assert(moving>0);assert(blocker.blocked>0&&blocker.clear>0);
const wide=impulses(s,Math.tan(Math.PI/60),256,true);let peak=0,loc=null;
for(let i=0;i<40;i++)for(let j=0;j<40;j++){let p=[-.55+i*.016,0,-.65+j*.018],joint=integrate(p,wide,true),v=integrate(p,wide,true,false)[0],filter=integrate(p,wide);let e=Math.max(...joint.map((x,k)=>Math.abs(x-v*filter[k])));if(e>peak){peak=e;loc={p,joint,product:scale(filter,v)}}}
console.log(JSON.stringify({rows,blocker,moving,scalar_product_counterexample:{peak,loc},native_gpu_run:false},null,2));
