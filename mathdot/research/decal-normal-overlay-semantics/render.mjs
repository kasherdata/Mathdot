// Original source-only CPU illustrative comparison; not actual Godot rendering.
import { writeFileSync } from "node:fs";
function demo(){
  const W=640,H=360,R=56,cx=[80,240,400,560],cy=172,PI=Math.PI;
  const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],
    add=(a,b)=>a.map((x,i)=>x+b[i]), sub=(a,b)=>a.map((x,i)=>x-b[i]),mul=(a,s)=>a.map(x=>x*s),
    norm=a=>{let l=Math.hypot(...a);return a.map(x=>x/l)},cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],
    sat=x=>Math.max(0,Math.min(1,x)),smooth=(a,b,x)=>{let t=sat((x-a)/(b-a));return t*t*(3-2*t)};
  const NP=norm([.50,.06,.864]), TP=norm(cross([0,1,0],NP)), BP=norm(cross(NP,TP));
  const project=(p,g)=>sub(g,mul(p,dot(p,g)));
  const rotate=(p,a)=>[p[0]*Math.cos(a)+p[2]*Math.sin(a),p[1],p[2]*Math.cos(a)-p[0]*Math.sin(a)];
  const baseH=p=>.0022*Math.sin(24*p[0]+7*p[1])+.0015*Math.sin(19*p[1]-4*p[2]);
  const baseGrad=p=>add(mul([24,7,0],.0022*Math.cos(24*p[0]+7*p[1])),mul([0,19,-4],.0015*Math.cos(19*p[1]-4*p[2])));
  // Constant, shallow decorative normal texture; no geometry/displacement.
  // h and gradient serve only to author example normals.
  const phase=(u,v)=>68*u+13*v+1.05*Math.sin(17*v);
  const scH=(u,v)=>.0013*Math.sin(phase(u,v))+.0007*Math.sin(95*u-7*v);
  const grad=(u,v)=>{let c=.0013*Math.cos(phase(u,v)),d=.0007*Math.cos(95*u-7*v);return [68*c+95*d,(13+17.85*Math.cos(17*v))*c-7*d]};
  function mask(p){
    let u=dot(p,TP),v=dot(p,BP);
    // Modest oval of rub, softened boundary with ordinary mask.
    let ell=Math.hypot(u/.44,(v+.015)/.25),t=(1-smooth(.50,1,ell))*smooth(.68,.9,dot(NP,p));
    // alpha .55 at core, no hard opacity or extreme relief.
    return {u,v,a:.55*t*smooth(.6,1,.5+.5*dot(p,NP))};
  }
  function baseNormal(p){return norm(sub(p,project(p,baseGrad(p))))}
  function bakedAt(p){
    let {u,v,a}=mask(p),eps=1e-4;
    // Independently central-difference authored fields; alpha is a strength mask,
    // not a height field: its derivatives are intentionally excluded.
    let gb=[0,1,2].map(k=>{let d=[0,0,0];d[k]=eps;return (baseH(add(p,d))-baseH(sub(p,d)))/(2*eps)});
    let du=(scH(u+eps,v)-scH(u-eps,v))/(2*eps),dv=(scH(u,v+eps)-scH(u,v-eps))/(2*eps);
    return norm(sub(p,project(p,add(gb,mul(add(mul(TP,du),mul(BP,dv)),a)))));
  }
  const BU=512,BV=256,bake=new Float64Array(BU*BV*3);
  for(let y=0;y<BV;y++)for(let x=0;x<BU;x++){
    const lon=(x+.5)/BU*2*PI-PI,lat=(y+.5)/BV*PI-PI/2;
    const p=[Math.sin(lon)*Math.cos(lat),Math.sin(lat),Math.cos(lon)*Math.cos(lat)];
    bake.set(bakedAt(p),(y*BU+x)*3);
  }
  function sampleBaked(p){
    let L=Math.atan2(p[0],p[2]),A=Math.asin(p[1]),u=(L+PI)/(2*PI)*BU-.5,v=(A+PI/2)/PI*BV-.5,ix=Math.floor(u),iy=Math.floor(v);let t=u-ix,s=v-iy;
    let get=(x,y,k)=>bake[(Math.max(0,Math.min(BV-1,y))*BU+((x%BU+BU)%BU))*3+k];
    return norm([0,1,2].map(k=>((1-t)*get(ix,iy,k)+t*get(ix+1,iy,k))*(1-s)+((1-t)*get(ix,iy+1,k)+t*get(ix+1,iy+1,k))*s));
  }
  function normal(p,m){
    const {u,v,a}=mask(p),b=baseNormal(p);
    if(m===0)return b; // ordinary color only
    if(m===3)return sampleBaked(p); // independently bake static scuff
    const [gx,gy]=grad(u,v),g=add(mul(TP,gx),mul(BP,gy));
    if(m===1){ // ordinary native-shaped override: decoded unit decal normal then mix
      // normal-fade .6; typical aligned projector, alpha also applied to albedo
      let n=norm(sub(NP,g));return norm(add(mul(b,1-a),mul(n,a)));
    }
    // Established first-order surface-gradient composition, not shader proposal.
    return norm(sub(p,project(p,add(baseGrad(p),mul(g,a)))));
  }
  function shade(p,n,V,L,m){
    const {a}=mask(p), A=a;
    const texture=.95+.035*Math.sin(12*p[0]-7*p[1])+.015*Math.cos(32*p[1]+7*p[2]);
    // Brown-red painted metal knob with a restrained brighter rub color.
    const base=[.34,.105,.055].map(x=>x*texture), albedo=base.map((x,k)=>x*(1-A*.24)+[.46,.16,.09][k]*A*.24);
    const l=sat(dot(n,L)),v=sat(dot(n,V)),h=norm(add(L,V)),nh=sat(dot(n,h)),vh=sat(dot(V,h));
    const rough=.29,aa=rough*rough,a2=aa*aa,nd=nh*nh*(a2-1)+1,D=a2/(PI*nd*nd);
    const vis=.5/(l*Math.sqrt(v*v*(1-a2)+a2)+v*Math.sqrt(l*l*(1-a2)+a2)+1e-7);
    const F=.055+(1-.055)*(1-vh)**5;
    return albedo.map((x,k)=>
      x*(.15+.80*l)+(.85*D*vis*F*l)*[1,.92,.78][k]);
  }
  const srgb=x=>Math.round(255*sat(x<=.0031308?12.92*x:1.055*Math.max(0,x)**(1/2.4)-.055));
  function one(yaw,L){
    const V=rotate([0,0,1],yaw);let pixels=new Uint8Array(W*H*3), sum=[0,0,0],ns=[0,0,0],gt=[0,0,0],max=[0,0,0],rawMax=[0,0,0];let count=0;
    for(let y=0;y<H;y++)for(let x=0;x<W;x++){let i=(y*W+x)*3; let b=22;pixels.set([b,b+2,b+5],i)}
    // Supersample 2×2; compare exact display code after filtering/sRGB.
    for(let y=Math.floor(cy-R-1);y<cy+R+1;y++)for(let x=-R-1;x<R+1;x++){
      const acc=Array.from({length:4},()=>[0,0,0]);let covered=0,marked=0;
      for(let j=0;j<2;j++)for(let i=0;i<2;i++){
        let sx=(x+(i+.5)/2)/R,sy=-(y+(j+.5)/2-cy)/R,q=sx*sx+sy*sy;
        if(q>=1){for(let m=0;m<4;m++)acc[m]=add(acc[m],[.008,.0091,.0109]);continue}
        covered++;const p=rotate([sx,sy,Math.sqrt(1-q)],yaw);marked+=mask(p).a>.05;
        for(let m=0;m<4;m++)acc[m]=add(acc[m],shade(p,normal(p,m),V,L,m));
      }
      const enc=acc.map(c=>c.map(z=>srgb(z/4)));
      for(let m=0;m<4;m++)pixels.set(enc[m],(y*W+x+cx[m])*3);
      if(covered===4&&marked>0){
        count++;
        for(let m=0;m<3;m++){
          let e=enc[m].map((z,k)=>z-enc[3][k]),a=e.reduce((s,z)=>s+Math.abs(z),0)/3;sum[m]+=e.reduce((s,z)=>s+z*z,0)/3;ns[m]+=a;gt[m]+=Math.max(...e.map(Math.abs))>8;max[m]=Math.max(max[m],...e.map(Math.abs));
        }
      }
    }return{pixels,count,rmse:sum.map(s=>Math.sqrt(s/count)),mae:ns.map(s=>s/count),above8:gt,max};
  }
  const res=[one(0,norm([.58,.06,.81])),one(.26,norm([.43,.14,.89]))];
  return {W,H,res};
}
function encodePNG(W,H,pixels){
 const raw=new Uint8Array((W*3+1)*H);
 for(let y=0;y<H;y++)raw.set(pixels.slice(y*W*3,(y+1)*W*3),y*(W*3+1)+1);
 let bit=0,acc=0,def=[];
 function put(v,n){for(let k=0;k<n;k++){acc|=((v>>>k)&1)<<bit;if(++bit===8){def.push(acc);acc=0;bit=0}}}
 const rev=(v,n)=>{let r=0;for(let i=0;i<n;i++)r=(r<<1)|((v>>>i)&1);return r};
 function sym(i){let c,n;if(i<144){c=48+i;n=8}else if(i<256){c=400+i-144;n=9}else if(i<280){c=i-256;n=7}else{c=192+i-280;n=8}put(rev(c,n),n)}
 const LB=[3,4,5,6,7,8,9,10,11,13,15,17,19,23,27,31,35,43,51,59,67,83,99,115,131,163,195,227,258],
   LE=[0,0,0,0,0,0,0,0,1,1,1,1,2,2,2,2,3,3,3,3,4,4,4,4,5,5,5,5,0],
   DB=[1,2,3,4,5,7,9,13,17,25,33,49,65,97,129,193,257,385,513,769,1025,1537,2049,3073,4097,6145,8193,12289,16385,24577],
   DE=[0,0,0,0,1,1,2,2,3,3,4,4,5,5,6,6,7,7,8,8,9,9,10,10,11,11,12,12,13,13];
 put(1,1);put(1,2);
 for(let i=0;i<raw.length;){
   let l=0,d=0;for(const dst of [1,3,6,W*3+1])if(i>=dst){let n=0;while(n<258&&i+n<raw.length&&raw[i+n]===raw[i+n-dst])n++;if(n>l){l=n;d=dst}}
   if(l>=3){
      let a=LB.length-1;while(LB[a]>l)a--;sym(257+a);put(l-LB[a],LE[a]);
      let b=DB.length-1;while(DB[b]>d)b--;put(rev(b,5),5);put(d-DB[b],DE[b]);i+=l;
   }else{sym(raw[i]);i++}
 }sym(256);if(bit)def.push(acc);
 let a=1,b=0;for(const x of raw){a=(a+x)%65521;b=(b+a)%65521}
 const u32=n=>[(n>>>24)&255,(n>>>16)&255,(n>>>8)&255,n&255];
 const z=[0x78,0x01,...def,...u32((b<<16)|a)];
 const table=Array.from({length:256},(_,n)=>{for(let k=0;k<8;k++)n=(n&1)?0xedb88320^(n>>>1):n>>>1;return n>>>0});
 function chunk(name,data){const t=Array.from(name,c=>c.charCodeAt(0));let crc=0xffffffff;for(const k of t)crc=(crc>>>8)^table[(crc^k)&255];for(const k of data)crc=(crc>>>8)^table[(crc^k)&255];return [...u32(data.length),...t,...data,...u32((crc^0xffffffff)>>>0)]}
 const png=[137,80,78,71,13,10,26,10,...chunk("IHDR",[...u32(W),...u32(H),8,2,0,0,0]),...chunk("IDAT",z),...chunk("IEND",[])];
 const alpha="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
 let out="";for(let i=0;i<png.length;i+=3){const n=(png[i]<<16)|((png[i+1]||0)<<8)|(png[i+2]||0);out+=alpha[(n>>>18)&63]+alpha[(n>>>12)&63]+(i+1<png.length?alpha[(n>>>6)&63]:"=")+(i+2<png.length?alpha[n&63]:"=")}
 return out;
}
function makeSheet(data){
const labels=["Color-only","Native-style override","Gradient add","Static baked"];
let out='<svg xmlns="http://www.w3.org/2000/svg" width="640" height="720" viewBox="0 0 640 720" role="img" aria-label="Synthetic 640 by 360 gameplay-size painted knob tests; two lighting and camera views">';
for(let i=0;i<2;i++){
let y=i*360;
out+=`<image x="0" y="${y}" width="640" height="360" href="data:image/png;base64,${data[i]}"/>`;
out+=`<g fill="#d7dbe0" font-family="sans-serif" font-size="11" text-anchor="middle"><text x="320" y="${y+28}">CPU analytical fixture: ${i===0?"view 1":"view 2, light and camera shifted"}</text>`;
for(let k=0;k<4;k++)out+=`<text x="${80+160*k}" y="${y+252}">${labels[k]}</text>`;
out+=`<text x="320" y="${y+322}">Original 112px prop; same paint mask and lights, no geometry change</text></g>`;
}return out+"</svg>\n";
}
const result=demo();
const data=result.res.map(r=>encodePNG(result.W,result.H,r.pixels));
data.forEach((p,i)=>writeFileSync("frame"+i+".png",Buffer.from(p,"base64")));
writeFileSync("sheet.svg",makeSheet(data));
writeFileSync("metrics.json",JSON.stringify(result.res.map(({pixels,...m})=>m),null,2)+"\n");
