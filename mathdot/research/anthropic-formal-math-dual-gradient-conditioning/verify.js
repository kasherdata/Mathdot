// Binary32 primitive operations without FMA; F64 angle/normal/display proxy.
const f=Math.fround,mul=(a,b)=>f(f(a)*f(b)),add=(a,b)=>f(f(a)+f(b)),sub=(a,b)=>f(f(a)-f(b)),div=(a,b)=>f(f(a)/f(b));
const norm=(x,y)=>{let r=Math.hypot(x,y,1);return [-x/r,-y/r,1/r]};
const angle=(a,b)=>Math.atan2(Math.hypot(a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]),a.reduce((s,v,i)=>s+v*b[i],0))*180/Math.PI;
const code=n=>{let y=Math.max(0,n[0]*.4+n[1]*(-.3)+n[2]*Math.sqrt(.75));return 255*(y<=.0031308?12.92*y:1.055*y**(1/2.4)-.055)};
let output=[];
for(let group=0;group<4;group++){
 let stats={gram:{n:0,refused:0,a2:0,c2:0,max:0},cross:{n:0,refused:0,a2:0,c2:0,max:0},naive:{n:0,refused:0,a2:0,c2:0,max:0},quant:{n:0,refused:0,a2:0,c2:0,max:0}};
 for(let i=0;i<1024;i++){
  let p=2*Math.PI*(i+.5)/1024,r=2*Math.PI*((i*137)%1024+.5)/1024;
  let a=1,b=1,s=0;
  if(group===1){a=2**(2*Math.sin(p));b=2**(2*Math.cos(r));}
  if(group===2){a=2**Math.sin(p);b=2**Math.cos(r);s=2.5*Math.sin(r+p);}
  if(group===3){a=1;let th=10**(-6+4*(i+.5)/1024);b=Math.sin(th);s=Math.cos(th);}
  let x=.32*Math.cos(p)+.12*Math.sin(r),y=.27*Math.sin(p)-.15*Math.cos(r);
  a=f(a);b=f(b);s=f(s);let gu=f(a*x),gv=f(s*x+b*y);
  let xx=gu/a,yy=(gv-s*xx)/b,reference=norm(xx,yy);
  let g00=mul(a,a),g01=mul(a,s),g11=add(mul(s,s),mul(b,b)),det=sub(mul(g00,g11),mul(g01,g01));
  let gram=null;
  if(det>0){let u=div(sub(mul(g11,gu),mul(g01,gv)),det),v=div(sub(mul(g00,gv),mul(g01,gu)),det);gram=[add(mul(a,u),mul(s,v)),mul(b,v)]}
  let d=mul(a,b),cross=[div(mul(b,gu),d),div(sub(mul(a,gv),mul(s,gu)),d)];
  let n=Math.hypot(s,b),naive=[gu+s/n*gv,b/n*gv];
  for(let [k,g] of [['gram',gram],['cross',cross],['naive',naive],['quant',[x,y]]]){
   let z=stats[k];if(!g||g.some(t=>!Number.isFinite(t))){z.refused++;continue}
   let n1=norm(...g),ang=angle(n1,reference),err=code(n1)-code(reference);z.n++;z.a2+=ang*ang;z.c2+=err*err;z.max=Math.max(z.max,ang)
  }
 }
 for(let z of Object.values(stats)){z.angleRMS=Math.sqrt(z.a2/z.n);z.codeRMS=Math.sqrt(z.c2/z.n);delete z.a2;delete z.c2}
 output.push(stats);
}
console.log(JSON.stringify(output,null,2));
